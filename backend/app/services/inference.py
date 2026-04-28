import os
import json
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
from datetime import datetime

from app import db
from app.models import Disease, Diagnosis
from app.services.image_processing import ImageProcessor


class ModelInferenceService:
    _instance = None
    _model = None
    _labels = None
    _transform = None
    _device = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._device is None:
            self._device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    def load_model(self, model_path, labels_path):
        if self._model is None or self._labels is None:
            self._labels = self._load_labels(labels_path)
            num_classes = len(self._labels)
            self._model = self._build_resnet_model(num_classes)
            
            if os.path.exists(model_path):
                checkpoint = torch.load(model_path, map_location=self._device, weights_only=False)
                if 'state_dict' in checkpoint:
                    self._model.load_state_dict(checkpoint['state_dict'])
                else:
                    self._model.load_state_dict(checkpoint)
                self._model.eval()
            else:
                print(f"Warning: Model file not found at {model_path}. Using untrained model.")
            
            self._model.to(self._device)
            self._transform = self._get_transform()
        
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

    def _build_resnet_model(self, num_classes, model_type='resnet50'):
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

    def _get_transform(self):
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    def preprocess_image(self, image_path, use_enhancement=False):
        processor = ImageProcessor()
        
        if use_enhancement:
            enhanced_path = processor.enhance_image(image_path)
            if enhanced_path:
                image = Image.open(enhanced_path).convert('RGB')
            else:
                image = Image.open(image_path).convert('RGB')
        else:
            image = Image.open(image_path).convert('RGB')
        
        if self._transform:
            tensor = self._transform(image).unsqueeze(0)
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
