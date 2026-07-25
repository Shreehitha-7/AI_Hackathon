import os
import uvicorn
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.wsgi import WSGIMiddleware

from config import settings
from app.simulation.controller import controller
from app.database.repository import Repository
from app.models.schemas import ControlCommand, ModeToggleRequest, SimulationStatus
from app.reports.generator import ReportGenerator
from app.dashboard.dash_app import create_dash_app
from app.utils.logger import logger

app = FastAPI(
    title=settings.APP_NAME,
    description="Autonomous Physical AI Building Energy Optimization Closed-Loop System",
    version="1.0.0"
)

# Initialize Dash application and mount via Starlette WSGIMiddleware at /dashboard
dash_app = create_dash_app()
app.mount("/dashboard", WSGIMiddleware(dash_app.server))

repo = Repository()
report_gen = ReportGenerator()

@app.on_event("startup")
def startup_event():
    logger.info("Starting Honeywell EcoLoop Building Agents backend...")
    controller.start()

@app.on_event("shutdown")
def shutdown_event():
    logger.info("Stopping Honeywell EcoLoop Building Agents backend...")
    controller.stop()

@app.get("/", response_class=HTMLResponse)
def root_redirect():
    return """
    <html>
        <head>
            <title>EcoLoop AI Energy Optimizer</title>
            <style>
                body { font-family: sans-serif; background: #121212; color: #eee; padding: 40px; text-align: center; }
                a { color: #f39c12; text-decoration: none; font-weight: bold; }
                .card { background: #1e1e1e; border: 1px solid #333; padding: 20px; border-radius: 8px; max-width: 600px; margin: 20px auto; }
                .btn { display: inline-block; padding: 12px 24px; background: #f39c12; color: #121212; border-radius: 4px; font-weight: bold; margin: 10px; font-size: 16px; }
            </style>
        </head>
        <body>
            <div class="card">
                <h1>⚡ EcoLoop AI Energy Optimizer</h1>
                <p>Autonomous Physical AI Proof-of-Concept for Smart Building Optimization</p>
                <a href="/dashboard/" class="btn">🖥️ Open BMS Dashboard</a><br/>
                <a href="/docs" class="btn" style="background:#00bc8c; color:#121212;">📄 API Documentation</a>
                <a href="/report" class="btn" style="background:#375a7f; color:#fff;">📊 View Energy Savings Report</a>
            </div>
        </body>
    </html>
    """

@app.post("/start", response_model=dict)
def start_simulation():
    controller.start()
    return {"status": "success", "message": "Simulation control loop started."}

@app.post("/stop", response_model=dict)
def stop_simulation():
    controller.stop()
    return {"status": "success", "message": "Simulation control loop stopped."}

@app.post("/mode", response_model=dict)
def toggle_mode(req: ModeToggleRequest):
    controller.set_mode(req.mode)
    return {"status": "success", "mode": controller.mode}

@app.get("/status", response_model=SimulationStatus)
def get_status():
    st = controller.get_status()
    return SimulationStatus(
        is_running=st["is_running"],
        step_count=st["step_count"],
        current_mode=st["current_mode"],
        last_updated=st["last_updated"],
        cooling_setpoint=st["cooling_setpoint"],
        fan_speed=st["fan_speed"],
        lighting_level=st["lighting_level"]
    )

@app.get("/sensors", response_model=dict)
def get_sensors():
    latest = repo.get_latest_sensor_data()
    if not latest:
        controller.step_once()
        latest = repo.get_latest_sensor_data()
    return latest or {}

@app.post("/control", response_model=dict)
def manual_control(cmd: ControlCommand):
    controller.current_cooling_setpoint = cmd.cooling_setpoint
    controller.current_heating_setpoint = cmd.heating_setpoint
    controller.current_fan_speed = cmd.fan_speed
    controller.current_lighting_level = cmd.lighting_level
    return {
        "status": "success",
        "cooling_setpoint": cmd.cooling_setpoint,
        "heating_setpoint": cmd.heating_setpoint,
        "fan_speed": cmd.fan_speed,
        "lighting_level": cmd.lighting_level
    }

@app.get("/report", response_class=Response)
def get_report():
    md_content = report_gen.generate_markdown_report()
    return Response(content=md_content, media_type="text/markdown")

@app.get("/metrics", response_model=dict)
def get_metrics():
    comp = repo.get_comparison_metrics()
    return comp.model_dump()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False
    )
