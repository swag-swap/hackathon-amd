from typing import Dict, Any

class ValidationAgent:
    def validate(self, metrics: Dict[str, Any]) -> bool:
        """
        Evaluates whether infrastructure telemetry has returned to normal levels.
        """
        cpu_ok = metrics.get("cpu", 0.0) < 50.0
        mem_ok = metrics.get("memory", 0.0) < 65.0
        lat_ok = metrics.get("latency", 0.0) < 200.0
        err_ok = metrics.get("error_rate", 0.0) < 1.0

        return cpu_ok and mem_ok and lat_ok and err_ok
