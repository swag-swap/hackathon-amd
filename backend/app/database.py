import sqlite3
import json
from datetime import datetime

DB_PATH = "healops.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Incidents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id TEXT PRIMARY KEY,
            scenario TEXT,
            status TEXT,
            root_cause TEXT,
            action_taken TEXT,
            confidence REAL,
            created_at TEXT,
            resolved_at TEXT,
            logs TEXT,
            metrics_at_incident TEXT,
            timeline TEXT
        )
    """)
    # Knowledge Base table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_base (
            scenario TEXT PRIMARY KEY,
            root_cause TEXT,
            recommended_remediation TEXT,
            success_count INTEGER DEFAULT 0,
            failure_count INTEGER DEFAULT 0
        )
    """)
    
    # Pre-populate Knowledge Base with initial knowledge
    cursor.execute("SELECT COUNT(*) FROM knowledge_base")
    if cursor.fetchone()[0] == 0:
        initial_kb = [
            ("database_failure", "DB connection pool exhausted by runaway analytics queries.", "Restart Database Service", 12, 1),
            ("cpu_spike", "High CPU usage caused by log compression background job.", "Scale Resource Limit", 8, 0),
            ("memory_leak", "Memory leak in query cache layer.", "Clear Cache and Restart Service", 15, 2),
            ("network_timeout", "External payment API timeout causing gateway threads to hang.", "Restart Service", 6, 1),
            ("service_crash", "Uncaught NullPointerException in web worker pool.", "Rollback Deployment", 10, 0),
        ]
        cursor.executemany("""
            INSERT INTO knowledge_base (scenario, root_cause, recommended_remediation, success_count, failure_count)
            VALUES (?, ?, ?, ?, ?)
        """, initial_kb)
        
    conn.commit()
    conn.close()

def save_incident(incident):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO incidents 
        (id, scenario, status, root_cause, action_taken, confidence, created_at, resolved_at, logs, metrics_at_incident, timeline)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        incident["id"],
        incident["scenario"],
        incident["status"],
        incident["root_cause"],
        incident["action_taken"],
        incident["confidence"],
        incident["created_at"],
        incident.get("resolved_at"),
        json.dumps(incident["logs"]),
        json.dumps(incident["metrics_at_incident"]),
        json.dumps(incident["timeline"])
    ))
    conn.commit()
    conn.close()

def get_incidents():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents ORDER BY created_at DESC")
    rows = cursor.fetchall()
    incidents = []
    for r in rows:
        incidents.append({
            "id": r["id"],
            "scenario": r["scenario"],
            "status": r["status"],
            "root_cause": r["root_cause"],
            "action_taken": r["action_taken"],
            "confidence": r["confidence"],
            "created_at": r["created_at"],
            "resolved_at": r["resolved_at"],
            "logs": json.loads(r["logs"]) if r["logs"] else [],
            "metrics_at_incident": json.loads(r["metrics_at_incident"]) if r["metrics_at_incident"] else {},
            "timeline": json.loads(r["timeline"]) if r["timeline"] else []
        })
    conn.close()
    return incidents

def get_knowledge_base():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM knowledge_base")
    rows = cursor.fetchall()
    kb = []
    for r in rows:
        kb.append({
            "scenario": r["scenario"],
            "root_cause": r["root_cause"],
            "recommended_remediation": r["recommended_remediation"],
            "success_count": r["success_count"],
            "failure_count": r["failure_count"]
        })
    conn.close()
    return kb

def update_kb_statistics(scenario, was_successful: bool):
    conn = get_db_connection()
    cursor = conn.cursor()
    if was_successful:
        cursor.execute("""
            UPDATE knowledge_base 
            SET success_count = success_count + 1 
            WHERE scenario = ?
        """, (scenario,))
    else:
        cursor.execute("""
            UPDATE knowledge_base 
            SET failure_count = failure_count + 1 
            WHERE scenario = ?
        """, (scenario,))
    conn.commit()
    conn.close()
