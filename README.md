# Group 4 — Smart Production Line Monitoring

IoT monitoring system for a smart production line built with MQTT over TLS, Python/Flask dashboard, MySQL deduplication, Matplotlib visualizations, Docker, and Jenkins CI/CD.

## Team Members & Roles (Group 4)
- **Feyzullaeva Evelina** — Project Lead, MQTT/Flask Integration
- **Mirfotixova Ominabonu** — RAG & TLS Broker Documentation
- **Xolmirzaeva Hilola** — Database Schema (MySQL) & Deduplication
- **Sharipova Maftuna** — Automated Testing (Pytest)
- **Muradova Zarina** — CI/CD Pipeline (Jenkins/Docker) & Documentation

## Architecture & Tech Stack
- **Telemetry Ingestion:** MQTT over TLS (`group04/#`, port `8883`)
- **Backend & Web Dashboard:** Python 3, Flask, Matplotlib
- **Database:** MySQL 8.4 (`sql/init.sql`, unique key `(topic, run_id, sequence_number)`)
- **Testing:** Pytest (`tests/`)
- **CI/CD & Containerization:** Docker (`Dockerfile`) & Jenkins (`Jenkinsfile`)
- **AI-Assisted Development:** Aider + local Ollama (`qwen2.5-coder:3b`)

## Repository Structure
- `app/` — Flask dashboard, MQTT client, database repository, and chart generation
- `sql/init.sql` — MySQL schema with deduplication constraint
- `tests/` — Unit and smoke tests (Pytest)
- `fixtures/group04_sample.json` — Local sample telemetry payload stub
- `docs/` — TLS/RAG notes (`docs/rag/`) and staged Aider plan
- `Jenkinsfile` — CI/CD pipeline (Checkout -> Syntax Check -> Pytest -> Docker Build -> Deploy & Health Check)
- `.env.example` — Environment variables template (no secrets committed)

## Configuration & Security
- Real broker credentials, database passwords, and the official Data Dictionary are **not** stored in this repository.
- Copy `.env.example` to `.env` locally (or configure Jenkins Credentials / secrets in CI) before connecting to an external broker.
- `fixtures/group04_sample.json` is provided as a local stub for development and automated testing.

## Quick Start

### 1. Run Automated Tests
    pytest -v

### 2. Build and Run with Docker
    docker build -t group04-iot-app:ci .
    docker run -d --name group04-iot-ci -p 5000:5000 group04-iot-app:ci

### 3. Verify Health Check & Dashboard
    curl -fsS [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health)

Open `[http://127.0.0.1:5000](http://127.0.0.1:5000)` in your browser to view the dashboard and Matplotlib charts.

## CI/CD Pipeline (Jenkins)
The `Jenkinsfile` executes five stages automatically:
1. **Checkout** — Pulls the latest repository state
2. **Syntax Check** — `python3 -m py_compile agent.py app/*.py tests/*.py`
3. **Pytest** — Runs `pytest -v`
4. **Docker Build** — Builds image `group04-iot-app:ci`
5. **Deploy & Health Check** — Restarts container on port `5000` and verifies `/health`
