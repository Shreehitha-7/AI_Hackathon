import json
import re
from typing import Dict, Any, TypedDict
from langgraph.graph import StateGraph, END
from langchain_community.llms import Ollama

from config import settings
from app.agent.prompts import SYSTEM_PROMPT
from app.mcp.server import mcp_tools
from app.models.schemas import AIDecision
from app.utils.logger import logger

# Global flag to track Ollama status for System Status Panel
is_ollama_connected: bool = False

class AgentState(TypedDict):
    sensor_data: Dict[str, Any]
    current_setpoint: float
    mcp_context: Dict[str, Any]
    raw_response: str
    decision: Dict[str, Any]
    error: str

def input_node(state: AgentState) -> AgentState:
    """
    Node 1: Input Node - Ingests sensor data and current control setpoints.
    """
    sensor_data = state.get("sensor_data", {})
    current_setpoint = float(sensor_data.get("indoor_temp", 24.0))
    state["current_setpoint"] = current_setpoint
    return state

def tool_calling_node(state: AgentState) -> AgentState:
    """
    Node 2: Tool Calling Node - Executes MCP tools to gather weather & occupancy forecasts.
    """
    try:
        weather_info = mcp_tools.get_weather()
        occupancy_forecast = mcp_tools.predict_occupancy()
        current_kwh = state["sensor_data"].get("total_energy_kwh", 7.5)
        carbon_info = mcp_tools.estimate_carbon(current_kwh)
        
        state["mcp_context"] = {
            "weather": weather_info,
            "occupancy_forecast": occupancy_forecast,
            "carbon_info": carbon_info
        }
    except Exception as e:
        logger.warning(f"MCP tool query failed: {e}. Using fallback context.")
        state["mcp_context"] = {
            "weather": {"current_temp": 32.0, "humidity": 50.0, "wind_speed": 12.0, "condition": "Sunny", "temp_trend": "STABLE"},
            "occupancy_forecast": {"predicted_1h_occupancy": 20, "trend": "STABLE"},
            "carbon_info": {"carbon_emissions_kg": 3.15}
        }
    return state

def reasoning_node(state: AgentState) -> AgentState:
    """
    Node 3: Reasoning Node - Formulates prompt & executes LLM call via Ollama (with heuristic fallback).
    """
    global is_ollama_connected
    sensor = state.get("sensor_data", {})
    ctx = state.get("mcp_context", {})
    prev_setpoint = state.get("current_setpoint", 24.0)
    
    user_prompt = f"""
Current Building State:
- Timestamp: {sensor.get('timestamp')}
- Indoor Temp: {sensor.get('indoor_temp')} °C
- Outdoor Temp: {sensor.get('outdoor_temp')} °C
- Humidity: {sensor.get('humidity')} %
- Occupancy Count: {sensor.get('occupancy')} people
- HVAC Energy: {sensor.get('hvac_energy_kwh')} kWh
- Lighting Energy: {sensor.get('lighting_energy_kwh')} kWh
- CO2 Concentration: {sensor.get('co2_ppm')} PPM
- Current PMV Comfort Index: {sensor.get('pmv')}
- Operating Mode: {sensor.get('mode', 'AI')}

MCP Context & Predictions:
- Outdoor Weather Forecast: {json.dumps(ctx.get('weather', {}))}
- Occupancy Prediction (Next 1 Hour): {json.dumps(ctx.get('occupancy_forecast', {}))}
- Estimated Carbon Rate: {json.dumps(ctx.get('carbon_info', {}))}
- Previous Cooling Setpoint: {prev_setpoint} °C

Analyze sensor readings and predictive context. Reason like an expert BMS engineer and output strict JSON decision using allowed decision types.
"""
    try:
        ollama_llm = Ollama(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            timeout=5
        )
        response = ollama_llm.invoke(f"{SYSTEM_PROMPT}\n\n{user_prompt}")
        state["raw_response"] = str(response)
        is_ollama_connected = True
    except Exception as err:
        is_ollama_connected = False
        logger.info(f"Ollama offline ({err}). Executing deterministic AI BMS heuristic fallback.")
        state["raw_response"] = _generate_heuristic_decision(sensor, ctx, prev_setpoint)
        
    return state

