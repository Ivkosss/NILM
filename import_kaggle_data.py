import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import database
from sqlalchemy import text

# --- PODEŠAVANJA ---
CSV_FILE = "smart_meter_data.csv"

def import_data():
    print(f"--- 📂 UČITAVANJE KAGGLE PODATAKA (ISPRAVLJENO) ---")
    
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        print(f"❌ GREŠKA: Fajl '{CSV_FILE}' nije pronađen!")
        return

    # 1. Priprema Datuma
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    
    # Pomeramo datume da se završavaju DANAS
    last_csv_date = df['Timestamp'].max()
    now = datetime.now()
    time_delta = now - last_csv_date
    time_delta = timedelta(days=time_delta.days, seconds=time_delta.seconds)
    
    print("⏳ Sinhronizujem datume sa današnjim danom...")
    df['Timestamp'] = df['Timestamp'] + time_delta

    # 2. KONVERZIJA (FIZIKA) - OVO JE ISPRAVLJENO
    # Podatak u CSV-u je: kWh potrošeno u 30 minuta.
    # Snaga (W) = (Energija (kWh) / Vreme (h)) * 1000
    # Vreme = 0.5 sati (30 min)
    # W = (kWh / 0.5) * 1000  =>  W = kWh * 2000
    
    df['active_power_w'] = df['Electricity_Consumed'] * 2000 
    
    # Dataset je malo previše "savršen" (ravan), dodajemo minimalni šum (±5W) da izgleda kao pravi uređaj
    df['active_power_w'] = df['active_power_w'].apply(lambda x: max(0, x + np.random.uniform(-5, 5)))

    # 3. Reset Baze
    database.init_db()
    session = database.Session()
    
    print("🧹 Čišćenje baze...")
    session.execute(text("TRUNCATE TABLE meter_readings RESTART IDENTITY CASCADE"))
    session.execute(text("TRUNCATE TABLE daily_analysis_results RESTART IDENTITY CASCADE"))
    session.commit()

    # 4. Upisivanje
    print("💾 Upisivanje realnih podataka...")
    
    user_id = "USER_001" # Koristimo ID koji tvoj frontend već čita
    records = []
    
    # Limitiramo na poslednjih 365 dana ako fajl ima više, ili sve ako ima manje
    # Sortiramo da budemo sigurni
    df = df.sort_values('Timestamp')
    
    count = 0
    for index, row in df.iterrows():
        ts = row['Timestamp']
        power = float(row['active_power_w'])
        
        # UPSAMPLING: 30 min -> 15 min
        # CSV ima jedan zapis za 30 min. Mi pravimo dva zapisa od po 15 min sa sličnom snagom.
        
        # Tačka 1 (npr. 12:00)
        records.append(database.MeterReading(
            meter_id=user_id,
            timestamp=ts,
            active_power_w=power
        ))
        
        # Tačka 2 (npr. 12:15)
        records.append(database.MeterReading(
            meter_id=user_id,
            timestamp=ts + timedelta(minutes=15),
            active_power_w=power * np.random.uniform(0.98, 1.02) # Sitna varijacija 2%
        ))
        
        count += 1
        if len(records) > 5000:
            session.bulk_save_objects(records)
            records = []
            print(f"   -> Upisano {count} redova...")

    if records:
        session.bulk_save_objects(records)
        
    session.commit()
    session.close()
    
    print(f"✅ GOTOVO! Podaci su sada realni.")
    print(f"   Prosečna snaga u datasetu: {df['active_power_w'].mean():.2f} W")

if __name__ == "__main__":
    import_data()