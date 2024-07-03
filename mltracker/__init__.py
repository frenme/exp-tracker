__version__ = "1.0.0"

from .client import MLTracker, start_experiment, log_metric, log_parameter, log_metrics, log_parameters, set_experiment_status

try:
    from .sklearn_integration import MLTrackerEstimator
    __all_sklearn__ = ["MLTrackerEstimator"]
except ImportError:
    __all_sklearn__ = []

try:
    from .pytorch_integration import MLTrackerCallback, MLTrackerTrainer
    __all_pytorch__ = ["MLTrackerCallback", "MLTrackerTrainer"]
except ImportError:
    __all_pytorch__ = []

try:
    from .jupyter_integration import JupyterTracker
    __all_jupyter__ = ["JupyterTracker"]
except ImportError:
    __all_jupyter__ = []

__all__ = [
    "MLTracker", 
    "start_experiment", 
    "log_metric", 
    "log_parameter", 
    "log_metrics", 
    "log_parameters",
    "set_experiment_status"
] + __all_sklearn__ + __all_pytorch__ + __all_jupyter__