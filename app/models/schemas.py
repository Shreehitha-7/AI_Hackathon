from pydantic import BaseModel, Field
from typing import Optional, Literal

class SensorData(BaseModel):
    timestamp: str
    indoor_temp: float = Field(..., description="Indoor temperature in Celsius")
    outdoor_temp: float = Field(..., description="Outdoor temperature in Celsius")
    humidity: float = Field(..., description="Relative humidity percentage")
    occupancy: int = Field(..., description="Current zone occupancy count")
    hvac_energy_kwh: float = Field(..., description="HVAC energy consumption in kWh")
    lighting_energy_kwh: float = Field(..., description="Lighting energy consumption in kWh")
    total_energy_kwh: float = Field(..., description="Total building energy in kWh")
    electricity_usage_kwh: float = Field(..., description="Electricity power draw in kWh")
    co2_ppm: float = Field(..., description="CO2 concentration in PPM")
    pmv: float = Field(..., description="Predicted Mean Vote thermal comfort index (-3 to +3)")
    mode: str = Field(default="AI", description="Operating mode: Manual or AI")

class AIDecision(BaseModel):
    timestamp: Optional[str] = None
    decision: str = Field(..., description="Core optimization action summary")
    previous_setpoint: float = Field(..., description="Previous cooling setpoint in Celsius")
    new_setpoint: float = Field(..., description="New target cooling setpoint in Celsius")
    fan_speed: Literal["LOW", "MEDIUM", "HIGH", "OFF"] = "LOW"
    lighting_level: Literal["DIM", "MODERATE", "FULL", "OFF"] = "MODERATE"
    reason: str = Field(..., description="BMS reasoning explanation")
    confidence: int = Field(..., description="Confidence score 0-100%")
    expected_energy_saving: str = Field(..., description="Expected energy saving percentage string e.g. '8%'")
    comfort_status: str = Field(..., description="Thermal comfort compliance status")

class ControlCommand(BaseModel):
    cooling_setpoint: float = Field(default=24.0, ge=18.0, le=30.0)
    heating_setpoint: float = Field(default=20.0, ge=16.0, le=26.0)
    fan_speed: Literal["LOW", "MEDIUM", "HIGH", "OFF"] = "LOW"
    lighting_level: Literal["DIM", "MODERATE", "FULL", "OFF"] = "MODERATE"

class ModeToggleRequest(BaseModel):
    mode: Literal["Manual", "AI"]

class SimulationStatus(BaseModel):
    is_running: bool
    step_count: int
    current_mode: str
    last_updated: str
    cooling_setpoint: float
    fan_speed: str
    lighting_level: str

class ComparisonMetrics(BaseModel):
    baseline_energy_kwh: float
    ai_energy_kwh: float
    baseline_hvac_kwh: float
    ai_hvac_kwh: float
    baseline_lighting_kwh: float
    ai_lighting_kwh: float
    carbon_baseline_kg: float
    carbon_ai_kg: float
    carbon_saved_kg: float
    cost_saved_usd: float
    energy_savings_pct: float
    comfort_score_pct: float
