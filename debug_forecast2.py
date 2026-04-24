import sys, os, traceback, json
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from src.data_loader import DataLoader
from src.price_forecast import PriceForecastEngine

print("Loading data...")
data_loader = DataLoader()
data_loader.load_all_data()
data_loader.run_all_preprocessing()

price_engine = PriceForecastEngine(data_loader.market_data_processed)

crop = "Rice"
print(f"\nTesting forecast for: {crop}")

try:
    outlook = price_engine.get_market_outlook(crop)
    print("  get_market_outlook OK:", list(outlook.keys()))
    print("  current_price type:", type(outlook['current_price']), "=", outlook['current_price'])
    print("  volatility type:", type(outlook['volatility']), "=", outlook['volatility'])

    forecast_df = price_engine.forecast_prices(crop, days=90)
    print("  forecast_prices OK, shape:", forecast_df.shape)

    hist_df = price_engine.generate_synthetic_prices(crop, outlook['current_price'], outlook['volatility'], days=90)
    print("  generate_synthetic_prices OK, shape:", hist_df.shape)

    hist_prices = hist_df['price'].tolist()
    hist_dates  = hist_df['date'].dt.strftime('%Y-%m-%d').tolist()
    fc_prices   = forecast_df['forecast_price'].tolist()
    fc_dates    = forecast_df['date'].dt.strftime('%Y-%m-%d').tolist()

    last_price  = hist_prices[-1]
    volatility  = outlook['volatility']

    payload = {
        "crop": crop,
        "historical": [{"date": d, "price": round(float(p), 2)} for d, p in zip(hist_dates, hist_prices)],
        "forecast":   [{"date": d, "price": round(float(p), 2)} for d, p in zip(fc_dates, fc_prices)],
        "metrics": {
            "current_price":          round(float(last_price), 2),
            "predicted_30d":          round(float(fc_prices[29] if len(fc_prices) > 29 else fc_prices[-1]), 2),
            "predicted_90d":          round(float(fc_prices[-1]), 2),
            "volatility":             round(float(volatility), 1),
            "drift":                  5.0,
            "var_95":                 round(float(last_price) * (float(volatility) / 100) * 1.645, 2),
            "confidence_band_upper":  round(float(forecast_df['upper_bound'].iloc[-1]), 2),
            "confidence_band_lower":  round(float(forecast_df['lower_bound'].iloc[-1]), 2),
        }
    }

    # Try JSON serialisation
    s = json.dumps(payload)
    print("\n  JSON serialisation OK! Length:", len(s))

except Exception as e:
    traceback.print_exc()
    print("\nFAILED:", e)
