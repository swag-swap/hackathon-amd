from app.database import update_kb_statistics

class LearningAgent:
    def learn(self, scenario: str, was_successful: bool) -> str:
        """
        Updates knowledge base stats and compiles a summary message.
        """
        update_kb_statistics(scenario, was_successful)
        outcome = "SUCCESSFUL" if was_successful else "UNSUCCESSFUL"
        return f"Incident signature for '{scenario}' compiled. Healing outcome recorded as {outcome} in Knowledge Base."
