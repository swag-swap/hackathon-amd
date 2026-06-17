import time
import random
import threading
import os
from datetime import datetime
from typing import List, Dict, Any

SIMULATED_LOG_FILE = "app_simulator.log"

def infer_metrics_from_log_text(log_text: str) -> Dict[str, Any]:
    """
    Analyzes log signatures to dynamically guess metric parameters.
    """
    text = log_text.lower()
    metrics = {}
    
    if any(k in text for k in ["pool", "hikari", "database", "connection timeout"]):
        metrics["connections"] = 150
        metrics["latency"] = 5000.0
        metrics["error_rate"] = 65.0
        metrics["cpu"] = 28.0
    elif any(k in text for k in ["cpu utilization", "starvation", "load spike", "thread starvation", "cpu usage"]):
        metrics["cpu"] = 98.4
        metrics["latency"] = 1200.0
        metrics["error_rate"] = 8.5
    elif any(k in text for k in ["memory", "gc overhead", "outofmemory", "heap space", "garbage collector"]):
        metrics["memory"] = 96.2
        metrics["cpu"] = 42.0
        metrics["latency"] = 3200.0
        metrics["error_rate"] = 45.0
    elif any(k in text for k in ["timeout", "stripe", "billing_client", "connect failed"]):
        metrics["latency"] = 10000.0
        metrics["error_rate"] = 25.0
        metrics["cpu"] = 18.0
    elif any(k in text for k in ["crash", "segv", "segmentation fault", "exited unexpectedly", "status 139"]):
        metrics["cpu"] = 0.0
        metrics["memory"] = 0.0
        metrics["latency"] = 0.0
        metrics["error_rate"] = 100.0
        metrics["connections"] = 0
        
    return metrics

