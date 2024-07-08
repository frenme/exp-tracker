import hashlib
import json
from typing import Dict, Any
from datetime import datetime

def generate_experiment_hash(name: str, parameters: Dict[str, Any]) -> str:
    data = {"name": name, "parameters": parameters}
    json_str = json.dumps(data, sort_keys=True)
    return hashlib.md5(json_str.encode()).hexdigest()[:8]

def format_duration(start_time: datetime, end_time: datetime = None) -> str:
    if end_time is None:
        end_time = datetime.utcnow()
    
    duration = end_time - start_time
    total_seconds = int(duration.total_seconds())
    
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    
    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"

def sanitize_filename(filename: str) -> str:
    import re
    return re.sub(r'[^\w\-_.]', '_', filename)