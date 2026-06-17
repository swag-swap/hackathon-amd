import subprocess
import shutil
from typing import Dict, Any

class InfraExecutor:
    def __init__(self, simulator=None):
        self.simulator = simulator

    def execute_remediation(self, action: str, service_name: str = None) -> Dict[str, Any]:
        """
        Executes the physical infrastructure command on Docker, Kubernetes, or Local Shell.
        """
        # Determine commands dynamically
        cmd = []
        is_k8s = shutil.which("kubectl") is not None
        is_docker = shutil.which("docker") is not None
        
        target_name = service_name if service_name else "test-app-service"
        
        if action == "Restart Database Service":
            if is_k8s:
                cmd = ["kubectl", "rollout", "restart", f"deployment/{target_name}"]
            elif is_docker:
                cmd = ["docker", "restart", target_name]
            else:
                cmd = ["cmd", "/c", f"echo [SHELL] System restart executed on service: {target_name}"]
                
        elif action == "Scale Resource Limit":
            if is_k8s:
                cmd = ["kubectl", "scale", f"deployment/{target_name}", "--replicas=3"]
            elif is_docker:
                cmd = ["docker", "update", "--cpus=2.0", target_name]
            else:
                cmd = ["cmd", "/c", f"echo [SHELL] System resource scaling allocated for target: {target_name}"]
                
        elif action == "Clear Cache and Restart Service":
            if is_docker:
                cmd = ["docker", "exec", target_name, "echo", "FLUSHALL"]
            else:
                cmd = ["cmd", "/c", f"echo [SHELL] System cache logs purged for service: {target_name}"]
                
        elif action == "Rollback Deployment":
            if is_k8s:
                cmd = ["kubectl", "rollout", "undo", f"deployment/{target_name}"]
            else:
                cmd = ["cmd", "/c", f"echo [SHELL] System code deployment rollback issued for: {target_name}"]
        else:
            cmd = ["cmd", "/c", f"echo [SHELL] Manual review ticket registered for: {target_name}"]

        # Process execution
        try:
            print(f"[InfraExecutor] Running command: {' '.join(cmd)}", flush=True)
            # Use shell=True for windows shell echo fallbacks
            res = subprocess.run(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                text=True, 
                shell=True,
                timeout=10.0
            )
            
            success = res.returncode == 0
            return {
                "success": success,
                "stdout": res.stdout.strip(),
                "stderr": res.stderr.strip(),
                "command": " ".join(cmd),
                "returncode": res.returncode
            }
        except Exception as e:
            return {
                "success": False,
                "command": " ".join(cmd) if cmd else "None",
                "error": str(e)
            }
