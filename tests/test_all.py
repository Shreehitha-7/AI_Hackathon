import os
import pytest
from fastapi.testclient import TestClient

from app.simulation.simulator import SmartBuildingSimulator
from app.utils.sensor_collector import SensorCollector
from app.database.connection import init_db
from app.database.repository import Repository
from app.mcp.server import MCPServerTools
from app.agent.graph import agent_graph
from app.reports.generator import ReportGenerator
from main import app

TEST_DB_PATH = "test_ecoloop.db"

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    init_db(TEST_DB_PATH)
    yield
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)

def test_smart_building_simulator():
    sim = SmartBuildingSimulator()
    metrics = sim.step(mode="AI")
    assert "indoor_temp" in metrics
    assert "outdoor_temp" in metrics
    assert "total_energy_kwh" in metrics
    assert "weather_condition" in metrics
    assert "wind_speed" in metrics
    assert "time_of_day" in metrics
    assert "predicted_occupancy" in metrics
    assert metrics["total_energy_kwh"] > 0

def test_sensor_collector():
    raw = {
        "indoor_temp": 24.5,
        "outdoor_temp": 32.0,
        "humidity": 55.0,
        "occupancy": 12,
        "hvac_energy_kwh": 6.0,
        "lighting_energy_kwh": 2.5
    }
    data = SensorCollector.collect(raw, mode="AI")
    assert data.indoor_temp == 24.5
    assert data.pmv is not None
    assert data.total_energy_kwh == 8.5

def test_repository_operations():
    repo = Repository(TEST_DB_PATH)
    raw = {
        "indoor_temp": 24.0, "outdoor_temp": 30.0, "humidity": 50.0,
        "occupancy": 10, "hvac_energy_kwh": 5.0, "lighting_energy_kwh": 2.0
    }
    sensor_obj = SensorCollector.collect(raw)
    row_id = repo.insert_sensor_data(sensor_obj)
    assert row_id > 0
    
    latest = repo.get_latest_sensor_data()
    assert latest is not None
    assert latest["indoor_temp"] == 24.0

    summary = repo.get_simulation_summary()
    assert "total_saved_kwh" in summary
    assert "avg_confidence" in summary

def test_mcp_tools():
    mcp = MCPServerTools(Repository(TEST_DB_PATH))
    setpoints = mcp.update_setpoints(24.0, 20.0, "LOW", "DIM")
    assert setpoints["cooling_setpoint"] == 24.0
    
    savings = mcp.calculate_savings(12.5, 9.8)
    assert "savings_percentage" in savings
    
    weather = mcp.get_weather()
    assert "current_temp" in weather
    
    occ = mcp.predict_occupancy()
    assert "predicted_1h_occupancy" in occ
    
    carbon = mcp.estimate_carbon(10.0)
    assert carbon["carbon_emissions_kg"] == 4.2

def test_agent_graph_execution():
    raw_sensor = {
        "timestamp": "2026-07-25 14:00:00",
        "indoor_temp": 25.5,
        "outdoor_temp": 34.0,
        "humidity": 60.0,
        "occupancy": 25,
        "hvac_energy_kwh": 8.0,
        "lighting_energy_kwh": 3.0,
        "total_energy_kwh": 11.0,
        "co2_ppm": 750,
        "pmv": 0.45,
        "mode": "AI"
    }
    input_state = {
        "sensor_data": raw_sensor,
        "current_setpoint": 24.0
    }
    result_state = agent_graph.invoke(input_state)
    assert "decision" in result_state
    decision = result_state["decision"]
    assert "new_setpoint" in decision
    assert "confidence" in decision
    assert decision["confidence"] >= 70

def test_report_generator():
    gen = ReportGenerator(TEST_DB_PATH)
    md = gen.generate_markdown_report()
    assert "EcoLoop AI Energy Optimizer" in md
    assert "Quantitative Performance" in md

def test_fastapi_endpoints():
    client = TestClient(app)
    resp = client.get("/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_mode" in data
    
    resp_sensors = client.get("/sensors")
    assert resp_sensors.status_code == 200
    
    resp_report = client.get("/report")
    assert resp_report.status_code == 200
    assert "EcoLoop AI Energy Optimizer" in resp_report.text
