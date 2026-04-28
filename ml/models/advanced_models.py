import os
import json
from pathlib import Path
from PIL import Image
import torch
import torch.nn as nn
from torchvision import models, transforms
from typing import List, Dict, Optional, Tuple, Callable
import numpy as np


class FocalLoss(nn.Module):
    def __init__(self, alpha=None, gamma=2.0, reduction='mean'):
        super(FocalLoss, self).__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction
        
        if isinstance(alpha, (list, np.ndarray)):
            self.alpha = torch.tensor(alpha, dtype=torch.float32)
    
    def forward(self, inputs, targets):
        ce_loss = nn.functional.cross_entropy(inputs, targets, reduction='none')
        pt = torch.exp(-ce_loss)
        
        if self.alpha is not None:
            if self.alpha.device != inputs.device:
                self.alpha = self.alpha.to(inputs.device)
            alpha_t = self.alpha[targets]
            focal_loss = alpha_t * (1 - pt) ** self.gamma * ce_loss
        else:
            focal_loss = (1 - pt) ** self.gamma * ce_loss
        
        if self.reduction == 'mean':
            return focal_loss.mean()
        elif self.reduction == 'sum':
            return focal_loss.sum()
        else:
            return focal_loss


class MixUp:
    def __init__(self, alpha=0.2):
        self.alpha = alpha
    
    def __call__(self, x, y):
        if self.alpha > 0:
            lam = np.random.beta(self.alpha, self.alpha)
        else:
            lam = 1
        
        batch_size = x.size()[0]
        index = torch.randperm(batch_size).to(x.device)
        
        mixed_x = lam * x + (1 - lam) * x[index, :]
        y_a, y_b = y, y[index]
        
        return mixed_x, y_a, y_b, lam
    
    @staticmethod
    def mixup_criterion(criterion, pred, y_a, y_b, lam):
        return lam * criterion(pred, y_a) + (1 - lam) * criterion(pred, y_b)


