try:
    from IPython.display import display, HTML
    from IPython.core.magic import Magics, magics_class, line_magic, cell_magic
    import IPython
    JUPYTER_AVAILABLE = True
except ImportError:
    JUPYTER_AVAILABLE = False

from .client import MLTracker

class JupyterTracker:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.tracker = MLTracker(base_url)
        self.current_experiment = None
    
    def start_experiment(self, name: str, description: str = None):
        self.current_experiment = self.tracker.create_experiment(name, description)
        if JUPYTER_AVAILABLE:
            display(HTML(f"""
            <div style="background: #e7f3ff; padding: 10px; border-radius: 5px; border-left: 4px solid #2196F3;">
                <strong>🧪 Эксперимент запущен!</strong><br>
                Название: {name}<br>
                ID: {self.current_experiment}<br>
                <a href="http://localhost:8000/web/experiments/{self.current_experiment}" target="_blank">
                    Открыть в веб-интерфейсе
                </a>
            </div>
            """))
        return self.current_experiment
    
    def log_metric(self, name: str, value: float, step: int = 0):
        self.tracker.log_metric(name, value, step)
        if JUPYTER_AVAILABLE:
            display(HTML(f"""
            <div style="background: #f0f8ff; padding: 5px; margin: 2px 0; border-radius: 3px;">
                📊 <strong>{name}:</strong> {value:.4f} (шаг {step})
            </div>
            """))
    
    def log_parameter(self, name: str, value):
        self.tracker.log_parameter(name, value)
        if JUPYTER_AVAILABLE:
            display(HTML(f"""
            <div style="background: #fff8f0; padding: 5px; margin: 2px 0; border-radius: 3px;">
                ⚙️ <strong>{name}:</strong> {value}
            </div>
            """))
    
    def show_progress(self, current: int, total: int, metric_name: str = None, metric_value: float = None):
        if not JUPYTER_AVAILABLE:
            return
        
        progress = (current / total) * 100
        bar = "█" * int(progress / 5) + "░" * (20 - int(progress / 5))
        
        metric_info = ""
        if metric_name and metric_value is not None:
            metric_info = f"| {metric_name}: {metric_value:.4f}"
        
        display(HTML(f"""
        <div style="background: #f8f9fa; padding: 10px; border-radius: 5px; font-family: monospace;">
            Progress: {bar} {progress:.1f}% ({current}/{total}) {metric_info}
        </div>
        """))
    
    def finish_experiment(self, status: str = "completed"):
        self.tracker.set_experiment_status(status)
        if JUPYTER_AVAILABLE:
            display(HTML(f"""
            <div style="background: #e8f5e8; padding: 10px; border-radius: 5px; border-left: 4px solid #4CAF50;">
                <strong>✅ Эксперимент завершён!</strong><br>
                Статус: {status}<br>
                <a href="http://localhost:8000/web/experiments/{self.current_experiment}" target="_blank">
                    Посмотреть результаты
                </a>
            </div>
            """))

if JUPYTER_AVAILABLE:
    @magics_class
    class MLTrackerMagics(Magics):
        def __init__(self, shell):
            super().__init__(shell)
            self.jupyter_tracker = JupyterTracker()
        
        @line_magic
        def mltrack_start(self, line):
            parts = line.split(',', 1)
            name = parts[0].strip()
            description = parts[1].strip() if len(parts) > 1 else None
            return self.jupyter_tracker.start_experiment(name, description)
        
        @line_magic
        def mltrack_metric(self, line):
            parts = line.split(',')
            if len(parts) >= 2:
                name = parts[0].strip()
                value = float(parts[1].strip())
                step = int(parts[2].strip()) if len(parts) > 2 else 0
                self.jupyter_tracker.log_metric(name, value, step)
        
        @line_magic
        def mltrack_param(self, line):
            parts = line.split(',', 1)
            if len(parts) >= 2:
                name = parts[0].strip()
                value = parts[1].strip()
                self.jupyter_tracker.log_parameter(name, value)
        
        @line_magic
        def mltrack_finish(self, line):
            status = line.strip() or "completed"
            self.jupyter_tracker.finish_experiment(status)
    
    def load_ipython_extension(ipython):
        ipython.register_magic_function(MLTrackerMagics(ipython).mltrack_start, 'line', 'mltrack_start')
        ipython.register_magic_function(MLTrackerMagics(ipython).mltrack_metric, 'line', 'mltrack_metric')
        ipython.register_magic_function(MLTrackerMagics(ipython).mltrack_param, 'line', 'mltrack_param')
        ipython.register_magic_function(MLTrackerMagics(ipython).mltrack_finish, 'line', 'mltrack_finish')