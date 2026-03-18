# config.py
import os

# --- PODEŠAVANJE BAZE (PostgreSQL) ---
DB_PATH = "postgresql://postgres:1234@localhost:5432/nilm_db"

# --- SIMULACIJA ---
SIMULATION_DAYS = 365       # Cela godina
SIMULATION_USERS = 3        # 3 usera
INTERVAL_MINUTES = 15