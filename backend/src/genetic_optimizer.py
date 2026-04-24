# src/genetic_optimizer.py - Qudit Genetic Algorithm (QudGA)
"""
Quantum-Inspired Genetic Algorithm with Qudit Representation
Based on the paper: "Multilevel Image Thresholding using Qudit Genetic Algorithm"
Implements qubit, qutrit, and qudit representations for portfolio optimization
"""

import numpy as np
import pandas as pd
import random
import math
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import seaborn as sns
import copy
from enum import Enum

# Import PortfolioConstraints from quantum_portfolio
from src.quantum_portfolio import PortfolioConstraints


class QuantumRepresentation(Enum):
    """Quantum representation types"""
    QUBIT = 2      # 2-state quantum system
    QUTRIT = 3     # 3-state quantum system  
    QUDIT = 4      # 4-state quantum system (higher dimensional)


@dataclass
class QudGAParameters:
    """Qudit Genetic Algorithm parameters"""
    population_size: int = 50
    generations: int = 1000
    mutation_rate: float = 0.025
    crossover_rate: float = 0.95
    quantum_representation: QuantumRepresentation = QuantumRepresentation.QUDIT
    quantum_disaster_threshold: float = 0.1  # Trigger disaster if fitness improvement < this
    elitism_count: int = 2


