from sqlalchemy import create_engine, Column, Integer, Float, DateTime, String, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base
import config

Base = declarative_base()
engine = create_engine(config.DB_PATH, echo=False)
Session = sessionmaker(bind=engine)

class MeterReading(Base):
    __tablename__ = 'meter_readings'

    id = Column(Integer, primary_key=True)
    meter_id = Column(String(50), index=True)
    timestamp = Column(DateTime, index=True)
    active_power_w = Column(Float)
    voltage_v = Column(Float)
    current_a = Column(Float)

class DailyAnalysisResult(Base):
    __tablename__ = 'daily_analysis_results'

    id = Column(Integer, primary_key=True)
    meter_id = Column(String(50), index=True)
    date = Column(DateTime, index=True)
    
    total_consumption_kwh = Column(Float)
    standby_power_w = Column(Float)
    vampire_energy_kwh = Column(Float)
    waste_percentage = Column(Float)

    __table_args__ = (UniqueConstraint('meter_id', 'date', name='uix_meter_date'),)

def init_db():
    Base.metadata.create_all(engine)
    print(f"Baza inicijalizovana: {config.DB_PATH}")