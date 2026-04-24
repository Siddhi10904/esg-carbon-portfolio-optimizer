# src/quantum_portfolio.py - Simulated Quantum Annealing Portfolio Optimizer
"""
Portfolio optimization using Simulated Quantum Annealing
Modified to use HIGHER FITNESS = BETTER (consistent with GA)
"""

import numpy as np
import pandas as pd
import dimod
import neal
from dimod import BinaryQuadraticModel
from typing import List, Dict, Tuple, Optional
import itertools
from dataclasses import dataclass
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import seaborn as sns


@dataclass
class PortfolioConstraints:
    """Portfolio optimization constraints"""
    max_allocation: float = 0.3
    min_allocation: float = 0.01
    max_risk: float = 0.5
    min_esg_score: float = 4.0
    min_carbon_reduction: float = 50.0  # tons CO2
    max_crops: int = 12  # Maximum number of different crops


class QuantumPortfolioOptimizer:
    """Portfolio optimizer using simulated quantum annealing"""
    
    def __init__(self, 
                 investment_universe: pd.DataFrame, 
                 performance_predictions: pd.DataFrame,
                 constraints: PortfolioConstraints = None):
        """
        Initialize optimizer
        
        Args:
            investment_universe: DataFrame with all crop-region combinations
            performance_predictions: DataFrame with predicted performance metrics
            constraints: Portfolio constraints
        """
        self.universe = investment_universe
        self.predictions = performance_predictions.reset_index(drop=True)
        self.constraints = constraints or PortfolioConstraints()
        
        # Sampler for simulated annealing
        self.sampler = neal.SimulatedAnnealingSampler()
        
        # Results storage
        self.best_portfolio = None
        self.portfolio_history = []
        self.fitness_history = []  # Track fitness over annealing runs
        
    def create_bqm(self, 
                   objective_weights: Dict[str, float],
                   penalty_strength: float = 100.0) -> BinaryQuadraticModel:
        """
        Create Binary Quadratic Model for portfolio optimization
        ENERGY = -FITNESS + PENALTIES (so minimizing energy = maximizing fitness)
        
        Args:
            objective_weights: Weights for objectives {
                'return': 0.4,
                'esg': 0.3,
                'carbon': 0.2,
                'risk': -0.1  # negative for minimization
            }
            penalty_strength: Strength of penalty terms
        
        Returns:
            BQM for the optimization problem
        """
        
        n_assets = len(self.predictions)
        
        # Initialize BQM
        bqm = BinaryQuadraticModel('BINARY')
        
        # Linear terms (asset selection)
        for i in range(n_assets):
            asset = self.predictions.iloc[i]
            
            # Calculate fitness for this asset (higher is better)
            # This matches GA's fitness calculation
            fitness = (
                objective_weights.get('return', 0.4) * asset['financial_return'] +
                objective_weights.get('esg', 0.3) * asset['esg_total'] * 10 +  # Scale ESG to 0-100
                objective_weights.get('carbon', 0.2) * (asset['carbon_credit_value'] / 1000) -
                objective_weights.get('risk', 0.1) * asset['risk_score']
            )
            
            # Add to BQM with NEGATIVE sign so minimizing energy = maximizing fitness
            bqm.add_variable(f'x{i}', -fitness)
        
        # Quadratic terms (asset interactions - for diversification)
        for i, j in itertools.combinations(range(n_assets), 2):
            asset_i = self.predictions.iloc[i]
            asset_j = self.predictions.iloc[j]
            
            # Penalize similarity (same crop or same region)
            penalty = 0
            if asset_i['crop_name'] == asset_j['crop_name']:
                penalty += 0.5  # Penalize same crop
            if asset_i['region'] == asset_j['region']:
                penalty += 0.3  # Penalize same region
            
            if penalty > 0:
                # Add penalty (increases energy = decreases fitness)
                bqm.add_interaction(f'x{i}', f'x{j}', penalty * penalty_strength)
        
        # Add constraint: total assets <= max_crops
        # Convert to penalty: (sum(x) - max_crops)^2
        sum_x = dimod.quicksum([dimod.Binary(f'x{i}') for i in range(n_assets)])
        constraint_penalty = (sum_x - self.constraints.max_crops) ** 2
        bqm.update(constraint_penalty * penalty_strength)
        
        return bqm
    
    def optimize(self, 
                 objective_weights: Dict[str, float] = None,
                 num_reads: int = 1000) -> List[Dict]:
        """
        Run portfolio optimization using simulated annealing
        Returns portfolios sorted by FITNESS (higher is better)
        
        Args:
            objective_weights: Weights for different objectives
            num_reads: Number of annealing runs
        
        Returns:
            List of top portfolios (sorted by fitness descending)
        """
        
        if objective_weights is None:
            objective_weights = {
                'return': 0.4,
                'esg': 0.3,
                'carbon': 0.2,
                'risk': -0.1
            }
        
        print(f"  Running simulated annealing with {num_reads} reads...")
        
        try:
            # Create BQM
            bqm = self.create_bqm(objective_weights)
            
            # Run simulated annealing
            sampleset = self.sampler.sample(
                bqm, 
                num_reads=num_reads,
                beta_range=[2.0, 8.0]
            )
            
            # Convert samples to portfolios
            portfolios = []
            for i in range(len(sampleset.record)):
                sample = sampleset.record[i][0]
                energy = sampleset.record[i][1]
                
                # Convert energy to fitness (higher fitness = better)
                # Since Energy = -Fitness + Penalties, Fitness ≈ -Energy for good solutions
                fitness = -energy
                
                selected_indices = [idx for idx, val in enumerate(sample) if val == 1]
                
                if selected_indices and len(selected_indices) <= self.constraints.max_crops:
                    portfolio = self.create_portfolio(selected_indices, objective_weights)
                    portfolio['energy'] = energy
                    portfolio['fitness'] = fitness
                    portfolios.append(portfolio)
                    
                    # Track fitness for history
                    self.fitness_history.append(fitness)
            
            # Sort by FITNESS (higher is better)
            portfolios.sort(key=lambda x: x['fitness'], reverse=True)
            
            self.best_portfolio = portfolios[0] if portfolios else None
            self.portfolio_history = portfolios
            
            return portfolios[:10]  # Return top 10
            
        except Exception as e:
            print(f"  Error in optimization: {e}")
            return []
    
    def create_portfolio(self, indices: List[int], objective_weights: Dict[str, float] = None) -> Dict:
        """Create a portfolio from selected indices with fitness score"""
        
        selected = self.predictions.iloc[indices].copy()
        
        if objective_weights is None:
            objective_weights = {
                'return': 0.4,
                'esg': 0.3,
                'carbon': 0.2,
                'risk': -0.1
            }
        
        # Calculate portfolio metrics
        total_return = selected['financial_return'].sum()
        avg_esg = selected['esg_total'].mean()
        total_carbon = selected['carbon_credit_value'].sum()
        
        # Portfolio risk (considering correlations - simplified)
        avg_risk = selected['risk_score'].mean()
        diversification_benefit = 1 - (len(indices) / 100)  # Simple diversification benefit
        portfolio_risk = avg_risk * diversification_benefit
        
        # Calculate fitness (same formula as GA for consistency)
        fitness = (
            objective_weights.get('return', 0.4) * total_return +
            objective_weights.get('esg', 0.3) * avg_esg * 10 +  # Scale ESG to 0-100
            objective_weights.get('carbon', 0.2) * (total_carbon / 1000) -
            objective_weights.get('risk', 0.1) * portfolio_risk
        )
        
        # Create crop details
        crops = []
        for _, row in selected.iterrows():
            crops.append({
                'crop_name': row['crop_name'],
                'region': row['region'],
                'financial_return': float(row['financial_return']),
                'esg_total': float(row['esg_total']),
                'risk_score': float(row['risk_score']),
                'carbon_credit_value': float(row['carbon_credit_value'])
            })
        
        return {
            'indices': indices,
            'crops': crops,
            'num_crops': len(indices),
            'total_return': float(total_return),
            'avg_esg': float(avg_esg),
            'total_carbon_value': float(total_carbon),
            'portfolio_risk': float(portfolio_risk),
            'risk_adjusted_return': float(total_return / (portfolio_risk + 0.01)),
            'fitness': float(fitness)  # Higher is better
        }
    
    def optimize_with_constraints(self, 
                                  objective_weights: Dict[str, float],
                                  constraints: Dict) -> List[Dict]:
        """
        Optimize with custom constraints
        
        Args:
            objective_weights: Weights for objectives
            constraints: Dictionary of constraints {
                'min_return': 0.5,
                'min_esg': 6.0,
                'max_risk': 0.3,
                'min_carbon': 500
            }
        """
        
        # Filter predictions based on constraints
        filtered = self.predictions.copy()
        
        if 'min_return' in constraints:
            filtered = filtered[filtered['financial_return'] >= constraints['min_return']]
        if 'min_esg' in constraints:
            filtered = filtered[filtered['esg_total'] >= constraints['min_esg']]
        if 'max_risk' in constraints:
            filtered = filtered[filtered['risk_score'] <= constraints['max_risk']]
        if 'min_carbon' in constraints:
            filtered = filtered[filtered['carbon_credit_value'] >= constraints['min_carbon']]
        
        if len(filtered) == 0:
            print("No assets satisfy constraints")
            return []
        
        # Create temporary optimizer with filtered universe
        temp_optimizer = QuantumPortfolioOptimizer(
            self.universe.loc[filtered.index] if filtered.index.isin(self.universe.index).all() else self.universe,
            filtered,
            self.constraints
        )
        
        return temp_optimizer.optimize(objective_weights)
    
    def plot_pareto_frontier(self, portfolios: List[Dict] = None):
        """Plot the Pareto frontier of portfolios"""
        
        if portfolios is None:
            portfolios = self.portfolio_history
        
        if not portfolios:
            print("No portfolios to plot")
            return
        
        # Extract metrics
        returns = [p['total_return'] for p in portfolios]
        esg_scores = [p['avg_esg'] for p in portfolios]
        risks = [p['portfolio_risk'] for p in portfolios]
        fitness = [p['fitness'] for p in portfolios]
        
        # Create 3D plot
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        scatter = ax.scatter(risks, returns, esg_scores, 
                           c=fitness, cmap='viridis', s=50, alpha=0.6)
        
        # Highlight best portfolio
        if self.best_portfolio:
            ax.scatter([self.best_portfolio['portfolio_risk']], 
                      [self.best_portfolio['total_return']],
                      [self.best_portfolio['avg_esg']], 
                      color='red', s=200, marker='*', 
                      label=f'Best Portfolio (Fitness: {self.best_portfolio["fitness"]:.1f})')
        
        ax.set_xlabel('Risk')
        ax.set_ylabel('Return')
        ax.set_zlabel('ESG Score')
        ax.set_title('SQA Pareto Frontier: Risk-Return-ESG Trade-off\n(Higher Fitness = Better)')
        
        cbar = plt.colorbar(scatter, label='Fitness Score', pad=0.1)
        plt.legend()
        plt.tight_layout()
        plt.show()
    
    def plot_fitness_history(self):
        """Plot fitness progression over annealing runs"""
        if not self.fitness_history:
            print("No fitness history to plot")
            return
        
        plt.figure(figsize=(10, 6))
        plt.plot(self.fitness_history, 'b-', alpha=0.5, label='Individual Runs')
        
        # Add moving average
        window = min(50, len(self.fitness_history))
        if window > 1:
            moving_avg = np.convolve(self.fitness_history, np.ones(window)/window, mode='valid')
            plt.plot(range(window-1, len(self.fitness_history)), moving_avg, 
                    'r-', linewidth=2, label=f'{window}-Run Moving Average')
        
        plt.xlabel('Annealing Run')
        plt.ylabel('Fitness (Higher is Better)')
        plt.title('SQA Fitness Progression')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.show()
    
    def generate_portfolio_report(self, portfolio: Dict = None) -> str:
        """Generate a detailed portfolio report"""
        
        if portfolio is None:
            portfolio = self.best_portfolio
        
        if portfolio is None:
            return "No portfolio available"
        
        report = []
        report.append("=" * 60)
        report.append("SQA PORTFOLIO OPTIMIZATION REPORT")
        report.append("=" * 60)
        report.append(f"\nNumber of Assets: {portfolio['num_crops']}")
        report.append(f"Total Expected Return: {portfolio['total_return']:.2f}")
        report.append(f"Average ESG Score: {portfolio['avg_esg']:.2f}/10")
        report.append(f"Portfolio Risk: {portfolio['portfolio_risk']:.3f}")
        report.append(f"Risk-Adjusted Return: {portfolio['risk_adjusted_return']:.2f}")
        report.append(f"Total Carbon Credit Value: ₹{portfolio['total_carbon_value']:,.2f}")
        report.append(f"Portfolio Fitness: {portfolio['fitness']:.2f} (Higher is Better)")
        
        report.append("\n" + "-" * 40)
        report.append("Asset Allocation:")
        report.append("-" * 40)
        
        for i, crop in enumerate(portfolio['crops'], 1):
            report.append(f"\n{i}. {crop['crop_name']} - {crop['region']}")
            report.append(f"   Return: {crop['financial_return']:.2f}")
            report.append(f"   ESG: {crop['esg_total']:.2f}")
            report.append(f"   Risk: {crop['risk_score']:.3f}")
            report.append(f"   Carbon Value: ₹{crop['carbon_credit_value']:,.2f}")
        
        report.append("\n" + "=" * 60)
        
        return "\n".join(report)


# Example usage
if __name__ == "__main__":
    print("Quantum Portfolio Optimizer module loaded successfully")
