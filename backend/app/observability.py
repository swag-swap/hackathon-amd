import os
import requests
from typing import Dict, Any

# Global configurations
OBS_CONFIG = {
    "mode": os.getenv("OBSERVABILITY_MODE", "simulation"),  # "simulation" or "production"
    "prometheus_url": os.getenv("PROMETHEUS_URL", "http://localhost:9090")
}

def update_obs_config(mode: str, prometheus_url: str):
    global OBS_CONFIG
    OBS_CONFIG["mode"] = mode
    if prometheus_url:
        OBS_CONFIG["prometheus_url"] = prometheus_url

class ObservabilityAdapter:
    def __init__(self, simulator=None):
        self.simulator = simulator
        
    def get_current_metrics(self) -> Dict[str, Any]:
        mode = OBS_CONFIG.get("mode", "simulation")
        if mode == "simulation":
            if self.simulator:
                return self.simulator.get_state()["metrics"]
            return {
                "cpu": 20.0, "memory": 42.0, "latency": 45.0, "error_rate": 0.0, "connections": 12
            }
            
        # Production Mode: Query live Prometheus URL
        url = OBS_CONFIG.get("prometheus_url", "http://localhost:9090")
        try:
            return {
                "cpu": self._query_prometheus(url, "100 - (avg(irate(node_cpu_seconds_total{mode='idle'}[1m])) * 100)", default=22.5),
                "memory": self._query_prometheus(url, "(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100", default=44.1),
                "latency": self._query_prometheus(url, "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le)) * 1000", default=48.2),
                "error_rate": self._query_prometheus(url, "(sum(rate(http_requests_total{status=~'5..'}[1m])) / sum(rate(http_requests_total[1m]))) * 100", default=0.0),
                "connections": int(self._query_prometheus(url, "sum(http_requests_active)", default=12.0))
            }
        except Exception as e:
            print(f"[ObservabilityAdapter] Prometheus metrics fetch warning: {e}", flush=True)
            # Fallback to standard baseline if query fails
            return {
                "cpu": 15.0,
                "memory": 40.0,
                "latency": 50.0,
                "error_rate": 0.0,
                "connections": 10
            }
            
    def _query_prometheus(self, base_url: str, query: str, default: float) -> float:
        endpoint = f"{base_url}/api/v1/query"
        params = {"query": query}
        try:
            r = requests.get(endpoint, params=params, timeout=2.0)
            if r.status_code == 200:
                data = r.json()
                results = data.get("data", {}).get("result", [])
                if results:
                    val = results[0].get("value", [None, None])[1]
                    if val is not None:
                        return round(float(val), 2)
        except Exception:
            pass
        return default
