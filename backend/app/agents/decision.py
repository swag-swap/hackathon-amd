import json
from typing import Dict, Any, Tuple
from app.database import get_knowledge_base
from app.model_client import ModelClient

class DecisionAgent:
    def decide(self, scenario: str, root_cause: str) -> Tuple[str, float, str]:
        """
        Calculates confidence score and remediation action.
        Uses LLM JSON output first; falls back to rules if JSON is invalid or query fails.
        """
        # 1. Attempt LLM Query
        client = ModelClient()
        system_prompt = "You are HealOps Decision Agent, an autonomous infrastructure remediation controller."
        prompt = f"""
        Given the diagnosed root cause:
        "{root_cause}"
        
        Select the most appropriate self-healing action from this list of options:
        - "Restart Database Service"
        - "Scale Resource Limit"
        - "Clear Cache and Restart Service"
        - "Rollback Deployment"
        - "Create Manual Review Ticket"
        
        Also, assign a confidence rating from 0.0 to 100.0 based on the root cause analysis.
        
        You MUST respond ONLY with a valid JSON block containing:
        - "remediation": the chosen action string exactly matching one of the options listed above
        - "confidence": the confidence score (float or integer)
        
        Example JSON Response:
        {{"remediation": "Restart Database Service", "confidence": 92.5}}
        """
        
        llm_response = client.query(prompt, system_prompt)
        if llm_response:
            try:
                # Strip markdown markers if present
                cleaned = llm_response.strip()
                if cleaned.startswith("```"):
                    lines = cleaned.split("\n")
                    # Remove first and last line if they contain backticks
                    if lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines[-1].startswith("```"):
                        lines = lines[:-1]
                    cleaned = "\n".join(lines).strip()
                
                data = json.loads(cleaned)
                action = data.get("remediation", "").strip()
                confidence = float(data.get("confidence", 50.0))
                
                valid_actions = [
                    "Restart Database Service",
                    "Scale Resource Limit",
                    "Clear Cache and Restart Service",
                    "Rollback Deployment",
                    "Create Manual Review Ticket"
                ]
                
                if action in valid_actions:
                    if confidence >= 85.0:
                        status = "AUTO_APPROVED"
                    elif confidence >= 60.0:
                        status = "HUMAN_APPROVAL_REQUIRED"
                    else:
                        status = "ESCALATED"
                    return action, confidence, status
            except Exception as e:
                print(f"[DecisionAgent] Failed to parse LLM response as JSON: {e}. Output was: {llm_response}", flush=True)

        # 2. Fallback to Rule-based matching
        kb_entries = get_knowledge_base()
        kb_match = next((entry for entry in kb_entries if entry["scenario"] == scenario), None)

        if kb_match:
            action = kb_match["recommended_remediation"]
            if scenario == "memory_leak":
                confidence = 78.0  # -> HUMAN_APPROVAL_REQUIRED
            elif scenario == "network_timeout":
                confidence = 55.0  # -> ESCALATED
            elif scenario == "database_failure":
                confidence = 94.0  # -> AUTO_APPROVED
            elif scenario == "cpu_spike":
                confidence = 91.0  # -> AUTO_APPROVED
            elif scenario == "service_crash":
                confidence = 88.0  # -> AUTO_APPROVED
            else:
                confidence = 85.0
        else:
            action = "Create Manual Review Ticket"
            confidence = 45.0

        if confidence >= 85.0:
            status = "AUTO_APPROVED"
        elif confidence >= 60.0:
            status = "HUMAN_APPROVAL_REQUIRED"
        else:
            status = "ESCALATED"

        return action, confidence, status
