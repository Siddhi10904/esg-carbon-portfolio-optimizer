# carbon_trader.py - Carbon credit trading strategy module
"""
Carbon credit valuation and trading strategy module
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


class CarbonTradingStrategy:
    """Carbon credit valuation and trading strategy generator"""
    
    def __init__(self, market_data: pd.DataFrame, predictions: pd.DataFrame):
        """
        Initialize carbon trading strategy module
        
        Args:
            market_data: Market data with carbon prices
            predictions: Performance predictions with carbon credit values
        """
        self.market_data = market_data
        self.predictions = predictions
        
        # Carbon market segments
        self.market_segments = {
            'Premium': {'price_multiplier': 1.2, 'volatility': 0.15},
            'Compliance': {'price_multiplier': 1.0, 'volatility': 0.20},
            'Voluntary': {'price_multiplier': 0.9, 'volatility': 0.25},
            'Limited': {'price_multiplier': 0.8, 'volatility': 0.30},
            'Industrial': {'price_multiplier': 0.85, 'volatility': 0.22},
            'None': {'price_multiplier': 0.0, 'volatility': 0.0}
        }
        
    def calculate_carbon_value(self, 
                              crop_name: str, 
                              carbon_tons: float,
                              market_type: str = 'Voluntary') -> Dict:
        """
        Calculate comprehensive carbon credit value
        
        Args:
            crop_name: Name of the crop
            carbon_tons: Amount of carbon credits in tons
            market_type: Type of carbon market
            
        Returns:
            Dictionary with carbon valuation metrics
        """
        
        # Get market data for this crop
        crop_market = self.market_data[self.market_data['Crop Name'] == crop_name]
        
        if crop_market.empty:
            base_price = 500  # Default price
            market_multiplier = self.market_segments[market_type]['price_multiplier']
        else:
            base_price = crop_market.iloc[0].get('Carbon Credit Price (₹/ton CO2)', 500)
            market_access = crop_market.iloc[0].get('Carbon Market Access', 'Voluntary')
            market_multiplier = self.market_segments.get(market_access, {}).get('price_multiplier', 0.9)
        
        # Calculate base value
        base_value = carbon_tons * base_price
        
        # Apply market premium
        adjusted_value = base_value * market_multiplier
        
        # Calculate risk-adjusted value
        volatility = self.market_segments[market_type]['volatility']
        risk_adjusted_value = adjusted_value * (1 - volatility * 0.5)
        
        # Calculate future value projection (simple linear growth)
        # Assume 8% annual growth in carbon prices
        growth_rate = 0.08
        future_values = {}
        for years in [1, 3, 5]:
            future_values[f'year_{years}'] = adjusted_value * (1 + growth_rate) ** years
        
        return {
            'crop_name': crop_name,
            'carbon_tons': carbon_tons,
            'base_price': base_price,
            'market_type': market_type,
            'market_multiplier': market_multiplier,
            'base_value': base_value,
            'adjusted_value': adjusted_value,
            'risk_adjusted_value': risk_adjusted_value,
            'future_values': future_values,
            'volatility': volatility
        }
    
    def generate_trading_strategy(self, 
                                 portfolio: Dict,
                                 time_horizon: int = 5) -> Dict:
        """
        Generate carbon credit trading strategy for a portfolio
        
        Args:
            portfolio: Portfolio dictionary from optimizer
            time_horizon: Investment horizon in years
            
        Returns:
            Trading strategy recommendations
        """
        
        strategy = {
            'holdings': [],
            'recommendations': [],
            'total_value': 0,
            'projected_values': {}
        }
        
        total_carbon_value = 0
        
        for crop in portfolio['crops']:
            crop_name = crop['crop_name']
            carbon_value = crop['carbon_credit_value']
            carbon_tons = carbon_value / 500  # Approximate conversion
            
            # Get market type for this crop
            crop_market = self.market_data[self.market_data['Crop Name'] == crop_name]
            if not crop_market.empty:
                market_type = crop_market.iloc[0].get('Carbon Market Access', 'Voluntary')
            else:
                market_type = 'Voluntary'
            
            # Calculate valuation
            valuation = self.calculate_carbon_value(crop_name, carbon_tons, market_type)
            strategy['holdings'].append(valuation)
            total_carbon_value += valuation['risk_adjusted_value']
            
            # Generate recommendation based on market type and volatility
            if market_type == 'Premium':
                if valuation['volatility'] < 0.2:
                    rec = 'HOLD - Premium market with low volatility'
                else:
                    rec = 'CONSIDER SELLING - High volatility in premium market'
            elif market_type == 'Compliance':
                rec = 'HOLD - Stable compliance market'
            elif market_type == 'Voluntary':
                if valuation['volatility'] > 0.25:
                    rec = 'SELL - High voluntary market volatility'
                else:
                    rec = 'HOLD - Monitor for better prices'
            elif market_type == 'Limited':
                rec = 'SELL - Limited market access, realize value now'
            else:
                rec = 'NO RECOMMENDATION - Limited market data'
            
            strategy['recommendations'].append({
                'crop': crop_name,
                'recommendation': rec,
                'current_value': valuation['risk_adjusted_value'],
                'projected_1yr': valuation['future_values']['year_1'],
                'projected_3yr': valuation['future_values']['year_3']
            })
        
        strategy['total_value'] = total_carbon_value
        
        # Project total portfolio value
        for year in [1, 3, 5]:
            strategy['projected_values'][f'year_{year}'] = total_carbon_value * (1.08 ** year)
        
        return strategy
    
    def optimize_selling_strategy(self, 
                                 holdings: List[Dict],
                                 risk_tolerance: str = 'moderate') -> Dict:
        """
        Optimize when to sell carbon credits
        
        Args:
            holdings: List of carbon credit holdings
            risk_tolerance: 'low', 'moderate', or 'high'
            
        Returns:
            Optimal selling schedule
        """
        
        # Define risk parameters
        risk_params = {
            'low': {'target_return': 0.05, 'max_volatility': 0.15},
            'moderate': {'target_return': 0.08, 'max_volatility': 0.25},
            'high': {'target_return': 0.12, 'max_volatility': 0.35}
        }
        
        params = risk_params[risk_tolerance]
        
        selling_schedule = []
        total_value = 0
        
        for holding in holdings:
            crop_name = holding['crop_name']
            current_value = holding['risk_adjusted_value']
            future_values = holding['future_values']
            volatility = holding['volatility']
            
            # Decision logic
            if volatility > params['max_volatility']:
                # Too volatile, sell now
                sell_year = 0
                expected_value = current_value
                reason = f"High volatility ({volatility:.2f}) exceeds risk tolerance"
            else:
                # Compare future values
                best_year = 1
                best_value = future_values['year_1']
                
                for year, value in future_values.items():
                    if value > best_value and (year == 'year_1' or year == 'year_3'):
                        best_year = int(year.split('_')[1])
                        best_value = value
                
                # Check if target return is met
                annualized_return = (best_value / current_value) ** (1/best_year) - 1
                
                if annualized_return >= params['target_return']:
                    sell_year = best_year
                    expected_value = best_value
                    reason = f"Target return of {params['target_return']:.1%} achievable in {best_year} year(s)"
                else:
                    sell_year = 0
                    expected_value = current_value
                    reason = f"Projected return {annualized_return:.1%} below target {params['target_return']:.1%}"
            
            selling_schedule.append({
                'crop': crop_name,
                'sell_in_year': sell_year,
                'current_value': current_value,
                'expected_value': expected_value,
                'reason': reason
            })
            
            if sell_year == 0:
                total_value += current_value
            else:
                total_value += expected_value
        
        return {
            'selling_schedule': selling_schedule,
            'total_realized_value': total_value,
            'risk_tolerance': risk_tolerance,
            'strategy_date': datetime.now().strftime('%Y-%m-%d')
        }
    
    def generate_trading_report(self, strategy: Dict) -> str:
        """Generate a formatted trading strategy report"""
        
        report = []
        report.append("=" * 60)
        report.append("Carbon Credit Trading Strategy Report")
        report.append("=" * 60)
        
        report.append(f"\nTotal Portfolio Carbon Value: ₹{strategy['total_value']:,.2f}")
        report.append("\nProjected Portfolio Values:")
        for year, value in strategy['projected_values'].items():
            report.append(f"  {year.replace('_', ' ')}: ₹{value:,.2f}")
        
        report.append("\n" + "-" * 40)
        report.append("Individual Holdings & Recommendations:")
        report.append("-" * 40)
        
        for i, rec in enumerate(strategy['recommendations'], 1):
            report.append(f"\n{i}. {rec['crop']}")
            report.append(f"   Recommendation: {rec['recommendation']}")
            report.append(f"   Current Value: ₹{rec['current_value']:,.2f}")
            report.append(f"   Projected (1 yr): ₹{rec['projected_1yr']:,.2f}")
            report.append(f"   Projected (3 yr): ₹{rec['projected_3yr']:,.2f}")
        
        report.append("\n" + "=" * 60)
        
        return "\n".join(report)


# Example usage
if __name__ == "__main__":
    from data_loader import DataLoader
    from crop_performance import CropPerformancePredictor
    from quantum_portfolio import QuantumPortfolioOptimizer
    
    # Load data
    loader = DataLoader()
    loader.load_all_data().run_all_preprocessing()
    
    # Get predictions
    predictor = CropPerformancePredictor(
        loader.investment_universe,
        loader.practice_variations_processed
    )
    predictions = predictor.evaluate_all_combinations(top_n=100)
    
    # Get portfolio
    optimizer = QuantumPortfolioOptimizer(
        loader.investment_universe,
        predictions
    )
    portfolios = optimizer.optimize()
    best_portfolio = portfolios[0] if portfolios else None
    
    if best_portfolio:
        # Initialize carbon trader
        trader = CarbonTradingStrategy(loader.market_data_processed, predictions)
        
        # Generate trading strategy
        strategy = trader.generate_trading_strategy(best_portfolio)
        
        # Print report
        print(trader.generate_trading_report(strategy))
        
        # Optimize selling strategy for different risk tolerances
        print("\n" + "=" * 60)
        print("Optimal Selling Strategies by Risk Tolerance")
        print("=" * 60)
        
        for risk in ['low', 'moderate', 'high']:
            selling_strategy = trader.optimize_selling_strategy(
                strategy['holdings'], 
                risk_tolerance=risk
            )
            print(f"\n{risk.upper()} RISK TOLERANCE:")
            print(f"Total Realized Value: ₹{selling_strategy['total_realized_value']:,.2f}")
            for item in selling_strategy['selling_schedule'][:3]:  # Show first 3
                print(f"  {item['crop']}: Sell in year {item['sell_in_year']} - {item['reason']}")