import os
import sys
from app.utils.logger import logger

class EnergyPlusWrapper:
    """
    Wrapper for EnergyPlus C-API / PyEnergyPlus python runtime.
    Automatically detects if PyEnergyPlus is installed & valid IDF path exists.
    """
    def __init__(self, energyplus_dir: str = None, idf_path: str = None):
        self.energyplus_dir = energyplus_dir or "C:/EnergyPlusV23-2-0"
        self.idf_path = idf_path or ""
        self.available = self._check_availability()
        self.api = None
        self.state = None

    def _check_availability(self) -> bool:
        if os.path.exists(self.energyplus_dir) and os.path.exists(self.idf_path) and self.idf_path.endswith('.idf'):
            try:
                if self.energyplus_dir not in sys.path:
                    sys.path.insert(0, self.energyplus_dir)
                from pyenergyplus.api import EnergyPlusAPI
                logger.info(f"PyEnergyPlus detected at {self.energyplus_dir}")
                return True
            except ImportError:
                logger.info("PyEnergyPlus bindings not importable. Will use Smart Building Simulator fallback.")
                return False
        logger.info("EnergyPlus binaries/IDF not specified or missing. Using Smart Building Simulator fallback.")
        return False

    def is_available(self) -> bool:
        return self.available

    def run_step(self, cooling_setpoint: float, heating_setpoint: float) -> dict:
        """
        Executes one step in EnergyPlus if available.
        """
        if not self.available:
            raise RuntimeError("EnergyPlus is not available. Use SmartBuildingSimulator instead.")
        # Placeholder for EnergyPlus callback execution
        return {}
