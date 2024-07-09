import mltracker
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
import numpy as np

iris = load_iris()
X, y = iris.data, iris.target
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

models = {
    "RandomForest": RandomForestClassifier(random_state=42),
    "SVM": SVC(random_state=42),
    "LogisticRegression": LogisticRegression(random_state=42, max_iter=200)
}

hyperparams = {
    "RandomForest": [
        {"n_estimators": 50}, 
        {"n_estimators": 100}, 
        {"n_estimators": 200}
    ],
    "SVM": [
        {"C": 0.1}, 
        {"C": 1.0}, 
        {"C": 10.0}
    ],
    "LogisticRegression": [
        {"C": 0.1}, 
        {"C": 1.0}, 
        {"C": 10.0}
    ]
}

results = []

for model_name, model_class in models.items():
    for i, params in enumerate(hyperparams[model_name]):
        experiment_id = mltracker.start_experiment(
            f"{model_name}_experiment_{i+1}",
            f"Testing {model_name} with parameters {params}"
        )
        
        model = model_class(**params)
        mltracker.log_parameter("model_type", model_name)
        
        for param_name, param_value in params.items():
            mltracker.log_parameter(param_name, param_value)
        
        model.fit(X_train, y_train)
        
        train_score = model.score(X_train, y_train)
        test_score = model.score(X_test, y_test)
        
        mltracker.log_metric("train_accuracy", train_score)
        mltracker.log_metric("test_accuracy", test_score)
        
        results.append({
            "experiment_id": experiment_id,
            "model": model_name,
            "params": params,
            "test_score": test_score
        })
        
        mltracker.set_experiment_status("completed")

best_result = max(results, key=lambda x: x["test_score"])
print(f"Best experiment: {best_result['model']} with {best_result['params']}")
print(f"Test accuracy: {best_result['test_score']:.4f}")
print(f"Experiment ID: {best_result['experiment_id']}")