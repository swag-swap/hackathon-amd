import json
from typing import Dict, Any, List
from app.database import get_knowledge_base
from app.model_client import ModelClient

class RcaAgent:
    def analyze_root_cause(self, context: Dict[str, Any]) -> str:
        """
        Determines the root cause of the incident.
        First attempts to use LLM client; falls back to knowledge base / rules on failure.
        """
        # 1. Attempt LLM Query
        client = ModelClient()
        logs_text = "\n".join(context.get("relevant_logs", []))
        metrics_text = json.dumps(context.get("metrics_at_incident", {}))
        
        system_prompt = "You are HealOps RCA Agent, a senior site reliability engineer."
        prompt = f"""
        Analyze these system logs and telemetry metrics to identify the specific root cause.
        
        SYSTEM LOGS:
        {logs_text}
        
        TELEMETRY METRICS:
        {metrics_text}
        
        Provide a concise, professional 1-2 sentence explanation of the root cause of this failure. Do not include introductory text or code blocks.
        """
        
        llm_response = client.query(prompt, system_prompt)
        if llm_response and len(llm_response.strip()) > 10:
            return llm_response.strip()

        # 2. Fallback to Rule-based matching
        scenario = context.get("scenario", "unknown")
        
        kb_entries = get_knowledge_base()
        kb_map = {entry["scenario"]: entry["root_cause"] for entry in kb_entries}

        if scenario in kb_map:
            return kb_map[scenario]
            
        logs_joined = " ".join(context.get("relevant_logs", [])).lower()
        if "timeout" in logs_joined or "stripe" in logs_joined:
            return "Third-party payment gateway (api.stripe.com) failed to reply within the 10-second request deadline."
        elif "connection pool" in logs_joined or "hikari" in logs_joined:
            return "High query density causing PostgreSQL database connection pool exhaustion."
        elif "outofmemory" in logs_joined or "gc overhead" in logs_joined:
            return "Memory leak detected in cached session tokens pool."
        elif "cpu" in logs_joined or "worker" in logs_joined:
            return "Excessive thread scheduling contention during bulk telemetry processing."
        
        return "Unknown infrastructure anomaly detected. Further metrics evaluation required."
