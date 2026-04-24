"""
Utility functions for the ESG-Carbon Portfolio Optimization System
"""

import pandas as pd
import numpy as np
import json
import os
from datetime import datetime
from typing import Dict, List, Any


def save_json(data: Dict, filepath: str):
    """Save data to JSON file"""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=4, default=str)


def load_json(filepath: str) -> Dict:
    """Load data from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def format_currency(value: float) -> str:
    """Format value as Indian Rupees"""
    return f"₹{value:,.2f}"


def format_percentage(value: float) -> str:
    """Format value as percentage"""
    return f"{value:.1f}%"


def ensure_dir(directory: str):
    """Ensure directory exists"""
    if not os.path.exists(directory):
        os.makedirs(directory)


def timestamp() -> str:
    """Get current timestamp for filenames"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """Safe division to avoid division by zero"""
    return a / b if b != 0 else default


def parse_range_string(range_str: str) -> tuple:
    """Parse string like '100-200' into (min, max)"""
    if pd.isna(range_str):
        return (np.nan, np.nan)
    
    if isinstance(range_str, (int, float)):
        return (float(range_str), float(range_str))
    
    if isinstance(range_str, str):
        parts = range_str.split('-')
        if len(parts) == 2:
            try:
                return (float(parts[0]), float(parts[1]))
            except:
                return (np.nan, np.nan)
    
    return (np.nan, np.nan)


def get_average_of_range(range_str: str) -> float:
    """Get average of a range string"""
    min_val, max_val = parse_range_string(range_str)
    if pd.isna(min_val) or pd.isna(max_val):
        return np.nan
    return (min_val + max_val) / 2