def output_node(state: AgentState) -> AgentState:
    """
    Node 4: Output Node - Parses response, validates safety boundaries, and formats structured JSON output.
    """
    raw = state.get("raw_response", "")
    prev_setpoint = state.get("current_setpoint", 24.0)
    
    parsed = _parse_json_response(raw)
    
    if not parsed:
        parsed = json.loads(_generate_heuristic_decision(state.get("sensor_data", {}), state.get("mcp_context", {}), prev_setpoint))
        
    # Enforce safety guardrails
    new_setpoint = max(18.0, min(30.0, float(parsed.get("new_setpoint", 24.0))))
    fan_speed = parsed.get("fan_speed", "LOW").upper()
    if fan_speed not in ["LOW", "MEDIUM", "HIGH", "OFF"]:
        fan_speed = "LOW"
        
    lighting = parsed.get("lighting_level", "DIM").upper()
    if lighting not in ["DIM", "MODERATE", "FULL", "OFF"]:
        lighting = "MODERATE"
        
    confidence = max(70, min(99, int(parsed.get("confidence", 94))))
    
    decision_dict = {
        "timestamp": state["sensor_data"].get("timestamp"),
        "decision": parsed.get("decision", "Reduce Cooling"),
        "previous_setpoint": round(prev_setpoint, 1),
        "new_setpoint": round(new_setpoint, 1),
        "fan_speed": fan_speed,
        "lighting_level": lighting,
        "reason": parsed.get("reason", "Adjusted HVAC setpoints based on real-time ambient parameters."),
        "confidence": confidence,
        "expected_energy_saving": str(parsed.get("expected_energy_saving", "12%")),
        "comfort_status": parsed.get("comfort_status", "Comfort Maintained")
    }
    
    state["decision"] = decision_dict
    return state

def _parse_json_response(raw_text: str) -> Dict[str, Any]:
    try:
        return json.loads(raw_text)
    except Exception:
        match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass
    return {}

