import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from .client import MLTracker

class MLTrackerCallback:
    def __init__(self, tracker: MLTracker, log_every: int = 10):
        self.tracker = tracker
        self.log_every = log_every
        self.epoch = 0
        self.step = 0
    
    def on_epoch_start(self):
        self.epoch += 1
    
    def on_batch_end(self, loss: float):
        self.step += 1
        if self.step % self.log_every == 0:
            self.tracker.log_metric("batch_loss", loss, step=self.step)
    
    def on_epoch_end(self, train_loss: float, val_loss: float = None, **metrics):
        self.tracker.log_metric("epoch_train_loss", train_loss, step=self.epoch)
        
        if val_loss is not None:
            self.tracker.log_metric("epoch_val_loss", val_loss, step=self.epoch)
        
        for metric_name, value in metrics.items():
            self.tracker.log_metric(f"epoch_{metric_name}", value, step=self.epoch)

class MLTrackerTrainer:
    def __init__(self, model: nn.Module, tracker: MLTracker, experiment_name: str = None):
        self.model = model
        self.tracker = tracker
        self.callback = MLTrackerCallback(tracker)
        
        if experiment_name:
            self.experiment_id = tracker.create_experiment(experiment_name)
        
        self._log_model_info()
    
    def _log_model_info(self):
        total_params = sum(p.numel() for p in self.model.parameters())
        trainable_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        
        self.tracker.log_parameter("total_parameters", total_params)
        self.tracker.log_parameter("trainable_parameters", trainable_params)
        self.tracker.log_parameter("model_class", self.model.__class__.__name__)
    
    def train_epoch(self, train_loader: DataLoader, criterion, optimizer, device="cpu"):
        self.model.train()
        self.callback.on_epoch_start()
        
        running_loss = 0.0
        num_batches = 0
        
        for batch_idx, (data, target) in enumerate(train_loader):
            data, target = data.to(device), target.to(device)
            
            optimizer.zero_grad()
            output = self.model(data)
            loss = criterion(output, target)
            loss.backward()
            optimizer.step()
            
            batch_loss = loss.item()
            running_loss += batch_loss
            num_batches += 1
            
            self.callback.on_batch_end(batch_loss)
        
        epoch_loss = running_loss / num_batches
        self.callback.on_epoch_end(epoch_loss)
        
        return epoch_loss
    
    def validate(self, val_loader: DataLoader, criterion, device="cpu"):
        self.model.eval()
        
        running_loss = 0.0
        correct = 0
        total = 0
        
        with torch.no_grad():
            for data, target in val_loader:
                data, target = data.to(device), target.to(device)
                output = self.model(data)
                loss = criterion(output, target)
                
                running_loss += loss.item()
                
                _, predicted = torch.max(output.data, 1)
                total += target.size(0)
                correct += (predicted == target).sum().item()
        
        val_loss = running_loss / len(val_loader)
        val_accuracy = correct / total
        
        self.callback.on_epoch_end(0, val_loss, accuracy=val_accuracy)
        
        return val_loss, val_accuracy
    
    def fit(self, train_loader: DataLoader, val_loader: DataLoader, criterion, optimizer, 
            epochs: int, device="cpu"):
        
        self.tracker.log_parameter("epochs", epochs)
        self.tracker.log_parameter("optimizer", optimizer.__class__.__name__)
        self.tracker.log_parameter("criterion", criterion.__class__.__name__)
        
        best_val_loss = float('inf')
        
        for epoch in range(epochs):
            train_loss = self.train_epoch(train_loader, criterion, optimizer, device)
            val_loss, val_accuracy = self.validate(val_loader, criterion, device)
            
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.tracker.log_metric("best_val_loss", best_val_loss, step=epoch+1)
        
        self.tracker.set_experiment_status("completed")