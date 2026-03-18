from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, date
import database
from nilm_algorithms import VampireEnergyDetector

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = database.Session()
    try:
        yield db
    finally:
        db.close()

@app.get("/users")
def get_users(db: Session = Depends(get_db)):
    users = db.query(database.MeterReading.meter_id).distinct().all()
    return sorted([u[0] for u in users])

# Vraća agregirane podatke za celu godinu (za Mesečni grafik)
@app.get("/analysis/{user_id}")
def get_analysis(user_id: str, db: Session = Depends(get_db)):
    results = db.query(database.DailyAnalysisResult)\
        .filter_by(meter_id=user_id)\
        .order_by(database.DailyAnalysisResult.date).all()
    
    if not results:
        # Ako nema analize, treba pokrenuti analysis_service.py
        return []

    data_list = []
    # Detektor za anomalije
    detector = VampireEnergyDetector()
    
    # Priprema za detekciju anomalija
    raw_list = []

    for r in results:
        item = {
            "date": r.date.strftime("%Y-%m-%d"),
            "total_kwh": float(r.total_consumption_kwh or 0),
            "vampire_kwh": float(r.vampire_energy_kwh or 0),
            "waste_percentage": float(r.waste_percentage or 0),
            "standby_power_w": float(r.standby_power_w or 0),
            "is_anomaly": False
        }
        data_list.append(item)
        raw_list.append(item)

    # Naknadna provera anomalija
    anomalies = detector.detect_anomalies(raw_list)
    for i, is_anom in enumerate(anomalies):
        data_list[i]['is_anomaly'] = is_anom

    return data_list

# Vraća detaljnu krivu opterećenja za JEDAN DAN (15-min intervali)
@app.get("/details/{user_id}/{date_str}")
def get_day_details(user_id: str, date_str: str, db: Session = Depends(get_db)):
    target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    
    # Početak i kraj dana
    start_ts = datetime.combine(target_date, datetime.min.time())
    end_ts = datetime.combine(target_date, datetime.max.time())

    # Dohvati sirova očitavanja (15 min)
    readings = db.query(database.MeterReading).filter(
        database.MeterReading.meter_id == user_id,
        database.MeterReading.timestamp >= start_ts,
        database.MeterReading.timestamp <= end_ts
    ).order_by(database.MeterReading.timestamp).all()

    # Dohvati analizu za taj dan (da znamo koliki je bio standby)
    analysis = db.query(database.DailyAnalysisResult).filter_by(
        meter_id=user_id, date=target_date
    ).first()

    standby_w = float(analysis.standby_power_w) if analysis else 0

    return {
        "standby_line": standby_w,
        "chart_data": [
            {
                "time": r.timestamp.strftime("%H:%M"),
                "power_w": float(r.active_power_w),
                "standby_w": standby_w
            } 
            for r in readings
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)