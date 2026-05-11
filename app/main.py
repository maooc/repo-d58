from fastapi import FastAPI, Depends
from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func
from app.db.database import Base, engine, get_db
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Monitoring & Alert Service", version="1.0.0")


class MetricType(str, Enum):
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"


class AlertStatus(str, Enum):
    PENDING = "pending"
    TRIGGERED = "triggered"
    RESOLVED = "resolved"


class Metric(Base):
    __tablename__ = "metrics"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    metric_type = Column(String(50))
    value = Column(Float)
    unit = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AlertRule(Base):
    __tablename__ = "alert_rules"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    metric_type = Column(String(50))
    threshold = Column(Float)
    condition = Column(String(20))
    status = Column(String(50), default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(Integer)
    metric_value = Column(Float)
    status = Column(String(50), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MetricCreate(BaseModel):
    name: str
    metric_type: MetricType
    value: float
    unit: str


class AlertRuleCreate(BaseModel):
    name: str
    metric_type: MetricType
    threshold: float
    condition: str


class MetricResponse(BaseModel):
    id: int
    name: str
    metric_type: str
    value: float
    unit: str
    created_at: datetime

    class Config:
        from_attributes = True


@app.post("/api/metrics", response_model=MetricResponse, status_code=201)
def create_metric(metric: MetricCreate, db=Depends(get_db)):
    db_metric = Metric(name=metric.name, metric_type=metric.metric_type.value, value=metric.value, unit=metric.unit)
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric


@app.get("/api/metrics", response_model=List[MetricResponse])
def list_metrics(metric_type: Optional[str] = None, limit: int = 100, db=Depends(get_db)):
    query = db.query(Metric).order_by(Metric.created_at.desc()).limit(limit)
    if metric_type:
        query = query.filter(Metric.metric_type == metric_type)
    return query.all()


@app.post("/api/alert-rules", status_code=201)
def create_alert_rule(rule: AlertRuleCreate, db=Depends(get_db)):
    db_rule = AlertRule(name=rule.name, metric_type=rule.metric_type.value, threshold=rule.threshold, condition=rule.condition)
    db.add(db_rule)
    db.commit()
    return db_rule


@app.get("/api/alerts", status_code=201)
def list_alerts(db=Depends(get_db)):
    return db.query(Alert).all()


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/")
def root():
    return {"message": "Monitoring & Alert Service is running"}


from app.db.database import get_db

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
