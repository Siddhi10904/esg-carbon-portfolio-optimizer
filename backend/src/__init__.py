# src/__init__.py
"""
ESG-Carbon Portfolio Optimization System with Qudit Genetic Algorithm
Quantum-Enhanced AI System for Optimized ESG Portfolio Construction and Carbon Credit Trading
"""

from .config import *
from .data_loader import DataLoader
from .crop_performance import CropPerformancePredictor
from .quantum_portfolio import QuantumPortfolioOptimizer, PortfolioConstraints
from .genetic_optimizer import (
    QuditGeneticOptimizer, 
    QuantumRepresentation, 
    QudGAParameters,
    GeneticPortfolioOptimizer,
    create_quantum_optimizer
)
from .carbon_trader import CarbonTradingStrategy

__version__ = "2.0.0"
__author__ = "ESG-Carbon Research Team"