class QuditGeneticOptimizer:
    """
    Quantum-Inspired Genetic Algorithm with Qudit Representation
    Implements Qubit GA, Qutrit GA, and Qudit GA for portfolio optimization
    Based on the research paper: "Multilevel Image Thresholding using Qudit Genetic Algorithm"
    """
    
    def __init__(self, 
                 investment_universe: pd.DataFrame, 
                 performance_predictions: pd.DataFrame,
                 constraints: Optional[PortfolioConstraints] = None,
                 params: QudGAParameters = None):
        """
        Initialize Qudit Genetic Algorithm optimizer
        
        Args:
            investment_universe: DataFrame with all crop-region combinations
            performance_predictions: DataFrame with predicted performance metrics
            constraints: Portfolio constraints
            params: QudGA parameters
        """
        self.universe = investment_universe
        self.predictions = performance_predictions.reset_index(drop=True)
        self.constraints = constraints
        self.params = params or QudGAParameters()
        
        # Quantum population storage
        self.quantum_population = None      # Qudit representation
        self.classical_population = None    # Measured classical solutions
        self.quantum_population_copy = None
        
        # Results storage
        self.best_portfolio = None
        self.best_fitness_history = []
        self.avg_fitness_history = []
        self.portfolio_history = []
        
        # Quantum state dimensions
        self.dim = self.params.quantum_representation.value
   
        
    def initialize_quantum_population(self) -> np.ndarray:
        """
        Initialize quantum population with equal superposition of all basis states
        Following Eqn. 8 from the paper:
        |c⟩ = (1/√n) Σ|i⟩ for i = 0 to n-1
        """
        n_assets = len(self.predictions)
        population_size = self.params.population_size
        dim = self.dim
        
        # Each chromosome has n_assets qudits, each qudit has 'dim' probability amplitudes
        quantum_pop = np.zeros((population_size, n_assets, dim))
        
        for i in range(population_size):
            for j in range(n_assets):
                # Initialize with equal amplitudes (1/√dim)
                amplitude = 1.0 / math.sqrt(dim)
                quantum_pop[i, j, :] = amplitude
        
        # Normalize (should already be normalized, but ensure)
        quantum_pop = quantum_pop / np.sqrt(np.sum(quantum_pop**2, axis=2, keepdims=True))
        
        return quantum_pop
    
    def quantum_measurement(self, quantum_pop: np.ndarray) -> np.ndarray:
        """
        Perform quantum measurement on qudit population to obtain classical solutions
        Following quantum measurement principle from Section 3.2
        """
        pop_size, n_assets, dim = quantum_pop.shape
        classical_pop = np.zeros((pop_size, n_assets), dtype=int)
        
        for i in range(pop_size):
            for j in range(n_assets):
                # Get probability amplitudes
                amplitudes = quantum_pop[i, j, :]
                probabilities = amplitudes ** 2
                probabilities = probabilities / np.sum(probabilities)  # Normalize
                
                # Measure based on probabilities
                classical_pop[i, j] = np.random.choice(dim, p=probabilities)
        
        return classical_pop
    
    def decode_solution(self, classical_individual: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Decode classical individual (qudit states) to actual threshold values
        For portfolio optimization, each qudit state maps to a crop selection decision
        """
        # Convert qudit states to binary selection
        # State 0 = exclude, State 1-3 = include with different weights/priorities
        binary_selection = (classical_individual > 0).astype(int)
        
        # For qudit with dim > 2, higher states can indicate higher confidence/priority
        confidence_weights = classical_individual / (self.dim - 1)  # Normalize to [0,1]
        
        return binary_selection, confidence_weights
    
    def calculate_fitness(self, classical_individual: np.ndarray, 
                         objective_weights: Dict[str, float]) -> float:
        """
        Calculate fitness for a classical solution
        Higher fitness = better (matching the paper's approach)
        """
        binary_selection, confidence_weights = self.decode_solution(classical_individual)
        selected_indices = np.where(binary_selection == 1)[0]
        
        if len(selected_indices) == 0:
            return -1e10
        
        # Check constraints
        if self.constraints and len(selected_indices) > self.constraints.max_crops:
            return -1e10 + (len(selected_indices) - self.constraints.max_crops) * -1000
        
        # Get selected assets
        selected = self.predictions.iloc[selected_indices]
        
        # Apply confidence weights to returns (higher state = higher confidence)
        conf_weights_selected = confidence_weights[binary_selection == 1]
        conf_weights_selected = conf_weights_selected / np.sum(conf_weights_selected)  # Normalize
        
        # Calculate portfolio metrics with confidence weighting
        total_return = np.sum(selected['financial_return'].values * conf_weights_selected)
        avg_esg = np.average(selected['esg_total'].values, weights=conf_weights_selected)
        total_carbon = np.sum(selected['carbon_credit_value'].values * conf_weights_selected)
        
        # Portfolio risk
        avg_risk = np.average(selected['risk_score'].values, weights=conf_weights_selected)
        diversification = 1 - (len(selected_indices) / 100)
        portfolio_risk = avg_risk * diversification
        
        # Calculate fitness (higher is better)
        fitness = (
            objective_weights.get('return', 0.35) * total_return +
            objective_weights.get('esg', 0.35) * avg_esg * 10 +
            objective_weights.get('carbon', 0.2) * (total_carbon / 1000) -
            objective_weights.get('risk', 0.1) * portfolio_risk
        )
        
        return fitness
    
    def quantum_crossover(self, parent1: np.ndarray, parent2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Quantum crossover on qudit amplitudes
        Following Section 4.2 from the paper - crossover applied to all probability amplitudes
        """
        if random.random() > self.params.crossover_rate:
            return parent1.copy(), parent2.copy()
        
        n_assets = parent1.shape[0]
        dim = parent1.shape[1]
        
        child1 = parent1.copy()
        child2 = parent2.copy()
        
        # Crossover point
        crossover_point = random.randint(1, n_assets - 1)
        
        # Swap amplitudes after crossover point for all quantum states
        for i in range(crossover_point, n_assets):
            for d in range(dim):
                child1[i, d], child2[i, d] = child2[i, d], child1[i, d]
        
        # Normalize after crossover
        child1 = child1 / np.sqrt(np.sum(child1**2, axis=1, keepdims=True))
        child2 = child2 / np.sqrt(np.sum(child2**2, axis=1, keepdims=True))
        
        return child1, child2
    
    def quantum_mutation(self, quantum_individual: np.ndarray) -> np.ndarray:
        """
        Quantum mutation on qudit amplitudes
        Following Section 4.2 from the paper - Eqn. 9
        Swaps amplitudes based on cumulative probability
        """
        mutated = quantum_individual.copy()
        n_assets, dim = mutated.shape
        
        for i in range(n_assets):
            if random.random() < self.params.mutation_rate:
                # Generate random number r ∈ [0, 1]
                r = random.random()
                
                # Calculate cumulative probabilities
                cum_prob = 0
                swapped = False
                
                for k in range(dim - 1):
                    cum_prob += mutated[i, k] ** 2
                    
                    # Eqn. 9: If r < Σα_k², swap α₀ and α_{k+1}
                    if r < cum_prob:
                        # Swap amplitudes
                        mutated[i, 0], mutated[i, k + 1] = mutated[i, k + 1], mutated[i, 0]
                        swapped = True
                        break
                
                # If no swap performed, swap last two amplitudes
                if not swapped and dim >= 2:
                    mutated[i, dim - 2], mutated[i, dim - 1] = mutated[i, dim - 1], mutated[i, dim - 2]
        
        # Normalize after mutation
        mutated = mutated / np.sqrt(np.sum(mutated**2, axis=1, keepdims=True))
        
        return mutated
    
    def quantum_disaster(self, quantum_pop: np.ndarray, best_fitness: float, 
                         previous_best_fitness: float) -> np.ndarray:
        """
        Quantum disaster operation to preserve diversity
        Following Section 4.2 from the paper
        Triggered when fitness declines compared to previous generation
        """
        # Check if fitness declined
        if best_fitness < previous_best_fitness:
            # Reinitialize worst 30% of population
            pop_size, n_assets, dim = quantum_pop.shape
            n_to_reinit = int(pop_size * self.params.quantum_disaster_threshold)
            
            if n_to_reinit > 0:
                # Get fitness order (assume sorted)
                indices_to_reinit = range(pop_size - n_to_reinit, pop_size)
                
                for idx in indices_to_reinit:
                    for j in range(n_assets):
                        # Reset to equal superposition (Eqn. 8)
                        amplitude = 1.0 / math.sqrt(dim)
                        quantum_pop[idx, j, :] = amplitude
                
                print(f"  Quantum disaster triggered! Reinitialized {n_to_reinit} individuals")
        
        return quantum_pop
    
    def update_quantum_rotation(self, quantum_pop: np.ndarray, best_individual: np.ndarray,
                                fitness_values: List[float]) -> np.ndarray:
        """
        Quantum rotation gate update - rotates amplitudes towards better solutions
        Additional enhancement beyond the paper for portfolio optimization
        """
        updated_pop = quantum_pop.copy()
        pop_size, n_assets, dim = updated_pop.shape
        
        # Find best individual's classical state
        best_classical = best_individual
        
        for i in range(pop_size):
            # Higher rotation for lower fitness individuals
            max_fitness = max(fitness_values) if fitness_values else 1
            rotation_angle = 0.01 * (1 - fitness_values[i] / max_fitness)
            
            for j in range(n_assets):
                # Rotate towards best solution
                target_state = best_classical[j]
                
                for d in range(dim):
                    if d == target_state:
                        # Increase amplitude of target state
                        updated_pop[i, j, d] += rotation_angle * (1 - updated_pop[i, j, d])
                    else:
                        # Decrease amplitude of other states
                        updated_pop[i, j, d] -= rotation_angle * updated_pop[i, j, d]
        
        # Normalize
        updated_pop = updated_pop / np.sqrt(np.sum(updated_pop**2, axis=2, keepdims=True))
        
        return updated_pop
    
    def optimize(self, 
                objective_weights: Dict[str, float] = None,
                verbose: bool = True) -> List[Dict]:
        """
        Run Qudit Genetic Algorithm optimization
        Following Algorithm 1 from the paper
        """
        
        if objective_weights is None:
            objective_weights = {
                'return': 0.35,
                'esg': 0.35,
                'carbon': 0.2,
                'risk': -0.1
            }
        
        rep_name = self.params.quantum_representation.name
        print(f"  Running {rep_name} Genetic Algorithm with population {self.params.population_size}, "
              f"generations {self.params.generations}...")
        
        # Step 1: Initialization
        self.quantum_population = self.initialize_quantum_population()
        self.quantum_population_copy = self.quantum_population.copy()
        
        best_global_fitness = -float('inf')
        best_global_individual = None
        previous_best_fitness = -float('inf')
        
        # Evolution loop
        for generation in range(self.params.generations):
            # Step 2: Measurement and Evaluation
            self.classical_population = self.quantum_measurement(self.quantum_population)
            
            # Calculate fitness for all individuals
            fitness_values = []
            for i in range(self.params.population_size):
                fitness = self.calculate_fitness(self.classical_population[i], objective_weights)
                fitness_values.append(fitness)
            
            # Track best fitness
            best_idx = np.argmax(fitness_values)
            best_fitness = fitness_values[best_idx]
            best_individual = self.classical_population[best_idx].copy()
            
            self.best_fitness_history.append(best_fitness)
            self.avg_fitness_history.append(np.mean(fitness_values))
            
            # Update global best
            if best_fitness > best_global_fitness:
                best_global_fitness = best_fitness
                best_global_individual = best_individual.copy()
            
            # Step 2.4 & 2.5: Sort and rearrange
            sorted_indices = np.argsort(fitness_values)[::-1]
            sorted_classical = self.classical_population[sorted_indices]
            
            # Rearrange quantum population copy
            self.quantum_population_copy = self.quantum_population_copy[sorted_indices]
            
            # Step 3: Quantum Crossover
            new_quantum_pop = []
            for i in range(0, self.params.population_size, 2):
                if i + 1 < self.params.population_size:
                    child1, child2 = self.quantum_crossover(
                        self.quantum_population_copy[i],
                        self.quantum_population_copy[i + 1]
                    )
                    new_quantum_pop.extend([child1, child2])
                else:
                    new_quantum_pop.append(self.quantum_population_copy[i])
            
            self.quantum_population_copy = np.array(new_quantum_pop)
            
            # Step 4: Quantum Mutation
            for i in range(self.params.population_size):
                self.quantum_population_copy[i] = self.quantum_mutation(
                    self.quantum_population_copy[i]
                )
            
            # Step 5: Quantum Disaster
            self.quantum_population_copy = self.quantum_disaster(
                self.quantum_population_copy, best_fitness, previous_best_fitness
            )
            
            # Additional: Quantum rotation update (enhancement)
            self.quantum_population_copy = self.update_quantum_rotation(
                self.quantum_population_copy, best_individual, fitness_values
            )
            
            # Step 6: Update population
            self.quantum_population = self.quantum_population_copy.copy()
            previous_best_fitness = best_fitness
            
            # Store portfolio every 50 generations
            if generation % 50 == 0 and best_global_individual is not None:
                portfolio = self.create_portfolio_from_individual(best_global_individual)
                portfolio['generation'] = generation
                portfolio['fitness'] = best_global_fitness
                self.portfolio_history.append(portfolio)
            
            if verbose and generation % 100 == 0:
                print(f"    Gen {generation}: Best Fitness = {best_fitness:.2f}, "
                      f"Avg Fitness = {np.mean(fitness_values):.2f}, "
                      f"Global Best = {best_global_fitness:.2f}")
        
        # Create final portfolio from global best
        if best_global_individual is not None:
            self.best_portfolio = self.create_portfolio_from_individual(best_global_individual)
            self.best_portfolio['fitness'] = best_global_fitness
        
        # Get top 10 portfolios
        top_portfolios = self.get_top_portfolios()
        
        return top_portfolios
    
    def create_portfolio_from_individual(self, classical_individual: np.ndarray) -> Dict:
        """Create portfolio dictionary from classical individual"""
        binary_selection, confidence_weights = self.decode_solution(classical_individual)
        selected_indices = np.where(binary_selection == 1)[0]
        
        if len(selected_indices) == 0:
            return None
        
        selected = self.predictions.iloc[selected_indices]
        conf_weights_selected = confidence_weights[binary_selection == 1]
        
        # Normalize confidence weights
        conf_weights_selected = conf_weights_selected / np.sum(conf_weights_selected)
        
        # Calculate portfolio metrics
        total_return = np.sum(selected['financial_return'].values * conf_weights_selected)
        avg_esg = np.average(selected['esg_total'].values, weights=conf_weights_selected)
        total_carbon = np.sum(selected['carbon_credit_value'].values * conf_weights_selected)
        
        avg_risk = np.average(selected['risk_score'].values, weights=conf_weights_selected)
        diversification = 1 - (len(selected_indices) / 100)
        portfolio_risk = avg_risk * diversification
        
        # Create crop details
        crops = []
        for idx, weight in zip(selected_indices, conf_weights_selected):
            row = self.predictions.iloc[idx]
            crops.append({
                'crop_name': row['crop_name'],
                'region': row['region'],
                'financial_return': float(row['financial_return']),
                'esg_total': float(row['esg_total']),
                'risk_score': float(row['risk_score']),
                'carbon_credit_value': float(row['carbon_credit_value']),
                'quantum_state': int(classical_individual[idx]),
                'confidence_weight': float(weight)
            })
        
        return {
            'indices': selected_indices.tolist(),
            'crops': crops,
            'num_crops': len(selected_indices),
            'total_return': float(total_return),
            'avg_esg': float(avg_esg),
            'total_carbon_value': float(total_carbon),
            'portfolio_risk': float(portfolio_risk),
            'risk_adjusted_return': float(total_return / (portfolio_risk + 0.01)),
            'quantum_representation': self.params.quantum_representation.name
        }
    
    def get_top_portfolios(self) -> List[Dict]:
        """Get top 10 portfolios from history"""
        if not self.portfolio_history:
            return [self.best_portfolio] if self.best_portfolio else []
        
        # Sort by fitness
        sorted_portfolios = sorted(self.portfolio_history, 
                                   key=lambda x: x.get('fitness', -float('inf')), 
                                   reverse=True)
        
        return sorted_portfolios[:10]
    
    def plot_convergence(self):
        """Plot QudGA convergence history"""
        plt.figure(figsize=(10, 6))
        generations = range(len(self.best_fitness_history))
        
        plt.plot(generations, self.best_fitness_history, 'b-', 
                label='Best Fitness', linewidth=2)
        plt.plot(generations, self.avg_fitness_history, 'r--', 
                label='Avg Fitness', linewidth=2)
        
        plt.xlabel('Generation')
        plt.ylabel('Fitness')
        plt.title(f'{self.params.quantum_representation.name} GA Convergence')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.show()
    
    def plot_pareto_frontier(self, portfolios: List[Dict] = None):
        """Plot Pareto frontier of portfolios"""
        if portfolios is None:
            portfolios = self.portfolio_history
        
        if not portfolios:
            print("No portfolios to plot")
            return
        
        returns = [p['total_return'] for p in portfolios]
        esg_scores = [p['avg_esg'] for p in portfolios]
        risks = [p['portfolio_risk'] for p in portfolios]
        fitness = [p.get('fitness', 0) for p in portfolios]
        
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        scatter = ax.scatter(risks, returns, esg_scores, 
                           c=fitness, cmap='viridis', s=50, alpha=0.6)
        
        if self.best_portfolio:
            ax.scatter([self.best_portfolio['portfolio_risk']], 
                      [self.best_portfolio['total_return']],
                      [self.best_portfolio['avg_esg']], 
                      color='red', s=200, marker='*', 
                      label='Best Portfolio')
        
        ax.set_xlabel('Risk')
        ax.set_ylabel('Return')
        ax.set_zlabel('ESG Score')
        ax.set_title(f'{self.params.quantum_representation.name} GA Pareto Frontier')
        
        plt.colorbar(scatter, label='Fitness', pad=0.1)
        plt.legend()
        plt.tight_layout()
        plt.show()


# Factory function to create different quantum representations
def create_quantum_optimizer(representation: QuantumRepresentation,
                            investment_universe: pd.DataFrame,
                            performance_predictions: pd.DataFrame,
                            constraints=None,
                            **kwargs):
    """
    Factory function to create optimizer with specific quantum representation
    
    Args:
        representation: QUBIT, QUTRIT, or QUDIT
        investment_universe: DataFrame with crop-region combinations
        performance_predictions: DataFrame with predictions
        constraints: Portfolio constraints
        **kwargs: Additional parameters
    
    Returns:
        QuditGeneticOptimizer with specified representation
    """
    params = QudGAParameters(quantum_representation=representation, **kwargs)
    
    return QuditGeneticOptimizer(
        investment_universe=investment_universe,
        performance_predictions=performance_predictions,
        constraints=constraints,
        params=params
    )


# Backward compatibility for original GA
class GeneticPortfolioOptimizer(QuditGeneticOptimizer):
    """
    Backward compatibility wrapper for original GA
    Uses Qubit representation (2-state)
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Override with qubit representation for backward compatibility
        self.params.quantum_representation = QuantumRepresentation.QUBIT
        self.dim = 2
        print("  Note: Using Qubit representation (backward compatibility mode)")


if __name__ == "__main__":
    print("Qudit Genetic Algorithm module loaded")
    print("Available quantum representations: QUBIT (2-state), QUTRIT (3-state), QUDIT (4-state)")