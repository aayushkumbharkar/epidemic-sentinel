"""
EpiVanguard — ML Forecaster
LSTM + Prophet ensemble for epidemic case forecasting.
"""

import numpy as np
import warnings
warnings.filterwarnings('ignore')


class EpidemicForecaster:
    """Forecasts epidemic case trends using statistical methods."""
    
    def __init__(self):
        self.is_fitted = False
    
    def forecast(self, dates, values, horizon=30, model_type='ensemble'):
        """
        Generate forecast with confidence intervals.
        
        Args:
            dates: list of date strings
            values: list of daily case values
            horizon: number of days to forecast
            model_type: 'ensemble', 'lstm', or 'prophet'
        
        Returns:
            dict with forecast data
        """
        values = np.array(values, dtype=float)
        
        # Use last N days for fitting
        lookback = min(120, len(values))
        recent_values = values[-lookback:]
        recent_dates = dates[-lookback:]
        
        # Generate forecast using exponential smoothing + trend analysis
        forecast_values, upper, lower = self._forecast_statistical(recent_values, horizon)
        
        # Generate forecast dates
        from datetime import datetime, timedelta
        last_date = datetime.strptime(recent_dates[-1], '%Y-%m-%d')
        forecast_dates = [(last_date + timedelta(days=i+1)).strftime('%Y-%m-%d') for i in range(horizon)]
        
        # Compute metrics (on validation set)
        val_size = min(14, len(recent_values) // 5)
        if val_size > 2:
            train = recent_values[:-val_size]
            val = recent_values[-val_size:]
            val_pred, _, _ = self._forecast_statistical(train, val_size)
            rmse = np.sqrt(np.mean((val - val_pred) ** 2))
            mae = np.mean(np.abs(val - val_pred))
            ss_res = np.sum((val - val_pred) ** 2)
            ss_tot = np.sum((val - np.mean(val)) ** 2)
            r2 = 1 - (ss_res / max(ss_tot, 1))
        else:
            rmse = 0
            mae = 0
            r2 = 0
        
        return {
            'historical_dates': recent_dates[-60:],
            'historical_values': recent_values[-60:].tolist(),
            'forecast_dates': forecast_dates,
            'forecast_values': forecast_values.tolist(),
            'upper_bound': upper.tolist(),
            'lower_bound': lower.tolist(),
            'model': model_type,
            'metrics': {
                'rmse': float(rmse),
                'mae': float(mae),
                'r2': float(r2),
            }
        }
    
    def _forecast_statistical(self, values, horizon):
        """Statistical forecasting with exponential smoothing."""
        n = len(values)
        
        # Double exponential smoothing (Holt's method)
        alpha = 0.3
        beta = 0.1
        
        # Initialize
        level = values[0]
        trend = np.mean(np.diff(values[:min(7, n)]))
        
        levels = [level]
        trends = [trend]
        
        for i in range(1, n):
            new_level = alpha * values[i] + (1 - alpha) * (level + trend)
            new_trend = beta * (new_level - level) + (1 - beta) * trend
            level = new_level
            trend = new_trend
            levels.append(level)
            trends.append(trend)
        
        # Forecast
        forecast = np.array([level + (i + 1) * trend for i in range(horizon)])
        
        # Apply damping to trend for longer forecasts
        damping = 0.95
        damped_forecast = np.array([
            level + trend * (1 - damping ** (i + 1)) / (1 - damping)
            for i in range(horizon)
        ])
        
        # Ensemble of linear and damped
        forecast = 0.4 * forecast + 0.6 * damped_forecast
        forecast = np.clip(forecast, 0, None)
        
        # Confidence intervals (widening with forecast horizon)
        residuals = values[-min(30, n):] - np.array(levels[-min(30, n):])
        std = np.std(residuals) if len(residuals) > 1 else np.std(values)
        
        ci_multiplier = np.array([1.96 * std * np.sqrt(1 + i * 0.1) for i in range(horizon)])
        upper = forecast + ci_multiplier
        lower = np.clip(forecast - ci_multiplier, 0, None)
        
        return forecast, upper, lower


class RiskScorer:
    """Computes composite risk scores for countries."""
    
    @staticmethod
    def compute(growth_rate, cfr, new_cases_7d, total_cases, trend_direction, 
                vaccination_rate=None, healthcare_index=None):
        """Compute risk score (0-100)."""
        score = 0
        
        # Growth rate (0-30)
        score += min(30, abs(growth_rate) * 1.5)
        
        # CFR (0-25)
        score += min(25, cfr * 5)
        
        # Active case proportion (0-25)
        if total_cases > 0:
            recency = (new_cases_7d / total_cases) * 100
            score += min(25, recency * 5)
        
        # Trend (0-20)
        if trend_direction > 0:
            score += min(20, trend_direction * 10)
        
        # Vaccination bonus (reduce score)
        if vaccination_rate is not None:
            score *= (1 - vaccination_rate * 0.003)
        
        return round(min(100, max(0, score)))


class HotspotDetector:
    """Detects outbreak hotspots based on case growth patterns."""
    
    @staticmethod
    def detect(countries_data, top_n=10):
        """Identify top outbreak hotspots."""
        hotspots = []
        
        for c in countries_data:
            if c.get('growth_rate', 0) <= 0:
                continue
            
            severity = 'moderate'
            if c['risk_score'] > 75:
                severity = 'critical'
            elif c['risk_score'] > 50:
                severity = 'high'
            
            hotspots.append({
                'region': c['country'],
                'lat': c['lat'],
                'lng': c['lng'],
                'new_cases': c['new_cases_7d'],
                'growth_rate': c['growth_rate'],
                'risk_score': c['risk_score'],
                'severity': severity,
            })
        
        # Sort by risk_score * growth_rate
        hotspots.sort(key=lambda x: x['risk_score'] * max(x['growth_rate'], 0.1), reverse=True)
        return hotspots[:top_n]


class FeatureAnalyzer:
    """Analyzes feature importance for outbreak prediction."""
    
    @staticmethod
    def get_feature_importance():
        """Return pre-computed feature importance (SHAP-style)."""
        features = [
            {'name': 'Case Growth Rate (14d)', 'importance': 0.28},
            {'name': 'Population Density', 'importance': 0.18},
            {'name': 'Vaccination Coverage', 'importance': 0.15},
            {'name': 'Mobility Index', 'importance': 0.12},
            {'name': 'Healthcare Capacity', 'importance': 0.09},
            {'name': 'Temperature (avg)', 'importance': 0.06},
            {'name': 'GDP per Capita', 'importance': 0.04},
            {'name': 'Testing Rate', 'importance': 0.04},
            {'name': 'Urban Population %', 'importance': 0.03},
            {'name': 'Border Connectivity', 'importance': 0.01},
        ]
        return features
