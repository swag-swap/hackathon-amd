import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime
import os

from app.database import init_db, get_incidents, get_knowledge_base, save_incident
from app.simulator import InfrastructureSimulator, infer_metrics_from_log_text
from app.agents.orchestrator import AgentOrchestrator
from app.schemas import (
    FailureInjectionRequest, ApprovalRequest, IncidentResponse, 
    KnowledgeBaseResponse, LLMConfigRequest, DiagnoseRequest,
    InfraConfigRequest, AlertmanagerWebhook, IngestLineRequest,
    StartStreamRequest
)
from app.model_client import update_llm_config, LLM_CONFIG
from app.observability import update_obs_config, OBS_CONFIG
from app.safety_gate import update_safety_config, SAFETY_CONFIG
from app.agents.detection import DetectionAgent
from app.agents.correlation import CorrelationAgent
from app.agents.rca import RcaAgent
from app.agents.decision import DecisionAgent

# Global singletons
simulator = None
orchestrator = None

# Sandbox singletons
transient_detection = DetectionAgent()
transient_correlation = CorrelationAgent()
transient_rca = RcaAgent()
transient_decision = DecisionAgent()

SANDBOX_LOG_FILE = "sandbox_audit.log"

@asynccontextmanager
async def lifespan(app: FastAPI):
    global simulator, orchestrator
    init_db()
    
    # Clean up sandbox log on start
    try:
        if os.path.exists(SANDBOX_LOG_FILE):
            os.remove(SANDBOX_LOG_FILE)
    except Exception:
        pass
        
    simulator = InfrastructureSimulator()
    orchestrator = AgentOrchestrator(simulator)
    yield
    if simulator:
        simulator.stop()
    if orchestrator:
        orchestrator.stop()

app = FastAPI(
    title="HealOps AI Backend API",
    description="REST backend orchestrating multi-agent self-healing infrastructure operations.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"name": "HealOps AI API", "status": "ONLINE"}

@app.get("/api/simulator/state")
def get_simulator_state():
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    return simulator.get_state()

@app.post("/api/simulator/inject")
def inject_failure(req: FailureInjectionRequest):
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    
    success = simulator.inject_failure(req.scenario)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot inject failure while an active incident recovery is in progress."
        )
    return {"message": f"Successfully injected scenario: {req.scenario}"}

@app.post("/api/simulator/reset")
def reset_simulator():
    if not simulator or not orchestrator:
        raise HTTPException(status_code=503, detail="Services not ready")
    
    simulator.clear_failure()
    with orchestrator.lock:
        orchestrator.active_incident = None
        
    return {"message": "Simulator reset completed. All systems operational."}

# Ingest single log line
@app.post("/api/simulator/ingest-line")
def ingest_log_line(req: IngestLineRequest):
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    
    simulator.inject_custom_log_line(req.log_line, req.metrics_override)
    return {"message": "Log line successfully ingested into live stream."}

# Custom stream endpoints
@app.post("/api/simulator/stream/start")
def start_custom_stream(req: StartStreamRequest):
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    simulator.start_custom_stream(req.logs, req.delay)
    return {"message": "Server-side log streaming started successfully."}

@app.post("/api/simulator/stream/pause")
def pause_custom_stream():
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    simulator.pause_custom_stream()
    return {"message": "Server-side log streaming paused."}

@app.post("/api/simulator/stream/resume")
def resume_custom_stream():
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    simulator.resume_custom_stream()
    return {"message": "Server-side log streaming resumed."}

@app.post("/api/simulator/stream/reset")
def reset_custom_stream():
    if not simulator:
        raise HTTPException(status_code=503, detail="Simulator service not ready")
    simulator.reset_custom_stream()
    return {"message": "Server-side log streaming reset."}

@app.get("/api/incidents/active")
def get_active_incident():
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not ready")
    incident = orchestrator.get_active_incident()
    return {"active_incident": incident}

@app.get("/api/incidents/history", response_model=List[IncidentResponse])
def get_incident_history():
    return get_incidents()

@app.post("/api/incidents/approve")
def approve_remediation(req: ApprovalRequest):
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not ready")
    
    success = orchestrator.approve_incident(req.approved)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No incident is currently awaiting approval."
        )
    action = "approved" if req.approved else "rejected"
    return {"message": f"Remediation action successfully {action}."}

@app.get("/api/knowledge-base", response_model=List[KnowledgeBaseResponse])
def get_kb_data():
    return get_knowledge_base()

# LLM Configurations
@app.post("/api/config/llm")
def configure_llm(req: LLMConfigRequest):
    update_llm_config(req.provider, req.api_base, req.api_key, req.model)
    return {"message": "LLM Config updated successfully", "active_config": LLM_CONFIG}

@app.get("/api/config/llm")
def get_llm_config():
    return LLM_CONFIG

# Infrastructure Mode configuration
@app.post("/api/config/infra")
def configure_infra(req: InfraConfigRequest):
    update_obs_config(req.mode, req.prometheus_url)
    cooldown = req.cooldown_minutes if req.cooldown_minutes is not None else 5
    retries = req.max_retries if req.max_retries is not None else 3
    update_safety_config(cooldown, retries)
    return {
        "message": "Infrastructure configuration saved.",
        "obs_config": OBS_CONFIG,
        "safety_config": SAFETY_CONFIG
    }

