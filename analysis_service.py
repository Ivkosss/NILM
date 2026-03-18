import pandas as pd
import database
from nilm_algorithms import VampireEnergyDetector
from sqlalchemy import func

class AnalysisService:
    def __init__(self):
        self.db_session = database.Session()
        self.detector = VampireEnergyDetector()

    def run_full_analysis(self):
        # 1. Nađi sve korisnike
        users = self.db_session.query(database.MeterReading.meter_id).distinct().all()
        users = [u[0] for u in users]
        
        print(f"Pronađeno {len(users)} korisnika za analizu.")

        for user in users:
            print(f"Analiziram korisnika: {user}...")
            self._analyze_single_user(user)
            
    def _analyze_single_user(self, user_id):
        # Izvlačimo datume za tog korisnika
        dates = self.db_session.query(func.date(database.MeterReading.timestamp))\
            .filter_by(meter_id=user_id).distinct().all()
        
        for date_val in dates:
            date_str = date_val[0]
            
            # Učitaj podatke za taj dan i tog korisnika
            query = f"""
                SELECT timestamp, active_power_w 
                FROM meter_readings 
                WHERE meter_id = '{user_id}' 
                AND date(timestamp) = '{date_str}'
            """
            df = pd.read_sql(query, self.db_session.bind)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # AI Analiza
            result = self.detector.analyze_day(df)
            
            if result:
                self._save_result(user_id, date_str, result)

    def _save_result(self, user_id, date_str, res):
        # Provera da li postoji zapis (da ne bi puklo zbog UniqueConstraint)
        existing = self.db_session.query(database.DailyAnalysisResult).filter_by(
            meter_id=user_id, 
            date=pd.to_datetime(date_str)
        ).first()

        if not existing:
            new_rec = database.DailyAnalysisResult(
                meter_id=user_id,
                date=pd.to_datetime(date_str),
                total_consumption_kwh=res['total_consumption_kwh'],
                standby_power_w=res['standby_power_w'],
                vampire_energy_kwh=res['vampire_energy_kwh'],
                waste_percentage=res['waste_percentage']
            )
            self.db_session.add(new_rec)
        
        self.db_session.commit()
    
    def process_history(self):
        """Alias za run_full_analysis - koristi se u run_analysis.py"""
        self.run_full_analysis()
    
    def close(self):
        """Zatvara sesiju sa bazom"""
        if self.db_session:
            self.db_session.close()

if __name__ == "__main__":
    service = AnalysisService()
    service.run_full_analysis()
    print("✅ Analiza završena.")