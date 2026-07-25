# ⚡ EcoLoop AI Energy Optimizer

A modular, extensible, hackathon-ready Proof of Concept demonstrating autonomous AI-driven building energy optimization.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green)
![LangGraph](https://img.shields.io/badge/LangGraph-0.0.26-orange)
![Dash](https://img.shields.io/badge/Plotly_Dash-2.16-darkblue)
![SQLite](https://img.shields.io/badge/SQLite-3-lightgrey)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)

---

## 🌟 Project Overview

**EcoLoop AI Energy Optimizer** is an AI-powered Building Energy Management System (BEMS) that demonstrates autonomous, closed-loop optimisation of HVAC and lighting for commercial buildings.

```
Smart Building Simulator / EnergyPlus
                │
                ▼
         Sensor Collector
                │
                ▼
         FastAPI Backend
                │
                ▼
      LangGraph AI Agent
                │
       ┌────────┴────────┐
       ▼                 ▼
  Ollama (Llama 3)    MCP Tools
                │
                ▼
      Control Decisions
                │
                ▼
 HVAC & Lighting Controller
                │
                ▼
 Updated Building State
                │
                ▼
      Plotly Dash Dashboard
```

The system continuously monitors indoor and outdoor environmental conditions, occupancy, and energy usage. Using a LangGraph-based AI agent powered by Ollama (Llama 3) and MCP tools, it autonomously generates HVAC and lighting control decisions that optimise energy efficiency while maintaining occupant comfort. All sensor readings, AI decisions, and performance metrics are stored in SQLite and visualised through an interactive Plotly Dash dashboard, providing real-time monitoring and baseline-versus-AI performance comparison.

---
## ✨ Key Features

- 🤖 Autonomous LangGraph-powered AI Building Management Agent
- 🧠 Open-source Llama 3 reasoning via Ollama with intelligent fallback
- 🔄 Closed-loop HVAC and Lighting Optimization
- 🌦️ Weather-aware and Occupancy-aware Decision Making
- 📊 Interactive Plotly Dash Building Management Dashboard
- 📉 Baseline vs AI Performance Comparison
- 💾 SQLite-based Data Logging and Analytics
- 🔌 EnergyPlus-compatible Architecture with Smart Simulator Fallback


## 📁 Repository Structure (Simplified)

```
AI_Hackathon/
├── README.md
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── config.py
├── main.py
├── run_demo.py
├── app/
│   ├── agent/
│   │   ├── prompts.py
│   │   └── graph.py
│   ├── dashboard/
│   ├── database/
│   ├── energyplus/
│   ├── mcp/
│   ├── models/
│   ├── reports/
│   ├── simulation/
│   └── utils/
├── docs/
│   └── architecture.md
└── tests/
    └── test_all.py
---

## 🛠️ Tech Stack

- **Language**: Python 3.12
- **API Framework**: FastAPI & Uvicorn
- **AI Agent Framework**: LangGraph & LangChain
- **LLM Engine**: Ollama (Llama3) with deterministic BMS fallback
- **Tools Interface**: MCP Server (Model Context Protocol)
- **Simulation**: PyEnergyPlus & Smart Building Simulator fallback
- **Database**: SQLite3
- **BMS Dashboard**: Plotly Dash & Plotly Graphs (Bootstrap Dark Theme)
- **Testing**: PyTest & HTTPX
- **Deployment**: Docker & Docker Compose

---

## 🚀 Quick Start Guide

### 1. Prerequisites & Installation

Ensure Python 3.12 is installed. Clone the repository and setup virtual environment:

```bash
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

### 3. Running Ollama (Optional)

If running Ollama locally for Llama3 inference:

```bash
ollama run llama3
```
*Note: If Ollama is offline or not installed, the system automatically uses an internal deterministic BMS reasoning fallback engine without crashing.*

### 4. Running the Application

Launch the unified FastAPI and Plotly Dash server:

```bash
python main.py
```

Access the interfaces:
- 🖥️ **BMS Control Panel Dashboard**: `http://localhost:8000/dashboard/`
- 📄 **FastAPI Swagger API Docs**: `http://localhost:8000/docs`
- 📊 **Automated Energy Report**: `http://localhost:8000/report`

---

## 🕹️ Manual Mode vs. AI Mode Demonstration

The system supports two operating modes for direct hackathon comparison:

1. **Manual Mode (Baseline)**: Simulates standard building schedule with unoptimized fixed cooling setpoint (22.0°C), full fan speed, and 100% lighting draw.
2. **AI Mode (Autonomous)**: Activates closed-loop optimization where the LangGraph agent inspects ambient sensor readings, predicts upcoming occupancy/weather, and dynamically adjusts setpoints.

### Switch Modes via REST API:

```bash
# Switch to Manual Baseline Mode
curl -X POST "http://localhost:8000/mode" -H "Content-Type: application/json" -d "{\"mode\": \"Manual\"}"

# Switch to Autonomous AI Mode
curl -X POST "http://localhost:8000/mode" -H "Content-Type: application/json" -d "{\"mode\": \"AI\"}"
```

Or click the **Operating Mode Toggle** directly on the Dash dashboard header!

---

## 📊 Sample AI Output Schema

Every AI decision produces structured JSON:

```json
{
    "decision": "Pre-Cooling Zone for Occupancy Surge",
    "previous_setpoint": 24.0,
    "new_setpoint": 23.0,
    "fan_speed": "HIGH",
    "lighting_level": "FULL",
    "reason": "Occupancy predicted to surge from 15 to 32 people in 1 hour. Pre-cooling zone to 23.0°C.",
    "confidence": 96,
    "expected_energy_saving": "12%",
    "comfort_status": "Pre-Cooling Active"
}
```

---

## 🧪 Running Unit Tests

Run the complete test suite:

```bash
pytest -v tests/test_all.py
```

---

## 🐳 Docker Deployment

Build and run using Docker Compose:

```bash
docker-compose up --build
```
