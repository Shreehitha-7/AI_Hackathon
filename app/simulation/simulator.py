import math
import random
from datetime import datetime, timedelta

class SmartBuildingSimulator:
    """
    Lightweight, explainable Smart Building Simulator.
    Simulates dynamic thermal, occupancy, lighting, CO2, weather, and energy metrics
    in response to outdoor weather and BMS control decisions.
    """
    def __init__(self):
        self.step_count = 0
        self.sim_time = datetime.now()
        
        # State variables
        self.indoor_temp = 24.2
        self.outdoor_temp = 31.5
        self.humidity = 52.0
        self.wind_speed = 12.0
        self.weather_condition = "Sunny"
        self.occupancy = 15
        self.predicted_occupancy = 18
        self.co2_ppm = 650.0
        
        # Controls
        self.cooling_setpoint = 24.0
        self.heating_setpoint = 20.0
        self.fan_speed = "MEDIUM" # LOW, MEDIUM, HIGH, OFF
        self.lighting_level = "MODERATE" # DIM, MODERATE, FULL, OFF
        
    def set_controls(self, cooling_setpoint: float, heating_setpoint: float, fan_speed: str, lighting_level: str):
        self.cooling_setpoint = max(18.0, min(30.0, cooling_setpoint))
        self.heating_setpoint = max(16.0, min(26.0, heating_setpoint))
        self.fan_speed = fan_speed.upper()
        self.lighting_level = lighting_level.upper()

    def step(self, mode: str = "AI") -> dict:
        """
        Executes one simulation step (advances 15 minutes of simulated time).
        """
        self.step_count += 1
        self.sim_time += timedelta(minutes=15)
        
        hour = self.sim_time.hour + (self.sim_time.minute / 60.0)
        time_of_day = self.sim_time.strftime("%H:%M")
        
        # 1. Outdoor Temperature & Weather simulation
        solar_factor = math.sin((hour - 9) * math.pi / 12)
        self.outdoor_temp = round(28.5 + (6.5 * solar_factor) + (random.uniform(-0.3, 0.3)), 2)
        
        if self.outdoor_temp > 34.0:
            self.weather_condition = "Heatwave"
        elif random.random() < 0.2:
            self.weather_condition = "Cloudy"
        elif random.random() < 0.05:
            self.weather_condition = "Rainy"
        else:
            self.weather_condition = "Sunny"
            
        self.wind_speed = round(8.0 + random.uniform(0.0, 10.0), 1)
        
        # 2. Current & Predicted Occupancy Simulation
        if 8.0 <= hour <= 17.5:
            target_occ = 25 + int(10 * math.sin((hour - 8) * math.pi / 9.5))
        elif 17.5 < hour <= 20.0:
            target_occ = 8
        else:
            target_occ = 2
            
        self.occupancy = max(0, target_occ + random.randint(-2, 2))
        
        # Predict 1-hour future occupancy
        next_hour = (hour + 1.0) % 24.0
        if 8.0 <= next_hour <= 17.5:
            pred_target = 25 + int(10 * math.sin((next_hour - 8) * math.pi / 9.5))
        elif 17.5 < next_hour <= 20.0:
            pred_target = 8
        else:
            pred_target = 2
        self.predicted_occupancy = max(0, pred_target + random.randint(-1, 2))
        
        # 3. Lighting Energy calculation based on level & occupancy
        light_watts = {
            "OFF": 0.2,
            "DIM": 1.5,
            "MODERATE": 3.0,
            "FULL": 5.0
        }.get(self.lighting_level, 3.0)
        lighting_energy_kwh = round((light_watts * (1.0 + (self.occupancy * 0.02))) + random.uniform(0.05, 0.15), 2)
        
        # 4. Indoor Thermal Dynamics
        heat_gain = (self.outdoor_temp - self.indoor_temp) * 0.15 + (self.occupancy * 0.08)
        
        if mode == "Manual":
            effective_setpoint = 22.0
            fan_mult = 1.2
        else:
            effective_setpoint = self.cooling_setpoint
            fan_mult = {"OFF": 0.0, "LOW": 0.7, "MEDIUM": 1.0, "HIGH": 1.3}.get(self.fan_speed, 1.0)
            
        temp_delta = self.indoor_temp - effective_setpoint
        if temp_delta > 0:
            cooling_effect = (temp_delta * 0.35) * fan_mult
        else:
            cooling_effect = 0.0
            
        self.indoor_temp = round(self.indoor_temp + heat_gain - cooling_effect + random.uniform(-0.1, 0.1), 2)
        
        # 5. HVAC Energy Consumption
        base_hvac = 3.0
        hvac_load = max(0.5, (self.outdoor_temp - effective_setpoint) * 0.85 + (self.occupancy * 0.12)) * fan_mult
        hvac_energy_kwh = round(base_hvac + hvac_load + random.uniform(-0.2, 0.2), 2)
        
        # 6. Humidity & CO2 Dynamics
        self.humidity = round(max(35.0, min(70.0, 50.0 + (self.outdoor_temp - 25.0) * 0.6 + random.uniform(-1.0, 1.0))), 1)
        self.co2_ppm = round(max(400.0, 450.0 + (self.occupancy * 22.0) - (fan_mult * 50.0) + random.uniform(-10, 10)), 1)
        
        # 7. Total Energy
        total_energy_kwh = round(hvac_energy_kwh + lighting_energy_kwh, 2)
        
        return {
            "timestamp": self.sim_time.strftime("%Y-%m-%d %H:%M:%S"),
            "time_of_day": time_of_day,
            "indoor_temp": self.indoor_temp,
            "outdoor_temp": self.outdoor_temp,
            "humidity": self.humidity,
            "wind_speed": self.wind_speed,
            "weather_condition": self.weather_condition,
            "occupancy": self.occupancy,
            "predicted_occupancy": self.predicted_occupancy,
            "hvac_energy_kwh": hvac_energy_kwh,
            "lighting_energy_kwh": lighting_energy_kwh,
            "total_energy_kwh": total_energy_kwh,
            "electricity_usage_kwh": total_energy_kwh,
            "co2_ppm": self.co2_ppm,
            "mode": mode
        }