class CutMix:
    def __init__(self, alpha=1.0):
        self.alpha = alpha
    
    def __call__(self, x, y):
        if self.alpha > 0:
            lam = np.random.beta(self.alpha, self.alpha)
        else:
            lam = 1
        
        batch_size = x.size()[0]
        index = torch.randperm(batch_size).to(x.device)
        
        bbx1, bby1, bbx2, bby2 = self._rand_bbox(x.size(), lam)
        x[:, :, bbx1:bbx2, bby1:bby2] = x[index, :, bbx1:bbx2, bby1:bby2]
        
        lam = 1 - ((bbx2 - bbx1) * (bby2 - bby1) / (x.size()[-1] * x.size()[-2]))
        
        y_a, y_b = y, y[index]
        
        return x, y_a, y_b, lam
    
    def _rand_bbox(self, size, lam):
        W = size[2]
        H = size[3]
        cut_rat = np.sqrt(1. - lam)
        cut_w = np.int(W * cut_rat)
        cut_h = np.int(H * cut_rat)
        
        cx = np.random.randint(W)
        cy = np.random.randint(H)
        
        bbx1 = np.clip(cx - cut_w // 2, 0, W)
        bby1 = np.clip(cy - cut_h // 2, 0, H)
        bbx2 = np.clip(cx + cut_w // 2, 0, W)
        bby2 = np.clip(cy + cut_h // 2, 0, H)
        
        return bbx1, bby1, bbx2, bby2
    
    @staticmethod
    def cutmix_criterion(criterion, pred, y_a, y_b, lam):
        return lam * criterion(pred, y_a) + (1 - lam) * criterion(pred, y_b)


class AdvancedPestDetectionModel:
    def __init__(self, model_path: str, labels_path: str, device: str = None, model_type: str = 'efficientnet_b3'):
        self.model_path = Path(model_path)
        self.labels_path = Path(labels_path)
        self.model_type = model_type
        
        if device:
            self.device = torch.device(device)
        else:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        print(f'Using device: {self.device}')
        
        self.labels = self._load_labels()
        self.num_classes = len(self.labels)
        self.model = self._build_model()
        self._load_weights()
        self.transform = self._get_transform()
        self.tta_transforms = self._get_tta_transforms()
        
        self.model.eval()
    
    def _load_labels(self) -> List[str]:
        if not self.labels_path.exists():
            raise FileNotFoundError(f'Labels file not found: {self.labels_path}')
        
        with open(self.labels_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_model(self) -> nn.Module:
        if self.model_type.startswith('efficientnet'):
            model = self._build_efficientnet()
        elif self.model_type.startswith('convnext'):
            model = self._build_convnext()
        elif self.model_type.startswith('resnet'):
            model = self._build_resnet()
        else:
            raise ValueError(f'Unsupported model type: {self.model_type}')
        
        return model
    
    def _build_efficientnet(self) -> nn.Module:
        if self.model_type == 'efficientnet_b3':
            model = models.efficientnet_b3(weights=None)
            num_ftrs = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(num_ftrs, self.num_classes)
        elif self.model_type == 'efficientnet_b4':
            model = models.efficientnet_b4(weights=None)
            num_ftrs = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(num_ftrs, self.num_classes)
        else:
            raise ValueError(f'Unsupported EfficientNet type: {self.model_type}')
        
        return model
    
    def _build_convnext(self) -> nn.Module:
        if self.model_type == 'convnext_small':
            model = models.convnext_small(weights=None)
            num_ftrs = model.classifier[2].in_features
            model.classifier[2] = nn.Linear(num_ftrs, self.num_classes)
        elif self.model_type == 'convnext_tiny':
            model = models.convnext_tiny(weights=None)
            num_ftrs = model.classifier[2].in_features
            model.classifier[2] = nn.Linear(num_ftrs, self.num_classes)
        else:
            raise ValueError(f'Unsupported ConvNeXt type: {self.model_type}')
        
        return model
    
    def _build_resnet(self) -> nn.Module:
        if self.model_type == 'resnet18':
            model = models.resnet18(weights=None)
        elif self.model_type == 'resnet34':
            model = models.resnet34(weights=None)
        elif self.model_type == 'resnet50':
            model = models.resnet50(weights=None)
        elif self.model_type == 'resnet101':
            model = models.resnet101(weights=None)
        else:
            raise ValueError(f'Unsupported ResNet type: {self.model_type}')
        
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, self.num_classes)
        
        return model
    
    def _load_weights(self):
        if not self.model_path.exists():
            raise FileNotFoundError(f'Model file not found: {self.model_path}')
        
        checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=False)
        
        if 'state_dict' in checkpoint:
            self.model.load_state_dict(checkpoint['state_dict'])
        elif 'model_state_dict' in checkpoint:
            self.model.load_state_dict(checkpoint['model_state_dict'])
        else:
            self.model.load_state_dict(checkpoint)
        
        self.model.to(self.device)
        print(f'Model loaded from: {self.model_path}')
    
    def _get_transform(self) -> transforms.Compose:
        if self.model_type.startswith('efficientnet'):
            if self.model_type == 'efficientnet_b3':
                resize_size = 300
                crop_size = 300
            elif self.model_type == 'efficientnet_b4':
                resize_size = 380
                crop_size = 380
            else:
                resize_size = 256
                crop_size = 224
        elif self.model_type.startswith('convnext'):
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
    
    def _get_tta_transforms(self) -> List[Callable]:
        if self.model_type.startswith('efficientnet'):
            if self.model_type == 'efficientnet_b3':
                resize_size = 300
                crop_size = 300
            elif self.model_type == 'efficientnet_b4':
                resize_size = 380
                crop_size = 380
            else:
                resize_size = 256
                crop_size = 224
        elif self.model_type.startswith('convnext'):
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
    
    def preprocess_image(self, image_path: str, transform: Callable = None) -> torch.Tensor:
        image = Image.open(image_path).convert('RGB')
        if transform is None:
            transform = self.transform
        tensor = transform(image).unsqueeze(0)
        return tensor.to(self.device)
    
    def predict(self, image_tensor: torch.Tensor, top_k: int = 5) -> List[Dict]:
        with torch.no_grad():
            outputs = self.model(image_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            top_probs, top_indices = torch.topk(probabilities, top_k, dim=1)
        
        results = []
        for i in range(top_k):
            idx = top_indices[0][i].item()
            prob = top_probs[0][i].item()
            
            if idx < len(self.labels):
                label = self.labels[idx]
            else:
                label = f'Unknown_{idx}'
            
            disease_name = self._parse_label_to_name(label)
            
            results.append({
                'label_index': idx,
                'label': label,
                'disease_name': disease_name,
                'confidence': prob,
                'is_healthy': 'healthy' in label.lower()
            })
        
        return results
    
    def predict_with_tta(self, image_path: str, top_k: int = 5) -> List[Dict]:
        all_probabilities = []
        
        with torch.no_grad():
            for transform in self.tta_transforms:
                image_tensor = self.preprocess_image(image_path, transform)
                outputs = self.model(image_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                all_probabilities.append(probabilities)
        
        avg_probabilities = torch.mean(torch.cat(all_probabilities, dim=0), dim=0, keepdim=True)
        
        top_probs, top_indices = torch.topk(avg_probabilities, top_k, dim=1)
        
        results = []
        for i in range(top_k):
            idx = top_indices[0][i].item()
            prob = top_probs[0][i].item()
            
            if idx < len(self.labels):
                label = self.labels[idx]
            else:
                label = f'Unknown_{idx}'
            
            disease_name = self._parse_label_to_name(label)
            
            results.append({
                'label_index': idx,
                'label': label,
                'disease_name': disease_name,
                'confidence': prob,
                'is_healthy': 'healthy' in label.lower(),
                'tta_enabled': True
            })
        
        return results
    
    def _parse_label_to_name(self, label: str) -> str:
        parts = label.replace('___', '___').split('___')
        if len(parts) >= 2:
            plant = parts[0].replace('_', ' ').replace(',', ', ')
            disease = parts[1].replace('_', ' ')
            return f'{plant} - {disease}'
        return label.replace('_', ' ')
    
    def predict_from_path(self, image_path: str, top_k: int = 5, use_tta: bool = False) -> List[Dict]:
        if use_tta:
            return self.predict_with_tta(image_path, top_k=top_k)
        else:
            image_tensor = self.preprocess_image(image_path)
            return self.predict(image_tensor, top_k=top_k)
    
    def predict_batch(self, image_paths: List[str], top_k: int = 5, use_tta: bool = False) -> List[List[Dict]]:
        results = []
        for path in image_paths:
            try:
                pred = self.predict_from_path(path, top_k=top_k, use_tta=use_tta)
                results.append(pred)
            except Exception as e:
                print(f'Error predicting {path}: {e}')
                results.append([])
        return results
    
    def get_class_names(self) -> List[str]:
        return self.labels
    
    def get_num_classes(self) -> int:
        return self.num_classes
    
    def get_disease_info(self, label_index: int) -> Optional[Dict]:
        if 0 <= label_index < len(self.labels):
            label = self.labels[label_index]
            return {
                'label_index': label_index,
                'label': label,
                'disease_name': self._parse_label_to_name(label),
                'is_healthy': 'healthy' in label.lower()
            }
        return None
