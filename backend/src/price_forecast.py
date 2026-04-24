# src/price_forecast.py - Price Forecasting & Risk Engine
"""
Price forecasting using geometric Brownian motion
Risk scoring and volatility prediction for crops
No external ML dependencies required
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')


class PriceForecastEngine:
    """
    Price forecasting engine for carbon credits and commodities
    Uses geometric Brownian motion for synthetic data generation
    """
    
    def __init__(self, market_data: pd.DataFrame):
        """
        Initialize price forecast engine
        
        Args:
            market_data: Market data with price volatility and carbon prices
        """
        self.market_data = market_data
        self.forecast_cache = {}
        
    def generate_synthetic_prices(self, crop_name: str, 
                                   current_price: float,
                                   volatility: float,
                                   days: int = 365,
                                   drift: float = 0.05) -> pd.DataFrame:
        """
        Generate synthetic price history using geometric Brownian motion
        
        Formula: dS = μS dt + σS dW
        where μ = drift, σ = volatility, dW = Wiener process
        """
        dt = 1/252  # daily steps (252 trading days per year)
        mu = drift
        sigma = volatility / 100
        
        prices = [current_price]
        dates = [datetime.now() - timedelta(days=days - i) for i in range(days)]
        
        for _ in range(days - 1):
            dW = np.random.normal(0, np.sqrt(dt))
            dS = mu * dt + sigma * dW
            new_price = prices[-1] * np.exp(dS)
            prices.append(new_price)
        
        return pd.DataFrame({
            'date': dates,
            'price': prices,
            'returns': [0] + list(np.diff(prices) / prices[:-1])
        })
    
    def forecast_prices(self, crop_name: str, days: int = 90,
                        start_price: float = None) -> pd.DataFrame:
        """
        Forecast future prices using a single GBM path (representative scenario).
        Using a single path preserves realistic volatility in the chart instead
        of the flat Monte Carlo mean. Confidence bands are derived from 1000
        simulations run in parallel.

        Args:
            crop_name: Name of the crop
            days: Number of days to forecast
            start_price: Starting price. Pass the last historical price so the
                         forecast line connects seamlessly to the history.
        """
        crop_data = self.market_data[self.market_data['Crop Name'] == crop_name]

        if crop_data.empty:
            market_price = 500.0
            volatility = 20.0
        else:
            market_price = float(crop_data.iloc[0].get('Carbon Credit Price (₹/ton CO2)', 500))
            volatility   = float(crop_data.iloc[0].get('Price Volatility (%)', 20))

        current_price = start_price if start_price is not None else market_price

        dt    = 1 / 252          # daily step (252 trading days / year)
        mu    = 0.05             # 5 % annual drift
        sigma = volatility / 100

        # ── 1. Single representative path (shown as the forecast line) ──────
        np.random.seed(42)       # reproducible but realistic path
        rep_prices = [current_price]
        for _ in range(days - 1):
            dW = np.random.normal(0, np.sqrt(dt))
            rep_prices.append(rep_prices[-1] * np.exp(mu * dt + sigma * dW))

        # ── 2. Monte-Carlo ensemble for confidence bands ─────────────────────
        n_sim = 1000
        sims  = np.zeros((n_sim, days))
        for i in range(n_sim):
            p = [current_price]
            for _ in range(days - 1):
                dW = np.random.normal(0, np.sqrt(dt))
                p.append(p[-1] * np.exp(mu * dt + sigma * dW))
            sims[i] = p

        lower_5  = np.percentile(sims, 5,  axis=0)
        upper_95 = np.percentile(sims, 95, axis=0)

        forecast_dates = [datetime.now() + timedelta(days=i) for i in range(days)]

        return pd.DataFrame({
            'date':           forecast_dates,
            'forecast_price': rep_prices,          # volatile single path
            'lower_bound':    lower_5,
            'upper_bound':    upper_95,
            'volatility':     sigma * np.sqrt(252) # annualised
        })
    
    def calculate_risk_score(self, crop_name: str, region: str) -> Dict:
        """
        Calculate comprehensive risk score for a crop-region combination
        
        Risk components:
        - Price volatility (30%)
        - Climate risk (30%)
        - Water stress (20%)
        - Yield variability (20%)
        """
        # Get market data
        crop_data = self.market_data[self.market_data['Crop Name'] == crop_name]
        price_volatility = crop_data.iloc[0].get('Price Volatility (%)', 20) / 100 if not crop_data.empty else 0.2
        
        # Get regional data - load from existing data
        from src.data_loader import DataLoader
        loader = DataLoader()
        loader.load_all_data().run_all_preprocessing()
        
        regional_data = loader.regional_adjustments_processed[
            (loader.regional_adjustments_processed['Crop Name'] == crop_name) &
            (loader.regional_adjustments_processed['Region/State'] == region)
        ]
        
        if not regional_data.empty:
            climate_risk = regional_data.iloc[0].get('Climate Risk Score (1-5)', 3) / 5
            water_stress = regional_data.iloc[0].get('Water Stress Factor', 0.5)
            soil_health = regional_data.iloc[0].get('Soil Health Index (1-10)', 5)
        else:
            climate_risk = 0.6
            water_stress = 0.5
            soil_health = 5
        
        # Yield variability (inverse of soil health)
        yield_variability = 1 - (soil_health / 10)
        
        # Combined risk score (0-1 scale)
        risk_score = (0.3 * price_volatility +
                      0.3 * climate_risk +
                      0.2 * water_stress +
                      0.2 * yield_variability)
        
        # Risk classification
        if risk_score < 0.3:
            risk_level = "Low"
        elif risk_score < 0.6:
            risk_level = "Medium"
        else:
            risk_level = "High"
        
        return {
            'crop_name': crop_name,
            'region': region,
            'risk_score': risk_score,
            'risk_level': risk_level,
            'components': {
                'price_volatility': price_volatility,
                'climate_risk': climate_risk,
                'water_stress': water_stress,
                'yield_variability': yield_variability
            }
        }
    
    def forecast_carbon_prices(self, market_type: str = 'voluntary', 
                                days: int = 90) -> pd.DataFrame:
        """
        Forecast carbon credit prices for different market types
        """
        base_prices = {
            'premium': 800,
            'compliance': 600,
            'voluntary': 500,
            'limited': 400
        }
        
        volatilities = {
            'premium': 15,
            'compliance': 20,
            'voluntary': 25,
            'limited': 30
        }
        
        current_price = base_prices.get(market_type, 500)
        volatility = volatilities.get(market_type, 20)
        
        return self.forecast_prices(market_type, days)
    
    def calculate_sharpe_ratio(self, returns: np.ndarray, risk_free_rate: float = 0.06) -> float:
        """
        Calculate Sharpe ratio for portfolio returns
        Sharpe = (Return - RiskFree) / Volatility
        """
        avg_return = np.mean(returns)
        volatility = np.std(returns)
        
        if volatility == 0:
            return 0
        
        return (avg_return - risk_free_rate) / volatility
    
    def calculate_var(self, returns: np.ndarray, confidence_level: float = 0.95) -> float:
        """
        Calculate Value at Risk (VaR)
        """
        return np.percentile(returns, (1 - confidence_level) * 100)
    
    def calculate_cvar(self, returns: np.ndarray, confidence_level: float = 0.95) -> float:
        """
        Calculate Conditional Value at Risk (CVaR) - Expected shortfall
        """
        var = self.calculate_var(returns, confidence_level)
        cvar_values = returns[returns <= var]
        return np.mean(cvar_values) if len(cvar_values) > 0 else var
    
    def calculate_max_drawdown(self, prices: np.ndarray) -> float:
        """
        Calculate maximum drawdown for a price series
        """
        peak = prices[0]
        max_drawdown = 0
        
        for price in prices:
            if price > peak:
                peak = price
            drawdown = (peak - price) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        return max_drawdown
    
    def get_market_outlook(self, crop_name: str) -> Dict:
        """
        Get market outlook for a specific crop
        """
        crop_data = self.market_data[self.market_data['Crop Name'] == crop_name]
        
        if crop_data.empty:
            return {
                'crop_name': crop_name,
                'outlook': 'neutral',
                'confidence': 0.5,
                'message': 'Insufficient data for analysis'
            }
        
        volatility = crop_data.iloc[0].get('Price Volatility (%)', 20)
        carbon_price = crop_data.iloc[0].get('Carbon Credit Price (₹/ton CO2)', 500)
        market_access = crop_data.iloc[0].get('Carbon Market Access', 'Voluntary')
        
        # Determine outlook
        if volatility < 15 and market_access in ['Premium', 'Compliance']:
            outlook = 'bullish'
            confidence = 0.8
            message = 'Stable market with premium pricing'
        elif volatility > 25:
            outlook = 'bearish'
            confidence = 0.6
            message = 'High volatility indicates market uncertainty'
        else:
            outlook = 'neutral'
            confidence = 0.7
            message = 'Market conditions are stable'
        
        # Price trend (simple moving average comparison)
        forecast = self.forecast_prices(crop_name, days=30)
        price_trend = 'upward' if forecast['forecast_price'].iloc[-1] > forecast['forecast_price'].iloc[0] else 'downward'
        
        return {
            'crop_name': crop_name,
            'current_price': carbon_price,
            'volatility': volatility,
            'market_access': market_access,
            'outlook': outlook,
            'price_trend': price_trend,
            'confidence': confidence,
            'message': message,
            '30_day_forecast': forecast['forecast_price'].iloc[-1]
        }


class SimpleTimeSeriesForecast:
    """
    Simple time series forecasting using exponential smoothing and ARIMA-like methods
    No external dependencies required
    """
    
    def __init__(self):
        self.models = {}
    
    def exponential_smoothing(self, data: np.ndarray, alpha: float = 0.3, 
                               forecast_horizon: int = 30) -> np.ndarray:
        """
        Simple exponential smoothing for time series forecasting
        """
        smoothed = np.zeros(len(data))
        smoothed[0] = data[0]
        
        for t in range(1, len(data)):
            smoothed[t] = alpha * data[t] + (1 - alpha) * smoothed[t-1]
        
        # Generate forecasts
        last_value = smoothed[-1]
        forecasts = np.full(forecast_horizon, last_value)
        
        return forecasts
    
    def holt_winters(self, data: np.ndarray, seasonality: int = 7,
                     alpha: float = 0.2, beta: float = 0.1,
                     gamma: float = 0.1, forecast_horizon: int = 30) -> np.ndarray:
        """
        Holt-Winters triple exponential smoothing with seasonality
        """
        n = len(data)
        
        # Initialize level, trend, and seasonal components
        level = data[0]
        trend = np.mean(data[1:7] - data[:6]) if n > 6 else 0.01
        
        # Simple seasonal indices (weekly pattern)
        seasonal = np.zeros(seasonality)
        for i in range(min(seasonality, n)):
            seasonal[i % seasonality] += data[i]
        seasonal = seasonal / (n // seasonality + 1) if n >= seasonality else np.ones(seasonality)
        seasonal = seasonal / np.mean(seasonal) if np.mean(seasonal) > 0 else seasonal
        
        # Forecast
        forecasts = np.zeros(forecast_horizon)
        for t in range(forecast_horizon):
            forecast = (level + (t + 1) * trend) * seasonal[t % seasonality]
            forecasts[t] = max(forecast, 0)  # Ensure non-negative
        
        return forecasts
    
    def moving_average(self, data: np.ndarray, window: int = 7,
                       forecast_horizon: int = 30) -> np.ndarray:
        """
        Simple moving average forecast
        """
        ma = np.convolve(data, np.ones(window)/window, mode='valid')
        last_ma = ma[-1]
        
        return np.full(forecast_horizon, last_ma)
    
    def predict(self, historical_data: pd.Series, days: int = 30,
                method: str = 'exponential') -> pd.DataFrame:
        """
        Predict future values using specified method
        """
        data = historical_data.values
        
        if method == 'exponential':
            forecasts = self.exponential_smoothing(data, forecast_horizon=days)
        elif method == 'holt_winters':
            forecasts = self.holt_winters(data, forecast_horizon=days)
        else:
            forecasts = self.moving_average(data, forecast_horizon=days)
        
        # Calculate confidence intervals
        residuals = data[1:] - data[:-1]
        residual_std = np.std(residuals)
        
        forecast_dates = pd.date_range(
            start=historical_data.index[-1],
            periods=days + 1,
            freq='D'
        )[1:]
        
        results = []
        for i, (date, pred) in enumerate(zip(forecast_dates, forecasts)):
            results.append({
                'date': date,
                'forecast': pred,
                'lower_bound': pred - 1.96 * residual_std,
                'upper_bound': pred + 1.96 * residual_std
            })
        
        return pd.DataFrame(results)


# Example usage
if __name__ == "__main__":
    from src.data_loader import DataLoader
    
    loader = DataLoader()
    loader.load_all_data().run_all_preprocessing()
    
    # Initialize forecast engine
    engine = PriceForecastEngine(loader.market_data_processed)
    
    # Forecast carbon prices
    forecast = engine.forecast_carbon_prices('voluntary', days=30)
    print(f"\n📈 Carbon Price Forecast (Voluntary Market):")
    print(f"  Current: ₹{forecast['forecast_price'].iloc[0]:.0f}")
    print(f"  30-day forecast: ₹{forecast['forecast_price'].iloc[-1]:.0f}")
    print(f"  Range: ₹{forecast['lower_bound'].iloc[-1]:.0f} - ₹{forecast['upper_bound'].iloc[-1]:.0f}")
    
    # Calculate risk score for a crop
    risk = engine.calculate_risk_score("Rice", "Punjab")
    print(f"\n⚠ Risk Analysis for Rice in Punjab:")
    print(f"  Risk Score: {risk['risk_score']:.2f}")
    print(f"  Risk Level: {risk['risk_level']}")
    for comp, val in risk['components'].items():
        print(f"    {comp}: {val:.2f}")
    
    # Market outlook
    outlook = engine.get_market_outlook("Rice")
    print(f"\n📊 Market Outlook for Rice:")
    print(f"  Outlook: {outlook['outlook']}")
    print(f"  Price Trend: {outlook['price_trend']}")
    print(f"  Message: {outlook['message']}")