from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db, init_db, Experiment, Metric, Parameter
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

app = FastAPI(title="ML Experiment Tracker", version="1.0.0")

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