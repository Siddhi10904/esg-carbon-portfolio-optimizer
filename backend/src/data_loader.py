# src/data_loader.py - Data loading and preprocessing
"""
Data loader module for ESG-Carbon Portfolio Optimization System
"""

import sys
import pandas as pd
import numpy as np
import re
from pathlib import Path
from src.config import DATA_FILES  # Updated import


class DataLoader:
    """Loads and preprocesses all datasets for the optimization system"""
    
    def __init__(self):
        self.crop_master = None
        self.market_data = None
        self.input_norms = None
        self.baseline_emission = None
        self.practice_variations = None
        self.regional_adjustments = None
        
        # Processed data
        self.crops_df = None
        self.practices_df = None
        self.regional_df = None
        self.investment_universe = None
        
        # Processed versions
        self.crop_master_processed = None
        self.market_data_processed = None
        self.input_norms_processed = None
        self.baseline_emission_processed = None
        self.practice_variations_processed = None
        self.regional_adjustments_processed = None
        
    def load_all_data(self):
        """Load all Excel files"""
        print("Loading datasets...")
        
        try:
            # Load crop master
            self.crop_master = pd.read_excel(DATA_FILES['crop_master'], sheet_name=0)
            print(f"[OK] Loaded crop master: {len(self.crop_master)} crops")
            
            # Load market data
            self.market_data = pd.read_excel(DATA_FILES['market_data'], sheet_name=0)
            print(f"[OK] Loaded market data: {len(self.market_data)} crops")
            
            # Load input norms
            self.input_norms = pd.read_excel(DATA_FILES['input_norms'], sheet_name=0)
            print(f"[OK] Loaded input norms: {len(self.input_norms)} crops")
            
            # Load baseline emission
            self.baseline_emission = pd.read_excel(DATA_FILES['baseline_emission'], sheet_name=0)
            print(f"[OK] Loaded baseline emission: {len(self.baseline_emission)} crops")
            
            # Load practice variations
            self.practice_variations = pd.read_excel(DATA_FILES['practice_variations'], sheet_name=0)
            print(f"[OK] Loaded practice variations: {len(self.practice_variations)} practices")
            
            # Load regional adjustments
            self.regional_adjustments = pd.read_excel(DATA_FILES['regional_adjustments'], sheet_name=0)
            print(f"[OK] Loaded regional adjustments: {len(self.regional_adjustments)} records")
            
            print("All datasets loaded successfully!\n")
            
        except FileNotFoundError as e:
            print(f"[ERROR] Error loading file: {e}")
            print("Please ensure all Excel files are in the 'data' folder:")
            for file in DATA_FILES.values():
                print(f"  - {file}")
            raise
            
        return self
    
    # ... rest of the class remains exactly the same ...
    # (keep all the preprocessing methods as they were)
    
    def preprocess_numeric_ranges(self, df: pd.DataFrame, column: str) -> pd.DataFrame:
        """Convert string ranges like '1200-2000' to average values"""
        def parse_range(value):
            if pd.isna(value):
                return np.nan
            if isinstance(value, (int, float)):
                return float(value)
            
            # Handle date strings that might be misinterpreted
            if isinstance(value, str) and ('-' in value) and not any(c.isalpha() for c in value):
                # Check if it's a date-like pattern (YYYY-MM-DD)
                if re.match(r'\d{4}-\d{2}-\d{2}', value):
                    return np.nan
                
                parts = value.split('-')
                if len(parts) == 2:
                    try:
                        low = float(parts[0].strip())
                        high = float(parts[1].strip())
                        return (low + high) / 2
                    except:
                        return np.nan
            return np.nan
        
        df[f'{column}_avg'] = df[column].apply(parse_range)
        return df
    
    def preprocess_crop_master(self):
        """Preprocess crop master data"""
        df = self.crop_master.copy()
        
        # Parse numeric ranges
        df = self.preprocess_numeric_ranges(df, 'Water Requirement (mm/season)')
        df = self.preprocess_numeric_ranges(df, 'Typical Yield (t/ha)')
        
        # Parse growing days
        def parse_growing_days(value):
            if pd.isna(value):
                return 0
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                if 'Perennial' in value:
                    return 365
                if '-' in value:
                    parts = value.split('-')
                    try:
                        return (float(parts[0]) + float(parts[1])) / 2
                    except:
                        return 0
            return 0
        
        df['growing_days_avg'] = df['Growing Days'].apply(parse_growing_days)
        
        # Split seasons
        df['seasons'] = df['Season'].str.split('/')
        
        self.crop_master_processed = df
        return self
    
    def preprocess_market_data(self):
        """Preprocess market data"""
        df = self.market_data.copy()
        
        # Parse price ranges
        df = self.preprocess_numeric_ranges(df, 'Avg Market Price (₹/kg)')
        
        # Parse MSP (handle N/A)
        df['MSP_2023_24'] = pd.to_numeric(df['MSP 2023-24 (₹/quintal)'], errors='coerce')
        
        # Parse global market price
        df = self.preprocess_numeric_ranges(df, 'Global Market Price (US$/ton)')
        
        # Create carbon market access multiplier
        df['carbon_market_multiplier'] = df['Carbon Market Access'].map({
            'Premium': 1.2,
            'Compliance': 1.0,
            'Voluntary': 0.9,
            'Limited': 0.8,
            'Industrial': 0.85,
            'None': 0.0
        }).fillna(0.5)
        
        self.market_data_processed = df
        return self
    
    def preprocess_practice_variations(self):
        """Preprocess practice variations"""
        df = self.practice_variations.copy()
        
        # Clean numeric columns
        numeric_cols = ['Emission Multiplier', 'Yield Impact (%)', 'Cost Impact (₹/ha)', 
                       'Water Savings (%)', 'Soil Carbon Sequestration (kg CO2-eq/ha/yr)',
                       'Adoption Rate (%)', 'Carbon Credit Potential (t CO2-eq/ha)']
        
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Create practice categories mapping
        df['category_encoded'] = pd.Categorical(df['Category']).codes
        
        self.practice_variations_processed = df
        return self
    
    def preprocess_regional_adjustments(self):
        """Preprocess regional adjustments"""
        df = self.regional_adjustments.copy()
        
        # Ensure numeric columns
        numeric_cols = ['Production Share (%)', 'Yield Multiplier', 'Emission Multiplier',
                       'Water Stress Factor', 'Soil Health Index (1-10)', 'Labor Cost Index (₹/day)',
                       'Market Access Score (1-10)', 'Infrastructure Score (1-10)', 'Climate Risk Score (1-5)']
        
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        self.regional_adjustments_processed = df
        return self
    
    def create_investment_universe(self):
        """Create the complete investment universe by joining all datasets"""
        
        # Start with regional adjustments as base (crop-region combinations)
        universe = self.regional_adjustments_processed.copy()
        
        # Merge with crop master
        universe = universe.merge(
            self.crop_master_processed[['Crop ID', 'Crop Category', 'Scientific Name', 'growing_days_avg']],
            on='Crop ID',
            how='left'
        )
        
        # Merge with market data
        market_cols = ['Crop ID', 'Avg Market Price (₹/kg)_avg', 'Price Volatility (%)', 
                      'Export Volume (tons/year)', 'Domestic Demand (million tons)',
                      'Carbon Credit Price (₹/ton CO2)', 'carbon_market_multiplier',
                      'APMC Fee (%)', 'Transport Cost (₹/ton/km)', 'Storage Cost (₹/ton/month)',
                      'Processing Cost (₹/ton)', 'Insurance Premium (%)']
        
        universe = universe.merge(
            self.market_data_processed[market_cols],
            on='Crop ID',
            how='left'
        )
        
        # Merge with baseline emission
        emission_cols = ['Crop ID', 'Farm Production (kg CO2-eq/kg)', 
                        'Processing (kg CO2-eq/kg)', 'Transport (kg CO2-eq/kg/100km)',
                        'Total Farm-Gate', 'Carbon Credit Potential (kg CO2-eq/ha)']
        
        universe = universe.merge(
            self.baseline_emission[emission_cols],
            on='Crop ID',
            how='left'
        )
        
        # Merge with input norms
        input_cols = ['Crop ID', 'N (kg/ha)', 'P2O5 (kg/ha)', 'K2O (kg/ha)',
                     'Pesticide (kg ai/ha)', 'Diesel (L/ha)', 'Electricity (kWh/ha)',
                     'Water (m³/ha)', 'Labor (person-days/ha)', 'Irrigation Type']
        
        universe = universe.merge(
            self.input_norms[input_cols],
            on='Crop ID',
            how='left'
        )
        
        # Calculate baseline production cost (simplified)
        # This would need actual cost data for inputs - using placeholder values
        universe['input_cost_per_ha'] = (
            universe['N (kg/ha)'] * 25 +  # ₹25/kg N
            universe['P2O5 (kg/ha)'] * 30 +  # ₹30/kg P
            universe['K2O (kg/ha)'] * 20 +  # ₹20/kg K
            universe['Diesel (L/ha)'] * 90 +  # ₹90/L diesel
            universe['Electricity (kWh/ha)'] * 6 +  # ₹6/kWh
            universe['Labor (person-days/ha)'] * universe['Labor Cost Index (₹/day)']
        )
        
        self.investment_universe = universe
        print(f"[OK] Created investment universe with {len(universe)} crop-region combinations")
        
        return self
    
    def run_all_preprocessing(self):
        """Run all preprocessing steps"""
        self.preprocess_crop_master()
        self.preprocess_market_data()
        self.preprocess_practice_variations()
        self.preprocess_regional_adjustments()
        self.create_investment_universe()
        return self
    
    def get_practice_compatibility(self, crop_name: str) -> pd.DataFrame:
        """Get compatible practices for a given crop"""
        compatible = []
        for _, practice in self.practice_variations_processed.iterrows():
            applicable = practice['Crop Applicability']
            if applicable == 'All' or crop_name in applicable or any(
                cat in applicable for cat in crop_name.split()
            ):
                compatible.append(practice)
        
        return pd.DataFrame(compatible)


# Example usage
if __name__ == "__main__":
    loader = DataLoader()
    loader.load_all_data().run_all_preprocessing()
    print("\nSample investment universe:")
    print(loader.investment_universe.head())
    print(f"\nColumns: {loader.investment_universe.columns.tolist()}")