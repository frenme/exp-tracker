import requests
import json
from typing import Dict, Any, Optional, Union
import os
import time

class MLTracker:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.current_experiment_id = None
        
    def create_experiment(self, name: str, description: str = None) -> int:
        data = {"name": name}
        if description:
            data["description"] = description
            
        response = requests.post(f"{self.base_url}/experiments/", json=data)
        response.raise_for_status()
        
        experiment = response.json()
        self.current_experiment_id = experiment["id"]
        return experiment["id"]
    
    def set_experiment(self, experiment_id: int):
        self.current_experiment_id = experiment_id
    
    def log_metric(self, name: str, value: float, step: int = 0, experiment_id: Optional[int] = None):
        exp_id = experiment_id or self.current_experiment_id
        if exp_id is None:
            raise ValueError("No experiment set. Call create_experiment() or set_experiment() first.")
        
        data = {"name": name, "value": value, "step": step}
        try:
            response = requests.post(f"{self.base_url}/experiments/{exp_id}/metrics/", json=data, timeout=10)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Warning: Failed to log metric {name}: {e}")
    
    def log_parameter(self, name: str, value: Any, experiment_id: Optional[int] = None):
        exp_id = experiment_id or self.current_experiment_id
        if exp_id is None:
            raise ValueError("No experiment set. Call create_experiment() or set_experiment() first.")
        
        data = {"name": name, "value": str(value)}
        response = requests.post(f"{self.base_url}/experiments/{exp_id}/parameters/", json=data)
        response.raise_for_status()
    
    def log_metrics(self, metrics: Dict[str, float], step: int = 0, experiment_id: Optional[int] = None):
        for name, value in metrics.items():
            self.log_metric(name, value, step, experiment_id)
    
    def log_parameters(self, parameters: Dict[str, Any], experiment_id: Optional[int] = None):
        for name, value in parameters.items():
            self.log_parameter(name, value, experiment_id)
    
    def set_experiment_status(self, status: str, experiment_id: Optional[int] = None):
        exp_id = experiment_id or self.current_experiment_id
        if exp_id is None:
            raise ValueError("No experiment set. Call create_experiment() or set_experiment() first.")
        
        data = {"status": status}
        response = requests.patch(f"{self.base_url}/experiments/{exp_id}", json=data)
        response.raise_for_status()
    
    def get_artifact_manager(self, experiment_id: Optional[int] = None):
        from .artifacts import ArtifactManager
        exp_id = experiment_id or self.current_experiment_id
        if exp_id is None:
            raise ValueError("No experiment set. Call create_experiment() or set_experiment() first.")
        
        return ArtifactManager(self, exp_id)

_global_tracker = MLTracker()

def start_experiment(name: str, description: str = None, base_url: str = "http://localhost:8000") -> int:
    global _global_tracker
    _global_tracker = MLTracker(base_url)
    return _global_tracker.create_experiment(name, description)

def log_metric(name: str, value: float, step: int = 0):
    _global_tracker.log_metric(name, value, step)

def log_parameter(name: str, value: Any):
    _global_tracker.log_parameter(name, value)

def log_metrics(metrics: Dict[str, float], step: int = 0):
    _global_tracker.log_metrics(metrics, step)

def log_parameters(parameters: Dict[str, Any]):
    _global_tracker.log_parameters(parameters)

def set_experiment_status(status: str):
    _global_tracker.set_experiment_status(status)