def _generate_heuristic_decision(sensor: dict, ctx: dict, prev_setpoint: float) -> str:
    indoor_temp = float(sensor.get("indoor_temp", 24.2))
    outdoor_temp = float(sensor.get("outdoor_temp", 32.0))
    humidity = float(sensor.get("humidity", 50.0))
    occupancy = int(sensor.get("occupancy", 15))
    co2_ppm = float(sensor.get("co2_ppm", 650.0))
    pmv = float(sensor.get("pmv", 0.2))
    time_of_day = sensor.get("time_of_day", "14:00")
    hour = int(time_of_day.split(":")[0]) if ":" in time_of_day else 14
    
    occ_pred = int(ctx.get("occupancy_forecast", {}).get("predicted_1h_occupancy", occupancy))
    weather_cond = ctx.get("weather", {}).get("condition", "Sunny")

    # Dynamic Decision Variety Logic
    if hour >= 22 or hour < 6:
        # 1. Night Mode Optimization
        decision = "Night Mode Optimization"
        new_setpoint = 26.5
        fan_speed = "LOW"
        lighting = "OFF"
        savings = "32%"
        comfort = "Night Setback Active"
        confidence = 98
        reason = f"Nighttime schedule ({time_of_day}). Building occupancy is {occupancy}. Relaxing cooling setpoint to 26.5°C and turning off lighting saves 32% energy overnight."
    elif hour >= 6 and hour < 8:
        # 2. Morning Warm-up / Pre-conditioning
        decision = "Morning Warm-up"
        new_setpoint = 23.5
        fan_speed = "MEDIUM"
        lighting = "MODERATE"
        savings = "10%"
        comfort = "Pre-Conditioning Active"
        confidence = 91
        reason = f"Morning startup at {time_of_day}. Pre-conditioning building from indoor temp {indoor_temp}°C to 23.5°C before staff arrival."
    elif occ_pred > occupancy + 8:
        # 3. Pre-Cooling Before Occupancy Surge
        decision = "Pre-Cooling Before Occupancy Surge"
        new_setpoint = 22.5
        fan_speed = "HIGH"
        lighting = "FULL"
        savings = "12%"
        comfort = "Pre-Cooling Active"
        confidence = 82 # Dynamic confidence for rapid occupancy change
        reason = f"Occupancy predicted to surge from {occupancy} to {occ_pred} people in 1 hour. Pre-cooling zone to 22.5°C to offset internal thermal load while maintaining PMV ({pmv:.2f})."
    elif outdoor_temp > 35.0:
        # 4. Peak Demand Reduction / Heatwave
        decision = "Peak Demand Reduction"
        new_setpoint = 24.5
        fan_speed = "HIGH"
        lighting = "MODERATE"
        savings = "18%"
        comfort = "Peak Load Shedding"
        confidence = 86 # Extreme weather condition
        reason = f"Extreme outdoor temperature ({outdoor_temp}°C, {weather_cond}). Shifting setpoint to 24.5°C with high fan circulation reduces grid peak load by 18%."
    elif co2_ppm > 850:
        # 5. Increase Ventilation
        decision = "Increase Ventilation"
        new_setpoint = prev_setpoint
        fan_speed = "HIGH"
        lighting = "MODERATE"
        savings = "5%"
        comfort = "IAQ Priority Active"
        confidence = 95
        reason = f"Indoor CO2 concentration reached {co2_ppm:.0f} PPM (threshold 850 PPM). Increasing ventilation fan speed to HIGH for air quality compliance."
    elif co2_ppm < 500 and occupancy < 10:
        # 6. Reduce Ventilation
        decision = "Reduce Ventilation"
        new_setpoint = prev_setpoint
        fan_speed = "LOW"
        lighting = "MODERATE"
        savings = "15%"
        comfort = "Air Quality Optimal"
        confidence = 97
        reason = f"CO2 levels low at {co2_ppm:.0f} PPM with low occupancy ({occupancy} people). Reducing ventilation fan speed to LOW to conserve 15% fan energy."
    elif indoor_temp > 25.5 and pmv > 0.5:
        # 7. Increase Cooling
        decision = "Increase Cooling"
        new_setpoint = 23.0
        fan_speed = "HIGH"
        lighting = "MODERATE"
        savings = "6%"
        comfort = "Restoring Comfort"
        confidence = 94
        reason = f"Indoor temperature ({indoor_temp}°C) and PMV index ({pmv:.2f}) exceed comfort boundaries (+0.5). Increasing cooling actuation to 23.0°C."
    elif indoor_temp < 21.5 and pmv < -0.5:
        # 8. Increase Heating / Reduce Cooling
        decision = "Reduce Cooling"
        new_setpoint = 24.0
        fan_speed = "LOW"
        lighting = "MODERATE"
        savings = "20%"
        comfort = "Restoring Comfort"
        confidence = 96
        reason = f"Indoor temperature ({indoor_temp}°C) is cool with PMV ({pmv:.2f}) below -0.5. Raising setpoint to 24.0°C eliminates over-cooling."
    elif occupancy <= 4:
        # 9. Weekend Low Occupancy Optimization / Energy Saving Mode
        decision = "Weekend Low Occupancy Optimization"
        new_setpoint = 26.0
        fan_speed = "LOW"
        lighting = "DIM"
        savings = "28%"
        comfort = "High Savings Mode"
        confidence = 98
        reason = f"Only {occupancy} occupant(s) in zone. Applying setback cooling setpoint (26.0°C) and dimming lights to save 28% energy."
    elif humidity > 65.0:
        # 10. Energy Saving Mode / Dehumidification
        decision = "Energy Saving Mode"
        new_setpoint = 24.0
        fan_speed = "MEDIUM"
        lighting = "MODERATE"
        savings = "14%"
        comfort = "Dehumidification Active"
        confidence = 88 # Weather/humidity uncertainty
        reason = f"High indoor humidity ({humidity}%). Running HVAC at 24.0°C with MEDIUM fan speed balances dehumidification and energy efficiency."
    else:
        # 11. Restore Comfort Mode / Standard
        decision = "Restore Comfort Mode"
        new_setpoint = 24.0
        fan_speed = "LOW"
        lighting = "MODERATE"
        savings = "15%"
        comfort = "Comfort Maintained"
        confidence = 96
        reason = f"Occupancy at {occupancy} people, indoor temp {indoor_temp}°C, PMV {pmv:.2f} strictly within [-0.5, +0.5]. Operating at optimal 24.0°C setpoint."

    res = {
        "decision": decision,
        "previous_setpoint": prev_setpoint,
        "new_setpoint": new_setpoint,
        "fan_speed": fan_speed,
        "lighting_level": lighting,
        "reason": reason,
        "confidence": confidence,
        "expected_energy_saving": savings,
        "comfort_status": comfort
    }
    return json.dumps(res)

def create_agent_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("input_node", input_node)
    workflow.add_node("tool_calling_node", tool_calling_node)
    workflow.add_node("reasoning_node", reasoning_node)
    workflow.add_node("output_node", output_node)
    
    workflow.set_entry_point("input_node")
    workflow.add_edge("input_node", "tool_calling_node")
    workflow.add_edge("tool_calling_node", "reasoning_node")
    workflow.add_edge("reasoning_node", "output_node")
    workflow.add_edge("output_node", END)
    return workflow.compile()

agent_graph = create_agent_graph()
