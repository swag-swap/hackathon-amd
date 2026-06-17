# HealOps AI — Agentic Self-Healing Infrastructure Platform

HealOps AI is an enterprise-grade multi-agent AIOps platform that monitors infrastructure metrics and logs, identifies complex failure conditions, executes automated or operator-approved healing workflows, and logs details in an incident knowledge base to reduce MTTR to seconds.

## 🚀 Key Platform Features

- **Multi-Agent Orchestration**: Specialised agents for Detection, Correlation, Root Cause Analysis (RCA), Decision-making, Actions execution, Validation, and Learning.
- **Dynamic Simulation Engine**: Simulates live production telemetry (CPU load, memory allocation, network delay, error rates) and structured application log streams.
- **Human-in-the-Loop Workflow**: Automatically pauses and requests authorization from manual operators when remediation action confidence is between 60% and 85%.
- **Local SQLite Knowledge Base**: Learns from every resolved or escalated incident, automatically updating confidence coefficients over time.
- **Real-Time Visual Dashboard**: Premium styled dark-mode dashboard with interactive charts, timeline monitors, and live console logs.

---

## 🛠️ Tech Stack

- **Backend**: Python 3.10+, FastAPI, SQLite database.
- **Frontend**: Streamlit, Pandas.
- **Deployment**: Docker, Docker Compose.

---

## 🐳 Running with Docker (Recommended)

To run the full stack immediately inside containerised environments:

1. Clone or copy this repository to your environment.
2. Build and start the containers using Docker Compose:
   ```bash
   docker-compose up --build
   ```
3. Open your browser and navigate to the Streamlit Dashboard:
   * **Dashboard UI**: [http://localhost:8501](http://localhost:8501)
   * **Backend API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 💻 Running Locally without Docker

If you prefer to run the components manually:

### 1. Start the Backend API
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Start the Frontend Dashboard (in a separate terminal)
```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

---

## 💡 Demo Flow & Verification Scenarios

Use the **Control Center** in the sidebar of the dashboard to trigger different failure scenarios:

### Scenario 1: Database Failure (`database_failure`)
- **What happens**: The simulator initiates database pool exhaustion. Connections rise rapidly, error rates spike, and response latency breaches the SLA threshold.
- **Agent Flow**:
  1. **Detection Agent** raises anomaly alerts based on latency and database pool logs.
  2. **Correlation Agent** groups connections anomalies.
  3. **RCA Agent** identifies the root cause: *DB connection pool exhausted by runaway analytics queries*.
  4. **Decision Agent** selects `Restart Database Service` with **94% confidence**.
  5. **Action Agent** triggers database restart.
  6. **Validation Agent** monitors metrics back to normal boundaries.
  7. **Learning Agent** writes resolution to the Knowledge Base.

### Scenario 2: Memory Leak (`memory_leak` - Human-in-the-Loop Test)
- **What happens**: Memory climbs steadily past 90% triggering Garbage Collector bottlenecks.
- **Agent Flow**:
  1. The agents trace memory limits.
  2. **Decision Agent** chooses `Clear Cache and Restart Service` but assigns **78% confidence** (medium range).
  3. The platform enters **ACTION PENDING** state. A warning display appears on the dashboard prompting the human user to **Approve** or **Reject** the remediation plan.
  4. Once clicked, the healing continues and metrics return to normal.

### Scenario 3: Network Timeout (`network_timeout` - Escalation Test)
- **What happens**: Connection to external payments gateway timeouts.
- **Agent Flow**:
  1. **Decision Agent** identifies that external API dependencies cannot be automatically resolved and gives a low confidence score of **55%**.
  2. The system enters **ESCALATED** state, logs the escalation in the DB, and raises a manual L3 reviewer ticket.
