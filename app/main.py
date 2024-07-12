from fastapi import FastAPI, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from app.database import get_db, init_db, Experiment, Metric, Parameter, Artifact
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import plotly.graph_objects as go
import plotly.utils
import json
import os
import shutil
from collections import defaultdict

app = FastAPI(title="ML Experiment Tracker", version="1.0.0")
templates = Jinja2Templates(directory="app/templates")

class ExperimentCreate(BaseModel):
    name: str
    description: Optional[str] = None

class ExperimentResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: datetime
    status: str
    
    class Config:
        from_attributes = True

class MetricCreate(BaseModel):
    name: str
    value: float
    step: int = 0

class ParameterCreate(BaseModel):
    name: str
    value: str

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ML Experiment Tracker"}

@app.get("/")
async def root():
    return {
        "message": "ML Experiment Tracker", 
        "version": "1.0.0",
        "endpoints": {
            "experiments": "/experiments/",
            "web_ui": "/web",
            "api_docs": "/docs",
            "health": "/health"
        }
    }

@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    total_experiments = db.query(Experiment).count()
    total_metrics = db.query(Metric).count()
    total_artifacts = db.query(Artifact).count()
    
    return {
        "total_experiments": total_experiments,
        "total_metrics": total_metrics,
        "total_artifacts": total_artifacts
    }

@app.post("/experiments/", response_model=ExperimentResponse)
async def create_experiment(
    experiment: ExperimentCreate, 
    db: Session = Depends(get_db)
):
    db_experiment = Experiment(
        name=experiment.name,
        description=experiment.description
    )
    db.add(db_experiment)
    db.commit()
    db.refresh(db_experiment)
    return db_experiment

@app.get("/experiments/", response_model=List[ExperimentResponse])
async def get_experiments(db: Session = Depends(get_db)):
    experiments = db.query(Experiment).all()
    return experiments

@app.get("/experiments/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment

@app.patch("/experiments/{experiment_id}")
async def update_experiment_status(experiment_id: int, status_data: dict, db: Session = Depends(get_db)):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    if "status" in status_data:
        experiment.status = status_data["status"]
        db.commit()
    
    return {"message": "Experiment updated successfully"}

@app.delete("/experiments/{experiment_id}")
async def delete_experiment(experiment_id: int, db: Session = Depends(get_db)):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    db.query(Metric).filter(Metric.experiment_id == experiment_id).delete()
    db.query(Parameter).filter(Parameter.experiment_id == experiment_id).delete()
    db.query(Artifact).filter(Artifact.experiment_id == experiment_id).delete()
    db.delete(experiment)
    db.commit()
    
    import shutil
    artifacts_dir = os.path.join("artifacts", f"experiment_{experiment_id}")
    if os.path.exists(artifacts_dir):
        shutil.rmtree(artifacts_dir)
    
    return {"message": "Experiment deleted successfully"}

@app.post("/experiments/{experiment_id}/metrics/")
async def log_metric(
    experiment_id: int,
    metric: MetricCreate,
    db: Session = Depends(get_db)
):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    db_metric = Metric(
        experiment_id=experiment_id,
        name=metric.name,
        value=metric.value,
        step=metric.step
    )
    db.add(db_metric)
    db.commit()
    return {"message": "Metric logged successfully"}

@app.post("/experiments/{experiment_id}/parameters/")
async def log_parameter(
    experiment_id: int,
    parameter: ParameterCreate,
    db: Session = Depends(get_db)
):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    db_parameter = Parameter(
        experiment_id=experiment_id,
        name=parameter.name,
        value=parameter.value
    )
    db.add(db_parameter)
    db.commit()
    return {"message": "Parameter logged successfully"}

@app.get("/experiments/{experiment_id}/metrics/")
async def get_metrics(experiment_id: int, db: Session = Depends(get_db)):
    metrics = db.query(Metric).filter(Metric.experiment_id == experiment_id).all()
    return metrics

@app.get("/experiments/{experiment_id}/parameters/")
async def get_parameters(experiment_id: int, db: Session = Depends(get_db)):
    parameters = db.query(Parameter).filter(Parameter.experiment_id == experiment_id).all()
    return parameters

@app.get("/web", response_class=HTMLResponse)
async def web_experiments(request: Request, db: Session = Depends(get_db)):
    experiments = db.query(Experiment).order_by(Experiment.created_at.desc()).all()
    return templates.TemplateResponse("experiments.html", {"request": request, "experiments": experiments})

@app.post("/web/experiments")
async def web_create_experiment(name: str = Form(...), description: str = Form(""), db: Session = Depends(get_db)):
    db_experiment = Experiment(name=name, description=description)
    db.add(db_experiment)
    db.commit()
    return RedirectResponse(url="/web", status_code=303)

@app.get("/web/experiments/{experiment_id}", response_class=HTMLResponse)
async def web_experiment_detail(request: Request, experiment_id: int, db: Session = Depends(get_db)):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    metrics = db.query(Metric).filter(Metric.experiment_id == experiment_id).all()
    parameters = db.query(Parameter).filter(Parameter.experiment_id == experiment_id).all()
    artifacts = db.query(Artifact).filter(Artifact.experiment_id == experiment_id).all()
    
    metric_plots = {}
    if metrics:
        metric_data = defaultdict(list)
        for metric in metrics:
            metric_data[metric.name].append((metric.step, metric.value))
        
        for metric_name, values in metric_data.items():
            values.sort(key=lambda x: x[0])
            steps, vals = zip(*values) if values else ([], [])
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=steps, y=vals, mode='lines+markers', name=metric_name))
            fig.update_layout(title=f"Метрика: {metric_name}", xaxis_title="Шаг", yaxis_title="Значение")
            
            metric_plots[metric_name] = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return templates.TemplateResponse("experiment_detail.html", {
        "request": request, 
        "experiment": experiment, 
        "metrics": metrics,
        "parameters": parameters,
        "metric_plots": metric_plots,
        "artifacts": artifacts
    })

