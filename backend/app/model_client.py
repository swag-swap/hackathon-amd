import os
import requests
import json
from typing import Dict, Any

# Global in-memory configuration, initialized from env variables
LLM_CONFIG: Dict[str, Any] = {
    "provider": os.getenv("LLM_PROVIDER", "fallback"),  # "fallback", "ollama", "openai", "gemini"
    "api_base": os.getenv("LLM_API_BASE", ""),
    "api_key": os.getenv("LLM_API_KEY", ""),
    "model": os.getenv("LLM_MODEL", "llama3")
}

def update_llm_config(provider: str, api_base: str, api_key: str, model: str):
    global LLM_CONFIG
    LLM_CONFIG["provider"] = provider
    LLM_CONFIG["api_base"] = api_base
    LLM_CONFIG["api_key"] = api_key
    LLM_CONFIG["model"] = model

class ModelClient:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config if config else LLM_CONFIG
        
    def query(self, prompt: str, system_prompt: str = "") -> str:
        provider = self.config.get("provider", "fallback")
        if provider == "fallback":
            return ""
            
        try:
            if provider == "ollama":
                return self._query_ollama(prompt, system_prompt)
            elif provider == "openai":
                return self._query_openai(prompt, system_prompt)
            elif provider == "gemini":
                return self._query_gemini(prompt, system_prompt)
        except Exception as e:
            # Silent fallback trigger
            print(f"[ModelClient Error] Query failed for provider '{provider}': {e}", flush=True)
            
        return ""
        
    def _query_ollama(self, prompt: str, system_prompt: str) -> str:
        base_url = self.config.get("api_base") or "http://localhost:11434"
        url = f"{base_url}/api/chat"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.config.get("model", "llama3"),
            "messages": messages,
            "stream": False
        }
        
        r = requests.post(url, json=payload, timeout=10.0)
        if r.status_code == 200:
            return r.json().get("message", {}).get("content", "").strip()
        return ""
        
    def _query_openai(self, prompt: str, system_prompt: str) -> str:
        base_url = self.config.get("api_base") or "https://api.openai.com/v1"
        url = f"{base_url}/chat/completions"
        
        headers = {}
        api_key = self.config.get("api_key")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
            
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.config.get("model", "gpt-4o-mini"),
            "messages": messages,
            "temperature": 0.2
        }
        
        r = requests.post(url, json=payload, headers=headers, timeout=12.0)
        if r.status_code == 200:
            return r.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        return ""
        
    def _query_gemini(self, prompt: str, system_prompt: str) -> str:
        api_key = self.config.get("api_key")
        if not api_key:
            return ""
            
        model = self.config.get("model") or "gemini-1.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        
        contents = []
        if system_prompt:
            contents.append({
                "role": "user",
                "parts": [{"text": f"SYSTEM INSTRUCTION: {system_prompt}"}]
            })
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })
        
        payload = {
            "contents": contents
        }
        
        r = requests.post(url, json=payload, timeout=12.0)
        if r.status_code == 200:
            candidates = r.json().get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return parts[0].get("text", "").strip()
        return ""
