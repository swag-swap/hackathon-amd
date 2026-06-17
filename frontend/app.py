import streamlit as st
import requests
import time
import pandas as pd
import os
import json
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="HealOps AI — Agentic Self-Healing Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration from Environment
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Load CSS custom styles for modern human-crafted SaaS look
def local_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500&family=Outfit:wght@400;500;600;700;800&display=swap');
        
        .stApp {
            background-color: #0b0c10 !important;
            color: #e2e8f0 !important;
            font-family: 'Outfit', sans-serif !important;
        }
        
        section[data-testid="stSidebar"] {
            background-color: #0f111a !important;
            border-right: 1px solid #1e2230 !important;
        }
        
        h1, h2, h3, h4, h5, h6, p, label, span {
            font-family: 'Outfit', sans-serif !important;
        }
        
        button[data-baseweb="tab"] {
            background-color: transparent !important;
            color: #a0aec0 !important;
            font-weight: 600 !important;
            border: none !important;
            padding: 10px 20px !important;
            font-size: 14px !important;
            transition: all 0.2s !important;
        }
        button[data-baseweb="tab"]:hover {
            color: #ffffff !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #3182ce !important;
            border-bottom: 2px solid #3182ce !important;
        }
        
        div[data-testid="metric-container"] {
            background-color: #141722 !important;
            border: 1px solid #1f2334 !important;
            border-radius: 12px !important;
            padding: 18px !important;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.25) !important;
            transition: all 0.25s ease-in-out !important;
        }
        div[data-testid="metric-container"]:hover {
            transform: translateY(-2px) !important;
            border-color: #3182ce !important;
            box-shadow: 0 6px 18px rgba(49, 130, 206, 0.15) !important;
        }
        
        div[data-testid="stSidebar"] div.stButton > button {
            width: 100% !important;
            text-align: left !important;
            justify-content: flex-start !important;
            background-color: #141722 !important;
            border: 1px solid #1f2334 !important;
            font-size: 13px !important;
            padding: 10px 14px !important;
            border-radius: 8px !important;
            color: #cbd5e0 !important;
            transition: all 0.2s !important;
        }
        div[data-testid="stSidebar"] div.stButton > button:hover {
            background-color: #1a1e2d !important;
            border-color: #3182ce !important;
            color: #ffffff !important;
            transform: translateX(2px);
        }
        
        div.stButton > button[kind="primary"] {
            background-color: #e53e3e !important;
            border-color: #fc8181 !important;
            color: #ffffff !important;
            font-weight: 600 !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background-color: #c53030 !important;
            border-color: #f56565 !important;
            transform: none !important;
        }
        
        div[data-baseweb="select"] > div {
            background-color: #141722 !important;
            border-color: #1f2334 !important;
            color: #e2e8f0 !important;
            border-radius: 8px !important;
        }
        textarea {
            background-color: #141722 !important;
            color: #e2e8f0 !important;
            border: 1px solid #1f2334 !important;
            border-radius: 8px !important;
            font-family: 'Fira Code', monospace !important;
            font-size: 12px !important;
            padding: 12px !important;
        }
        
        .terminal-container {
            background-color: #08090d;
            border: 1px solid #181b28;
            border-radius: 8px;
            padding: 18px;
            font-family: 'Fira Code', 'Courier New', monospace;
            max-height: 280px;
            overflow-y: auto;
            box-shadow: inset 0 2px 8px rgba(0,0,0,0.5);
        }
        .log-line {
            display: flex;
            font-size: 11.5px;
            line-height: 1.6;
            margin-bottom: 3px;
        }
        .log-num {
            color: #4a5568;
            min-width: 32px;
            user-select: none;
            border-right: 1px solid #1e2230;
            padding-right: 8px;
            margin-right: 8px;
            text-align: right;
        }
        .log-info { color: #52a9ff; }
        .log-warn { color: #ecc94b; }
        .log-error { color: #f56565; }
        .log-critical { color: #e53e3e; font-weight: bold; }
        .log-action { color: #48bb78; }
        
        @keyframes pulse {
            0% { transform: scale(0.95); opacity: 0.5; }
            50% { transform: scale(1.05); opacity: 1; }
            100% { transform: scale(0.95); opacity: 0.5; }
        }
        </style>
    """, unsafe_allow_html=True)

local_css()

# API Helpers
def fetch_simulator_state():
    try:
        r = requests.get(f"{BACKEND_URL}/api/simulator/state", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

def fetch_active_incident():
    try:
        r = requests.get(f"{BACKEND_URL}/api/incidents/active", timeout=2)
        if r.status_code == 200:
            return r.json().get("active_incident")
    except Exception:
        pass
    return None

def inject_failure(scenario):
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/inject", json={"scenario": scenario}, timeout=2)
        if r.status_code == 200:
            st.success(f"Successfully injected failure: {scenario}")
            return True
        else:
            st.error(r.json().get("detail", "Error injecting failure"))
    except Exception as e:
        st.error(f"Failed to connect to backend: {e}")
    return False

def reset_simulation():
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/reset", timeout=2)
        if r.status_code == 200:
            st.success("Simulator reset requested.")
            return True
    except Exception as e:
        st.error(f"Failed to connect to backend: {e}")
    return False

def approve_remediation(approved: bool):
    try:
        r = requests.post(f"{BACKEND_URL}/api/incidents/approve", json={"approved": approved}, timeout=2)
        if r.status_code == 200:
            return True
    except Exception as e:
        st.error(f"Failed to submit approval: {e}")
    return False

def fetch_history():
    try:
        r = requests.get(f"{BACKEND_URL}/api/incidents/history", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []

def fetch_kb():
    try:
        r = requests.get(f"{BACKEND_URL}/api/knowledge-base", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []

def get_llm_config():
    try:
        r = requests.get(f"{BACKEND_URL}/api/config/llm", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"provider": "fallback", "api_base": "", "api_key": "", "model": "llama3"}

def save_llm_config(provider, base_url, api_key, model):
    try:
        payload = {
            "provider": provider,
            "api_base": base_url,
            "api_key": api_key,
            "model": model
        }
        r = requests.post(f"{BACKEND_URL}/api/config/llm", json=payload, timeout=2)
        if r.status_code == 200:
            st.success("LLM Configuration saved.")
            return True
    except Exception as e:
        st.error(f"Failed to save LLM configuration: {e}")
    return False

def get_infra_config():
    try:
        r = requests.get(f"{BACKEND_URL}/api/config/infra", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"mode": "simulation", "prometheus_url": "http://localhost:9090", "cooldown_minutes": 5, "max_retries": 3}

def save_infra_config(mode, prometheus_url, cooldown, max_retries):
    try:
        payload = {
            "mode": mode,
            "prometheus_url": prometheus_url,
            "cooldown_minutes": cooldown,
            "max_retries": max_retries
        }
        r = requests.post(f"{BACKEND_URL}/api/config/infra", json=payload, timeout=2)
        if r.status_code == 200:
            st.success("Infrastructure configuration saved.")
            return True
    except Exception as e:
        st.error(f"Failed to save infra config: {e}")
    return False

def run_custom_diagnosis(logs, metrics=None):
    try:
        payload = {"logs": logs}
        if metrics:
            payload["metrics"] = metrics
        r = requests.post(f"{BACKEND_URL}/api/agents/diagnose", json=payload, timeout=15)
        if r.status_code == 200:
            return r.json()
    except Exception as e:
        st.error(f"Sandbox analysis failed: {e}")
    return None

def submit_alert_webhook(payload_str):
    try:
        data = json.loads(payload_str)
        r = requests.post(f"{BACKEND_URL}/api/webhooks/alerts", json=data, timeout=5)
        if r.status_code == 200:
            st.success("Webhook alert ingested successfully!")
            return True
        else:
            st.error(f"Backend webhook ingestion error: {r.text}")
    except Exception as e:
        st.error(f"Failed to fire alert webhook: {e}")
    return False

def submit_log_line(line):
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/ingest-line", json={"log_line": line}, timeout=2)
        return r.status_code == 200
    except Exception as e:
        st.error(f"Failed to submit log line: {e}")
    return False

def start_backend_stream(logs, delay):
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/stream/start", json={"logs": logs, "delay": delay}, timeout=5)
        return r.status_code == 200
    except Exception as e:
        st.error(f"Failed to start log stream: {e}")
    return False

def pause_backend_stream():
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/stream/pause", timeout=2)
        return r.status_code == 200
    except Exception as e:
        st.error(f"Failed to pause log stream: {e}")
    return False

def resume_backend_stream():
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/stream/resume", timeout=2)
        return r.status_code == 200
    except Exception as e:
        st.error(f"Failed to resume log stream: {e}")
    return False

def reset_backend_stream():
    try:
        r = requests.post(f"{BACKEND_URL}/api/simulator/stream/reset", timeout=2)
        return r.status_code == 200
    except Exception as e:
        st.error(f"Failed to reset log stream: {e}")
    return False

# Sidebar UI Configuration
st.sidebar.markdown("<h3 style='text-align: left; color: #52a9ff; font-weight: 800; letter-spacing: -0.5px; margin-bottom: 0px;'>🛡️ HEALOPS CONTROL</h3>", unsafe_allow_html=True)
st.sidebar.markdown("<p style='font-size: 11px; color: #718096; margin-top: 0px;'>Simulation & Settings Hub</p>", unsafe_allow_html=True)
st.sidebar.markdown("---")

st.sidebar.subheader("Inject Infrastructure Failure")
failures = [
    ("Database failure", "database_failure", "🔌 DB pool exhaustion"),
    ("CPU Spike", "cpu_spike", "🔥 Thread load spike"),
    ("Memory Leak", "memory_leak", "💾 GC allocation failure (HITL)"),
    ("Network Timeout", "network_timeout", "📡 External API timeout"),
    ("Service Crash", "service_crash", "☠️ Process crash")
]

for label, key, icon in failures:
    if st.sidebar.button(icon + " " + label, use_container_width=True, key=f"sidebar_btn_{key}"):
        inject_failure(key)

st.sidebar.markdown("---")
if st.sidebar.button("♻️ Reset Platform State", type="primary", use_container_width=True, key="reset_platform_btn"):
    reset_simulation()

# LLM Configuration Panel in Sidebar
st.sidebar.markdown("---")
with st.sidebar.expander("⚙️ LLM Model Settings", expanded=False):
    current_config = get_llm_config()
    provider_options = ["fallback", "ollama", "openai", "gemini"]
    default_idx = provider_options.index(current_config.get("provider", "fallback"))
    
    selected_provider = st.selectbox(
        "LLM Provider",
        provider_options,
        index=default_idx,
        format_func=lambda x: {
            "fallback": "Fallback (Rule-based Heuristics)",
            "ollama": "Ollama (Local GPU runtime)",
            "openai": "OpenAI / compatible vLLM",
            "gemini": "Gemini API (Google Cloud)"
        }[x]
    )
    
    base_url_default = current_config.get("api_base", "")
    if not base_url_default:
        if selected_provider == "ollama":
            base_url_default = "http://localhost:11434"
        elif selected_provider == "openai":
            base_url_default = "https://api.openai.com/v1"
            
    api_base = st.text_input("API Base URL", value=base_url_default, placeholder="e.g. http://localhost:11434")
    api_key = st.text_input("API Key / Token", value=current_config.get("api_key", ""), type="password", placeholder="Enter key if required")
    model_name = st.text_input("Model Name", value=current_config.get("model", "llama3"), placeholder="e.g. llama3 or gpt-4o-mini")
    
    if st.button("Save Model Settings", use_container_width=True):
        save_llm_config(selected_provider, api_base, api_key, model_name)

# Infrastructure Mode Panel in Sidebar
with st.sidebar.expander("⚙️ Infrastructure Settings", expanded=False):
    infra_config = get_infra_config()
    mode_options = ["simulation", "production"]
    default_mode_idx = mode_options.index(infra_config.get("mode", "simulation"))
    
    selected_mode = st.selectbox(
        "Execution Mode",
        mode_options,
        index=default_mode_idx,
        format_func=lambda x: {
            "simulation": "Simulation (Mock environment)",
            "production": "Production (Actual commands)"
        }[x]
    )
    
    prom_url = st.text_input("Prometheus Server URL", value=infra_config.get("prometheus_url", "http://localhost:9090"))
    cooldown = st.slider("Cooldown period (minutes)", min_value=1, max_value=60, value=infra_config.get("cooldown_minutes", 5))
    retries = st.slider("Max retries per rolling 30m", min_value=1, max_value=10, value=infra_config.get("max_retries", 3))
    
    if st.button("Save Infra Settings", use_container_width=True):
        save_infra_config(selected_mode, prom_url, cooldown, retries)

st.sidebar.markdown("---")
auto_refresh = st.sidebar.checkbox("Auto Refresh Stream (1s)", value=True, key="auto_refresh_chk")

# Main Header
col_hdr1, col_hdr2 = st.columns([3, 1])
with col_hdr1:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 15px; margin-top: 10px;">
            <div style="background-color: #3182ce; padding: 10px; border-radius: 10px; display: inline-flex; justify-content: center; align-items: center; box-shadow: 0 4px 12px rgba(49, 130, 206, 0.3);">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 22C12 22 20 18 20 12V5L12 2L4 5V12C4 12 4 18 12 22Z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <div>
                <h2 style="margin: 0; font-size: 28px; font-weight: 800; letter-spacing: -0.5px; color: #ffffff;">HealOps AI</h2>
                <p style="margin: 0; font-size: 13px; color: #718096; font-weight: 500;">Agentic Self-Healing Infrastructure Platform</p>
            </div>
        </div>
    """, unsafe_allow_html=True)
with col_hdr2:
    st.markdown("""
        <div style="text-align: right; margin-top: 22px;">
            <span style="background-color: #17241e; color: #48bb78; padding: 6px 14px; border-radius: 20px; font-size: 11px; font-weight: 600; border: 1px solid #1e3827; letter-spacing: 0.5px;">
                ● Platform Telemetry Active
            </span>
        </div>
    """, unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# Main tabs layout
tab_dash, tab_sandbox, tab_webhook, tab_step = st.tabs([
    "📊 Live Orchestrator Dashboard", 
    "🔬 Log Diagnostic Sandbox", 
    "📡 Alert Webhook Ingester",
    "➡️ Sequential Log Streamer"
])

# QUERY RECENT STATE
state = fetch_simulator_state()
active_inc = fetch_active_incident()
current_infra = get_infra_config()

# ================= TAB 1: DASHBOARD =================
with tab_dash:
    if state is None:
        st.error("⚠️ Connection Error: Unable to communicate with the HealOps AI Backend API service.")
    else:
        metrics = state["metrics"]
        logs = state["logs"]
        history_metrics = state["metrics_history"]
        
        health_status = "NORMAL"
        health_color = "#38a169"
        pulse_color = "#48bb78"
        if active_inc:
            if active_inc["status"] == "HUMAN_APPROVAL_REQUIRED":
                health_status = "ACTION PENDING"
                health_color = "#dd6b20"
                pulse_color = "#ed8936"
            elif active_inc["status"] == "ESCALATED":
                health_status = "CRITICAL / ESCALATED"
                health_color = "#e53e3e"
                pulse_color = "#f56565"
            else:
                health_status = f"HEALING IN PROGRESS ({active_inc['status'].replace('_', ' ')})"
                health_color = "#3182ce"
                pulse_color = "#4299e1"
                
        exec_mode_label = "SIMULATION RUNTIME" if current_infra["mode"] == "simulation" else "PRODUCTION CLI ACTIVE"
        mode_badge_color = "#3182ce" if current_infra["mode"] == "simulation" else "#dd6b20"
        
        st.markdown(f"""
            <div style="display: flex; gap: 20px; margin-bottom: 25px;">
                <div style="flex: 2; background-color: #141722; padding: 18px 24px; border-radius: 12px; border: 1px solid #1f2334; border-left: 6px solid {health_color}; box-shadow: 0 4px 10px rgba(0,0,0,0.25);">
                    <span style="font-size: 10px; text-transform: uppercase; color: #718096; font-weight: 700; letter-spacing: 1.5px;">Platform Orchestrator Status</span>
                    <div style="display: flex; align-items: center; gap: 10px; margin-top: 5px;">
                        <span style="height: 10px; width: 10px; background-color: {pulse_color}; border-radius: 50%; display: inline-block; animation: pulse 2s infinite;"></span>
                        <span style="font-size: 24px; font-weight: 800; color: {health_color}; letter-spacing: -0.5px;">{health_status}</span>
                    </div>
                </div>
                <div style="flex: 1; background-color: #141722; padding: 18px; border-radius: 12px; border: 1px solid #1f2334; border-top: 4px solid {mode_badge_color}; box-shadow: 0 4px 10px rgba(0,0,0,0.25); text-align: center; display: flex; flex-direction: column; justify-content: center;">
                    <span style="font-size: 10px; text-transform: uppercase; color: #718096; font-weight: 700; letter-spacing: 1.5px;">Active Execution Mode</span>
                    <h4 style="margin: 6px 0 0 0; color: #f7fafc; font-size: 18px; font-weight: 700;">{exec_mode_label}</h4>
                </div>
            </div>
        """, unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns(4)
        cpu_delta = f"{metrics['cpu'] - 20:.1f}%" if metrics['cpu'] > 35 else None
        mem_delta = f"{metrics['memory'] - 40:.1f}%" if metrics['memory'] > 60 else None
        lat_delta = f"{metrics['latency'] - 50:.1f}ms" if metrics['latency'] > 200 else None
        err_delta = f"{metrics['error_rate']:.1f}%" if metrics['error_rate'] > 1.0 else None

        col1.metric("CPU Load", f"{metrics['cpu']:.1f}%", delta=cpu_delta, delta_color="inverse")
        col2.metric("Memory Usage", f"{metrics['memory']:.1f}%", delta=mem_delta, delta_color="inverse")
        col3.metric("Response Latency", f"{metrics['latency']:.1f} ms", delta=lat_delta, delta_color="inverse")
        col4.metric("HTTP Error Rate", f"{metrics['error_rate']:.2f}%", delta=err_delta, delta_color="inverse")

        # Agent Pipeline View
        st.subheader("🤖 Live Agent Orchestration Pipeline")
        def draw_agent_pipeline_html(status):
            steps = [
                ("Detection", ["ANOMALY_DETECTED"]),
                ("Correlation", ["CORRELATED"]),
                ("RCA", ["RCA_IN_PROGRESS", "ROOT_CAUSE_FOUND"]),
                ("Decision", ["DECISION_PENDING", "HUMAN_APPROVAL_REQUIRED"]),
                ("Action", ["REMEDIATION_RUNNING"]),
                ("Validation", ["VALIDATING"]),
                ("Learning", ["RESOLVED", "ESCALATED"])
            ]
            current_idx = -1
            for idx, (name, states) in enumerate(steps):
                if status in states:
                    current_idx = idx
                    break
            html = '<div style="display: flex; justify-content: space-between; align-items: center; background-color: #141722; padding: 22px; border-radius: 12px; border: 1px solid #1f2334; margin-bottom: 25px; box-shadow: 0 4px 10px rgba(0,0,0,0.25); overflow-x: auto;">'
            for i, (name, states) in enumerate(steps):
                is_active = (i == current_idx)
                is_completed = (i < current_idx)
                if is_completed:
                    color = "rgba(56, 161, 105, 0.12)"
                    border = "1px solid #38a169"
                    text_color = "#38a169"
                    badge = "✓"
                elif is_active:
                    color = "rgba(229, 62, 62, 0.15)" if status == "ESCALATED" else "rgba(49, 130, 206, 0.15)"
                    border = "2px solid #e53e3e" if status == "ESCALATED" else "2px solid #3182ce"
                    text_color = "#e53e3e" if status == "ESCALATED" else "#4299e1"
                    badge = "⚡"
                else:
                    color = "transparent"
                    border = "1px solid #2d3142"
                    text_color = "#718096"
                    badge = "○"
                html += f"""
                <div style="flex: 1; min-width: 110px; background: {color}; border: {border}; color: {text_color}; border-radius: 8px; padding: 12px 6px; text-align: center; margin: 0 4px; transition: all 0.3s;">
                    <div style="font-size: 8px; text-transform: uppercase; letter-spacing: 1.5px; color: #a0aec0; font-weight: 700;">Step {i+1}</div>
                    <div style="font-weight: bold; font-size: 13px; margin: 6px 0 4px 0;">{name}</div>
                    <div style="font-size: 14px; font-weight: bold;">{badge}</div>
                </div>
                """
                if i < len(steps) - 1:
                    arrow_color = "#38a169" if is_completed else ("#3182ce" if is_active else "#2d3142")
                    html += f'<div style="color: {arrow_color}; font-size: 22px; font-weight: bold; margin: 0 2px;">→</div>'
            html += '</div>'
            return html

        if active_inc:
            st.markdown(draw_agent_pipeline_html(active_inc["status"]), unsafe_allow_html=True)
        else:
            st.markdown(draw_agent_pipeline_html("RESOLVED"), unsafe_allow_html=True)

        if active_inc:
            st.markdown(f"""
                <div style="background-color: #171923; border: 1px solid #2d3142; border-radius: 12px; padding: 20px; margin-bottom: 25px; box-shadow: 0 4px 10px rgba(0,0,0,0.25);">
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #2d3142; padding-bottom: 12px; margin-bottom: 15px;">
                        <h4 style="margin: 0; color: #e2e8f0; font-size: 18px; font-weight: 700;">🚨 Active Incident Case: #{active_inc['id']}</h4>
                        <span style="background-color: #2b2f44; color: #a0aec0; padding: 4px 12px; border-radius: 6px; font-size: 11px; font-weight: 600;">Status: {active_inc['status'].replace('_', ' ')}</span>
                    </div>
                    <div style="display: flex; gap: 40px; margin-bottom: 15px;">
                        <div style="flex: 2;">
                            <p style="margin: 0 0 8px 0; font-size: 13px; color: #718096; text-transform: uppercase; font-weight: 700; letter-spacing: 0.5px;">Anomalous Scenario</p>
                            <code style="background-color: #0b0c10; color: #fc8181; padding: 4px 8px; border-radius: 4px; font-size: 13px;">{active_inc['scenario']}</code>
                            <p style="margin: 15px 0 8px 0; font-size: 13px; color: #718096; text-transform: uppercase; font-weight: 700; letter-spacing: 0.5px;">Root Cause Analysis (RCA)</p>
                            <p style="margin: 0; font-size: 14px; line-height: 1.5; color: #cbd5e0;">{active_inc['root_cause'] if active_inc['root_cause'] else 'Analyzing metrics logs for root cause pattern...'}</p>
                            <p style="margin: 15px 0 8px 0; font-size: 13px; color: #718096; text-transform: uppercase; font-weight: 700; letter-spacing: 0.5px;">Proposed Healing Action</p>
                            <code style="background-color: #0b0c10; color: #48bb78; padding: 4px 8px; border-radius: 4px; font-size: 13px;">{active_inc['action_taken'] if active_inc['action_taken'] else 'Compiling healing action prescription...'}</code>
                        </div>
                        <div style="flex: 1; border-left: 1px solid #2d3142; padding-left: 40px; display: flex; flex-direction: column; justify-content: center;">
                            <span style="font-size: 11px; text-transform: uppercase; color: #718096; font-weight: 700; letter-spacing: 1px;">Decision Confidence</span>
                            <h2 style="color: #4299e1; margin: 5px 0; font-size: 32px; font-weight: 800;">{active_inc['confidence']:.1f}%</h2>
                            <span style="font-size: 12px; color: #a0aec0; margin-top: 10px;">Trigger Time: {active_inc['created_at']}</span>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            
            if active_inc["status"] == "HUMAN_APPROVAL_REQUIRED":
                st.warning("⚠️ **Human-in-the-loop action approval required!**")
                col_app1, col_app2 = st.columns(2)
                if col_app1.button("✅ Approve & Execute Remediation", type="primary", use_container_width=True, key="dash_approve_btn"):
                    approve_remediation(approved=True)
                    st.rerun()
                if col_app2.button("❌ Reject & Escalate to L3 queue", use_container_width=True, key="dash_reject_btn"):
                    approve_remediation(approved=False)
                    st.rerun()
            
            st.markdown("<p style='font-size: 13px; color: #718096; text-transform: uppercase; font-weight: 700; letter-spacing: 0.5px; margin-bottom: 12px;'>Incident Resolution Timeline</p>", unsafe_allow_html=True)
            timeline_html = "<div style='background-color: #141722; border: 1px solid #1f2334; border-radius: 8px; padding: 15px; box-shadow: 0 4px 8px rgba(0,0,0,0.15);'>"
            for evt in active_inc["timeline"]:
                timeline_html += f"""
                <div style="display: flex; gap: 12px; margin-bottom: 10px; font-size: 13px; line-height: 1.4;">
                    <span style="color: #4a5568; font-family: monospace; font-size: 12px; min-width: 60px;">[{evt['timestamp']}]</span>
                    <span style="background-color: #1e2536; color: #90cdf4; font-size: 10px; font-weight: bold; border-radius: 4px; padding: 2px 6px; height: fit-content; text-transform: uppercase;">{evt['agent']}</span>
                    <span style="color: #cbd5e0;">{evt['event']}</span>
                </div>
                """
            timeline_html += "</div>"
            st.markdown(timeline_html, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

        col_chart, col_log = st.columns([3, 2])
        with col_chart:
            st.subheader("📈 Real-Time Metrics Stream")
            if history_metrics:
                df = pd.DataFrame(history_metrics)
                st.markdown("**CPU and Memory Load (%)**")
                st.line_chart(df.set_index("timestamp")[["cpu", "memory"]])
                st.markdown("**API Latency (ms)**")
                st.line_chart(df.set_index("timestamp")[["latency"]])
            else:
                st.info("Loading metrics telemetry stream...")
                
        with col_log:
            st.subheader("📟 System Console & Agent Logs")
            log_lines_html = ""
            for idx, log in enumerate(reversed(logs)):
                line_number = len(logs) - idx
                css_class = "log-info"
                if "[WARN]" in log:
                    css_class = "log-warn"
                elif "[ERROR]" in log:
                    css_class = "log-error"
                elif "[CRITICAL]" in log:
                    css_class = "log-critical"
                elif "agent" in log.lower() or "remediation" in log.lower():
                    css_class = "log-action"
                    
                log_lines_html += f"""
                <div class="log-line">
                    <span class="log-num">{line_number}</span>
                    <span class="{css_class}" style="flex: 1; white-space: pre-wrap;">{log}</span>
                </div>
                """
                
            st.markdown(f"""
                <div class="terminal-container">
                    {log_lines_html if log_lines_html else "<div class='log-line'><span class='log-num'>1</span><span class='log-info'>System idle. Monitoring operational telemetry logs...</span></div>"}
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<p style='font-size: 11px; color: #4a5568; margin-top: 5px; text-align: right;'>Audit trail output: backend/app_simulator.log</p>", unsafe_allow_html=True)

        st.markdown("---")
        
        col_hist, col_kb = st.columns(2)
        with col_hist:
            st.subheader("📜 Incident Resolution History")
            history = fetch_history()
            if history:
                hist_df = pd.DataFrame(history)[["id", "scenario", "status", "root_cause", "action_taken", "confidence", "created_at"]]
                st.dataframe(hist_df, use_container_width=True)
            else:
                st.info("No historic incidents logged yet.")
                
        with col_kb:
            st.subheader("💡 Learning Incident Knowledge Base")
            kb_data = fetch_kb()
            if kb_data:
                kb_df = pd.DataFrame(kb_data)
                st.dataframe(kb_df, use_container_width=True)
            else:
                st.info("Knowledge Base index empty.")

# ================= TAB 2: DIAGNOSTIC SANDBOX =================
with tab_sandbox:
    st.subheader("🔬 Custom Log Diagnostic Sandbox")
    st.markdown("""
    Paste any custom application trace logs or operational incident telemetry. 
    The HealOps multi-agent layers will dynamically process the logs using the configured LLM and compile an SRE healing prescription.
    """)
    
    sample_logs = (
        "[2026-06-17 00:30:11.452] [ERROR] [db_client] Connection acquisition timeout after 5000ms.\n"
        "[2026-06-17 00:30:11.901] [ERROR] [db_pool] HikariPool-1 - Connection is not available, request timed out after 5003ms.\n"
        "[2026-06-17 00:30:12.110] [CRITICAL] [api_gateway] 500 Internal Server Error: Database connectivity issues detected."
    )
    
    log_input = st.text_area(
        "Paste System Logs here",
        value=sample_logs,
        height=180,
        placeholder="Paste your system logs here...",
        key="sandbox_log_input"
    )
    
    auto_infer = st.checkbox("Auto-infer Telemetry Metrics from Logs", value=True, key="sandbox_auto_infer")
    
    metrics_payload = None
    if not auto_infer:
        st.markdown("**Override Simulated Telemetry Context (Manual Sliders)**")
        col_sc1, col_sc2, col_sc3, col_sc4 = st.columns(4)
        sc_cpu = col_sc1.slider("Simulated CPU Load (%)", min_value=0.0, max_value=100.0, value=45.0, step=1.0, key="slide_cpu")
        sc_mem = col_sc2.slider("Simulated Memory Usage (%)", min_value=0.0, max_value=100.0, value=50.0, step=1.0, key="slide_mem")
        sc_lat = col_sc3.slider("Simulated Latency (ms)", min_value=0.0, max_value=5000.0, value=150.0, step=10.0, key="slide_lat")
        sc_err = col_sc4.slider("Simulated Error Rate (%)", min_value=0.0, max_value=100.0, value=2.0, step=0.5, key="slide_err")
        metrics_payload = {
            "cpu": sc_cpu, "memory": sc_mem, "latency": sc_lat, "error_rate": sc_err, "connections": 20
        }
    else:
        st.info("💡 **Auto-Infer Active**: The RCA agent will automatically parse CPU load, memory utilization, latency triggers, and error signatures directly from the logs.")
    
    if st.button("⚡ Run SRE Agent Diagnosis", type="primary", use_container_width=True, key="run_diagnosis_btn"):
        if not log_input.strip():
            st.warning("Please paste some logs before running the diagnosis.")
        else:
            with st.spinner("Multi-agent system analyzing inputs... Running RCA & Decision logic..."):
                active_cfg = get_llm_config()
                provider_name = active_cfg.get("provider", "fallback")
                st.info(f"Using reasoning provider: **{provider_name.upper()}** (Model: {active_cfg.get('model', 'llama3')})")
                
                result = run_custom_diagnosis(log_input, metrics_payload)
                if result:
                    st.markdown("### 📋 SRE Agentic Diagnosis Report")
                    status_colors = {
                        "AUTO_APPROVED": "#38a169",
                        "HUMAN_APPROVAL_REQUIRED": "#dd6b20",
                        "ESCALATED": "#e53e3e"
                    }
                    badge_color = status_colors.get(result['status'], "#718096")
                    col_r1, col_r2 = st.columns([2, 1])
                    
                    with col_r1:
                        st.markdown(f"#### 🔍 Root Cause Analysis (RCA Agent)")
                        st.info(result['root_cause'])
                        st.markdown(f"#### 🛠️ Recommended Action (Decision Agent)")
                        st.success(f"**Action**: `{result['recommended_action']}`")
                        st.markdown("**Incident Classification**")
                        st.write(f"- **Detected Failure Signature**: `{result['detected_anomaly']}`")
                        st.write(f"- **Primary Log Triggers**: `{result['triggers']}`")
                        
                    with col_r2:
                        st.markdown("#### ⚡ Recovery Action Workflow")
                        st.markdown(f"""
                        <div style="background-color: #141722; border: 1px solid #1f2334; padding: 20px; border-radius: 12px; text-align: center; box-shadow: 0 4px 10px rgba(0,0,0,0.25);">
                            <span style="font-size: 11px; color: #718096; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Confidence Score</span>
                            <h1 style="color: #3182ce; margin: 8px 0; font-size: 36px; font-weight: 800;">{result['confidence']:.1f}%</h1>
                            <div style="background-color: {badge_color}; color: #fff; padding: 6px 14px; border-radius: 6px; font-weight: bold; display: inline-block; font-size: 11px; margin-top: 10px; text-transform: uppercase; letter-spacing: 0.5px;">
                                {result['status'].replace('_', ' ')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        if result['status'] == "HUMAN_APPROVAL_REQUIRED":
                            st.warning("Decision engine paused. Operator review required before auto-executing this script on target node clusters.")
                        elif result['status'] == "ESCALATED":
                            st.error("Decision engine failed safety threshold checks. Paging secondary L3 SRE team.")
                        else:
                            st.success("Decision auto-approved. Healing scripts scheduled on cluster targets.")
                            
                    st.markdown("<p style='font-size: 11px; color: #4a5568; margin-top: 15px; text-align: right;'>Audit trail output: backend/sandbox_audit.log</p>", unsafe_allow_html=True)

# ================= TAB 3: WEBHOOK INGESTER =================
with tab_webhook:
    st.subheader("📡 Alert Webhook Ingester")
    st.markdown("""
    Prometheus Alertmanager, Datadog, or custom monitoring webhooks fire JSON alert payloads directly at HealOps to trigger self-healing processes. 
    Modify and trigger the payload below to test the end-to-end alert pipeline.
    """)
    
    alert_templates = {
        "Database pool exhausted (Prometheus)": {
            "receiver": "healops-webhook",
            "status": "firing",
            "alerts": [{
                "status": "firing",
                "labels": {
                    "alertname": "PostgreSQLPoolExhausted",
                    "severity": "critical",
                    "service": "postgres-db"
                },
                "annotations": {
                    "summary": "Database connectivity pool exhausted on node-db-1",
                    "description": "Active connection pool utilization is 100% (150 connections active)."
                }
            }]
        },
        "Worker node CPU spike (Datadog)": {
            "receiver": "healops-webhook",
            "status": "firing",
            "alerts": [{
                "status": "firing",
                "labels": {
                    "alertname": "WorkerThreadLoadSpike",
                    "severity": "warning",
                    "service": "worker-service"
                },
                "annotations": {
                    "summary": "Worker telemetry scheduler thread load high",
                    "description": "CPU utilization reached 98% during background indexing operations."
                }
            }]
        },
        "Process crashed unexpectedly (Docker)": {
            "receiver": "healops-webhook",
            "status": "firing",
            "alerts": [{
                "status": "firing",
                "labels": {
                    "alertname": "ContainerCrashStatus",
                    "severity": "critical",
                    "service": "api-worker"
                },
                "annotations": {
                    "summary": "Docker container exited with status 139",
                    "description": "Main thread pool segmentation fault SEGV inside api-worker container."
                }
            }]
        }
    }
    
    selected_template = st.selectbox("Select Webhook Alert Template", list(alert_templates.keys()))
    webhook_payload = alert_templates[selected_template]
    webhook_str = st.text_area(
        "Edit Webhook Alert Payload (JSON)",
        value=json.dumps(webhook_payload, indent=2),
        height=250,
        key="webhook_json_area"
    )
    
    if st.button("🚀 Fire Webhook Alert Payload", type="primary", use_container_width=True):
        success = submit_alert_webhook(webhook_str)
        if success:
            st.info("Check Tab 1: Live Dashboard to watch the SRE agent orchestrator process the alert!")

# ================= TAB 4: SEQUENTIAL LOG STREAMER =================
with tab_step:
    st.subheader("➡️ Real-Time Log Streamer")
    st.markdown("""
    Paste your multi-line log sequence below and click **Start Log Stream**.
    The dashboard will automatically ingest the logs dynamically at runtime with a configurable delay, letting you watch the SRE agents detect and resolve the issue live.
    """)
    
    default_stream = (
        "[INFO] [gateway] Processing incoming user checkout session token hash: JWT-98c2\n"
        "[WARN] [db_client] Active database connection pool utilisation climbing: 110/150\n"
        "[ERROR] [db_client] Connection acquisition timeout after 5000ms. Pool status: 150 active, 0 free.\n"
        "[CRITICAL] [db_pool] HikariPool-1 - Connection is not available, request timed out after 5003ms."
    )
    
    stream_input = st.text_area(
        "Enter Log Lines sequence (one line per event)",
        value=default_stream,
        height=150,
        placeholder="Enter your log lines...",
        key="sequential_stream_input"
    )
    
    # Split lines
    lines = [line.strip() for line in stream_input.split("\n") if line.strip()]
    total_lines = len(lines)
    
    # Sync streamer states with the backend simulator
    stream_active = state.get("stream_active", False) if state else False
    stream_current_idx = state.get("stream_current_idx", 0) if state else 0
    stream_total_lines = state.get("stream_total_lines", 0) if state else 0
    stream_delay_backend = state.get("stream_delay", 1.0) if state else 1.0
        
    st.markdown("### 📋 Log Streaming Status")
    
    # Display lines as a visual step checklist
    for i, line in enumerate(lines):
        if i < stream_current_idx:
            st.markdown(f"✅ **Line {i+1}** (Ingested): `{line}`")
        elif i == stream_current_idx and stream_active:
            st.markdown(f"📡 **Line {i+1}** (Streaming...): **`{line}`**")
        elif i == stream_current_idx:
            st.markdown(f"👉 **Line {i+1}** (Next): `{line}`")
        else:
            st.markdown(f"⚪ **Line {i+1}**: `{line}`")
            
    col_str1, col_str2, col_str3 = st.columns([3, 2, 2])
    
    # Ingestion delay setting
    stream_delay = col_str1.slider("Ingestion Delay (seconds)", min_value=0.5, max_value=5.0, value=stream_delay_backend, step=0.5, disabled=stream_active)
    
    # Stream toggle buttons
    if stream_active:
        if col_str2.button("⏸️ Pause Log Stream", use_container_width=True, key="pause_stream_btn"):
            pause_backend_stream()
            st.rerun()
    else:
        if stream_current_idx < total_lines:
            button_label = "▶️ Start Log Stream" if stream_current_idx == 0 else "▶️ Resume Log Stream"
            if col_str2.button(button_label, type="primary", use_container_width=True, key="start_stream_btn"):
                if stream_current_idx == 0:
                    start_backend_stream(lines, stream_delay)
                else:
                    resume_backend_stream()
                st.rerun()
        else:
            col_str2.info("Stream Finished")
            
    # Reset button
    if col_str3.button("♻️ Reset Stream", use_container_width=True, key="reset_stream_btn"):
        reset_backend_stream()
        reset_simulation()
        st.rerun()

# Autorefresh hook
# Clean up auto refresh loop: if auto_refresh is enabled, reload the page every 1s
# to fetch backend simulator metrics and log streams smoothly.
if auto_refresh:
    time.sleep(1.0)
    st.rerun()
