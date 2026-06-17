from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class FailureInjectionRequest(BaseModel):
    scenario: str

class ApprovalRequest(BaseModel):
    approved: bool

class MetricState(BaseModel):
    cpu: float
    memory: float
    latency: float
    error_rate: float
    connections: int
    timestamp: str

class IncidentTimelineEvent(BaseModel):
    timestamp: str
    event: str
    agent: str

class IncidentResponse(BaseModel):
    id: str
    scenario: str
    status: str
    root_cause: str
    action_taken: str
    confidence: float
    created_at: str
    resolved_at: Optional[str] = None
    logs: List[str]
    metrics_at_incident: Dict[str, Any]
    timeline: List[IncidentTimelineEvent]

class KnowledgeBaseResponse(BaseModel):
    scenario: str
    root_cause: str
    recommended_remediation: str
    success_count: int
    failure_count: int

# Configuration updates
class LLMConfigRequest(BaseModel):
    provider: str
    api_base: str
    api_key: str
    model: str

# Diagnostic Sandbox
class DiagnoseRequest(BaseModel):
    logs: str
    metrics: Optional[Dict[str, Any]] = None

# Infrastructure Mode configuration
class InfraConfigRequest(BaseModel):
    mode: str  # "simulation" or "production"
    prometheus_url: Optional[str] = None
    cooldown_minutes: Optional[int] = None
    max_retries: Optional[int] = None

# Webhook Alert Ingestion
class AlertmanagerWebhook(BaseModel):
    receiver: Optional[str] = None
    status: str
    alerts: List[Dict[str, Any]]

# Ingest single log line
class IngestLineRequest(BaseModel):
    log_line: str
    metrics_override: Optional[Dict[str, Any]] = None

# Custom stream requests
class StartStreamRequest(BaseModel):
    logs: List[str]
    delay: float = 1.0
