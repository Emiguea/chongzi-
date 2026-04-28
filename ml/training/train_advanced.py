import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, WeightedRandomSampler
from torchvision import models, transforms, datasets
from torch.optim.lr_scheduler import StepLR, CosineAnnealingLR
import argparse
import json
from datetime import datetime
from pathlib import Path
import numpy as np

import sys
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from ml.models.advanced_models import FocalLoss, MixUp, CutMix


def get_transforms(is_train=True, model_type='resnet50'):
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
    
    if is_train:
        return transforms.Compose([
            transforms.RandomResizedCrop(crop_size),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(),
            transforms.RandomRotation(30),
            transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.1),
            transforms.RandomAffine(degrees=0, translate=(0.1, 0.1), scale=(0.9, 1.1)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
    else:
        return transforms.Compose([
            transforms.Resize(resize_size),
            transforms.CenterCrop(crop_size),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])


def build_model(num_classes, model_type='resnet50', pretrained=True):
    if model_type.startswith('efficientnet'):
        model = build_efficientnet(num_classes, model_type, pretrained)
    elif model_type.startswith('convnext'):
        model = build_convnext(num_classes, model_type, pretrained)
    elif model_type.startswith('resnet'):
        model = build_resnet(num_classes, model_type, pretrained)
    else:
        raise ValueError(f"Unsupported model type: {model_type}")
    
    return model


def build_efficientnet(num_classes, model_type, pretrained):
    if model_type == 'efficientnet_b3':
        if pretrained:
            model = models.efficientnet_b3(weights=models.EfficientNet_B3_Weights.IMAGENET1K_V1)
        else:
            model = models.efficientnet_b3(weights=None)
        num_ftrs = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(num_ftrs, num_classes)
    elif model_type == 'efficientnet_b4':
        if pretrained:
            model = models.efficientnet_b4(weights=models.EfficientNet_B4_Weights.IMAGENET1K_V1)
        else:
            model = models.efficientnet_b4(weights=None)
        num_ftrs = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(num_ftrs, num_classes)
    else:
        raise ValueError(f"Unsupported EfficientNet type: {model_type}")
    
    return model


def build_convnext(num_classes, model_type, pretrained):
    if model_type == 'convnext_small':
        if pretrained:
            model = models.convnext_small(weights=models.ConvNeXt_Small_Weights.IMAGENET1K_V1)
        else:
            model = models.convnext_small(weights=None)
        num_ftrs = model.classifier[2].in_features
        model.classifier[2] = nn.Linear(num_ftrs, num_classes)
    elif model_type == 'convnext_tiny':
        if pretrained:
            model = models.convnext_tiny(weights=models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1)
        else:
            model = models.convnext_tiny(weights=None)
        num_ftrs = model.classifier[2].in_features
        model.classifier[2] = nn.Linear(num_ftrs, num_classes)
    else:
        raise ValueError(f"Unsupported ConvNeXt type: {model_type}")
    
    return model


def build_resnet(num_classes, model_type, pretrained):
    if model_type == 'resnet18':
        if pretrained:
            model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet18(weights=None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet34':
        if pretrained:
            model = models.resnet34(weights=models.ResNet34_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet34(weights=None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet50':
        if pretrained:
            model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet50(weights=None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet101':
        if pretrained:
            model = models.resnet101(weights=models.ResNet101_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet101(weights=None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    else:
        raise ValueError(f"Unsupported ResNet type: {model_type}")
    
    return model


def get_class_weights(dataset):
    class_counts = np.bincount(dataset.targets)
    total_samples = len(dataset.targets)
    class_weights = total_samples / (len(class_counts) * class_counts)
    return torch.tensor(class_weights, dtype=torch.float32)


def train_model(model, train_loader, val_loader, criterion, optimizer, scheduler, 
                num_epochs, device, save_dir, early_stopping_patience=10,
                use_mixup=False, use_cutmix=False, mixup_alpha=0.2, cutmix_alpha=1.0):
    
    best_val_acc = 0.0
    patience_counter = 0
    
    mixup = MixUp(alpha=mixup_alpha) if use_mixup else None
    cutmix = CutMix(alpha=cutmix_alpha) if use_cutmix else None
    
    history = {
        'train_loss': [],
        'train_acc': [],
        'val_loss': [],
        'val_acc': []
    }
    
    for epoch in range(num_epochs):
        print(f'Epoch {epoch + 1}/{num_epochs}')
        print('-' * 10)
        
        for phase in ['train', 'val']:
            if phase == 'train':
                model.train()
                loader = train_loader
            else:
                model.eval()
                loader = val_loader
            
            running_loss = 0.0
            running_corrects = 0
            total_samples = 0
            
            for inputs, labels in loader:
                inputs = inputs.to(device)
                labels = labels.to(device)
                
                optimizer.zero_grad()
                
                with torch.set_grad_enabled(phase == 'train'):
                    if phase == 'train' and (use_mixup or use_cutmix):
                        if use_cutmix and np.random.rand() < 0.5:
                            mixed_inputs, labels_a, labels_b, lam = cutmix(inputs, labels)
                            outputs = model(mixed_inputs)
                            loss = CutMix.cutmix_criterion(criterion, outputs, labels_a, labels_b, lam)
                        elif use_mixup:
                            mixed_inputs, labels_a, labels_b, lam = mixup(inputs, labels)
                            outputs = model(mixed_inputs)
                            loss = MixUp.mixup_criterion(criterion, outputs, labels_a, labels_b, lam)
                        else:
                            outputs = model(inputs)
                            loss = criterion(outputs, labels)
                    else:
                        outputs = model(inputs)
                        loss = criterion(outputs, labels)
                    
                    _, preds = torch.max(outputs, 1)
                    
                    if phase == 'train':
                        loss.backward()
                        optimizer.step()
                
                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)
                total_samples += inputs.size(0)
            
            epoch_loss = running_loss / total_samples
            epoch_acc = running_corrects.double() / total_samples
            
            print(f'{phase} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')
            
            if phase == 'train':
                history['train_loss'].append(epoch_loss)
                history['train_acc'].append(epoch_acc.item())
            else:
                history['val_loss'].append(epoch_loss)
                history['val_acc'].append(epoch_acc.item())
                
                if epoch_acc > best_val_acc:
                    best_val_acc = epoch_acc
                    patience_counter = 0
                    
                    best_model_path = save_dir / 'best_model.pth'
                    torch.save({
                        'epoch': epoch,
                        'model_state_dict': model.state_dict(),
                        'optimizer_state_dict': optimizer.state_dict(),
                        'best_val_acc': best_val_acc,
                        'history': history
                    }, best_model_path)
                    print(f'Best model saved with validation accuracy: {best_val_acc:.4f}')
                else:
                    patience_counter += 1
        
        if phase == 'train':
            scheduler.step()
        
        if patience_counter >= early_stopping_patience:
            print(f'Early stopping triggered after {epoch + 1} epochs')
            break
        
        print()
    
    final_model_path = save_dir / 'final_model.pth'
    torch.save({
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'best_val_acc': best_val_acc,
        'history': history
    }, final_model_path)
    
    print(f'Training complete. Best validation accuracy: {best_val_acc:.4f}')
    
    return model, history, best_val_acc


def main():
    parser = argparse.ArgumentParser(description='Train advanced model for pest detection')
    
    parser.add_argument('--data_dir', type=str, required=True,
                        help='Path to dataset directory (should have train/val subdirectories)')
    parser.add_argument('--model_type', type=str, default='efficientnet_b3',
                        choices=['resnet18', 'resnet34', 'resnet50', 'resnet101',
                                 'efficientnet_b3', 'efficientnet_b4',
                                 'convnext_tiny', 'convnext_small'],
                        help='Model type to use')
    parser.add_argument('--batch_size', type=int, default=32,
                        help='Batch size for training')
    parser.add_argument('--num_epochs', type=int, default=50,
                        help='Number of epochs to train')
    parser.add_argument('--learning_rate', type=float, default=0.001,
                        help='Initial learning rate')
    parser.add_argument('--step_size', type=int, default=7,
                        help='Step size for learning rate scheduler')
    parser.add_argument('--gamma', type=float, default=0.1,
                        help='Gamma for learning rate scheduler')
    parser.add_argument('--save_dir', type=str, default='./saved_models',
                        help='Directory to save trained models')
    parser.add_argument('--no_pretrained', action='store_true',
                        help='Do not use pretrained weights')
    parser.add_argument('--early_stopping_patience', type=int, default=10,
                        help='Patience for early stopping')
    parser.add_argument('--num_workers', type=int, default=4,
                        help='Number of workers for data loading')
    
    parser.add_argument('--use_mixup', action='store_true',
                        help='Use MixUp data augmentation')
    parser.add_argument('--use_cutmix', action='store_true',
                        help='Use CutMix data augmentation')
    parser.add_argument('--mixup_alpha', type=float, default=0.2,
                        help='Alpha parameter for MixUp')
    parser.add_argument('--cutmix_alpha', type=float, default=1.0,
                        help='Alpha parameter for CutMix')
    
    parser.add_argument('--use_focal_loss', action='store_true',
                        help='Use Focal Loss instead of CrossEntropyLoss')
    parser.add_argument('--focal_gamma', type=float, default=2.0,
                        help='Gamma parameter for Focal Loss')
    parser.add_argument('--use_class_weights', action='store_true',
                        help='Use class weights for loss function')
    
    parser.add_argument('--optimizer', type=str, default='SGD',
                        choices=['SGD', 'Adam', 'AdamW'],
                        help='Optimizer to use')
    parser.add_argument('--scheduler', type=str, default='StepLR',
                        choices=['StepLR', 'CosineAnnealingLR'],
                        help='Learning rate scheduler to use')
    parser.add_argument('--weight_decay', type=float, default=1e-4,
                        help='Weight decay for optimizer')
    
    args = parser.parse_args()
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'Using device: {device}')
    
    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    experiment_dir = save_dir / f'{args.model_type}_{timestamp}'
    experiment_dir.mkdir(exist_ok=True)
    
    data_dir = Path(args.data_dir)
    train_dir = data_dir / 'train'
    val_dir = data_dir / 'val'
    
    if not train_dir.exists():
        raise ValueError(f'Train directory not found: {train_dir}')
    if not val_dir.exists():
        raise ValueError(f'Validation directory not found: {val_dir}')
    
    train_dataset = datasets.ImageFolder(train_dir, transform=get_transforms(is_train=True, model_type=args.model_type))
    val_dataset = datasets.ImageFolder(val_dir, transform=get_transforms(is_train=False, model_type=args.model_type))
    
    class_weights = None
    if args.use_class_weights:
        class_weights = get_class_weights(train_dataset)
        print(f'Class weights: {class_weights}')
    
    train_sampler = None
    if args.use_class_weights:
        sample_weights = class_weights[train_dataset.targets]
        train_sampler = WeightedRandomSampler(sample_weights, len(sample_weights), replacement=True)
    
    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=(train_sampler is None),
        sampler=train_sampler,
        num_workers=args.num_workers,
        pin_memory=True
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        pin_memory=True
    )
    
    class_names = train_dataset.classes
    num_classes = len(class_names)
    print(f'Number of classes: {num_classes}')
    print(f'Class names: {class_names}')
    
    labels_path = experiment_dir / 'labels.json'
    with open(labels_path, 'w', encoding='utf-8') as f:
        json.dump(class_names, f, ensure_ascii=False, indent=2)
    print(f'Labels saved to: {labels_path}')
    
    model = build_model(
        num_classes=num_classes,
        model_type=args.model_type,
        pretrained=not args.no_pretrained
    )
    model = model.to(device)
    
    if args.use_focal_loss:
        alpha = class_weights if args.use_class_weights else None
        criterion = FocalLoss(alpha=alpha, gamma=args.focal_gamma)
        print(f'Using Focal Loss with gamma={args.focal_gamma}')
    else:
        if args.use_class_weights:
            criterion = nn.CrossEntropyLoss(weight=class_weights.to(device))
        else:
            criterion = nn.CrossEntropyLoss()
    
    if args.optimizer == 'SGD':
        optimizer = optim.SGD(model.parameters(), lr=args.learning_rate, momentum=0.9, weight_decay=args.weight_decay)
    elif args.optimizer == 'Adam':
        optimizer = optim.Adam(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    elif args.optimizer == 'AdamW':
        optimizer = optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    
    if args.scheduler == 'StepLR':
        scheduler = StepLR(optimizer, step_size=args.step_size, gamma=args.gamma)
    elif args.scheduler == 'CosineAnnealingLR':
        scheduler = CosineAnnealingLR(optimizer, T_max=args.num_epochs)
    
    config = {
        'model_type': args.model_type,
        'pretrained': not args.no_pretrained,
        'batch_size': args.batch_size,
        'num_epochs': args.num_epochs,
        'learning_rate': args.learning_rate,
        'step_size': args.step_size,
        'gamma': args.gamma,
        'num_classes': num_classes,
        'class_names': class_names,
        'device': str(device),
        'use_mixup': args.use_mixup,
        'use_cutmix': args.use_cutmix,
        'mixup_alpha': args.mixup_alpha,
        'cutmix_alpha': args.cutmix_alpha,
        'use_focal_loss': args.use_focal_loss,
        'focal_gamma': args.focal_gamma,
        'use_class_weights': args.use_class_weights,
        'optimizer': args.optimizer,
        'scheduler': args.scheduler,
        'weight_decay': args.weight_decay
    }
    
    config_path = experiment_dir / 'config.json'
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print('-' * 50)
    print('Training Configuration:')
    for key, value in config.items():
        print(f'  {key}: {value}')
    print('-' * 50)
    
    model, history, best_val_acc = train_model(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        criterion=criterion,
        optimizer=optimizer,
        scheduler=scheduler,
        num_epochs=args.num_epochs,
        device=device,
        save_dir=experiment_dir,
        early_stopping_patience=args.early_stopping_patience,
        use_mixup=args.use_mixup,
        use_cutmix=args.use_cutmix,
        mixup_alpha=args.mixup_alpha,
        cutmix_alpha=args.cutmix_alpha
    )
    
    history_path = experiment_dir / 'history.json'
    with open(history_path, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    
    print(f'\nTraining completed successfully!')
    print(f'Best validation accuracy: {best_val_acc:.4f}')
    print(f'Models saved to: {experiment_dir}')


if __name__ == '__main__':
    main()