@app.get("/web/compare", response_class=HTMLResponse)
async def web_compare_experiments(request: Request, exp: List[int] = [], db: Session = Depends(get_db)):
    all_experiments = db.query(Experiment).order_by(Experiment.created_at.desc()).all()
    
    if not exp:
        return templates.TemplateResponse("compare.html", {
            "request": request,
            "all_experiments": all_experiments,
            "selected_experiments": [],
            "experiments": [],
            "parameters_comparison": {},
            "metrics_comparison": {},
            "metric_plots": {}
        })
    
    experiments = db.query(Experiment).filter(Experiment.id.in_(exp)).all()
    
    parameters_comparison = {}
    metrics_comparison = {}
    metric_plots = {}
    
    for experiment in experiments:
        parameters = db.query(Parameter).filter(Parameter.experiment_id == experiment.id).all()
        for param in parameters:
            if param.name not in parameters_comparison:
                parameters_comparison[param.name] = {}
            parameters_comparison[param.name][experiment.id] = param.value
    
    all_metric_names = set()
    experiment_metrics = {}
    
    for experiment in experiments:
        metrics = db.query(Metric).filter(Metric.experiment_id == experiment.id).all()
        experiment_metrics[experiment.id] = {}
        
        for metric in metrics:
            all_metric_names.add(metric.name)
            if metric.name not in experiment_metrics[experiment.id]:
                experiment_metrics[experiment.id][metric.name] = []
            experiment_metrics[experiment.id][metric.name].append((metric.step, metric.value))
    
    for metric_name in all_metric_names:
        metrics_comparison[metric_name] = {}
        
        fig = go.Figure()
        
        for experiment in experiments:
            if metric_name in experiment_metrics[experiment.id]:
                values = experiment_metrics[experiment.id][metric_name]
                values.sort(key=lambda x: x[0])
                
                if values:
                    latest_value = values[-1][1]
                    metrics_comparison[metric_name][experiment.id] = latest_value
                    
                    steps, vals = zip(*values)
                    fig.add_trace(go.Scatter(
                        x=steps, 
                        y=vals, 
                        mode='lines+markers', 
                        name=experiment.name,
                        line=dict(width=2)
                    ))
        
        fig.update_layout(
            title=f"Сравнение метрики: {metric_name}",
            xaxis_title="Шаг",
            yaxis_title="Значение",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        metric_plots[metric_name] = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return templates.TemplateResponse("compare.html", {
        "request": request,
        "all_experiments": all_experiments,
        "selected_experiments": exp,
        "experiments": experiments,
        "parameters_comparison": parameters_comparison,
        "metrics_comparison": metrics_comparison,
        "metric_plots": metric_plots
    })

@app.post("/experiments/{experiment_id}/artifacts/")
async def upload_artifact(
    experiment_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    
    from .config import settings
    artifacts_dir = os.path.join(settings.ARTIFACTS_DIR, f"experiment_{experiment_id}")
    os.makedirs(artifacts_dir, exist_ok=True)
    
    file_path = os.path.join(artifacts_dir, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    file_size = os.path.getsize(file_path)
    
    db_artifact = Artifact(
        experiment_id=experiment_id,
        name=file.filename,
        file_path=file_path,
        file_type=file.content_type,
        size=file_size
    )
    db.add(db_artifact)
    db.commit()
    
    return {"message": "Artifact uploaded successfully", "artifact_id": db_artifact.id}

@app.get("/experiments/{experiment_id}/artifacts/")
async def get_artifacts(experiment_id: int, db: Session = Depends(get_db)):
    artifacts = db.query(Artifact).filter(Artifact.experiment_id == experiment_id).all()
    return artifacts

@app.get("/artifacts/{artifact_id}/download")
async def download_artifact(artifact_id: int, db: Session = Depends(get_db)):
    artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    
    if not os.path.exists(artifact.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=artifact.file_path,
        filename=artifact.name,
        media_type=artifact.file_type
    )