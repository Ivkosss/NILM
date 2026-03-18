import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest

class VampireEnergyDetector:
    
    def analyze_day(self, df: pd.DataFrame):
        """Osnovna NILM analiza (K-Means) za jedan dan."""
        if df.empty or len(df) < 48: return None
        X = df['active_power_w'].values.reshape(-1, 1)
        try:
            kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
            kmeans.fit(X)
            centroids = kmeans.cluster_centers_.flatten()
            baseload_w = min(centroids)
        except:
            baseload_w = df['active_power_w'].quantile(0.05)

        interval_hours = 0.25
        
        total_kwh = float((df['active_power_w'].sum() * interval_hours) / 1000)
        vampire_kwh = float((baseload_w * 24) / 1000)
        
        percentage = 0.0
        if total_kwh > 0:
            percentage = float(vampire_kwh / total_kwh * 100)

        return {
            "total_consumption_kwh": round(float(total_kwh), 3),
            "standby_power_w": round(float(baseload_w), 2),
            "vampire_energy_kwh": round(float(vampire_kwh), 3),
            "waste_percentage": round(min(float(percentage), 100.0), 2)
        }

    def detect_anomalies(self, history_data):
        """Traži dane kada je potrošnja bila nenormalna (Isolation Forest)."""
        if not history_data or len(history_data) < 5: 
            return [False] * len(history_data)
        
        df = pd.DataFrame(history_data)
        X = df[['vampire_kwh']].values
        
        try:
            model = IsolationForest(contamination=0.1, random_state=42)
            df['anomaly'] = model.fit_predict(X)
            return [True if x == -1 else False for x in df['anomaly']]
        except:
            return [False] * len(history_data)