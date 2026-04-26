import os
import json
from pathlib import Path
from PIL import Image
import torch
import torch.nn as nn
from torchvision import models, transforms
from typing import List, Dict, Optional, Tuple


class PestDetectionModel:
    def __init__(self, model_path: str, labels_path: str, device: str = None, model_type: str = 'resnet50'):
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
        
        self.model.eval()
    
    def _load_labels(self) -> List[str]:
        if not self.labels_path.exists():
            raise FileNotFoundError(f'Labels file not found: {self.labels_path}')
        
        with open(self.labels_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_model(self) -> nn.Module:
        if self.model_type == 'resnet18':
            model = models.resnet18(weights=None)
        elif self.model_type == 'resnet34':
            model = models.resnet34(weights=None)
        elif self.model_type == 'resnet50':
            model = models.resnet50(weights=None)
        elif self.model_type == 'resnet101':
            model = models.resnet101(weights=None)
        else:
            raise ValueError(f'Unsupported model type: {self.model_type}')
        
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
        return transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
    
    def preprocess_image(self, image_path: str) -> torch.Tensor:
        image = Image.open(image_path).convert('RGB')
        tensor = self.transform(image).unsqueeze(0)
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
    
    def _parse_label_to_name(self, label: str) -> str:
        parts = label.replace('___', '___').split('___')
        if len(parts) >= 2:
            plant = parts[0].replace('_', ' ').replace(',', ', ')
            disease = parts[1].replace('_', ' ')
            return f'{plant} - {disease}'
        return label.replace('_', ' ')
    
    def predict_from_path(self, image_path: str, top_k: int = 5) -> List[Dict]:
        image_tensor = self.preprocess_image(image_path)
        return self.predict(image_tensor, top_k=top_k)
    
    def predict_batch(self, image_paths: List[str], top_k: int = 5) -> List[List[Dict]]:
        results = []
        for path in image_paths:
            try:
                pred = self.predict_from_path(path, top_k=top_k)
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
