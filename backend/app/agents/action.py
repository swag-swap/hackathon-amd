from app.safety_gate import SafetyGate
from app.infra_executor import InfraExecutor
from app.observability import OBS_CONFIG

class ActionAgent:
    def __init__(self):
        self.safety_gate = SafetyGate()
        self.infra_executor = InfraExecutor()
        
    def execute(self, action: str, simulator, scenario: str, orchestrator=None) -> bool:
        """
        Evaluates safety gate checks and executes the healing task.
        In simulation mode, tells the simulator to heal.
        In production mode, triggers docker/kubectl CLI commands.
        """
        # 1. Enforce Safety Gate checks
        approved, reason = self.safety_gate.check_safety(scenario)
        if not approved:
            if orchestrator and orchestrator.active_incident:
                orchestrator._add_timeline_event(f"Safety Gate block: {reason}", "Safety Gate")
                orchestrator.active_incident["status"] = "ESCALATED"
                orchestrator.active_incident["action_taken"] = f"Remediation halted by Safety Gate: {reason}"
            return False

        # 2. Command execution routing
        mode = OBS_CONFIG.get("mode", "simulation")
        if mode == "simulation":
            # Trigger mock simulator cool-down ticks
            simulator.apply_remediation(action)
            if orchestrator and orchestrator.active_incident:
                orchestrator._add_timeline_event(f"Simulation healing trigger sent: {action}", "Action Agent")
        else:
            # Production execution (docker, kubectl, shell command)
            service_map = {
                "database_failure": "postgres-db",
                "cpu_spike": "worker-service",
                "memory_leak": "session-cache",
                "service_crash": "api-worker"
            }
            target_service = service_map.get(scenario, "test-app-service")
            
            if orchestrator and orchestrator.active_incident:
                orchestrator._add_timeline_event(f"Targeting service container: {target_service}", "Action Agent")
            
            res = self.infra_executor.execute_remediation(action, target_service)
            
            if orchestrator and orchestrator.active_incident:
                if res.get("success"):
                    stdout_log = res.get("stdout", "")[:100]
                    orchestrator._add_timeline_event(
                        f"Command execution success. CLI: {res.get('command')}. Output: {stdout_log}...",
                        "Action Agent"
                    )
                else:
                    stderr_log = res.get("error") or res.get("stderr", "Unknown error")
                    orchestrator._add_timeline_event(
                        f"Command execution failed: {stderr_log[:100]}...",
                        "Action Agent"
                    )
                    # Automatically escalate on terminal CLI execution errors
                    orchestrator.active_incident["status"] = "ESCALATED"
                    orchestrator.active_incident["action_taken"] = f"CLI Executor Failure: {stderr_log[:100]}"
                    return False
                    
        return True
