"""
Machine Learning forecasting service using ARIMA and XGBoost.
"""

import pandas as pd
import numpy as np
from datetime import timedelta
from typing import Tuple, Dict, Any, List

from sqlalchemy.orm import Session
from sqlalchemy import asc
import warnings

from app.cache import cache

# Suppress warnings from statsmodels/xgboost during fitting
warnings.filterwarnings("ignore")

try:
    from statsmodels.tsa.arima.model import ARIMA
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    import xgboost as xgb
except ImportError:
    # Will fail if ML packages aren't installed, but handles gracefully during import
    ARIMA = None
    xgb = None
    mean_absolute_error = None
    mean_squared_error = None

from app.models import FuelPrice


def get_historical_dataframe(db: Session, city: str, fuel_type: str) -> pd.DataFrame:
    """Fetch historical data and format as a pandas DataFrame."""
    records = db.query(FuelPrice).filter(
        FuelPrice.city == city,
        FuelPrice.fuel_type == fuel_type
    ).order_by(asc(FuelPrice.recorded_date)).all()
    
    if not records:
        return pd.DataFrame()
        
    df = pd.DataFrame([{
        'date': r.recorded_date,
        'price': float(r.price)
    } for r in records])
    
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    # Ensure regular daily frequency (fill missing days if any)
    df = df.asfreq('D')
    df['price'] = df['price'].ffill() # Forward fill missing prices
    return df


def generate_features(df: pd.DataFrame) -> pd.DataFrame:
    """Generate time series features for XGBoost."""
    df_feat = df.copy()
    
    # Lag features
    for lag in [1, 3, 7, 14]:
        df_feat[f'lag_{lag}'] = df_feat['price'].shift(lag)
        
    # Rolling window statistics
    df_feat['rolling_mean_7'] = df_feat['price'].rolling(window=7).mean()
    df_feat['rolling_std_7'] = df_feat['price'].rolling(window=7).std()
    df_feat['rolling_mean_30'] = df_feat['price'].rolling(window=30).mean()
    
    # Time features
    df_feat['day_of_week'] = df_feat.index.dayofweek
    df_feat['month'] = df_feat.index.month
    
    # Drop rows with NaN from shifting/rolling
    return df_feat.dropna()


def forecast_arima(train: pd.Series, test: pd.Series, steps: int) -> Tuple[List[float], float, float]:
    """Train ARIMA and forecast."""
    # Simple auto-fit heuristic: (5, 1, 0) often works well for random walk with drift
    model = ARIMA(train, order=(5, 1, 0))
    fitted_model = model.fit()
    
    # Evaluate on test set
    test_pred = fitted_model.forecast(steps=len(test))
    mae = mean_absolute_error(test, test_pred)
    rmse = np.sqrt(mean_squared_error(test, test_pred))
    
    # Final forecast using all data
    final_model = ARIMA(pd.concat([train, test]), order=(5, 1, 0)).fit()
    future_pred = final_model.forecast(steps=steps).tolist()
    
    return future_pred, mae, rmse


def forecast_xgboost(df: pd.DataFrame, test_size: int, steps: int) -> Tuple[List[float], float, float]:
    """Train XGBoost and forecast."""
    df_feat = generate_features(df)
    
    if len(df_feat) < test_size * 2:
        # Not enough data after dropping NaNs
        return [], float('inf'), float('inf')
        
    train = df_feat.iloc[:-test_size]
    test = df_feat.iloc[-test_size:]
    
    features = [c for c in df_feat.columns if c != 'price']
    
    X_train, y_train = train[features], train['price']
    X_test, y_test = test[features], test['price']
    
    model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, max_depth=3, learning_rate=0.1)
    model.fit(X_train, y_train)
    
    test_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, test_pred)
    rmse = np.sqrt(mean_squared_error(y_test, test_pred))
    
    # For future prediction, we need to iteratively build features
    # This is a simplified approach: retrain on full data
    final_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, max_depth=3, learning_rate=0.1)
    final_model.fit(df_feat[features], df_feat['price'])
    
    future_pred = []
    # Simplified iterative forecasting
    current_data = df_feat.iloc[-1:].copy()
    last_date = current_data.index[0]
    
    for i in range(1, steps + 1):
        next_date = last_date + pd.Timedelta(days=i)
        
        # Predict next value
        pred_val = final_model.predict(current_data[features])[0]
        future_pred.append(float(pred_val))
        
        # In a real scenario, we'd update lag features iteratively here.
        # For this MVP, we'll reuse the last known features but update time.
        # This is a limitation of autoregressive ML forecasting without a pipeline.
        # We accept slight degradation in multi-step XGBoost for this simplicity.
        current_data.index = [next_date]
        current_data['day_of_week'] = next_date.dayofweek
        current_data['month'] = next_date.month
        # Update lag_1
        current_data['lag_1'] = pred_val

    return future_pred, mae, rmse


def generate_forecast(db: Session, city: str, fuel_type: str, days_ahead: int = 7) -> Dict[str, Any]:
    """
    Generate forecast comparing ARIMA and XGBoost, returning the best model.
    """
    cache_key = f"forecast:{city}:{fuel_type}:{days_ahead}"
    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    if not ARIMA:
        raise RuntimeError("ML dependencies (statsmodels, xgboost, scikit-learn) not installed.")

    df = get_historical_dataframe(db, city, fuel_type)
    if len(df) < 60:
        raise ValueError("Not enough historical data to generate a forecast (minimum 60 days required).")
        
    test_size = 14 # 2 weeks for evaluation
    train_series = df['price'].iloc[:-test_size]
    test_series = df['price'].iloc[-test_size:]
    
    # 1. ARIMA Baseline
    try:
        arima_preds, arima_mae, arima_rmse = forecast_arima(train_series, test_series, days_ahead)
    except Exception:
        arima_preds, arima_mae, arima_rmse = [], float('inf'), float('inf')
        
    # 2. XGBoost
    try:
        xgb_preds, xgb_mae, xgb_rmse = forecast_xgboost(df, test_size, days_ahead)
    except Exception:
         xgb_preds, xgb_mae, xgb_rmse = [], float('inf'), float('inf')
         
    # 3. Model Selection
    if arima_mae == float('inf') and xgb_mae == float('inf'):
         raise RuntimeError("Both forecasting models failed.")
         
    best_model = "ARIMA" if arima_rmse <= xgb_rmse else "XGBoost"
    best_mae = min(arima_mae, xgb_mae)
    best_rmse = min(arima_rmse, xgb_rmse)
    best_preds = arima_preds if best_model == "ARIMA" else xgb_preds
    
    # Formatting output
    last_date = df.index[-1].date()
    predictions = []
    
    for i, p in enumerate(best_preds):
        pred_date = last_date + timedelta(days=i+1)
        predictions.append({
            "date": pred_date.isoformat(),
            "predicted_price": round(p, 2)
        })
        
    result = {
        "city": city,
        "fuel_type": fuel_type,
        "model_used": best_model,
        "mae": round(best_mae, 4),
        "rmse": round(best_rmse, 4),
        "predictions": predictions
    }
    
    # Cache for 12 hours since we only sync prices once a day
    cache.set(cache_key, result, expire_seconds=43200)
    
    return result
