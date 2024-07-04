from sklearn.base import BaseEstimator
from sklearn.model_selection import cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import numpy as np
from .client import MLTracker

class MLTrackerEstimator:
    def __init__(self, estimator: BaseEstimator, tracker: MLTracker, experiment_name: str = None):
        self.estimator = estimator
        self.tracker = tracker
        self.experiment_name = experiment_name
        
        if experiment_name:
            self.experiment_id = tracker.create_experiment(experiment_name)
        
        params = estimator.get_params()
        tracker.log_parameters(params)
    
    def fit(self, X, y):
        self.tracker.log_parameter("n_samples", len(X))
        self.tracker.log_parameter("n_features", X.shape[1] if hasattr(X, 'shape') else len(X[0]))
        
        result = self.estimator.fit(X, y)
        
        if hasattr(self.estimator, 'score'):
            train_score = self.estimator.score(X, y)
            self.tracker.log_metric("train_score", train_score)
        
        return result
    
    def predict(self, X):
        return self.estimator.predict(X)
    
    def score(self, X, y):
        score = self.estimator.score(X, y)
        self.tracker.log_metric("test_score", score)
        return score
    
    def evaluate_classification(self, X_test, y_test):
        y_pred = self.predict(X_test)
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, average='weighted'),
            "recall": recall_score(y_test, y_pred, average='weighted'),
            "f1_score": f1_score(y_test, y_pred, average='weighted')
        }
        
        self.tracker.log_metrics(metrics)
        return metrics
    
    def cross_validate(self, X, y, cv=5):
        scores = cross_val_score(self.estimator, X, y, cv=cv)
        
        self.tracker.log_metric("cv_mean_score", np.mean(scores))
        self.tracker.log_metric("cv_std_score", np.std(scores))
        
        for i, score in enumerate(scores):
            self.tracker.log_metric(f"cv_fold_{i+1}_score", score)
        
        return scores
    
    def log_feature_importance(self):
        if hasattr(self.estimator, 'feature_importances_'):
            importances = self.estimator.feature_importances_
            for i, importance in enumerate(importances):
                self.tracker.log_metric(f"feature_importance_{i}", importance)
        elif hasattr(self.estimator, 'coef_'):
            coefs = self.estimator.coef_
            if len(coefs.shape) == 1:
                for i, coef in enumerate(coefs):
                    self.tracker.log_metric(f"coefficient_{i}", coef)
    
    def __getattr__(self, name):
        return getattr(self.estimator, name)