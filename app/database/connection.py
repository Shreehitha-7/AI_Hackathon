import sqlite3
import os
from config import settings
from app.utils.logger import logger

def get_db_connection(db_path: str = None) -> sqlite3.Connection:
    if db_path is None:
        db_path = settings.DATABASE_PATH
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str = None):
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # 1. sensor_data table (unified environmental & energy store)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sensor_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        indoor_temp REAL NOT NULL,
        outdoor_temp REAL NOT NULL,
        humidity REAL NOT NULL,
        occupancy INTEGER NOT NULL,
        hvac_energy_kwh REAL NOT NULL,
        lighting_energy_kwh REAL NOT NULL,
        total_energy_kwh REAL NOT NULL,
        electricity_usage_kwh REAL NOT NULL,
        co2_ppm REAL NOT NULL,
        pmv REAL NOT NULL,
        mode TEXT NOT NULL DEFAULT 'AI'
    );
    """)
    
    # 2. ai_decisions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ai_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        decision TEXT NOT NULL,
        previous_setpoint REAL NOT NULL,
        new_setpoint REAL NOT NULL,
        fan_speed TEXT NOT NULL,
        lighting_level TEXT NOT NULL,
        reason TEXT NOT NULL,
        confidence INTEGER NOT NULL,
        expected_energy_saving TEXT NOT NULL,
        comfort_status TEXT NOT NULL,
        execution_time_ms REAL DEFAULT 0.0
    );
    """)
    
    # 3. simulation_logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS simulation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        level TEXT NOT NULL,
        message TEXT NOT NULL,
        details TEXT
    );
    """)
    
    conn.commit()
    
    # Check if empty and seed initial demo records
    cursor.execute("SELECT COUNT(*) FROM sensor_data")
    if cursor.fetchone()[0] == 0:
        _seed_demo_data(cursor)
        conn.commit()
        logger.info("Seeded initial demo sensor data & AI decision records into SQLite.")
        
    conn.close()

def _seed_demo_data(cursor):
    from datetime import datetime, timedelta
    now = datetime.now()
    
    # Seed 10 Manual records
    for i in range(10):
        ts = (now - timedelta(minutes=15 * (20 - i))).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO sensor_data (
                timestamp, indoor_temp, outdoor_temp, humidity, occupancy,
                hvac_energy_kwh, lighting_energy_kwh, total_energy_kwh,
                electricity_usage_kwh, co2_ppm, pmv, mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, 27.5 + (i * 0.1), 34.0 + (i * 0.2), 52.0, 25 + i, 18.5, 5.0, 23.5, 23.5, 720.0, 0.65, "Manual"))

    # Seed 10 AI records
    for i in range(10):
        ts = (now - timedelta(minutes=15 * (10 - i))).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO sensor_data (
                timestamp, indoor_temp, outdoor_temp, humidity, occupancy,
                hvac_energy_kwh, lighting_energy_kwh, total_energy_kwh,
                electricity_usage_kwh, co2_ppm, pmv, mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, 24.2 - (i * 0.05), 34.5, 50.0, 30, 11.2, 3.0, 14.2, 14.2, 610.0, 0.15, "AI"))
        
    # Seed AI Decisions
    decisions = [
        ("High Outdoor Load Mitigation", 24.0, 23.5, "MEDIUM", "MODERATE", "Outdoor temperature is 34.8°C. Cooling setpoint adjusted to maintain PMV comfort.", 94, "8%", "Comfort Maintained"),
        ("Pre-Cooling Zone for Occupancy Surge", 25.0, 23.0, "HIGH", "FULL", "Occupancy predicted to surge from 15 to 35 people. Pre-cooling zone to 23.0°C.", 96, "12%", "Pre-Cooling Active"),
        ("Eco Setpoint Optimization", 24.0, 25.5, "LOW", "DIM", "Low occupancy detected (2 people). Raising setpoint to 25.5°C to conserve energy.", 98, "22%", "High Savings Mode"),
        ("Standard Energy Optimization", 24.5, 24.0, "LOW", "MODERATE", "Indoor temp within comfort range. Optimized setpoint to minimize HVAC draw.", 92, "14%", "Comfort Maintained")
    ]
    
    for i, dec in enumerate(decisions):
        ts = (now - timedelta(minutes=15 * (4 - i))).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO ai_decisions (
                timestamp, decision, previous_setpoint, new_setpoint,
                fan_speed, lighting_level, reason, confidence,
                expected_energy_saving, comfort_status, execution_time_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, dec[0], dec[1], dec[2], dec[3], dec[4], dec[5], dec[6], dec[7], dec[8], 120.0))
