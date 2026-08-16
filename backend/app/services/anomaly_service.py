"""
Anomaly detection service using Z-score and Isolation Forest.
"""

import pandas as pd
from typing import List
from sqlalchemy.orm import Session

from app.schemas import AnomalyOut
from app.services.forecast_service import get_historical_dataframe

try:
    from sklearn.ensemble import IsolationForest
    import numpy as np
except ImportError:
    IsolationForest = None
    np = None


def detect_anomalies(db: Session, city: str, fuel_type: str, window_days: int = 30) -> List[AnomalyOut]:
    """
    Detect price anomalies using rolling Z-score and Isolation Forest.
    """
    if not IsolationForest:
        raise RuntimeError("ML dependencies not installed.")

    df = get_historical_dataframe(db, city, fuel_type)
    if len(df) < window_days * 2:
         return [] # Not enough data
         
    # 1. Calculate Rolling Statistics
    df['rolling_mean'] = df['price'].rolling(window=window_days).mean()
    df['rolling_std'] = df['price'].rolling(window=window_days).std()
    
    # Avoid division by zero
    df['rolling_std'] = df['rolling_std'].replace(0, 0.001)
    
    # Calculate Z-score
    df['z_score'] = (df['price'] - df['rolling_mean']) / df['rolling_std']
    
    # 2. Daily change feature for Isolation Forest
    df['daily_change'] = df['price'].diff()
    
    # Drop NaNs
    eval_df = df.dropna().copy()
    
    # 3. Isolation Forest Detection
    features = ['price', 'daily_change', 'z_score']
    iso_forest = IsolationForest(contamination=0.03, random_state=42) # Expect ~3% anomalies
    eval_df['if_anomaly'] = iso_forest.fit_predict(eval_df[features])
    # -1 means anomaly, 1 means normal
    
    anomalies = []
    
    for date, row in eval_df.iterrows():
        # A point is considered an anomaly if IF flags it AND z-score is high enough
        # OR if z-score is extremely high (e.g., > 3)
        is_if_anomaly = row['if_anomaly'] == -1
        is_z_anomaly = abs(row['z_score']) > 2.5
        
        if is_if_anomaly or is_z_anomaly:
            severity = "extreme" if abs(row['z_score']) > 3.5 else "moderate"
            direction = "spike" if row['z_score'] > 0 else "drop"
            
            anomalies.append(
                AnomalyOut(
                    city=city,
                    fuel_type=fuel_type,
                    date=date.date(),
                    price=round(row['price'], 2),
                    z_score=round(row['z_score'], 2),
                    direction=direction,
                    severity=severity
                )
            )
            
    # Return sorted by date, newest first
    return sorted(anomalies, key=lambda x: x.date, reverse=True)
