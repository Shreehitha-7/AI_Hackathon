import math
from datetime import datetime
from app.models.schemas import SensorData

class SensorCollector:
    """
    Sensor Collector module that standardizes and formats building sensor inputs,
    computing derived metrics like PMV (Predicted Mean Vote) thermal comfort.
    """
    @staticmethod
    def calculate_pmv(indoor_temp: float, humidity: float, cooling_setpoint: float = 24.0) -> float:
        """
        Simplified PMV thermal comfort index calculator (-3.0 cold to +3.0 hot, ideal [-0.5, +0.5]).
        Uses ambient temperature deviation from 23.5C neutral comfort target and humidity factor.
        """
        temp_diff = indoor_temp - 23.5
        humidity_factor = (humidity - 50.0) * 0.01
        setpoint_factor = (24.0 - cooling_setpoint) * 0.1
        pmv = (temp_diff * 0.35) + humidity_factor + setpoint_factor
        return round(max(-3.0, min(3.0, pmv)), 2)

    @classmethod
    def collect(
        cls,
        raw_metrics: dict,
        mode: str = "AI",
        cooling_setpoint: float = 24.0
    ) -> SensorData:
        timestamp = raw_metrics.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        indoor_temp = round(float(raw_metrics.get("indoor_temp", 24.0)), 2)
        outdoor_temp = round(float(raw_metrics.get("outdoor_temp", 32.0)), 2)
        humidity = round(float(raw_metrics.get("humidity", 50.0)), 1)
        occupancy = int(raw_metrics.get("occupancy", 10))
        
        hvac_kwh = round(float(raw_metrics.get("hvac_energy_kwh", 5.0)), 2)
        lighting_kwh = round(float(raw_metrics.get("lighting_energy_kwh", 2.0)), 2)
        total_kwh = round(hvac_kwh + lighting_kwh, 2)
        electricity_kwh = round(float(raw_metrics.get("electricity_usage_kwh", total_kwh)), 2)
        
        co2_ppm = round(float(raw_metrics.get("co2_ppm", 600.0)), 1)
        pmv = cls.calculate_pmv(indoor_temp, humidity, cooling_setpoint)
        
        return SensorData(
            timestamp=timestamp,
            indoor_temp=indoor_temp,
            outdoor_temp=outdoor_temp,
            humidity=humidity,
            occupancy=occupancy,
            hvac_energy_kwh=hvac_kwh,
            lighting_energy_kwh=lighting_kwh,
            total_energy_kwh=total_kwh,
            electricity_usage_kwh=electricity_kwh,
            co2_ppm=co2_ppm,
            pmv=pmv,
            mode=mode
        )
