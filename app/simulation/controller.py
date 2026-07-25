import time
import threading
from datetime import datetime
from typing import Dict, Any, Optional

from config import settings
from app.simulation.simulator import SmartBuildingSimulator
from app.energyplus.wrapper import EnergyPlusWrapper
from app.utils.sensor_collector import SensorCollector
from app.database.repository import Repository
from app.database.connection import init_db
from app.agent.graph import agent_graph
from app.models.schemas import AIDecision
from app.utils.logger import logger

class SimulationController:
    """
    Closed-Loop Simulation Controller driver.
    Orchestrates: Simulation Step -> Read Sensors -> Trigger Agent (in AI Mode) ->
    Validate & Actuate -> Store SQLite -> Update State -> Repeat.
    """
    def __init__(self, db_path: str = None):
        init_db(db_path)
        self.repo = Repository(db_path)
        self.simulator = SmartBuildingSimulator()
        self.eplus_wrapper = EnergyPlusWrapper(
            energyplus_dir=settings.ENERGYPLUS_DIR,
            idf_path=settings.ENERGYPLUS_IDF_PATH
        )
        
        self.is_running = False
        self.step_count = 0
        self.mode = settings.DEFAULT_MODE # "Manual" or "AI"
        
        self.current_cooling_setpoint = 24.0
        self.current_heating_setpoint = 20.0
        self.current_fan_speed = "LOW"
        self.current_lighting_level = "DIM"
        
        self.last_updated = datetime.now().isoformat()
        self.thread: Optional[threading.Thread] = None

    def set_mode(self, mode: str):
        if mode in ["Manual", "AI"]:
            self.mode = mode
            logger.info(f"Operating mode toggled to: {self.mode}")
            self.repo.insert_log("INFO", f"Operating mode switched to {self.mode}")

    def start(self):
        if not self.is_running:
            self.is_running = True
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()
            logger.info("Simulation closed-loop controller started.")
            self.repo.insert_log("INFO", "Closed-loop control loop started.")

    def stop(self):
        if self.is_running:
            self.is_running = False
            logger.info("Simulation closed-loop controller stopped.")
            self.repo.insert_log("INFO", "Closed-loop control loop stopped.")

    def step_once(self) -> Dict[str, Any]:
        """
        Executes a single closed-loop control iteration.
        """
        self.step_count += 1
        
        # 1. Update controls in simulator/EnergyPlus
        if self.mode == "Manual":
            # Manual baseline: fixed unoptimized setpoint 22C, HIGH fan, FULL lighting
            self.simulator.set_controls(22.0, 20.0, "HIGH", "FULL")
        else:
            self.simulator.set_controls(
                self.current_cooling_setpoint,
                self.current_heating_setpoint,
                self.current_fan_speed,
                self.current_lighting_level
            )
            
        # 2. Step Physics / Simulator
        if self.eplus_wrapper.is_available():
            raw_metrics = self.eplus_wrapper.run_step(self.current_cooling_setpoint, self.current_heating_setpoint)
        else:
            raw_metrics = self.simulator.step(mode=self.mode)
            
        # 3. Sensor Collector
        sensor_data = SensorCollector.collect(
            raw_metrics,
            mode=self.mode,
            cooling_setpoint=self.current_cooling_setpoint
        )
        
        # Save sensor data to SQLite
        self.repo.insert_sensor_data(sensor_data)
        
        # 4. If AI Mode, execute LangGraph Agent
        if self.mode == "AI":
            t0 = time.time()
            agent_input = {
                "sensor_data": sensor_data.model_dump(),
                "current_setpoint": self.current_cooling_setpoint
            }
            
            agent_output = agent_graph.invoke(agent_input)
            exec_time_ms = round((time.time() - t0) * 1000, 2)
            
            decision_dict = agent_output.get("decision", {})
            if decision_dict:
                # Update local setpoints
                self.current_cooling_setpoint = float(decision_dict.get("new_setpoint", 24.0))
                self.current_fan_speed = str(decision_dict.get("fan_speed", "LOW"))
                self.current_lighting_level = str(decision_dict.get("lighting_level", "DIM"))
                
                ai_decision_obj = AIDecision(**decision_dict)
                self.repo.insert_ai_decision(ai_decision_obj, execution_time_ms=exec_time_ms)
                
        self.last_updated = datetime.now().isoformat()
        return {
            "step": self.step_count,
            "mode": self.mode,
            "sensor": sensor_data.model_dump(),
            "cooling_setpoint": self.current_cooling_setpoint
        }

    def _run_loop(self):
        while self.is_running:
            try:
                self.step_once()
            except Exception as e:
                logger.error(f"Error in control loop step: {e}")
                self.repo.insert_log("ERROR", f"Control loop error: {str(e)}")
            time.sleep(settings.SIMULATION_STEP_INTERVAL)

    def get_status(self) -> Dict[str, Any]:
        return {
            "is_running": self.is_running,
            "step_count": self.step_count,
            "current_mode": self.mode,
            "last_updated": self.last_updated,
            "cooling_setpoint": self.current_cooling_setpoint,
            "fan_speed": self.current_fan_speed,
            "lighting_level": self.current_lighting_level
        }

controller = SimulationController()
