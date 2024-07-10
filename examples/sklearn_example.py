from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
import mltracker

print("Starting ML experiments with MLTracker...")

iris = load_iris()
X, y = iris.data, iris.target
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

experiment_id = mltracker.start_experiment(
    name="Iris Classification Comparison",
    description="Comparing RandomForest vs LogisticRegression on Iris dataset"
)

models = {
    "RandomForest": RandomForestClassifier(n_estimators=100, random_state=42),
    "LogisticRegression": LogisticRegression(random_state=42, max_iter=200)
}

for model_name, model in models.items():
    mltracker.log_parameter("model_type", model_name)
    
    if model_name == "RandomForest":
        mltracker.log_parameter("n_estimators", 100)
    else:
        mltracker.log_parameter("max_iter", 200)
    
    model.fit(X_train, y_train)
    
    train_score = model.score(X_train, y_train)
    test_score = model.score(X_test, y_test)
    
    mltracker.log_metric(f"{model_name}_train_accuracy", train_score)
    mltracker.log_metric(f"{model_name}_test_accuracy", test_score)

mltracker.set_experiment_status("completed")
print(f"Experiment completed! View results at: http://localhost:8000/web/experiments/{experiment_id}")