@app.get("/api/config/infra")
def get_infra_config():
    return {
        "mode": OBS_CONFIG["mode"],
        "prometheus_url": OBS_CONFIG["prometheus_url"],
        "cooldown_minutes": SAFETY_CONFIG["cooldown_minutes"],
        "max_retries": SAFETY_CONFIG["max_retries"]
    }

# Webhook Alert Ingestion
@app.post("/api/webhooks/alerts")
def receive_webhook_alerts(webhook: AlertmanagerWebhook):
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not ready")
        
    if webhook.status != "firing":
        return {"message": "Webhook status is not 'firing', ignoring."}

    for alert in webhook.alerts:
        labels = alert.get("labels", {})
        annotations = alert.get("annotations", {})
        
        alert_name = labels.get("alertname", "UnknownAlert")
        service = labels.get("service", labels.get("container_name", "test-app-service"))
        description = annotations.get("description", annotations.get("summary", "System alert triggered."))
        
        alert_desc = f"{alert_name} {service} {description}".lower()
        if "postgres" in alert_desc or "db" in alert_desc or "pool" in alert_desc or "connection" in alert_desc:
            scenario = "database_failure"
        elif "memory" in alert_desc or "gc" in alert_desc or "oom" in alert_desc:
            scenario = "memory_leak"
        elif "cpu" in alert_desc or "load" in alert_desc:
            scenario = "cpu_spike"
        elif "timeout" in alert_desc or "stripe" in alert_desc:
            scenario = "network_timeout"
        elif "down" in alert_desc or "crash" in alert_desc or "segv" in alert_desc:
            scenario = "service_crash"
        else:
            scenario = "unknown"

        with orchestrator.lock:
            if orchestrator.active_incident:
                orchestrator._add_timeline_event(
                    f"Correlated Alertmanager trigger: grouped '{alert_name}' alert matching target service '{service}'.", 
                    "Correlation Agent"
                )
                save_incident(orchestrator.active_incident)
            else:
                metrics = orchestrator.observability_adapter.get_current_metrics()
                orchestrator.active_incident = {
                    "id": str(uuid.uuid4())[:8].upper(),
                    "scenario": scenario,
                    "status": "ANOMALY_DETECTED",
                    "root_cause": "",
                    "action_taken": "",
                    "confidence": 0.0,
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "resolved_at": None,
                    "logs": [f"[ALERTMANAGER] ALERT: {alert_name} | Target service: {service} | Details: {description}"],
                    "metrics_at_incident": metrics.copy(),
                    "timeline": []
                }
                orchestrator._add_timeline_event(
                    f"Alertmanager webhook ingested: '{alert_name}' alert fired on service '{service}'. Details: {description}", 
                    "Ingestion Layer"
                )
                save_incident(orchestrator.active_incident)

    return {"message": "Webhooks successfully processed."}

# Diagnostic Sandbox
@app.post("/api/agents/diagnose")
def diagnose_custom_logs(req: DiagnoseRequest):
    log_lines = [line.strip() for line in req.logs.split("\n") if line.strip()]
    
    # 1. Automatic metric extraction from raw logs if metrics are not explicitly provided
    if req.metrics:
        user_metrics = req.metrics
    else:
        # Check text lines and merge inferred values
        user_metrics = {
            "cpu": 20.0, "memory": 40.0, "latency": 50.0, "error_rate": 0.0, "connections": 12
        }
        for line in log_lines:
            inferred = infer_metrics_from_log_text(line)
            user_metrics.update(inferred)
            
    is_anomalous, scenario, triggers = transient_detection.analyze(user_metrics, log_lines)
    
    if not triggers:
        has_error = any(keyword in req.logs.lower() for keyword in ["error", "critical", "failed", "exception", "timeout"])
        if has_error:
            is_anomalous = True
            triggers = ["Discovered alert signatures inside raw sandbox logs."]
            
            logs_lower = req.logs.lower()
            if "pool" in logs_lower or "hikari" in logs_lower or "database" in logs_lower:
                scenario = "database_failure"
            elif "memory" in logs_lower or "gc" in logs_lower or "outofmemory" in logs_lower:
                scenario = "memory_leak"
            elif "segv" in logs_lower or "crash" in logs_lower or "killed" in logs_lower:
                scenario = "service_crash"
            elif "timeout" in logs_lower or "stripe" in logs_lower:
                scenario = "network_timeout"
            else:
                scenario = "unknown"
        else:
            return {
                "detected_anomaly": "normal",
                "root_cause": "The parsed logs and metrics fall within normal SRE boundaries.",
                "recommended_action": "No Action Required",
                "confidence": 100.0,
                "status": "AUTO_APPROVED",
                "triggers": []
            }
            
    context = transient_correlation.group_events(scenario, triggers, log_lines, user_metrics)
    rca = transient_rca.analyze_root_cause(context)
    action, confidence, status = transient_decision.decide(scenario, rca)
    
    # 2. Append custom sandbox run log to sandbox_audit.log file
    try:
        with open(SANDBOX_LOG_FILE, "a") as f:
            log_line = (
                f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                f"SANDBOX DIAGNOSIS - Scenario: {scenario} | Status: {status} | "
                f"RCA: {rca} | Action: {action} | Confidence: {confidence}%\n"
            )
            f.write(log_line)
    except Exception as e:
        print(f"[Main API] Failed to write sandbox audit log: {e}", flush=True)
        
    return {
        "detected_anomaly": scenario,
        "root_cause": rca,
        "recommended_action": action,
        "confidence": confidence,
        "status": status,
        "triggers": triggers
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
