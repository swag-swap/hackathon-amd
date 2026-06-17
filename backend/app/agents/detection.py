from typing import Dict, Any, Tuple, List

class DetectionAgent:
    def __init__(self):
        # Operational thresholds
        self.cpu_threshold = 85.0
        self.memory_threshold = 85.0
        self.latency_threshold = 1000.0  # ms
        self.error_rate_threshold = 5.0  # %

    def analyze(self, metrics: Dict[str, Any], logs: List[str]) -> Tuple[bool, str, List[str]]:
        """
        Analyzes infrastructure state.
        Returns:
            - is_anomalous: bool
            - scenario_guess: str
            - triggers: List[str]
        """
        triggers = []
        
        # 1. Check metrics
        if metrics.get("cpu", 0) > self.cpu_threshold:
            triggers.append(f"CPU utilization ({metrics['cpu']}%) exceeded threshold of {self.cpu_threshold}%")
        if metrics.get("memory", 0) > self.memory_threshold:
            triggers.append(f"Memory utilization ({metrics['memory']}%) exceeded threshold of {self.memory_threshold}%")
        if metrics.get("latency", 0) > self.latency_threshold:
            triggers.append(f"Response latency ({metrics['latency']}ms) exceeded threshold of {self.latency_threshold}ms")
        if metrics.get("error_rate", 0) > self.error_rate_threshold:
            triggers.append(f"HTTP error rate ({metrics['error_rate']}%) exceeded threshold of {self.error_rate_threshold}%")

        # 2. Check logs for error statements
        log_anomalies = []
        for log in logs[-15:]:  # look at recent 15 lines
            if "[CRITICAL]" in log or "[ERROR]" in log or "OutOfMemoryError" in log or "timed out" in log.lower() or "connection pool exhausted" in log.lower():
                log_anomalies.append(log)
                
        if log_anomalies:
            triggers.append(f"Found {len(log_anomalies)} critical error log signatures in buffer.")

        if not triggers:
            return False, "normal", []

        # 3. Classify potential scenario
        # Rule-based heuristics matching simulation
        scenario_guess = "unknown"
        
        # Check logs for specific keywords first
        logs_joined = " ".join(logs[-15:]).lower()
        if "hikari" in logs_joined or "db_client" in logs_joined or "connection pool exhausted" in logs_joined:
            scenario_guess = "database_failure"
        elif "segmentation fault" in logs_joined or "segv" in logs_joined or "exited unexpectedly" in logs_joined:
            scenario_guess = "service_crash"
        elif "outofmemoryerror" in logs_joined or "gc overhead" in logs_joined or metrics.get("memory", 0) > 80:
            scenario_guess = "memory_leak"
        elif "stripe" in logs_joined or "gateway timeout" in logs_joined or "billing" in logs_joined:
            scenario_guess = "network_timeout"
        elif metrics.get("cpu", 0) > 90:
            scenario_guess = "cpu_spike"

        return True, scenario_guess, triggers
