import os
import json
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
from datetime import datetime
from typing import List, Dict, Optional, Callable

from app import db
from app.models import Disease, Diagnosis
from app.services.image_processing import ImageProcessor


class AdvancedModelInferenceService:
    _instance = None
    _model = None
    _labels = None
    _transform = None
    _tta_transforms = None
    _device = None
    _model_type = None
    _tta_enabled = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._device is None:
            self._device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    def load_model(self, model_path, labels_path, model_type='resnet50', tta_enabled=False):
        self._model_type = model_type
        self._tta_enabled = tta_enabled
        
        if self._model is None or self._labels is None:
            self._labels = self._load_labels(labels_path)
            num_classes = len(self._labels)
            self._model = self._build_model(num_classes, model_type)
            
            if os.path.exists(model_path):
                checkpoint = torch.load(model_path, map_location=self._device, weights_only=False)
                if 'state_dict' in checkpoint:
                    self._model.load_state_dict(checkpoint['state_dict'])
                elif 'model_state_dict' in checkpoint:
                    self._model.load_state_dict(checkpoint['model_state_dict'])
                else:
                    self._model.load_state_dict(checkpoint)
                self._model.eval()
            else:
                print(f"Warning: Model file not found at {model_path}. Using untrained model.")
            
            self._model.to(self._device)
            self._transform = self._get_transform(model_type)
            self._tta_transforms = self._get_tta_transforms(model_type)
        
        return self._model, self._labels

    def _load_labels(self, labels_path):
        if os.path.exists(labels_path):
            with open(labels_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            default_labels = self._get_default_plantvillage_labels()
            os.makedirs(os.path.dirname(labels_path), exist_ok=True)
            with open(labels_path, 'w', encoding='utf-8') as f:
                json.dump(default_labels, f, ensure_ascii=False, indent=2)
            return default_labels

    def _get_default_plantvillage_labels(self):
        return [
            "Apple___Apple_scab",
            "Apple___Black_rot",
            "Apple___Cedar_apple_rust",
            "Apple___healthy",
            "Blueberry___healthy",
            "Cherry_(including_sour)___Powdery_mildew",
            "Cherry_(including_sour)___healthy",
            "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
            "Corn_(maize)___Common_rust_",
            "Corn_(maize)___Northern_Leaf_Blight",
            "Corn_(maize)___healthy",
            "Grape___Black_rot",
            "Grape___Esca_(Black_Measles)",
            "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
            "Grape___healthy",
            "Orange___Haunglongbing_(Citrus_greening)",
            "Peach___Bacterial_spot",
            "Peach___healthy",
            "Pepper,_bell___Bacterial_spot",
            "Pepper,_bell___healthy",
            "Potato___Early_blight",
            "Potato___Late_blight",
            "Potato___healthy",
            "Raspberry___healthy",
            "Soybean___healthy",
            "Squash___Powdery_mildew",
            "Strawberry___Leaf_scorch",
            "Strawberry___healthy",
            "Tomato___Bacterial_spot",
            "Tomato___Early_blight",
            "Tomato___Late_blight",
            "Tomato___Leaf_Mold",
            "Tomato___Septoria_leaf_spot",
            "Tomato___Spider_mites Two-spotted_spider_mite",
            "Tomato___Target_Spot",
            "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
            "Tomato___Tomato_mosaic_virus",
            "Tomato___healthy"
        ]

    def _build_model(self, num_classes, model_type='resnet50'):
        if model_type.startswith('efficientnet'):
            model = self._build_efficientnet(num_classes, model_type)
        elif model_type.startswith('convnext'):
            model = self._build_convnext(num_classes, model_type)
        elif model_type.startswith('resnet'):
            model = self._build_resnet(num_classes, model_type)
        else:
            model = self._build_resnet(num_classes, 'resnet50')
        
        return model

    def _build_efficientnet(self, num_classes, model_type):
        if model_type == 'efficientnet_b3':
            model = models.efficientnet_b3(weights=models.EfficientNet_B3_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(num_ftrs, num_classes)
        elif model_type == 'efficientnet_b4':
            model = models.efficientnet_b4(weights=models.EfficientNet_B4_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(num_ftrs, num_classes)
        else:
            model = models.efficientnet_b3(weights=models.EfficientNet_B3_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(num_ftrs, num_classes)
        
        return model

    def _build_convnext(self, num_classes, model_type):
        if model_type == 'convnext_small':
            model = models.convnext_small(weights=models.ConvNeXt_Small_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[2].in_features
            model.classifier[2] = nn.Linear(num_ftrs, num_classes)
        elif model_type == 'convnext_tiny':
            model = models.convnext_tiny(weights=models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[2].in_features
            model.classifier[2] = nn.Linear(num_ftrs, num_classes)
        else:
            model = models.convnext_small(weights=models.ConvNeXt_Small_Weights.IMAGENET1K_V1)
            num_ftrs = model.classifier[2].in_features
            model.classifier[2] = nn.Linear(num_ftrs, num_classes)
        
        return model

    def _build_resnet(self, num_classes, model_type):
        if model_type == 'resnet18':
            model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        elif model_type == 'resnet34':
            model = models.resnet34(weights=models.ResNet34_Weights.IMAGENET1K_V1)
        elif model_type == 'resnet50':
            model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        elif model_type == 'resnet101':
            model = models.resnet101(weights=models.ResNet101_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)

        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
        
        return model

    def _get_transform(self, model_type='resnet50'):
        if model_type.startswith('efficientnet'):
            if model_type == 'efficientnet_b3':
                resize_size = 300
                crop_size = 300
            elif model_type == 'efficientnet_b4':
                resize_size = 380
                crop_size = 380
            else:
                resize_size = 256
                crop_size = 224
        elif model_type.startswith('convnext'):
            resize_size = 256
            crop_size = 224
        else:
            resize_size = 256
            crop_size = 224
        
        return transforms.Compose([
            transforms.Resize(resize_size),
            transforms.CenterCrop(crop_size),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    def _get_tta_transforms(self, model_type='resnet50'):
        if model_type.startswith('efficientnet'):
            if model_type == 'efficientnet_b3':
                resize_size = 300
                crop_size = 300
            elif model_type == 'efficientnet_b4':
                resize_size = 380
                crop_size = 380
            else:
                resize_size = 256
                crop_size = 224
        elif model_type.startswith('convnext'):
            resize_size = 256
            crop_size = 224
        else:
            resize_size = 256
            crop_size = 224
        
        tta_transforms = [
            transforms.Compose([
                transforms.Resize(resize_size),
                transforms.CenterCrop(crop_size),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ]),
            transforms.Compose([
                transforms.Resize(resize_size),
                transforms.RandomCrop(crop_size),
                transforms.RandomHorizontalFlip(p=1.0),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ]),
            transforms.Compose([
                transforms.Resize(resize_size),
                transforms.RandomCrop(crop_size),
                transforms.RandomVerticalFlip(p=1.0),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ]),
            transforms.Compose([
                transforms.Resize(int(resize_size * 1.1)),
                transforms.CenterCrop(crop_size),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ]),
            transforms.Compose([
                transforms.Resize(int(resize_size * 0.9)),
                transforms.Pad(int((resize_size - int(resize_size * 0.9)) / 2)),
                transforms.CenterCrop(crop_size),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ])
        ]
        
        return tta_transforms

    def preprocess_image(self, image_path, use_enhancement=False, transform=None):
        processor = ImageProcessor()
        
        if use_enhancement:
            enhanced_path = processor.enhance_image(image_path)
            if enhanced_path:
                image = Image.open(enhanced_path).convert('RGB')
            else:
                image = Image.open(image_path).convert('RGB')
        else:
            image = Image.open(image_path).convert('RGB')
        
        if transform is None:
            transform = self._transform
        
        if transform:
            tensor = transform(image).unsqueeze(0)
            return tensor.to(self._device)
        return None

    def predict(self, image_tensor, top_k=5):
        if self._model is None:
            return None, "Model not loaded"

        self._model.eval()
        with torch.no_grad():
            outputs = self._model(image_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            top_probs, top_indices = torch.topk(probabilities, top_k, dim=1)

        results = []
        for i in range(top_k):
            idx = top_indices[0][i].item()
            prob = top_probs[0][i].item()
            label = self._labels[idx] if idx < len(self._labels) else f"Unknown_{idx}"
            
            disease_name = self._parse_label_to_name(label)
            results.append({
                'label_index': idx,
                'label': label,
                'disease_name': disease_name,
                'confidence': prob,
                'is_healthy': 'healthy' in label.lower()
            })

        return results, None

    def predict_with_tta(self, image_path, top_k=5, use_enhancement=False):
        if self._model is None:
            return None, "Model not loaded"

        all_probabilities = []
        
        self._model.eval()
        with torch.no_grad():
            for transform in self._tta_transforms:
                image_tensor = self.preprocess_image(image_path, use_enhancement, transform)
                if image_tensor is None:
                    continue
                
                outputs = self._model(image_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                all_probabilities.append(probabilities)
        
        if not all_probabilities:
            return None, "No valid predictions"
        
        avg_probabilities = torch.mean(torch.cat(all_probabilities, dim=0), dim=0, keepdim=True)
        
        top_probs, top_indices = torch.topk(avg_probabilities, top_k, dim=1)

        results = []
        for i in range(top_k):
            idx = top_indices[0][i].item()
            prob = top_probs[0][i].item()
            label = self._labels[idx] if idx < len(self._labels) else f"Unknown_{idx}"
            
            disease_name = self._parse_label_to_name(label)
            results.append({
                'label_index': idx,
                'label': label,
                'disease_name': disease_name,
                'confidence': prob,
                'is_healthy': 'healthy' in label.lower(),
                'tta_enabled': True
            })

        return results, None

    def predict_from_path(self, image_path, top_k=5, use_enhancement=False, use_tta=None):
        if use_tta is None:
            use_tta = self._tta_enabled
        
        if use_tta:
            return self.predict_with_tta(image_path, top_k, use_enhancement)
        else:
            image_tensor = self.preprocess_image(image_path, use_enhancement)
            if image_tensor is None:
                return None, "Failed to preprocess image"
            return self.predict(image_tensor, top_k)

    def _parse_label_to_name(self, label):
        parts = label.replace('___', '___').split('___')
        if len(parts) >= 2:
            plant = parts[0].replace('_', ' ').replace(',', ', ')
            disease = parts[1].replace('_', ' ')
            return f"{plant} - {disease}"
        return label.replace('_', ' ')

    def get_disease_info(self, label_index):
        disease = Disease.query.filter_by(label_index=label_index).first()
        if disease:
            return disease.to_dict()
        
        if self._labels and label_index < len(self._labels):
            label = self._labels[label_index]
            name = self._parse_label_to_name(label)
            
            return {
                'name': name,
                'label': label,
                'label_index': label_index,
                'is_healthy': 'healthy' in label.lower()
            }
        
        return None

    def get_model_info(self):
        return {
            'model_type': self._model_type,
            'device': str(self._device),
            'num_classes': len(self._labels) if self._labels else 0,
            'tta_enabled': self._tta_enabled
        }
