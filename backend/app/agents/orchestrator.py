import uuid
import time
import threading
from datetime import datetime
from app.database import save_incident
from app.agents.detection import DetectionAgent
from app.agents.correlation import CorrelationAgent
from app.agents.rca import RcaAgent
from app.agents.decision import DecisionAgent
from app.agents.action import ActionAgent
from app.agents.validation import ValidationAgent
from app.agents.learning import LearningAgent
from app.observability import ObservabilityAdapter

class AgentOrchestrator:
    def __init__(self, simulator):
        self.simulator = simulator
        self.active_incident = None  # Holds active incident dictionary or None
        self.running = True
        self.lock = threading.Lock()
        
        # Instantiate agents
        self.detection_agent = DetectionAgent()
        self.correlation_agent = CorrelationAgent()
        self.rca_agent = RcaAgent()
        self.decision_agent = DecisionAgent()
        self.action_agent = ActionAgent()
        self.validation_agent = ValidationAgent()
        self.learning_agent = LearningAgent()
        
        # Ingest metrics adapter
        self.observability_adapter = ObservabilityAdapter(simulator)
        
        # Start background worker thread
        self.thread = threading.Thread(target=self._run_orchestrator, daemon=True)
        self.thread.start()
        
    def stop(self):
        self.running = False
        
    def get_active_incident(self):
        with self.lock:
            return self.active_incident.copy() if self.active_incident else None
            
    def approve_incident(self, approved: bool) -> bool:
        with self.lock:
            if not self.active_incident or self.active_incident["status"] != "HUMAN_APPROVAL_REQUIRED":
                return False
                
            if approved:
                self.active_incident["status"] = "REMEDIATION_RUNNING"
                self._add_timeline_event("Operator approved remediation plan. Starting action executor.", "Human-in-the-Loop")
                self.action_agent.execute(
                    self.active_incident["action_taken"], 
                    self.simulator, 
                    self.active_incident["scenario"], 
                    self
                )
            else:
                self.active_incident["status"] = "ESCALATED"
                self.active_incident["action_taken"] = "Escalated: Rejected by Human operator."
                self.active_incident["resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self._add_timeline_event("Operator rejected remediation plan. Escalated to manual queue.", "Human-in-the-Loop")
                
            save_incident(self.active_incident)
            return True

    def _add_timeline_event(self, event_msg: str, agent_name: str):
        if not self.active_incident:
            return
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.active_incident["timeline"].append({
            "timestamp": timestamp,
            "event": event_msg,
            "agent": agent_name
        })

    def _run_orchestrator(self):
        while self.running:
            try:
                self._tick()
            except Exception as e:
                print(f"[Orchestrator Error] Exception: {e}", flush=True)
            time.sleep(1.2)

    def _tick(self):
        # Fetch metrics dynamically from Observability client (Prometheus or Simulator)
        metrics = self.observability_adapter.get_current_metrics()
        state = self.simulator.get_state()
        logs = state["logs"]
        
        with self.lock:
            # 1. No Active Incident: Scan for anomalies
            if not self.active_incident:
                is_anomalous, scenario, triggers = self.detection_agent.analyze(metrics, logs)
                if is_anomalous:
                    self.active_incident = {
                        "id": str(uuid.uuid4())[:8].upper(),
                        "scenario": scenario,
                        "status": "ANOMALY_DETECTED",
                        "root_cause": "",
                        "action_taken": "",
                        "confidence": 0.0,
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "resolved_at": None,
                        "logs": logs[-10:],
                        "metrics_at_incident": metrics.copy(),
                        "timeline": []
                    }
                    self._add_timeline_event(f"Anomaly detected. Triggers: {', '.join(triggers)}", "Detection Agent")
                    save_incident(self.active_incident)
                return
                
            # 2. Active Incident: State Machine Transitions
            status = self.active_incident["status"]
            
            if status == "ANOMALY_DETECTED":
                self.active_incident["status"] = "CORRELATED"
                context = self.correlation_agent.group_events(
                    self.active_incident["scenario"],
                    [t["event"] for t in self.active_incident["timeline"]],
                    logs,
                    metrics
                )
                self._add_timeline_event(
                    f"Correlated alerts. Grouped {len(context['relevant_logs'])} related warning messages.",
                    "Correlation Agent"
                )
                save_incident(self.active_incident)
                
            elif status == "CORRELATED":
                self.active_incident["status"] = "RCA_IN_PROGRESS"
                self._add_timeline_event("Initiating depth RCA query against Knowledge Base catalog.", "RCA Agent")
                save_incident(self.active_incident)
                
            elif status == "RCA_IN_PROGRESS":
                self.active_incident["status"] = "ROOT_CAUSE_FOUND"
                context = {
                    "scenario": self.active_incident["scenario"],
                    "relevant_logs": logs[-20:]
                }
                rca = self.rca_agent.analyze_root_cause(context)
                self.active_incident["root_cause"] = rca
                self._add_timeline_event(f"Root cause analyzed: {rca}", "RCA Agent")
                save_incident(self.active_incident)
                
            elif status == "ROOT_CAUSE_FOUND":
                action, confidence, next_status = self.decision_agent.decide(
                    self.active_incident["scenario"],
                    self.active_incident["root_cause"]
                )
                self.active_incident["action_taken"] = action
                self.active_incident["confidence"] = confidence
                
                if next_status == "AUTO_APPROVED":
                    self.active_incident["status"] = "REMEDIATION_RUNNING"
                    self._add_timeline_event(
                        f"Remediation auto-approved (Confidence: {confidence}%). Executing: {action}",
                        "Decision Agent"
                    )
                    # Run action agent
                    self.action_agent.execute(action, self.simulator, self.active_incident["scenario"], self)
                elif next_status == "HUMAN_APPROVAL_REQUIRED":
                    self.active_incident["status"] = "HUMAN_APPROVAL_REQUIRED"
                    self._add_timeline_event(
                        f"Action planned: {action} (Confidence: {confidence}%). Awaiting Operator approval.",
                        "Decision Agent"
                    )
                else:  # ESCALATED
                    self.active_incident["status"] = "ESCALATED"
                    self.active_incident["resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._add_timeline_event(
                        f"Escalated to human-level ticket queue. Confidence ({confidence}%) below safe SLA auto thresholds.",
                        "Decision Agent"
                    )
                save_incident(self.active_incident)
                
            elif status == "HUMAN_APPROVAL_REQUIRED":
                # Awaiting operator manual command
                pass
                
            elif status == "REMEDIATION_RUNNING":
                # Wait for active remediation to complete.
                # In simulation mode, simulator clears remediation state. In production mode, CLI completes synchronously.
                # So we can transition to validation immediately once simulation is cleared.
                sim_state = self.simulator.get_state()
                if sim_state["remediation_in_progress"] is None:
                    self.active_incident["status"] = "VALIDATING"
                    self._add_timeline_event("Healing script execution complete. Starting telemetry validation loops.", "Action Agent")
                    save_incident(self.active_incident)
                    
            elif status == "VALIDATING":
                # Validate if system metrics are safe
                is_healthy = self.validation_agent.validate(metrics)
                if is_healthy:
                    self.active_incident["status"] = "RESOLVED"
                    self.active_incident["resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._add_timeline_event("Validation successful: metrics within targets. Marking incident resolved.", "Validation Agent")
                else:
                    self.active_incident["status"] = "ESCALATED"
                    self.active_incident["resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._add_timeline_event("Validation warning: metrics failed recovery bands. Escalated to on-call operator.", "Validation Agent")
                save_incident(self.active_incident)
                
            elif status == "RESOLVED":
                learn_msg = self.learning_agent.learn(self.active_incident["scenario"], was_successful=True)
                self._add_timeline_event(learn_msg, "Learning Agent")
                save_incident(self.active_incident)
                self.active_incident = None  # Free orchestration channel
                
            elif status == "ESCALATED":
                learn_msg = self.learning_agent.learn(self.active_incident["scenario"], was_successful=False)
                self._add_timeline_event(learn_msg, "Learning Agent")
                save_incident(self.active_incident)
                self.active_incident = None  # Free orchestration channel
