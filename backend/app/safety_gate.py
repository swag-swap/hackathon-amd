from datetime import datetime, timedelta
from app.database import get_db_connection

# Global safety thresholds
SAFETY_CONFIG = {
    "cooldown_minutes": 5,
    "max_retries": 3
}

def update_safety_config(cooldown_minutes: int, max_retries: int):
    global SAFETY_CONFIG
    SAFETY_CONFIG["cooldown_minutes"] = cooldown_minutes
    SAFETY_CONFIG["max_retries"] = max_retries

class SafetyGate:
    def check_safety(self, scenario: str) -> tuple[bool, str]:
        """
        Queries database records to verify safety thresholds.
        Returns:
            - approved: bool
            - reason: str
        """
        cooldown = SAFETY_CONFIG.get("cooldown_minutes", 5)
        max_retries = SAFETY_CONFIG.get("max_retries", 3)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Check Max Retries inside rolling 30-minute window
        thirty_mins_ago = (datetime.now() - timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            SELECT COUNT(*) FROM incidents 
            WHERE scenario = ? AND created_at >= ? AND status = 'RESOLVED'
        """, (scenario, thirty_mins_ago))
        
        recent_count = cursor.fetchone()[0]
        if recent_count >= max_retries:
            conn.close()
            return False, f"Safety Gate Blocked: Max retry limit ({max_retries}) reached for '{scenario}' inside a rolling 30-minute window."

        # 2. Check Cooldown period since the last successful resolution
        cooldown_limit = (datetime.now() - timedelta(minutes=cooldown)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            SELECT created_at FROM incidents 
            WHERE scenario = ? AND created_at >= ? AND status = 'RESOLVED'
            ORDER BY created_at DESC LIMIT 1
        """, (scenario, cooldown_limit))
        
        last_incident = cursor.fetchone()
        if last_incident:
            conn.close()
            return False, f"Safety Gate Cooldown: Active cooldown ({cooldown} mins) for '{scenario}'. Last resolution was at {last_incident[0]}."

        conn.close()
        return True, "Safety gate verified. Recovery action approved."
