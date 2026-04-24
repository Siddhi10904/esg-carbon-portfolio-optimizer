# src/config.py - Configuration and constants
"""
Configuration file for the ESG-Carbon Portfolio Optimization System
Supports SQA, Qubit GA, Qutrit GA, and Qudit GA
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"

# Output directories for different algorithms
OUTPUTS_SQA = BASE_DIR / "outputs_sqa"
OUTPUTS_GA = BASE_DIR / "outputs_ga"
OUTPUTS_QUDGA = BASE_DIR / "outputs_qudga"
OUTPUTS_COMPARE = BASE_DIR / "outputs_compare"

# Create all output directories
for dir_path in [OUTPUTS_SQA, OUTPUTS_GA, OUTPUTS_QUDGA, OUTPUTS_COMPARE]:
    dir_path.mkdir(parents=True, exist_ok=True)
    (dir_path / "reports").mkdir(parents=True, exist_ok=True)
    (dir_path / "excel").mkdir(parents=True, exist_ok=True)
    (dir_path / "charts").mkdir(parents=True, exist_ok=True)
    (dir_path / "csv").mkdir(parents=True, exist_ok=True)

# Data directory
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ESG Weight Configuration
ESG_WEIGHTS = {
    'environmental': 0.4,
    'social': 0.3,
    'governance': 0.3
}

# Carbon Market Types
CARBON_MARKET_TYPES = {
    'Premium': 1.2,
    'Compliance': 1.0,
    'Voluntary': 0.9,
    'Limited': 0.8,
    'Industrial': 0.85,
    'None': 0.0
}

# Optimization Parameters
POPULATION_SIZE = 100
NUM_GENERATIONS = 500
MUTATION_RATE = 0.1
CROSSOVER_RATE = 0.8

# Risk Parameters
RISK_FREE_RATE = 0.06
MAX_PORTFOLIO_ALLOCATION = 0.3
MIN_PORTFOLIO_ALLOCATION = 0.01

# Quantum Annealing Parameters
NUM_READS = 1000
ANNEALING_TIME = 100
BETA_RANGE = [2.0, 8.0]

# Qudit Genetic Algorithm Parameters (from research paper)
QUDGA_PARAMS = {
    'population_size': 50,           # Default from paper
    'generations': 1000,              # Default from paper
    'mutation_rate': 0.025,          # From paper
    'crossover_rate': 0.95,          # From paper
    'quantum_representation': 'qudit',  # Options: qubit, qutrit, qudit
    'quantum_disaster_threshold': 0.1,
    'elitism_count': 2
}

# Quantum representation options
QUANTUM_REPRESENTATIONS = {
    'qubit': 2,      # 2-state system (binary)
    'qutrit': 3,     # 3-state system (ternary)
    'qudit': 4       # 4-state system (higher dimensional)
}

# File Paths
DATA_FILES = {
    'crop_master': str(DATA_DIR / "CROP_MASTER.xlsx"),
    'market_data': str(DATA_DIR / "MARKET_DATA.xlsx"),
    'input_norms': str(DATA_DIR / "INPUT_NORMS.xlsx"),
    'baseline_emission': str(DATA_DIR / "CROP_BASELINE_EMISSION.xlsx"),
    'practice_variations': str(DATA_DIR / "PRACTICE_VARIATIONS.xlsx"),
    'regional_adjustments': str(DATA_DIR / "REGIONAL_ADJUSTMENTS.xlsx")
}

# Output file paths for main.py
OUTPUT_FILES = {
    'portfolio_results': str(OUTPUTS_SQA / "excel" / "portfolio_results.xlsx"),
    'top_predictions': str(OUTPUTS_SQA / "csv" / "top_predictions.csv"),
    'portfolio_report': str(OUTPUTS_SQA / "reports" / "portfolio_report.txt"),
    'pareto_chart': str(OUTPUTS_SQA / "charts" / "pareto_frontier.png"),
    'allocation_chart': str(OUTPUTS_SQA / "charts" / "portfolio_allocation.png")
}

# Crop Categories
CROP_CATEGORIES = [
    'Cereals', 'Pulses', 'Oilseeds', 'Fiber Crops', 
    'Plantation Crops', 'Fruits', 'Vegetables', 
    'Root & Tuber Crops', 'Leafy Vegetables', 'Spices',
    'Medicinal Plants', 'Aromatic Crops', 'Forage Crops',
    'Flowers', 'Miscellaneous'
]