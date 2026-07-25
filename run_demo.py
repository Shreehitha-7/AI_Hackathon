import json
import time
from app.simulation.controller import controller
from app.database.repository import Repository
from app.reports.generator import ReportGenerator

def run_demo():
    print("================================================================")
    print("HONEYWELL ECO-LOOP BUILDING AGENTS - LIVE DEMO RUN")
    print("================================================ architecture:\n")

    repo = Repository()

    # 1. Test Manual Baseline Mode
    print("[+] Step 1: Running Simulation in MANUAL BASELINE MODE...")
    controller.set_mode("Manual")
    for i in range(3):
        res = controller.step_once()
        print(f"   [Manual Step {i+1}] Indoor Temp: {res['sensor']['indoor_temp']} C | Outdoor Temp: {res['sensor']['outdoor_temp']} C | Occupancy: {res['sensor']['occupancy']} | HVAC: {res['sensor']['hvac_energy_kwh']} kWh | Total: {res['sensor']['total_energy_kwh']} kWh")
        time.sleep(0.2)

    print("\n----------------------------------------------------------------")

    # 2. Test Autonomous AI Optimization Mode
    print("[+] Step 2: Switching to AUTONOMOUS AI OPTIMIZATION MODE...")
    controller.set_mode("AI")
    for i in range(3):
        res = controller.step_once()
        print(f"   [AI Step {i+1}] Indoor Temp: {res['sensor']['indoor_temp']} C | Outdoor Temp: {res['sensor']['outdoor_temp']} C | Occupancy: {res['sensor']['occupancy']} | HVAC: {res['sensor']['hvac_energy_kwh']} kWh | Setpoint: {res['cooling_setpoint']} C")
        time.sleep(0.2)

    print("\n----------------------------------------------------------------")

    # 3. Fetch Latest AI Decision Panel Output
    print("[+] Step 3: Fetching Latest AI Decision Panel Data...")
    decision = repo.get_latest_ai_decision()
    if decision:
        print("   AI Decision Output JSON:")
        print(json.dumps({
            "decision": decision.get("decision"),
            "previous_setpoint": decision.get("previous_setpoint"),
            "new_setpoint": decision.get("new_setpoint"),
            "fan_speed": decision.get("fan_speed"),
            "lighting_level": decision.get("lighting_level"),
            "reason": decision.get("reason"),
            "confidence": decision.get("confidence"),
            "expected_energy_saving": decision.get("expected_energy_saving"),
            "comfort_status": decision.get("comfort_status")
        }, indent=4))
    else:
        print("   No decision recorded yet.")

    print("\n----------------------------------------------------------------")

    # 4. Fetch Baseline vs AI Comparison Metrics
    print("[+] Step 4: Fetching Baseline vs. AI Performance Comparison...")
    comp = repo.get_comparison_metrics()
    print(f"   - Baseline Energy: {comp.baseline_energy_kwh} kWh")
    print(f"   - AI Energy:       {comp.ai_energy_kwh} kWh")
    print(f"   - Energy Saved %:  {comp.energy_savings_pct}%")
    print(f"   - Carbon Reduction:{comp.carbon_saved_kg} kg CO2")
    print(f"   - Cost Savings:    ${comp.cost_saved_usd}")
    print(f"   - Comfort Score:   {comp.comfort_score_pct}%")

    print("\n----------------------------------------------------------------")

    # 5. Generate Sample Markdown Report Snippet
    print("[+] Step 5: Generating Performance Report Snippet...")
    report_gen = ReportGenerator()
    report_md = report_gen.generate_markdown_report()
    print("\n" + report_md[:600] + "\n... [Report Truncated] ...\n")
    print("================================================================")
    print("DEMO RUN COMPLETED SUCCESSFULLY!")
    print("================================================================")

if __name__ == "__main__":
    run_demo()
