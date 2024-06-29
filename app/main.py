from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from app.database import get_db, init_db, Experiment, Metric, Parameter
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import plotly.graph_objects as go
import plotly.utils
import json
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

@app.get("/")
async def root():
    return {"message": "ML Experiment Tracker"}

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
        "metric_plots": metric_plots
    })