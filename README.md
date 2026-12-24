# Group 4 — Smart Production Line Monitoring

IoT monitoring system for a smart production line built with MQTT over TLS, Python/Flask dashboard, HTML/CSS/JavaScript frontend, MySQL deduplication, Matplotlib visualizations, Docker, and Jenkins CI/CD.

## Team Members & Roles (Group 4)

* Feyzullaeva Evelina — Project Lead, MQTT/Flask Integration
* Mirfotixova Ominabonu — RAG & TLS Broker Documentation
* Xolmirzaeva Hilola — Database Schema (MySQL) & Deduplication
* Sharipova Maftuna — Automated Testing (Pytest)
* Muradova Zarina — CI/CD Pipeline (Jenkins/Docker) & Documentation

## Architecture & Tech Stack

* Telemetry Ingestion: MQTT over TLS (`mqtt.digi2t.uz`, port `8883`, Anonymous auth, JSON, `1s` interval, topic prefix `group04/#`)
* Backend & Web Dashboard: Python 3, Flask, HTML/CSS/JavaScript (polling `/api/state` and `/api/charts`), Matplotlib
* Database: MySQL 8.4 (`sql/init.sql`, unique key `(topic, run_id, sequence_number)`)
* Testing: Pytest (`tests/`)
* Verification & Simulation: `scripts/sim_mqtt.py` (telemetry simulator supporting `RUN_ID`)
* CI/CD & Containerization: Docker (`Dockerfile`) & Jenkins (`Jenkinsfile`)
* AI-Assisted Development: Aider + local Ollama (`qwen2.5-coder:3b`)

## Repository Structure

* `app/` — Flask dashboard, MQTT client (JSON payload parsing for `sequence_number` and `event_timestamp`), database repository, and chart generation
* `scripts/` — Local telemetry simulator (`scripts/sim_mqtt.py`) for live demos and verification
* `sql/init.sql` — MySQL schema with deduplication constraint
* `tests/` — Unit and smoke tests (Pytest)
* `fixtures/group04_sample.json` — Local sample telemetry payload stub
* `docs/` — TLS/RAG notes (`docs/rag/`) and staged Aider plan
* `Jenkinsfile` — CI/CD pipeline (`Checkout -> Syntax Check -> Pytest -> Docker Build -> Deploy & Health Check`)
* `.env.example` — Environment variables template (no secrets committed)

## Configuration & Security

* Real broker credentials, database passwords, and the official Data Dictionary are not stored in this repository.
* Copy `.env.example` to `.env` locally (or configure Jenkins Credentials / secrets in CI) before connecting to an external broker.
* Fallback mode: `scripts/sim_mqtt.py` supports local HTTP-ingest simulation (`RUN_ID=zoom-demo-01 python3 scripts/sim_mqtt.py`) if external broker access is unavailable.
* `fixtures/group04_sample.json` is provided as a local stub for development and automated testing.

## Quick Start

### 1. Run Automated Tests
```bash
pytest -v
2. Build and Run with Docker
Local/manual demo run (matches 127.0.0.1 binding used in WSL 2 verification):

Bash
docker build --no-cache -t group04-iot:latest .
docker run -d --name group04-iot --env-file .env -p 127.0.0.1:5000:5000 group04-iot:latest
CI image naming used in Jenkinsfile:

Bash
docker build -t group04-iot-app:ci .
docker run -d --name group04-iot-ci -p 5000:5000 group04-iot-app:ci
3. Verify Health Check, Live Telemetry & Dashboard
Bash
curl -fsS [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health)
To verify live progression (status: live, growing sequence_number and samples) with scripts/sim_mqtt.py:

Bash
RUN_ID=zoom-demo-01 python3 scripts/sim_mqtt.py
In a second WSL 2 terminal:

Bash
curl -s "[http://127.0.0.1:5000/api/state?device=all&window=15m](http://127.0.0.1:5000/api/state?device=all&window=15m)" | python3 -c "import sys,json; [print(x['device_id'], x['status'], x['run_id'], x['sequence_number'], x['samples'], x['telemetry'].get('temperature')) for x in json.load(sys.stdin)['lines']]"
Open http://127.0.0.1:5000 in your browser to view the dashboard and Matplotlib charts.

CI/CD Pipeline (Jenkins)
The Jenkinsfile executes five stages automatically:

Checkout — Pulls the latest repository state

Syntax Check — python3 -m py_compile agent.py app/*.py tests/*.py

Pytest — Runs pytest -v

Docker Build — Builds image group04-iot-app:ci

Deploy & Health Check — Restarts container on port 5000 and verifies /health
