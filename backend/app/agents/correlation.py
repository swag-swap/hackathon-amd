from typing import List, Dict, Any

class CorrelationAgent:
    def group_events(self, scenario: str, triggers: List[str], logs: List[str], metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Gathers raw details and groups them into a structured incident package.
        """
        # Filter relevant logs (errors and warnings)
        relevant_logs = []
        for log in logs[-30:]:  # look at last 30 logs
            if any(keyword in log for keyword in ["[ERROR]", "[WARN]", "[CRITICAL]", "Exception", "timeout", "failed"]):
                relevant_logs.append(log)

        # Build correlated incident context
        correlated_context = {
            "scenario": scenario,
            "primary_triggers": triggers,
            "relevant_logs": relevant_logs,
            "metrics_at_incident": metrics.copy(),
            "impact_level": "HIGH" if (metrics.get("error_rate", 0) > 50 or metrics.get("cpu", 0) > 95) else "MEDIUM"
        }
        
        return correlated_context
