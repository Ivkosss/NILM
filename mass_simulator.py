import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import database
import config
from sqlalchemy.orm import Session
from sqlalchemy import text
import math

# --- REALNE SNAGE UREĐAJA (W) ---
# Bazirano na analizi CSV fajla i standardnih potrošača
APPLIANCES = {
    # Bazni uređaji (Vampiri i stalni)
    "fridge":       {"power": 120,  "standby": 0,   "prob": 0.4,  "type": "base"}, 
    "router":       {"power": 15,   "standby": 15,  "prob": 1.0,  "type": "base"},
    "tv_standby":   {"power": 10,   "standby": 10,  "prob": 1.0,  "type": "base"},
    
    # Aktivni uređaji (Povremeni)
    "tv_active":    {"power": 150,  "standby": 0,   "prob": 0.15, "type": "active"},
    "pc":           {"power": 350,  "standby": 5,   "prob": 0.1,  "type": "active"},
    "lights":       {"power": 200,  "standby": 0,   "prob": 0.2,  "type": "active"},
    "washing":      {"power": 2200, "standby": 3,   "prob": 0.05, "type": "active"}, 
    "oven":         {"power": 2500, "standby": 2,   "prob": 0.05, "type": "active"},
    "boiler":       {"power": 2000, "standby": 0,   "prob": 0.15, "type": "active"},
    
    # Sezonski (Jaki)
    "ac_cooling":   {"power": 1800, "standby": 0,   "prob": 0.0,  "type": "seasonal"},
    "heater":       {"power": 2500, "standby": 0,   "prob": 0.0,  "type": "seasonal"},
}

def get_seasonal_factor(date_obj):
    day = date_obj.timetuple().tm_yday
    # Zima (1), Leto (-1)
    return math.cos((day - 20) * 2 * math.pi / 365)

def generate_daily_profile(date_obj, user_type="standard"):
    timestamps = pd.date_range(start=date_obj, periods=24*60/config.INTERVAL_MINUTES, freq=f'{config.INTERVAL_MINUTES}min')
    records = []
    
    season_val = get_seasonal_factor(date_obj) # 1.0 = Zima, -1.0 = Leto
    month = date_obj.month
    
    # Profilisanje po satima (0-23)
    # Ljudi su aktivni ujutru (7-9) i uveče (17-23)
    
    for ts in timestamps:
        hour = ts.hour
        is_weekend = ts.dayofweek >= 5
        
        # Aktivnost ukućana (0.0 do 1.0)
        activity_level = 0.1 # Spavanje
        if 7 <= hour <= 9: activity_level = 0.8  # Jutro
        elif 9 < hour < 17: activity_level = 0.3 # Posao/Škola
        elif 17 <= hour <= 23: activity_level = 1.0 # Veče
        
        if is_weekend and 9 <= hour <= 23:
            activity_level = 0.9 # Vikend kod kuće
            
        current_power = 0
        active_devices = [] # Lista uređaja koji rade u ovom trenutku (za analizu)

        for name, specs in APPLIANCES.items():
            prob = specs['prob']
            power = specs['power']
            standby = specs['standby']
            
            # 1. BAZNI UREĐAJI (Rade skoro uvek ili ciklično kao frižider)
            if specs['type'] == "base":
                if name == "fridge":
                    # Frižider pali/gasi kompresor
                    if random.random() < 0.4: 
                        current_power += power
                        # Ne dodajemo u active_devices jer je to "šum"
                    else:
                        current_power += 0 # Ništa
                else:
                    current_power += standby # Ruter, TV standby uvek troše

            # 2. SEZONSKI
            elif specs['type'] == "seasonal":
                run_seasonal = False
                if name == "heater" and season_val > 0.5: # Zima
                    if random.random() < (0.4 * activity_level): run_seasonal = True
                elif name == "ac_cooling" and season_val < -0.5: # Leto
                    if random.random() < (0.3 * activity_level): run_seasonal = True
                
                if run_seasonal:
                    current_power += power
                    active_devices.append(name)

            # 3. AKTIVNI (Bojler, TV, Komp, Svetlo)
            elif specs['type'] == "active":
                # Bojler radi nezavisno od ljudi (pali se kad se ohladi)
                if name == "boiler":
                    if random.random() < 0.15: # Radi 15% vremena
                        current_power += power
                        active_devices.append(name)
                else:
                    # Ostali zavise od ljudi
                    if random.random() < (prob * activity_level):
                        current_power += power
                        active_devices.append(name)
                        
        # Malo šuma
        total_power_w = current_power + random.uniform(-5, 5)
        
        records.append({
            "timestamp": ts,
            "active_power_w": max(0, total_power_w)
            # Ovde bismo u realnosti čuvali i 'devices' ali baza podržava samo power.
            # Frontend će "pogađati" uređaje na osnovu snage.
        })
            
    return records

def run_simulation():
    print("--- 🏭 GENERISANJE PODATAKA (Poboljšan Model) ---")
    database.init_db()
    session = database.Session()
    
    print("🧹 Čišćenje baze...")
    session.execute(text("TRUNCATE TABLE meter_readings RESTART IDENTITY CASCADE"))
    session.execute(text("TRUNCATE TABLE daily_analysis_results RESTART IDENTITY CASCADE"))
    session.commit()

    start_date = datetime.now().date() - timedelta(days=config.SIMULATION_DAYS)
    users = [f"USER_{i+1:03d}" for i in range(config.SIMULATION_USERS)]

    total_records = 0
    for user in users:
        print(f"👤 {user}...")
        batch = []
        for i in range(config.SIMULATION_DAYS):
            current_date = start_date + timedelta(days=i)
            daily_data = generate_daily_profile(current_date)
            
            for r in daily_data:
                batch.append(database.MeterReading(
                    meter_id=user,
                    timestamp=r['timestamp'],
                    active_power_w=r['active_power_w']
                ))
            
            if len(batch) > 5000:
                session.bulk_save_objects(batch)
                total_records += len(batch)
                batch = []
                
        if batch: session.bulk_save_objects(batch)
        session.commit()
    
    print(f"✅ GOTOVO! Upisano {total_records} redova.")

if __name__ == "__main__":
    run_simulation()