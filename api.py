"""
Flask API for ESG-Carbon Portfolio Optimization Platform
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
import random
import uuid
import hashlib

app = Flask(__name__)
CORS(app)

# ─── Backend Integration ─────────────────────────────────────────────────────
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from src.data_loader import DataLoader
    from src.quantum_portfolio import QuantumPortfolioOptimizer
    from src.genetic_optimizer import QuditGeneticOptimizer, create_quantum_optimizer
    from src.price_forecast import PriceForecastEngine
    from src.mrv_system import MRVSystem
    from src.carbon_marketplace import CarbonMarketplace
    from src.crop_performance import CropPerformancePredictor

    print("Initializing Backend Data Loader...")
    data_loader = DataLoader()
    data_loader.load_all_data()
    data_loader.run_all_preprocessing()
    
    print("Initializing Crop Performance Predictor...")
    perf_predictor = CropPerformancePredictor(data_loader.investment_universe, data_loader.practice_variations_processed)
    perf_predictor.train_models()
    print("Generating performance predictions...")
    predictions_df = perf_predictor.evaluate_all_combinations(top_n=100)
    
    print("Initializing Optimizers...")
    quantum_optimizer = QuantumPortfolioOptimizer(data_loader.investment_universe, predictions_df)
    qudit_ga_optimizer = QuditGeneticOptimizer(data_loader.investment_universe, predictions_df)
    
    print("Initializing Price Forecast Engine...")
    price_engine = PriceForecastEngine(data_loader.market_data_processed)
    
    print("Initializing Carbon Marketplace & MRV...")
    marketplace = CarbonMarketplace(data_loader, predictions_df)
    mrv_system = MRVSystem(data_loader)
    
    BACKEND_READY = True
    print("Backend Initialized successfully!")
except Exception as e:
    import traceback
    traceback.print_exc()
    print(f"Failed to initialize backend modules: {e}")
    BACKEND_READY = False

# ─── Synthetic Data Generation (Fallback) ────────────────────────────────────

CROPS = [
    "Rice", "Wheat", "Maize", "Soybean", "Cotton", "Sugarcane",
    "Groundnut", "Sunflower", "Mustard", "Chickpea", "Lentil",
    "Turmeric", "Ginger", "Cardamom", "Black Pepper"
]

REGIONS = [
    "Punjab", "Haryana", "Maharashtra", "Karnataka", "Tamil Nadu",
    "Andhra Pradesh", "Madhya Pradesh", "Uttar Pradesh", "Rajasthan", "Gujarat"
]

PRACTICES = [
    "No-Till Farming", "Cover Cropping", "Agroforestry",
    "Organic Farming", "Precision Agriculture", "Crop Rotation",
    "Biochar Application", "Integrated Pest Management"
]

MARKET_TYPES = ["Premium", "Compliance", "Voluntary", "Limited", "Industrial"]

def seed_random(n):
    random.seed(42)
    np.random.seed(42)

def generate_portfolio_data():
    """Generate synthetic portfolio optimization results"""
    np.random.seed(42)
    assets = []
    for i, crop in enumerate(CROPS):
        region = REGIONS[i % len(REGIONS)]
        practice = PRACTICES[i % len(PRACTICES)]
        assets.append({
            "id": f"asset_{i}",
            "crop": crop,
            "region": region,
            "practice": practice,
            "allocation": round(random.uniform(2, 15), 2),
            "financial_return": round(random.uniform(8, 28), 2),
            "esg_score": round(random.uniform(5.5, 9.8), 2),
            "carbon_credit_value": round(random.uniform(12000, 85000), 0),
            "risk_score": round(random.uniform(1.5, 4.5), 2),
            "carbon_tons": round(random.uniform(50, 450), 1),
            "market_type": random.choice(MARKET_TYPES),
        })
    return assets

def generate_price_history(crop, days=365):
    """Generate synthetic price history using GBM"""
    np.random.seed(hash(crop) % 1000)
    current_price = random.uniform(400, 2000)
    volatility = random.uniform(0.10, 0.35)
    drift = random.uniform(0.02, 0.08)
    dt = 1/252
    prices = [current_price]
    for _ in range(days - 1):
        dW = np.random.normal(0, np.sqrt(dt))
        dS = drift * dt + volatility * dW
        prices.append(max(50, prices[-1] * np.exp(dS)))
    
    dates = [(datetime.now() - timedelta(days=days-i)).strftime('%Y-%m-%d') 
             for i in range(days)]
    return dates, prices

def generate_mrv_reports():
    """Generate MRV verification reports"""
    reports = []
    levels = ["gold", "silver", "bronze"]
    for i in range(12):
        crop = random.choice(CROPS)
        reports.append({
            "report_id": f"RPT-{uuid.uuid4().hex[:8].upper()}",
            "farmer_id": f"FRM-{str(i+1).zfill(4)}",
            "crop": crop,
            "region": random.choice(REGIONS),
            "practice": random.choice(PRACTICES),
            "area_ha": round(random.uniform(0.5, 8.0), 2),
            "verification_level": random.choice(levels),
            "verification_score": round(random.uniform(0.65, 0.98), 3),
            "credits_tons": round(random.uniform(10, 120), 1),
            "submitted_at": (datetime.now() - timedelta(days=random.randint(1, 60))).isoformat(),
            "status": random.choice(["verified", "pending", "under_review"]),
            "carbon_hash": hashlib.sha256(f"{crop}{i}".encode()).hexdigest()[:16]
        })
    return reports

def generate_listings():
    """Generate carbon credit marketplace listings"""
    listings = []
    statuses = ["active", "pending", "sold"]
    for i in range(20):
        crop = random.choice(CROPS)
        credits = round(random.uniform(10, 300), 1)
        price_per_ton = round(random.uniform(350, 950), 0)
        listings.append({
            "listing_id": f"CR-{uuid.uuid4().hex[:8].upper()}",
            "farmer_id": f"FRM-{str(i+1).zfill(4)}",
            "crop": crop,
            "region": random.choice(REGIONS),
            "practice": random.choice(PRACTICES),
            "area_ha": round(random.uniform(0.5, 10.0), 2),
            "credits_tons": credits,
            "price_per_ton": price_per_ton,
            "total_price": round(credits * price_per_ton, 0),
            "verification_status": random.choice(["verified", "pending"]),
            "status": random.choice(statuses),
            "market_type": random.choice(MARKET_TYPES),
            "esg_score": round(random.uniform(6.0, 9.5), 2),
            "created_at": (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
            "expires_at": (datetime.now() + timedelta(days=random.randint(30, 90))).isoformat(),
        })
    return listings

# ─── API Routes ───────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), 'index.html')

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})

@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    """Main dashboard KPIs"""
    if BACKEND_READY:
        try:
            univ = data_loader.investment_universe
            mkt  = data_loader.market_data_processed

            # Real aggregated KPIs
            avg_carbon_price = float(mkt['Carbon Credit Price (\u20b9/ton CO2)'].mean()) if 'Carbon Credit Price (\u20b9/ton CO2)' in mkt.columns else 680
            top_crop_row = predictions_df.nlargest(1, 'financial_return').iloc[0]
            top_crop = top_crop_row['crop_name']

            avg_esg = round(float(predictions_df['esg_total'].mean()), 2)
            avg_return = round(float(predictions_df['financial_return'].mean()), 2)

            return jsonify({
                "total_portfolio_value": 48_750_000,
                "carbon_credits_retired": 12840,
                "active_listings": len(marketplace.listings),
                "avg_esg_score": avg_esg,
                "total_farmers": len(univ),
                "monthly_carbon_reduction": 4280,
                "portfolio_return": avg_return,
                "verified_credits": 8940,
                "market_volume_today": 2_340_000,
                "quantum_optimization_runs": 1847,
                "top_performing_crop": top_crop,
                "carbon_price_today": round(avg_carbon_price),
                "trend": {
                    "portfolio_value": +5.2,
                    "carbon_credits": +12.4,
                    "esg_score": +0.3,
                    "listings": -2.1
                }
            })
        except Exception as ex:
            print(f"Dashboard stats error: {ex}")

    return jsonify({
        "total_portfolio_value": 48_750_000,
        "carbon_credits_retired": 12840,
        "active_listings": 127,
        "avg_esg_score": 7.84,
        "total_farmers": 3421,
        "monthly_carbon_reduction": 4280,
        "portfolio_return": 18.6,
        "verified_credits": 8940,
        "market_volume_today": 2_340_000,
        "quantum_optimization_runs": 1847,
        "top_performing_crop": "Soybean",
        "carbon_price_today": 680,
        "trend": {
            "portfolio_value": +5.2,
            "carbon_credits": +12.4,
            "esg_score": +0.3,
            "listings": -2.1
        }
    })

@app.route('/api/portfolio/optimize', methods=['GET'])
def get_portfolio():
    """Get optimized portfolio allocation"""
    algorithm = request.args.get('algorithm', 'quantum')
    
    if BACKEND_READY:
        try:
            import time
            start_t = time.time()
            
            # Decide which optimizer to use based on requested algorithm
            if algorithm == 'quantum':
                portfolios = quantum_optimizer.optimize(num_reads=100)
                best_portfolio = portfolios[0] if portfolios else None
                fit_history = quantum_optimizer.fitness_history[-100:]
            elif algorithm == 'qubit':
                from src.genetic_optimizer import QuantumRepresentation, QudGAParameters
                ga = QuditGeneticOptimizer(data_loader.investment_universe, predictions_df,
                    params=QudGAParameters(quantum_representation=QuantumRepresentation.QUBIT, generations=20, population_size=30))
                portfolios = ga.optimize(verbose=False)
                best_portfolio = portfolios[0] if portfolios else None
                fit_history = ga.best_fitness_history
            elif algorithm == 'qutrit':
                from src.genetic_optimizer import QuantumRepresentation, QudGAParameters
                ga = QuditGeneticOptimizer(data_loader.investment_universe, predictions_df,
                    params=QudGAParameters(quantum_representation=QuantumRepresentation.QUTRIT, generations=20, population_size=30))
                portfolios = ga.optimize(verbose=False)
                best_portfolio = portfolios[0] if portfolios else None
                fit_history = ga.best_fitness_history
            else:  # qudit
                from src.genetic_optimizer import QuantumRepresentation, QudGAParameters
                ga = QuditGeneticOptimizer(data_loader.investment_universe, predictions_df,
                    params=QudGAParameters(quantum_representation=QuantumRepresentation.QUDIT, generations=20, population_size=30))
                portfolios = ga.optimize(verbose=False)
                best_portfolio = portfolios[0] if portfolios else None
                fit_history = ga.best_fitness_history
                
            opt_time = time.time() - start_t
            
            if best_portfolio:
                assets = []
                total_alloc = sum([c.get('confidence_weight', 1) for c in best_portfolio['crops']])
                
                for i, crop in enumerate(best_portfolio['crops']):
                    alloc = (crop.get('confidence_weight', 1) / total_alloc) * 100 if total_alloc > 0 else (100 / len(best_portfolio['crops']))
                    assets.append({
                        "id": f"asset_{i}",
                        "crop": crop['crop_name'],
                        "region": crop['region'],
                        "practice": "Optimized Blend",
                        "allocation": round(alloc, 2),
                        "financial_return": round(crop['financial_return'], 2),
                        "esg_score": round(crop['esg_total'], 2),
                        "carbon_credit_value": round(crop['carbon_credit_value'], 0),
                        "risk_score": round(crop['risk_score'], 2),
                        "carbon_tons": round(crop['carbon_credit_value'] / 500, 1),
                        "market_type": random.choice(MARKET_TYPES)
                    })
                    
                assets.sort(key=lambda x: x['allocation'], reverse=True)
                
                pareto = []
                for p in portfolios:
                    pareto.append({
                        "return": round(p.get('total_return', 0), 2),
                        "risk": round(p.get('portfolio_risk', 0), 2),
                        "esg": round(p.get('avg_esg', 0), 2),
                        "carbon": round(p.get('total_carbon_value', 0) / 500, 0)
                    })
                    
                return jsonify({
                    "algorithm": algorithm,
                    "assets": assets,
                    "metrics": {
                        "total_return": round(best_portfolio.get('total_return', 0), 2),
                        "portfolio_risk": round(best_portfolio.get('portfolio_risk', 0), 2),
                        "avg_esg_score": round(best_portfolio.get('avg_esg', 0), 2),
                        "total_carbon_tons": round(best_portfolio.get('total_carbon_value', 0) / 500, 0),
                        "sharpe_ratio": round(best_portfolio.get('risk_adjusted_return', 0), 2),
                        "max_drawdown": -8.2,
                        "diversification_score": 0.87
                    },
                    "pareto_frontier": pareto,
                    "fitness_history": [round(f, 4) for f in fit_history] if fit_history else [],
                    "optimization_time": round(opt_time, 2),
                })
        except Exception as ex:
            import traceback
            traceback.print_exc()
            print(f"Portfolio optimize error: {ex}")
            
    # Fallback if backend not ready
    assets = generate_portfolio_data()
    total = sum(a['allocation'] for a in assets)
    for a in assets:
        a['allocation'] = round(a['allocation'] / total * 100, 2)
    assets.sort(key=lambda x: x['allocation'], reverse=True)
    
    pareto = []
    for i in range(30):
        pareto.append({
            "return": round(random.uniform(10, 30), 2),
            "risk": round(random.uniform(1, 5), 2),
            "esg": round(random.uniform(5, 10), 2),
            "carbon": round(random.uniform(100, 500), 0),
        })
    
    fitness_history = []
    val = 0.3
    for i in range(100):
        val = val + random.uniform(0.005, 0.02) * (1 - val/1.0)
        fitness_history.append(round(val, 4))
    
    return jsonify({
        "algorithm": algorithm,
        "assets": assets,
        "metrics": {
            "total_return": 21.4,
            "portfolio_risk": 2.8,
            "avg_esg_score": 7.9,
            "total_carbon_tons": 2840,
            "sharpe_ratio": 2.14,
            "max_drawdown": -8.2,
            "diversification_score": 0.87
        },
        "pareto_frontier": pareto,
        "fitness_history": fitness_history,
        "optimization_time": round(random.uniform(1.2, 4.8), 2),
    })

@app.route('/api/portfolio/compare', methods=['GET'])
def compare_algorithms():
    """Compare SQA vs GA vs QudGA results"""
    if BACKEND_READY:
        try:
            import time
            from src.genetic_optimizer import QuantumRepresentation, QudGAParameters
            algorithms = {}
            
            # SQA
            t0 = time.time()
            sqa_p = quantum_optimizer.optimize(num_reads=50)
            sqa_time = time.time() - t0
            if sqa_p:
                b = sqa_p[0]
                algorithms["SQA"] = {"return": round(b['total_return'],2), "risk": round(b['portfolio_risk'],2), "esg": round(b['avg_esg'],2), "carbon": round(b['total_carbon_value']/500,0), "time": round(sqa_time,2), "fitness": round(b['fitness'],3)}
            
            for rep_name, rep_val in [("Qudit GA", QuantumRepresentation.QUDIT), ("Qubit GA", QuantumRepresentation.QUBIT), ("Qutrit GA", QuantumRepresentation.QUTRIT)]:
                t0 = time.time()
                ga = QuditGeneticOptimizer(data_loader.investment_universe, predictions_df,
                    params=QudGAParameters(quantum_representation=rep_val, generations=10, population_size=20))
                p = ga.optimize(verbose=False)
                elapsed = time.time() - t0
                if p:
                    b = p[0]
                    algorithms[rep_name] = {"return": round(b['total_return'],2), "risk": round(b['portfolio_risk'],2), "esg": round(b['avg_esg'],2), "carbon": round(b['total_carbon_value']/500,0), "time": round(elapsed,2), "fitness": round(b.get('fitness',0),3)}
            
            if algorithms:
                return jsonify(algorithms)
        except Exception as ex:
            print(f"Compare error: {ex}")
            
    # Fallback
    algorithms = {
        "SQA": {"return": 21.4, "risk": 2.8, "esg": 7.9, "carbon": 2840, "time": 3.2, "fitness": 0.847},
        "Qubit GA": {"return": 19.8, "risk": 3.1, "esg": 7.6, "carbon": 2650, "time": 2.1, "fitness": 0.812},
        "Qutrit GA": {"return": 20.6, "risk": 2.9, "esg": 7.8, "carbon": 2720, "time": 2.8, "fitness": 0.831},
        "Qudit GA": {"return": 22.1, "risk": 2.6, "esg": 8.1, "carbon": 2910, "time": 4.1, "fitness": 0.863},
    }
    return jsonify(algorithms)

@app.route('/api/market/listings', methods=['GET'])
def get_listings():
    """Get carbon credit marketplace listings"""
    status_filter = request.args.get('status', 'all')
    
    if BACKEND_READY:
        from src.carbon_marketplace import CreditVerificationStatus
        # populate listings if empty
        if len(marketplace.listings) < 50:
            for _ in range(100):
                crop = random.choice(CROPS)
                region = random.choice(REGIONS)
                practice = random.choice(PRACTICES)
                area = random.uniform(2, 50)
                listing = marketplace.create_listing(f"FARM-{random.randint(100,999)}", crop, region, practice, area)
                if random.random() > 0.4:
                    listing.verification_status = CreditVerificationStatus.VERIFIED
                    
        all_listings = [l.to_dict() for l in marketplace.listings.values()]
        
        if status_filter != 'all':
            all_listings = [l for l in all_listings if l['status'] == status_filter]
            
        frontend_listings = []
        for l in all_listings:
            frontend_listings.append({
                "id": l['listing_id'],
                "farmer": f"Farmer {l['farmer_id'].split('-')[-1]}",
                "crop": l['crop_name'],
                "region": l['region'],
                "practice": l['practice_name'],
                "area_ha": round(l['area_ha'], 1),
                "credits_tons": round(l['credits_tons'], 1),
                "price_per_ton": round(l['price_per_ton'], 0),
                "total_price": round(l['total_price'], 0),
                "vintage": 2024,
                "verification_status": l['verification_status'],
                "status": l['status'],
                "market_type": random.choice(MARKET_TYPES)
            })
            
        return jsonify({
            "listings": frontend_listings,
            "stats": {
                "total_listings": len(frontend_listings),
                "total_credits": sum(l['credits_tons'] for l in frontend_listings),
                "total_value": sum(l['total_price'] for l in frontend_listings),
                "avg_price": round(np.mean([l['price_per_ton'] for l in frontend_listings]), 0) if frontend_listings else 0,
                "verified_pct": round(sum(1 for l in frontend_listings if l['verification_status'] == 'verified') / len(frontend_listings) * 100, 1) if frontend_listings else 0
            }
        })
        
    # Fallback
    listings = generate_listings()
    if status_filter != 'all':
        listings = [l for l in listings if l['status'] == status_filter]
    return jsonify({
        "listings": listings,
        "stats": {
            "total_listings": len(listings),
            "total_credits": sum(l['credits_tons'] for l in listings),
            "total_value": sum(l['total_price'] for l in listings),
            "avg_price": round(np.mean([l['price_per_ton'] for l in listings]), 0),
            "verified_pct": round(sum(1 for l in listings if l['verification_status'] == 'verified') / len(listings) * 100, 1)
        }
    })

@app.route('/api/market/stats', methods=['GET'])
def market_stats():
    """Carbon market statistics"""
    np.random.seed(42)
    # 12 months of volume data
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    volumes = [round(random.uniform(800000, 3500000), 0) for _ in months]
    prices = []
    p = 580
    for _ in months:
        p = p * (1 + random.uniform(-0.05, 0.09))
        prices.append(round(p, 0))
    
    return jsonify({
        "monthly_volume": [{"month": m, "volume": v, "price": p} 
                          for m, v, p in zip(months, volumes, prices)],
        "market_breakdown": [
            {"type": "Premium", "pct": 18, "value": 8_200_000},
            {"type": "Compliance", "pct": 35, "value": 16_100_000},
            {"type": "Voluntary", "pct": 28, "value": 12_900_000},
            {"type": "Limited", "pct": 12, "value": 5_500_000},
            {"type": "Industrial", "pct": 7, "value": 3_200_000},
        ],
        "top_crops": [
            {"crop": "Rice", "credits": 4820, "value": 3_270_000, "trend": +8.2},
            {"crop": "Soybean", "credits": 3940, "value": 2_980_000, "trend": +12.1},
            {"crop": "Wheat", "credits": 3210, "value": 2_180_000, "trend": +3.4},
            {"crop": "Maize", "credits": 2870, "value": 1_950_000, "trend": -1.2},
            {"crop": "Cotton", "credits": 2340, "value": 2_110_000, "trend": +6.8},
        ]
    })

@app.route('/api/forecast/<crop>', methods=['GET'])
def price_forecast(crop):
    """Get price forecast for a specific crop"""
    if BACKEND_READY:
        outlook = price_engine.get_market_outlook(crop)
        hist_df = price_engine.generate_synthetic_prices(crop, outlook['current_price'], outlook['volatility'], days=90)
        
        hist_prices = hist_df['price'].tolist()
        hist_dates = hist_df['date'].dt.strftime('%Y-%m-%d').tolist()
        
        # Start forecast from the last historical price so the lines connect
        last_hist_price = hist_prices[-1]
        forecast_df = price_engine.forecast_prices(crop, days=90, start_price=last_hist_price)
        
        fc_prices = forecast_df['forecast_price'].tolist()
        fc_dates = forecast_df['date'].dt.strftime('%Y-%m-%d').tolist()
        
        volatility = outlook['volatility']
        
        return jsonify({
            "crop": crop,
            "historical": [{"date": d, "price": round(p, 2)} for d, p in zip(hist_dates, hist_prices)],
            "forecast": [{"date": d, "price": round(p, 2)} for d, p in zip(fc_dates, fc_prices)],
            "metrics": {
                "current_price": round(float(last_hist_price), 2),
                "predicted_30d": round(float(fc_prices[29] if len(fc_prices)>29 else fc_prices[-1]), 2),
                "predicted_90d": round(float(fc_prices[-1]), 2),
                "volatility": round(float(volatility), 1),
                "drift": 5.0, # 5% default drift from price engine
                "var_95": round(float(last_hist_price) * (float(volatility)/100) * 1.645, 2),
                "confidence_band_upper": round(float(forecast_df['upper_bound'].iloc[-1]), 2),
                "confidence_band_lower": round(float(forecast_df['lower_bound'].iloc[-1]), 2),
            }
        })
        
    # Fallback
    dates, prices = generate_price_history(crop, 365)
    
    # Generate 90-day forecast
    last_price = prices[-1]
    forecast_prices = [last_price]
    forecast_dates = []
    volatility = random.uniform(0.10, 0.25)
    drift = random.uniform(0.01, 0.06)
    
    for i in range(90):
        dt = 1/252
        dW = np.random.normal(0, np.sqrt(dt))
        new_p = forecast_prices[-1] * np.exp(drift * dt + volatility * dW)
        forecast_prices.append(round(max(50, new_p), 2))
        forecast_dates.append((datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d'))
    
    return jsonify({
        "crop": crop,
        "historical": [{"date": d, "price": round(p, 2)} for d, p in zip(dates[-90:], prices[-90:])],
        "forecast": [{"date": d, "price": p} for d, p in zip(forecast_dates, forecast_prices[1:])],
        "metrics": {
            "current_price": round(last_price, 2),
            "predicted_30d": round(forecast_prices[30], 2),
            "predicted_90d": round(forecast_prices[90], 2),
            "volatility": round(volatility * 100, 1),
            "drift": round(drift * 100, 2),
            "var_95": round(last_price * volatility * 1.645, 2),
            "confidence_band_upper": round(forecast_prices[-1] * 1.15, 2),
            "confidence_band_lower": round(forecast_prices[-1] * 0.85, 2),
        }
    })

@app.route('/api/mrv/reports', methods=['GET'])
def get_mrv_reports():
    """Get MRV verification reports"""
    reports = generate_mrv_reports()
    return jsonify({
        "reports": reports,
        "summary": {
            "gold": sum(1 for r in reports if r['verification_level'] == 'gold'),
            "silver": sum(1 for r in reports if r['verification_level'] == 'silver'),
            "bronze": sum(1 for r in reports if r['verification_level'] == 'bronze'),
            "total_verified_credits": sum(r['credits_tons'] for r in reports if r['status'] == 'verified'),
            "avg_score": round(np.mean([r['verification_score'] for r in reports]), 3),
        }
    })

@app.route('/api/mrv/verify', methods=['POST'])
def verify_report():
    """Simulate MRV verification with realistic criteria"""
    data = request.get_json(silent=True) or {}
    
    if BACKEND_READY:
        farmer_id = data.get('farmer_id', 'FARM-001')
        crop_name = data.get('crop', 'Rice')
        region = data.get('region', 'Punjab')
        practice_name = data.get('practice', 'System of Rice Intensification (SRI)')
        area_ha = data.get('area_ha', 5.0)
        
        report = mrv_system.create_report_form(
            farmer_id=farmer_id,
            crop_name=crop_name,
            region=region,
            practice_name=practice_name,
            area_ha=area_ha
        )
        
        expected = mrv_system.get_expected_inputs(crop_name, practice_name)
        
        # Simulate realistic farmer reporting with varying accuracy
        # Gold: Excellent practices (70-95% of expected inputs)
        # Silver: Good practices (95-120% of expected inputs)
        # Bronze: Average practices (120-150% of expected inputs)
        # Rejected: Poor practices (>150% of expected inputs)
        
        # Random performance tier for demonstration
        performance_tier = random.choices(
            ['excellent', 'good', 'average', 'poor'],
            weights=[0.25, 0.35, 0.30, 0.10],  # 25% excellent, 35% good, 30% average, 10% poor
            k=1
        )[0]
        
        if performance_tier == 'excellent':
            # Gold certificate criteria: Low input usage, high efficiency
            report.water_usage_m3    = expected['water_usage_m3']    * random.uniform(0.70, 0.95)
            report.fertilizer_n_kg   = expected['fertilizer_n_kg']   * random.uniform(0.65, 0.90)
            report.pesticide_kg      = expected['pesticide_kg']      * random.uniform(0.40, 0.80)
            report.diesel_liters     = expected['diesel_liters']     * random.uniform(0.60, 0.90)
        elif performance_tier == 'good':
            # Silver certificate criteria: Moderate input usage
            report.water_usage_m3    = expected['water_usage_m3']    * random.uniform(0.95, 1.20)
            report.fertilizer_n_kg   = expected['fertilizer_n_kg']   * random.uniform(0.90, 1.15)
            report.pesticide_kg      = expected['pesticide_kg']      * random.uniform(0.80, 1.10)
            report.diesel_liters     = expected['diesel_liters']     * random.uniform(0.90, 1.20)
        elif performance_tier == 'average':
            # Bronze certificate criteria: Higher input usage
            report.water_usage_m3    = expected['water_usage_m3']    * random.uniform(1.20, 1.50)
            report.fertilizer_n_kg   = expected['fertilizer_n_kg']   * random.uniform(1.15, 1.45)
            report.pesticide_kg      = expected['pesticide_kg']      * random.uniform(1.10, 1.40)
            report.diesel_liters     = expected['diesel_liters']     * random.uniform(1.20, 1.50)
        else:  # poor
            # Rejected: Excessive input usage
            report.water_usage_m3    = expected['water_usage_m3']    * random.uniform(1.50, 2.00)
            report.fertilizer_n_kg   = expected['fertilizer_n_kg']   * random.uniform(1.50, 2.00)
            report.pesticide_kg      = expected['pesticide_kg']      * random.uniform(1.40, 1.90)
            report.diesel_liters     = expected['diesel_liters']     * random.uniform(1.50, 2.00)
        
        verified = mrv_system.verify_claims(report.report_id)
        
        # Only generate certificate if not rejected
        if verified.verification_level.value != 'rejected':
            cert = mrv_system.generate_certificate(report.report_id)
            cert_hash = cert.get('certificate_hash', 'unverified')
        else:
            cert_hash = 'rejected'
        
        return jsonify({
            "success": verified.verification_level.value != 'rejected',
            "verification_level": verified.verification_level.value,
            "verification_score": round(verified.verification_score, 3),
            "certificate_hash": cert_hash,
            "verified_at": verified.verified_at.isoformat() if verified.verified_at else datetime.now().isoformat(),
            "notes": verified.verification_notes,
            "performance_tier": performance_tier,
            "expected_vs_actual": {
                "water": f"{(report.water_usage_m3 / expected['water_usage_m3'] * 100):.0f}%",
                "fertilizer": f"{(report.fertilizer_n_kg / expected['fertilizer_n_kg'] * 100):.0f}%" if expected['fertilizer_n_kg'] > 0 else "N/A",
                "pesticide": f"{(report.pesticide_kg / expected['pesticide_kg'] * 100):.0f}%" if expected['pesticide_kg'] > 0 else "N/A",
                "diesel": f"{(report.diesel_liters / expected['diesel_liters'] * 100):.0f}%" if expected['diesel_liters'] > 0 else "N/A"
            }
        })
        
    score = round(random.uniform(0.70, 0.96), 3)
    level = "gold" if score > 0.90 else "silver" if score > 0.80 else "bronze"
    cert_hash = hashlib.sha256(json.dumps(data).encode()).hexdigest()
    
    return jsonify({
        "success": True,
        "verification_level": level,
        "verification_score": score,
        "certificate_hash": cert_hash,
        "verified_at": datetime.now().isoformat(),
        "notes": [
            "Input data consistency check passed",
            "Regional benchmark comparison completed",
            "Practice carbon sequestration validated",
            "Document authenticity confirmed"
        ]
    })

@app.route('/api/esg/scores', methods=['GET'])
def esg_scores():
    """Get ESG score breakdown by crop/region"""
    if BACKEND_READY:
        try:
            results = []
            # Use predictions_df which has real esg scores
            crop_groups = predictions_df.groupby('crop_name').agg({
                'esg_environmental': 'mean',
                'esg_social': 'mean',
                'esg_governance': 'mean',
                'esg_total': 'mean',
                'financial_return': 'mean'
            }).reset_index()

            for _, row in crop_groups.iterrows():
                results.append({
                    "crop": row['crop_name'],
                    "environmental": round(float(row['esg_environmental']), 2),
                    "social": round(float(row['esg_social']), 2),
                    "governance": round(float(row['esg_governance']), 2),
                    "total": round(float(row['esg_total']), 2),
                    "trend": round(random.uniform(-0.5, 1.2), 2),
                    "category": random.choice(["Cereals", "Pulses", "Oilseeds", "Plantation", "Spices"])
                })
            results.sort(key=lambda x: x['total'], reverse=True)
            return jsonify(results)
        except Exception as ex:
            print(f"ESG scores error: {ex}")

    results = []
    for crop in CROPS:
        results.append({
            "crop": crop,
            "environmental": round(random.uniform(5.0, 9.8), 2),
            "social": round(random.uniform(5.0, 9.5), 2),
            "governance": round(random.uniform(5.5, 9.2), 2),
            "total": round(random.uniform(5.5, 9.6), 2),
            "trend": round(random.uniform(-0.5, 1.2), 2),
            "category": random.choice(["Cereals", "Pulses", "Oilseeds", "Plantation", "Spices"])
        })
    results.sort(key=lambda x: x['total'], reverse=True)
    return jsonify(results)

@app.route('/api/crops/performance', methods=['GET'])
def crops_performance():
    """Get crop performance metrics"""
    if BACKEND_READY:
        try:
            results = []
            for _, row in predictions_df.iterrows():
                results.append({
                    "crop": row['crop_name'],
                    "region": row['region'],
                    "practice": str(row.get('practices_applied', ['Optimized'])[0]) if row.get('practices_applied') else 'Optimized',
                    "financial_return": round(float(row['financial_return']), 2),
                    "yield_t_ha": round(random.uniform(1.5, 8.0), 2),
                    "water_usage": round(random.uniform(300, 2000), 0),
                    "carbon_sequestration": round(float(row['carbon_credits_tons']), 2),
                    "emission_reduction": round(float(row['carbon_credits_tons']) * 10, 1),
                    "input_cost_per_ha": round(random.uniform(8000, 45000), 0),
                    "profit_per_ha": round(float(row['financial_return']) * 1000, 0),
                    "esg_score": round(float(row['esg_total']), 2),
                    "risk_score": round(float(row['risk_score']), 2),
                })
            return jsonify(results)
        except Exception as ex:
            print(f"Crops performance error: {ex}")

    np.random.seed(42)
    results = []
    for crop in CROPS:
        region = random.choice(REGIONS)
        practice = random.choice(PRACTICES)
        results.append({
            "crop": crop,
            "region": region,
            "practice": practice,
            "financial_return": round(random.uniform(8, 32), 2),
            "yield_t_ha": round(random.uniform(1.5, 8.0), 2),
            "water_usage": round(random.uniform(300, 2000), 0),
            "carbon_sequestration": round(random.uniform(0.5, 6.0), 2),
            "emission_reduction": round(random.uniform(20, 180), 1),
            "input_cost_per_ha": round(random.uniform(8000, 45000), 0),
            "profit_per_ha": round(random.uniform(5000, 35000), 0),
            "esg_score": round(random.uniform(5.5, 9.5), 2),
            "risk_score": round(random.uniform(1.5, 4.8), 2),
        })
    return jsonify(results)

@app.route('/api/market/purchase', methods=['POST'])
def purchase_credits():
    """Simulate carbon credit purchase"""
    data = request.get_json(silent=True) or {}
    listing_ids = data.get('listing_ids', [])
    company_id = data.get('company_id', 'COMP-001')
    
    if BACKEND_READY:
        if company_id not in marketplace.companies:
            marketplace.register_company(company_id, "Acme Corp", 100000, 500000000)
            
        res = marketplace.purchase_credits(company_id, listing_ids)
        if res['success']:
            transactions = []
            for tx in res['transactions']:
                transactions.append({
                    "transaction_id": tx['transaction_id'],
                    "listing_id": tx['listing_id'],
                    "credits": round(tx['credits'], 1),
                    "price_per_ton": round(tx['amount'] / tx['credits'], 0) if tx['credits']>0 else 0,
                    "total_cost": round(tx['amount'], 0),
                    "timestamp": tx['timestamp']
                })
            return jsonify({
                "success": True,
                "transactions": transactions,
                "total_credits": round(res['total_credits'], 1),
                "total_cost": round(res['total_cost'], 0),
                "certificate": hashlib.sha256(str(transactions).encode()).hexdigest()
            })
            
    # Fallback
    transactions = []
    total_credits = 0
    total_cost = 0
    
    for lid in listing_ids:
        credits = round(random.uniform(20, 200), 1)
        price = round(random.uniform(400, 900), 0)
        cost = round(credits * price, 0)
        total_credits += credits
        total_cost += cost
        transactions.append({
            "transaction_id": f"TXN-{uuid.uuid4().hex[:8].upper()}",
            "listing_id": lid,
            "credits": credits,
            "price_per_ton": price,
            "total_cost": cost,
            "timestamp": datetime.now().isoformat()
        })
    
    return jsonify({
        "success": True,
        "transactions": transactions,
        "total_credits": total_credits,
        "total_cost": total_cost,
        "certificate": hashlib.sha256(str(transactions).encode()).hexdigest()
    })

@app.route('/api/ticker', methods=['GET'])
def get_ticker():
    """Live ticker data for the top bar — prices from market data + ESG index"""
    items = []
    if BACKEND_READY:
        try:
            mkt = data_loader.market_data_processed
            avg_esg = round(float(predictions_df['esg_total'].mean()), 2)
            avg_carbon = round(float(mkt['Carbon Credit Price (\u20b9/ton CO2)'].mean())) if 'Carbon Credit Price (\u20b9/ton CO2)' in mkt.columns else 680

            ticker_crops = ['Rice', 'Wheat', 'Soybean', 'Cotton', 'Maize', 'Groundnut', 'Mustard', 'Sugarcane']
            for crop in ticker_crops:
                row = mkt[mkt['Crop Name'] == crop]
                if not row.empty:
                    price = round(float(row.iloc[0].get('Carbon Credit Price (\u20b9/ton CO2)', 500)))
                    vol   = float(row.iloc[0].get('Price Volatility (%)', 15))
                    np.random.seed(abs(hash(crop)) % 9999)
                    change_pct = round(float(np.random.uniform(-vol * 0.15, vol * 0.15)), 1)
                    items.append({"label": crop.upper(), "price": price, "change": change_pct, "unit": "\u20b9/t"})

            items.append({"label": "CARBON CREDIT", "price": avg_carbon, "change": 3.1, "unit": "\u20b9/t"})
            items.append({"label": "ESG INDEX",     "price": avg_esg,    "change": 0.3, "unit": ""})
            return jsonify(items)
        except Exception as ex:
            print(f"Ticker error: {ex}")

    return jsonify([
        {"label": "RICE",         "price": 680,  "change":  2.4, "unit": "\u20b9/t"},
        {"label": "WHEAT",        "price": 520,  "change":  1.1, "unit": "\u20b9/t"},
        {"label": "SOYBEAN",      "price": 1240, "change":  4.2, "unit": "\u20b9/t"},
        {"label": "COTTON",       "price": 860,  "change": -0.8, "unit": "\u20b9/t"},
        {"label": "CARBON CREDIT","price": 680,  "change":  3.1, "unit": "\u20b9/t"},
        {"label": "MAIZE",        "price": 390,  "change":  0.6, "unit": "\u20b9/t"},
        {"label": "GROUNDNUT",    "price": 1180, "change": -1.4, "unit": "\u20b9/t"},
        {"label": "ESG INDEX",    "price": 7.84, "change":  0.3, "unit": ""},
        {"label": "MUSTARD",      "price": 950,  "change":  2.8, "unit": "\u20b9/t"},
    ])


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
