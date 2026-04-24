# crop_performance.py - Crop performance prediction model
"""
Crop performance prediction module using ensemble methods
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')


class CropPerformancePredictor:
    """Predicts financial, ESG, and risk metrics for crop-region-practice combinations"""
    
    def __init__(self, investment_universe: pd.DataFrame, practices_df: pd.DataFrame):
        self.universe = investment_universe
        self.practices = practices_df
        
        # Models for different targets
        self.financial_model = None
        self.esg_model = None
        self.risk_model = None
        self.carbon_model = None
        
        self.scaler = StandardScaler()
        self.is_trained = False
        
    def prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """Prepare feature matrix for prediction"""
        feature_cols = [
            # Market features
            'Price Volatility (%)',
            'Export Volume (tons/year)',
            'Domestic Demand (million tons)',
            'carbon_market_multiplier',
            
            # Regional features
            'Yield Multiplier',
            'Emission Multiplier',
            'Water Stress Factor',
            'Soil Health Index (1-10)',
            'Market Access Score (1-10)',
            'Infrastructure Score (1-10)',
            'Climate Risk Score (1-5)',
            'Production Share (%)',
            
            # Crop features
            'growing_days_avg',
            
            # Input features
            'N (kg/ha)',
            'P2O5 (kg/ha)',
            'K2O (kg/ha)',
            'Pesticide (kg ai/ha)',
            'Diesel (L/ha)',
            'Electricity (kWh/ha)',
            'Water (m³/ha)',
            'Labor (person-days/ha)',
            'input_cost_per_ha',
            
            # Emission features
            'Farm Production (kg CO2-eq/kg)',
            'Processing (kg CO2-eq/kg)',
            'Transport (kg CO2-eq/kg/100km)'
        ]
        
        # Select only available columns
        available_cols = [col for col in feature_cols if col in df.columns]
        X = df[available_cols].fillna(0).values
        
        return X
    
    def calculate_financial_return(self, row: pd.Series, practice_effects: Dict = None) -> float:
        """Calculate expected financial return for a crop-region combination"""
        # Base yield
        base_yield = row.get('Typical Yield (t/ha)_avg', 2.5)  # Default 2.5 t/ha
        
        # Apply yield multiplier from region
        adjusted_yield = base_yield * row.get('Yield Multiplier', 1.0)
        
        # Apply practice effects
        if practice_effects and 'yield_impact' in practice_effects:
            adjusted_yield *= (1 + practice_effects['yield_impact'] / 100)
        
        # Price
        base_price = row.get('Avg Market Price (₹/kg)_avg', 30) * 1000  # Convert to ₹/ton
        msp_price = row.get('MSP_2023_24', 0) * 10  # Convert quintal to ton
        
        # Use higher of MSP or market price
        price_per_ton = max(base_price, msp_price)
        
        # Calculate revenue
        revenue = adjusted_yield * price_per_ton
        
        # Costs
        base_cost = row.get('input_cost_per_ha', 50000)
        
        # Add post-harvest costs
        transport_cost = row.get('Transport Cost (₹/ton/km)', 2.5) * 100  # Assume 100km
        storage_cost = row.get('Storage Cost (₹/ton/month)', 250) * 2  # 2 months storage
        processing_cost = row.get('Processing Cost (₹/ton)', 1000)
        apmc_fee = revenue * (row.get('APMC Fee (%)', 1.5) / 100)
        insurance = revenue * (row.get('Insurance Premium (%)', 2) / 100)
        
        # Apply practice cost impact
        if practice_effects and 'cost_impact' in practice_effects:
            base_cost += practice_effects['cost_impact']
        
        total_cost = (base_cost + 
                     (adjusted_yield * (transport_cost + storage_cost + processing_cost)) +
                     apmc_fee + insurance)
        
        # Net profit
        net_profit = revenue - total_cost
        
        # Return on Investment (ROI)
        roi = net_profit / total_cost if total_cost > 0 else 0
        
        return roi
    
    def calculate_esg_score(self, row: pd.Series, practice_effects: Dict = None) -> Dict[str, float]:
        """Calculate ESG score components"""
        
        # Environmental Score (E)
        base_emission = row.get('Farm Production (kg CO2-eq/kg)', 1.0)
        
        # Apply emission multiplier from region
        adjusted_emission = base_emission * row.get('Emission Multiplier', 1.0)
        
        # Apply practice effects
        if practice_effects and 'emission_multiplier' in practice_effects:
            adjusted_emission *= practice_effects['emission_multiplier']
        
        # Lower emissions are better
        env_score = 10 * np.exp(-adjusted_emission / 2)  # Scale 0-10
        
        # Add water efficiency
        water_stress = row.get('Water Stress Factor', 0.5)
        water_savings = practice_effects.get('water_savings', 0) if practice_effects else 0
        water_efficiency = 10 * (1 - water_stress * (1 - water_savings/100))
        
        # Add soil health
        soil_health = row.get('Soil Health Index (1-10)', 5)
        
        # Carbon sequestration
        carbon_seq = practice_effects.get('carbon_seq', 0) if practice_effects else 0
        carbon_score = min(10, carbon_seq / 200)  # 2000 kg CO2/ha = 10 points
        
        env_score = 0.3 * env_score + 0.3 * water_efficiency + 0.2 * soil_health + 0.2 * carbon_score
        
        # Social Score (S)
        labor_days = row.get('Labor (person-days/ha)', 50)
        labor_cost = row.get('Labor Cost Index (₹/day)', 300)
        
        # More labor days and higher wages contribute to social score
        social_score = min(10, (labor_days / 50) * (labor_cost / 300) * 5)
        
        # Market access as proxy for farmer prosperity
        market_access = row.get('Market Access Score (1-10)', 5)
        social_score = 0.6 * social_score + 0.4 * market_access
        
        # Governance Score (G)
        carbon_market = row.get('carbon_market_multiplier', 0.5)
        infrastructure = row.get('Infrastructure Score (1-10)', 5)
        
        # Better market access and infrastructure indicate better governance
        governance_score = 5 * carbon_market + 0.5 * infrastructure
        
        return {
            'environmental': env_score,
            'social': social_score,
            'governance': governance_score,
            'total': (env_score + social_score + governance_score) / 3
        }
    
    def calculate_risk_score(self, row: pd.Series, practice_effects: Dict = None) -> float:
        """Calculate overall risk score (higher = more risky)"""
        
        # Market risk
        price_volatility = row.get('Price Volatility (%)', 20) / 100
        
        # Climate risk
        climate_risk = row.get('Climate Risk Score (1-5)', 3) / 5
        
        # Water risk
        water_stress = row.get('Water Stress Factor', 0.5)
        
        # Yield variability (proxy using climate risk and soil health)
        soil_health = row.get('Soil Health Index (1-10)', 5)
        yield_risk = (climate_risk + (1 - soil_health/10)) / 2
        
        # Practice risk (some practices increase risk, others decrease)
        practice_risk_modifier = 1.0
        if practice_effects:
            # Practices with negative yield impact increase risk
            if practice_effects.get('yield_impact', 0) < 0:
                practice_risk_modifier *= 1.2
            # Practices that save water reduce risk in water-stressed areas
            if practice_effects.get('water_savings', 0) > 0 and water_stress > 0.6:
                practice_risk_modifier *= 0.9
        
        # Combined risk score (0-1 scale, higher = more risky)
        risk_score = (0.3 * price_volatility + 
                     0.3 * climate_risk + 
                     0.2 * water_stress + 
                     0.2 * yield_risk) * practice_risk_modifier
        
        return risk_score
    
    def calculate_carbon_credits(self, row: pd.Series, practice_effects: Dict = None) -> float:
        """Calculate expected carbon credits per hectare"""
        
        # Baseline carbon potential
        baseline_credits = abs(row.get('Carbon Credit Potential (kg CO2-eq/ha)', 0)) / 1000  # Convert to tons
        
        # Add practice carbon sequestration
        practice_credits = practice_effects.get('carbon_credits', 0) if practice_effects else 0
        
        total_credits = baseline_credits + practice_credits
        
        # Apply carbon market multiplier for pricing
        carbon_price = row.get('Carbon Credit Price (₹/ton CO2)', 500)
        market_multiplier = row.get('carbon_market_multiplier', 0.5)
        
        credit_value = total_credits * carbon_price * market_multiplier
        
        return credit_value
    
    def train_models(self):
        """Train ML models for prediction (if historical data available)"""
        # For now, we'll use rule-based calculations
        # In production, you'd train on historical data
        
        self.is_trained = True
        print("Performance predictor initialized with rule-based models")
        
    def predict_performance(self, crop_region_row: pd.Series, 
                           practices: List[str] = None) -> Dict:
        """Predict performance for a crop-region with optional practices"""
        
        # Aggregate practice effects
        practice_effects = {}
        if practices:
            for practice_name in practices:
                practice = self.practices[self.practices['Practice Name'] == practice_name]
                if not practice.empty:
                    p = practice.iloc[0]
                    # Accumulate effects (simplified - in reality, effects are non-linear)
                    practice_effects['emission_multiplier'] = practice_effects.get('emission_multiplier', 1.0) * p['Emission Multiplier']
                    practice_effects['yield_impact'] = practice_effects.get('yield_impact', 0) + p['Yield Impact (%)']
                    practice_effects['cost_impact'] = practice_effects.get('cost_impact', 0) + p['Cost Impact (₹/ha)']
                    practice_effects['water_savings'] = practice_effects.get('water_savings', 0) + p['Water Savings (%)']
                    practice_effects['carbon_seq'] = practice_effects.get('carbon_seq', 0) + p['Soil Carbon Sequestration (kg CO2-eq/ha/yr)']
                    practice_effects['carbon_credits'] = practice_effects.get('carbon_credits', 0) + p['Carbon Credit Potential (t CO2-eq/ha)']
        
        # Calculate metrics
        financial_return = self.calculate_financial_return(crop_region_row, practice_effects)
        esg_scores = self.calculate_esg_score(crop_region_row, practice_effects)
        risk_score = self.calculate_risk_score(crop_region_row, practice_effects)
        carbon_credits = self.calculate_carbon_credits(crop_region_row, practice_effects)
        
        # Calculate Sharpe-like ratio (return per unit risk)
        risk_adjusted_return = financial_return / (risk_score + 0.01)  # Avoid division by zero
        
        return {
            'crop_id': crop_region_row['Crop ID'],
            'crop_name': crop_region_row['Crop Name'],
            'region': crop_region_row['Region/State'],
            'financial_return': financial_return,
            'esg_environmental': esg_scores['environmental'],
            'esg_social': esg_scores['social'],
            'esg_governance': esg_scores['governance'],
            'esg_total': esg_scores['total'],
            'risk_score': risk_score,
            'carbon_credits_tons': carbon_credits / 500,  # Convert value to tons (approx)
            'carbon_credit_value': carbon_credits,
            'risk_adjusted_return': risk_adjusted_return,
            'practices_applied': practices if practices else []
        }
    
    def evaluate_all_combinations(self, top_n: int = 1000) -> pd.DataFrame:
        """Evaluate all crop-region combinations (optionally with top practices)"""
        results = []
        
        for idx, row in self.universe.iterrows():
            # Get top 3 most adopted practices for this crop
            crop_name = row['Crop Name']
            compatible = self.practices[
                (self.practices['Crop Applicability'].str.contains('All', na=False)) |
                (self.practices['Crop Applicability'].str.contains(crop_name, na=False, case=False))
            ].nlargest(3, 'Adoption Rate (%)')
            
            practice_names = compatible['Practice Name'].tolist() if not compatible.empty else []
            
            # Evaluate with best practice combo
            perf = self.predict_performance(row, practice_names[:2])  # Use top 2 practices
            results.append(perf)
        
        results_df = pd.DataFrame(results)
        return results_df.nlargest(top_n, 'risk_adjusted_return')


# Example usage
if __name__ == "__main__":
    from data_loader import DataLoader
    
    # Load data
    loader = DataLoader()
    loader.load_all_data().run_all_preprocessing()
    
    # Initialize predictor
    predictor = CropPerformancePredictor(
        loader.investment_universe,
        loader.practice_variations_processed
    )
    
    # Evaluate top combinations
    top_combinations = predictor.evaluate_all_combinations(top_n=20)
    print("\nTop 20 Crop-Region Combinations by Risk-Adjusted Return:")
    print(top_combinations[['crop_name', 'region', 'financial_return', 
                           'esg_total', 'risk_score', 'carbon_credit_value']].head(10))