class InfrastructureSimulator:
    def __init__(self):
        self.active_scenario = None  # "cpu_spike", "memory_leak", "database_failure", "network_timeout", "service_crash" or None
        self.remediation_in_progress = None  # None or remediation name
        self.remediation_step = 0
        
        # Initial normal metrics
        self.metrics = {
            "cpu": 18.5,
            "memory": 42.1,
            "latency": 45.2,
            "error_rate": 0.1,
            "connections": 12
        }
        
        self.logs: List[str] = []
        self.metrics_history: List[Dict[str, Any]] = []
        self.lock = threading.Lock()
        self.running = True
        
        # Clear log file on startup
        try:
            if os.path.exists(SIMULATED_LOG_FILE):
                os.remove(SIMULATED_LOG_FILE)
        except Exception:
            pass
            
        # Start background simulator thread
        self.thread = threading.Thread(target=self._run_simulation, daemon=True)
        self.thread.start()

        # Custom stream states
        self.stream_queue: List[str] = []
        self.stream_delay: float = 1.0
        self.stream_active: bool = False
        self.stream_current_idx: int = 0
        self.stream_total_lines: int = 0

        # Start background stream thread
        self.stream_thread = threading.Thread(target=self._run_log_streamer, daemon=True)
        self.stream_thread.start()

    def stop(self):
        self.running = False

    def inject_failure(self, scenario: str) -> bool:
        with self.lock:
            if self.active_scenario is not None:
                return False
            self.active_scenario = scenario
            self.remediation_in_progress = None
            self.remediation_step = 0
            self._add_log("CRITICAL", "system_monitor", f"Failure scenario injected: {scenario}")
            return True

    def clear_failure(self):
        with self.lock:
            self.active_scenario = None
            self.remediation_in_progress = None
            self.remediation_step = 0
            self._add_log("INFO", "system_monitor", "Simulator state cleared. Forcing normal metrics.")

    def apply_remediation(self, action: str):
        with self.lock:
            self.remediation_in_progress = action
            self.remediation_step = 1
            self._add_log("INFO", "action_agent", f"Remediation action started: {action}")

    def inject_custom_log_line(self, line: str, metrics_override: Dict[str, Any] = None):
        """
        Appends a custom log line to the buffer and dynamically updates metrics.
        """
        with self.lock:
            # Format and add log
            level = "INFO"
            if any(k in line.upper() for k in ["ERROR", "FAIL"]):
                level = "ERROR"
            elif any(k in line.upper() for k in ["CRITICAL", "FATAL"]):
                level = "CRITICAL"
            elif "WARN" in line.upper():
                level = "WARN"
                
            self._add_log(level, "sandbox_ingester", line)
            
            # Infer metrics dynamically
            inferred = infer_metrics_from_log_text(line)
            if metrics_override:
                inferred.update(metrics_override)
                
            # Apply inferred metrics
            for k, v in inferred.items():
                self.metrics[k] = v

    def get_state(self) -> Dict[str, Any]:
        with self.lock:
            return {
                "active_scenario": self.active_scenario,
                "remediation_in_progress": self.remediation_in_progress,
                "metrics": self.metrics.copy(),
                "logs": self.logs[-50:],
                "metrics_history": self.metrics_history[-60:],
                "stream_active": self.stream_active,
                "stream_current_idx": self.stream_current_idx,
                "stream_total_lines": self.stream_total_lines,
                "stream_delay": self.stream_delay
            }

    def start_custom_stream(self, lines: List[str], delay: float):
        with self.lock:
            self.stream_queue = list(lines)
            self.stream_delay = delay
            self.stream_active = True
            self.stream_current_idx = 0
            self.stream_total_lines = len(lines)
            self._add_log("INFO", "system_monitor", f"Custom log stream started with {self.stream_total_lines} lines (delay: {delay}s).")

    def pause_custom_stream(self):
        with self.lock:
            self.stream_active = False
            self._add_log("INFO", "system_monitor", "Custom log stream paused.")

    def resume_custom_stream(self):
        with self.lock:
            if self.stream_queue:
                self.stream_active = True
                self._add_log("INFO", "system_monitor", "Custom log stream resumed.")

    def reset_custom_stream(self):
        with self.lock:
            self.stream_queue = []
            self.stream_active = False
            self.stream_current_idx = 0
            self.stream_total_lines = 0
            self._add_log("INFO", "system_monitor", "Custom log stream reset.")

    def _run_log_streamer(self):
        while self.running:
            line_to_inject = None
            delay = 0.2
            with self.lock:
                if self.stream_active and self.stream_queue:
                    line_to_inject = self.stream_queue.pop(0)
                    self.stream_current_idx += 1
                    delay = self.stream_delay
                    if not self.stream_queue:
                        self.stream_active = False
            
            if line_to_inject:
                self.inject_custom_log_line(line_to_inject)
            
            time.sleep(delay)

    def _add_log(self, level: str, component: str, message: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level}] [{component}] {message}"
        self.logs.append(log_line)
        
        # Append to physical file
        try:
            with open(SIMULATED_LOG_FILE, "a") as f:
                f.write(log_line + "\n")
        except Exception as e:
            print(f"[Simulator] Failed to write log file: {e}", flush=True)

        if len(self.logs) > 1000:
            self.logs = self.logs[-1000:]

    def _run_simulation(self):
        while self.running:
            with self.lock:
                self._update_metrics()
            time.sleep(1.0)

    def _update_metrics(self):
        if self.remediation_in_progress:
            self._execute_remediation_tick()
        elif self.active_scenario:
            self._execute_failure_tick()
        else:
            self._execute_normal_tick()

        metric_snapshot = self.metrics.copy()
        metric_snapshot["timestamp"] = datetime.now().strftime("%H:%M:%S")
        self.metrics_history.append(metric_snapshot)
        if len(self.metrics_history) > 200:
            self.metrics_history = self.metrics_history[-200:]

    def _execute_normal_tick(self):
        self.metrics["cpu"] = max(5.0, min(100.0, self.metrics["cpu"] + random.uniform(-1.5, 1.5)))
        self.metrics["cpu"] = round(0.7 * self.metrics["cpu"] + 0.3 * random.uniform(15, 25), 1)
        
        self.metrics["memory"] = max(5.0, min(100.0, self.metrics["memory"] + random.uniform(-0.5, 0.5)))
        self.metrics["memory"] = round(0.9 * self.metrics["memory"] + 0.1 * random.uniform(40, 44), 1)
        
        self.metrics["latency"] = max(5.0, self.metrics["latency"] + random.uniform(-5, 5))
        self.metrics["latency"] = round(0.8 * self.metrics["latency"] + 0.2 * random.uniform(35, 55), 1)
        
        self.metrics["error_rate"] = max(0.0, min(1.0, round(random.uniform(0.0, 0.3), 2)))
        
        self.metrics["connections"] = max(5, int(self.metrics["connections"] + random.choice([-1, 0, 1])))
        if self.metrics["connections"] > 20:
            self.metrics["connections"] = 15

        log_choices = [
            ("INFO", "api_gateway", f"GET /api/v1/status - 200 OK ({int(self.metrics['latency'])}ms)"),
            ("INFO", "user_service", "User session validation succeeded for token hash: a8f9c2"),
            ("INFO", "db_client", "Execution succeeded for query: SELECT * FROM configs WHERE key='api_key'"),
            ("INFO", "auth_service", "JSON Web Token parsed and signature verified successfully."),
            ("INFO", "cache_service", "Cache HIT for key: product_catalog_v2")
        ]
        if random.random() < 0.35:
            level, component, msg = random.choice(log_choices)
            self._add_log(level, component, msg)

    def _execute_failure_tick(self):
        sc = self.active_scenario
        if sc == "database_failure":
            self.metrics["cpu"] = round(self.metrics["cpu"] * 0.95 + random.uniform(18, 24) * 0.05, 1)
            self.metrics["connections"] = min(150, self.metrics["connections"] + random.randint(15, 25))
            self.metrics["latency"] = min(5000.0, round(self.metrics["latency"] * 0.6 + random.uniform(3500, 5000) * 0.4, 1))
            self.metrics["error_rate"] = min(100.0, round(self.metrics["error_rate"] * 0.7 + random.uniform(35, 60) * 0.3, 2))
            
            if random.random() < 0.7:
                errs = [
                    ("ERROR", "db_client", "Connection acquisition timeout after 5000ms. Active connections = 150."),
                    ("ERROR", "db_pool", "HikariPool-1 - Connection is not available, request timed out after 5003ms."),
                    ("CRITICAL", "api_gateway", "500 Internal Server Error: Database connectivity issues detected.")
                ]
                level, comp, msg = random.choice(errs)
                self._add_log(level, comp, msg)

        elif sc == "cpu_spike":
            self.metrics["cpu"] = min(100.0, round(self.metrics["cpu"] * 0.5 + random.uniform(96, 99.8) * 0.5, 1))
            self.metrics["memory"] = round(self.metrics["memory"] * 0.98 + random.uniform(45, 50) * 0.02, 1)
            self.metrics["latency"] = min(1500.0, round(self.metrics["latency"] * 0.7 + random.uniform(800, 1400) * 0.3, 1))
            self.metrics["error_rate"] = min(20.0, round(self.metrics["error_rate"] * 0.8 + random.uniform(8, 18) * 0.2, 2))
            self.metrics["connections"] = max(5, self.metrics["connections"] + random.choice([-2, 1, 3]))

            if random.random() < 0.7:
                errs = [
                    ("WARN", "host_monitor", f"CPU utilization critical: {self.metrics['cpu']}% user load."),
                    ("WARN", "worker_pool", "Thread starvation alert. Worker task queue size (245) exceeds threshold (100)."),
                    ("ERROR", "api_gateway", "Request timeout processing GET /api/v1/analytics - Thread blocked.")
                ]
                level, comp, msg = random.choice(errs)
                self._add_log(level, comp, msg)

        elif sc == "memory_leak":
            self.metrics["memory"] = min(100.0, round(self.metrics["memory"] + random.uniform(3.5, 6.0), 1))
            if self.metrics["memory"] > 90.0:
                self.metrics["cpu"] = min(100.0, round(self.metrics["cpu"] * 0.7 + random.uniform(85, 98) * 0.3, 1))
                self.metrics["latency"] = min(4000.0, round(self.metrics["latency"] * 0.6 + random.uniform(2500, 3800) * 0.4, 1))
                self.metrics["error_rate"] = min(95.0, round(self.metrics["error_rate"] * 0.7 + random.uniform(40, 85) * 0.3, 2))
                if random.random() < 0.8:
                    self._add_log("CRITICAL", "jvm_monitor", "java.lang.OutOfMemoryError: GC overhead limit exceeded.")
                    self._add_log("ERROR", "cache_service", "Failed to allocate memory buffer for incoming cache key.")
            else:
                self.metrics["cpu"] = round(self.metrics["cpu"] * 0.9 + random.uniform(25, 35) * 0.1, 1)
                self.metrics["latency"] = round(self.metrics["latency"] * 0.9 + random.uniform(100, 250) * 0.1, 1)
                if random.random() < 0.5:
                    self._add_log("WARN", "jvm_monitor", f"Garbage Collector running frequently. Free memory: {100 - self.metrics['memory']}%")

        elif sc == "network_timeout":
            self.metrics["cpu"] = round(self.metrics["cpu"] * 0.9 + random.uniform(10, 15) * 0.1, 1)
            self.metrics["latency"] = min(10000.0, round(self.metrics["latency"] * 0.5 + random.uniform(8000, 10000) * 0.5, 1))
            self.metrics["error_rate"] = min(40.0, round(self.metrics["error_rate"] * 0.8 + random.uniform(20, 35) * 0.2, 2))
            
            if random.random() < 0.7:
                errs = [
                    ("ERROR", "billing_client", "Failed to connect to api.stripe.com port 443: Connection timed out after 10000ms."),
                    ("ERROR", "payment_service", "Payment gateway unresponsive. Aborting checkout flow."),
                    ("WARN", "api_gateway", "GET /api/v1/checkout - 504 Gateway Timeout")
                ]
                level, comp, msg = random.choice(errs)
                self._add_log(level, comp, msg)

        elif sc == "service_crash":
            self.metrics["cpu"] = max(0.0, round(self.metrics["cpu"] * 0.3, 1))
            self.metrics["memory"] = max(0.0, round(self.metrics["memory"] * 0.3, 1))
            self.metrics["latency"] = 0.0
            self.metrics["error_rate"] = 100.0
            self.metrics["connections"] = 0

            if random.random() < 0.6:
                errs = [
                    ("CRITICAL", "process_manager", "Service 'healops-worker' exited unexpectedly. Exit code: 139 (Segmentation fault)."),
                    ("CRITICAL", "systemd", "healops-worker.service: Main process exited, code=exited, status=139/SEGV"),
                    ("ERROR", "load_balancer", "No healthy upstream hosts found in backend pool. Returning 502 Bad Gateway.")
                ]
                level, comp, msg = random.choice(errs)
                self._add_log(level, comp, msg)

    def _execute_remediation_tick(self):
        step = self.remediation_step
        action = self.remediation_in_progress
        
        if step == 1:
            self._add_log("INFO", "action_agent", f"Executing phase 1 of {action}: Preparing target cluster environment.")
            self.remediation_step = 2
            if action == "Restart Database Service":
                self.metrics["connections"] = int(self.metrics["connections"] * 0.3)
            elif action == "Scale Resource Limit":
                self.metrics["cpu"] = round(self.metrics["cpu"] * 0.7, 1)
            elif action == "Clear Cache and Restart Service":
                self.metrics["memory"] = round(self.metrics["memory"] * 0.5, 1)
            elif action == "Rollback Deployment":
                self._add_log("INFO", "process_manager", "Reverting image tag from 'v1.4.2-buggy' to 'v1.4.1-stable'.")
            
        elif step == 2:
            self._add_log("INFO", "action_agent", f"Executing phase 2 of {action}: Applying configuration updates.")
            self.remediation_step = 3
            if action == "Restart Database Service":
                self.metrics["connections"] = 0
                self.metrics["latency"] = 10.0
                self.metrics["error_rate"] = 5.0
            elif action == "Scale Resource Limit":
                self.metrics["cpu"] = 35.0
            elif action == "Clear Cache and Restart Service":
                self.metrics["memory"] = 30.0
                self.metrics["cpu"] = 40.0
            elif action == "Rollback Deployment":
                self.metrics["cpu"] = 10.0
                self.metrics["memory"] = 20.0
                
        elif step == 3:
            self._add_log("INFO", "action_agent", f"Executing phase 3 of {action}: Restoring traffic flow and verifying sync.")
            self.remediation_step = 4
            self.metrics["cpu"] = 20.0
            self.metrics["memory"] = 42.0
            self.metrics["latency"] = 50.0
            self.metrics["error_rate"] = 0.0
            self.metrics["connections"] = 12
            
        elif step == 4:
            self._add_log("INFO", "action_agent", f"Remediation action completed successfully: {action}. Transitioning to validation.")
            self.active_scenario = None
            self.remediation_in_progress = None
            self.remediation_step = 0
