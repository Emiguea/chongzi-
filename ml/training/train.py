import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import models, transforms, datasets
from torch.optim.lr_scheduler import StepLR
import argparse
import json
from datetime import datetime
from pathlib import Path


def get_transforms(is_train=True):
    if is_train:
        return transforms.Compose([
            transforms.RandomResizedCrop(224),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(15),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
    else:
        return transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])


def build_model(num_classes, model_type='resnet50', pretrained=True):
    if model_type == 'resnet18':
        model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet34':
        model = models.resnet34(weights=models.ResNet34_Weights.IMAGENET1K_V1 if pretrained else None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet50':
        model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1 if pretrained else None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    elif model_type == 'resnet101':
        model = models.resnet101(weights=models.ResNet101_Weights.IMAGENET1K_V1 if pretrained else None)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    
    else:
        raise ValueError(f"Unsupported model type: {model_type}")
    
    return model


def train_model(model, train_loader, val_loader, criterion, optimizer, scheduler, 
                num_epochs, device, save_dir, early_stopping_patience=10):
    best_val_acc = 0.0
    patience_counter = 0
    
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
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)
                    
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
    parser = argparse.ArgumentParser(description='Train ResNet model for pest detection')
    
    parser.add_argument('--data_dir', type=str, required=True,
                        help='Path to dataset directory (should have train/val subdirectories)')
    parser.add_argument('--model_type', type=str, default='resnet50',
                        choices=['resnet18', 'resnet34', 'resnet50', 'resnet101'],
                        help='ResNet model type to use')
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
    
    train_dataset = datasets.ImageFolder(train_dir, transform=get_transforms(is_train=True))
    val_dataset = datasets.ImageFolder(val_dir, transform=get_transforms(is_train=False))
    
    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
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
    
    criterion = nn.CrossEntropyLoss()
    
    optimizer = optim.SGD(model.parameters(), lr=args.learning_rate, momentum=0.9)
    
    scheduler = StepLR(optimizer, step_size=args.step_size, gamma=args.gamma)
    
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
        'device': str(device)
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
        early_stopping_patience=args.early_stopping_patience
    )
    
    history_path = experiment_dir / 'history.json'
    with open(history_path, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    
    print(f'\nTraining completed successfully!')
    print(f'Best validation accuracy: {best_val_acc:.4f}')
    print(f'Models saved to: {experiment_dir}')


if __name__ == '__main__':
    main()
