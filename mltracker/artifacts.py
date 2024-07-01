import os
import requests
import pickle
import joblib
import torch
from typing import Any

class ArtifactManager:
    def __init__(self, tracker, experiment_id: int):
        self.tracker = tracker
        self.experiment_id = experiment_id
        self.base_url = tracker.base_url
    
    def save_model(self, model: Any, name: str, framework: str = "auto"):
        if framework == "auto":
            if hasattr(model, 'state_dict'):
                framework = "pytorch"
            elif hasattr(model, 'predict'):
                framework = "sklearn"
            else:
                framework = "pickle"
        
        filename = f"{name}.{self._get_extension(framework)}"
        filepath = f"/tmp/{filename}"
        
        if framework == "pytorch":
            torch.save(model.state_dict(), filepath)
        elif framework == "sklearn":
            joblib.dump(model, filepath)
        else:
            with open(filepath, 'wb') as f:
                pickle.dump(model, f)
        
        self._upload_file(filepath, filename)
        os.remove(filepath)
        
        return {"name": filename, "framework": framework}
    
    def save_file(self, filepath: str, name: str = None):
        if name is None:
            name = os.path.basename(filepath)
        
        self._upload_file(filepath, name)
        return {"name": name}
    
    def _upload_file(self, filepath: str, filename: str):
        with open(filepath, 'rb') as f:
            files = {'file': (filename, f)}
            response = requests.post(
                f"{self.base_url}/experiments/{self.experiment_id}/artifacts/",
                files=files
            )
            response.raise_for_status()
    
    def _get_extension(self, framework: str) -> str:
        extensions = {
            "pytorch": "pth",
            "sklearn": "joblib",
            "pickle": "pkl"
        }
        return extensions.get(framework, "pkl")
    
    def list_artifacts(self):
        response = requests.get(f"{self.base_url}/experiments/{self.experiment_id}/artifacts/")
        response.raise_for_status()
        return response.json()
    
    def download_artifact(self, artifact_id: int, save_path: str):
        response = requests.get(f"{self.base_url}/artifacts/{artifact_id}/download")
        response.raise_for_status()
        
        with open(save_path, 'wb') as f:
            f.write(response.content)
        
        return save_path