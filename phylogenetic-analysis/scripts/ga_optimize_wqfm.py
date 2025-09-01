#!/usr/bin/env python3
"""
Genetic Algorithm optimization for WQFM parameters.
This script finds optimal parameters for WQFM tree construction
by using a genetic algorithm approach.
"""

import os
import argparse
import subprocess
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import multiprocessing
import json
import time
import shutil
from datetime import datetime

# Define parameter ranges for GA optimization
PARAM_RANGES = {
    'strategy': [1, 2, 3],                # WQFM strategy (1, 2, or 3)
    'weight_threshold': [0.0, 1.0],       # Weight threshold for quartets
    'sampling_rate': [0.1, 1.0],          # Sampling rate for quartets
    'seed': [1, 1000]                     # Random seed
}

def parse_args():
    parser = argparse.ArgumentParser(description="GA optimization for WQFM parameters")
    parser.add_argument("--quartet_file", default="../data/processed/quartets.wqfm",
                        help="Path to quartet file in WQFM format")
    parser.add_argument("--reference_tree", default=None,
                        help="Path to reference tree for fitness evaluation")
    parser.add_argument("--output_dir", default="../results/optimization",
                        help="Directory to save optimization results")
    parser.add_argument("--wqfm_path", default="../../wQFM-2020",
                        help="Path to WQFM installation directory")
    parser.add_argument("--pop_size", type=int, default=20,
                        help="Population size for GA")
    parser.add_argument("--generations", type=int, default=15,
                        help="Number of generations for GA")
    parser.add_argument("--threads", type=int, default=min(4, multiprocessing.cpu_count()),
                        help="Number of threads for parallel evaluation")
    parser.add_argument("--mutation_rate", type=float, default=0.2,
                        help="Mutation rate for GA")
    parser.add_argument("--crossover_rate", type=float, default=0.7,
                        help="Crossover rate for GA")
    return parser.parse_args()

def read_tree_simple(tree_file):
    """Simple tree reader that extracts taxa names."""
    try:
        with open(tree_file, 'r') as f:
            tree_string = f.read().strip()
        
        # Extract taxa names from the tree string
        taxa = []
        current_name = ""
        in_name = False
        
        for char in tree_string:
            if char in "(),;":
                if current_name:
                    taxa.append(current_name)
                    current_name = ""
                in_name = False
            elif char in " \t\n":
                continue
            elif char == ":":
                # Branch length follows, skip until next delimiter
                if current_name:
                    taxa.append(current_name)
                    current_name = ""
                in_name = False
            else:
                current_name += char
                in_name = True
        
        return set(taxa)
    except Exception as e:
        print(f"Error reading tree {tree_file}: {e}")
        return None

def calculate_tree_score(tree_file):
    """
    Calculate a simple tree score based on tree structure.
    This is used when no reference tree is available.
    """
    try:
        with open(tree_file, 'r') as f:
            tree_string = f.read().strip()
        
        # Count internal nodes (represented by parentheses)
        internal_nodes = tree_string.count('(')
        
        # Count taxa
        taxa_count = len([x for x in tree_string.split(',') if x.strip()])
        
        # Prefer trees with appropriate number of internal nodes
        expected_internal = max(0, taxa_count - 3)
        score = abs(internal_nodes - expected_internal)
        
        return score
    except Exception as e:
        print(f"Error calculating tree score: {e}")
        return float('inf')

def run_wqfm(quartet_file, output_dir, wqfm_path, individual, run_id):
    """Run WQFM with parameters from an individual and return the tree path."""
    # Create temporary directory for this run
    temp_dir = os.path.join(output_dir, f"run_{run_id}")
    os.makedirs(temp_dir, exist_ok=True)
    
    # Extract parameters from individual
    strategy = individual['strategy']
    weight_threshold = individual['weight_threshold']
    sampling_rate = individual['sampling_rate']
    seed = individual['seed']
    
    # Create a sampled quartet file if sampling_rate < 1.0
    if sampling_rate < 1.0:
        sampled_quartet_file = os.path.join(temp_dir, "sampled_quartets.wqfm")
        try:
            with open(quartet_file, 'r') as f_in:
                lines = f_in.readlines()
            
            if len(lines) < 2:
                return None
                
            # First line contains the number of quartets
            header = lines[0]
            quartets = lines[1:]
            
            # Sample quartets
            random.seed(seed)
            sampled_count = max(1, int(len(quartets) * sampling_rate))
            sampled_quartets = random.sample(quartets, min(sampled_count, len(quartets)))
            
            # Write sampled quartets to file
            with open(sampled_quartet_file, 'w') as f_out:
                f_out.write(f"{len(sampled_quartets)}\n")
                f_out.writelines(sampled_quartets)
                
            input_file = sampled_quartet_file
        except Exception as e:
            print(f"Error creating sampled quartet file: {e}")
            input_file = quartet_file
    else:
        input_file = quartet_file
    
    # Prepare WQFM command
    wqfm_exec = os.path.join(wqfm_path, "wQFM-2020")
    
    # Check if WQFM executable exists
    if not os.path.exists(wqfm_exec):
        print(f"WQFM executable not found at {wqfm_exec}")
        return None
    
    # Build the WQFM command
    cmd = [
        wqfm_exec,
        "-i", input_file,
        "-o", temp_dir,
        "-t", "1",  # Use single thread for consistent evaluation
        "-s", str(strategy),
        "-w", str(weight_threshold),
        "-r", str(seed)
    ]
    
    try:
        # Run WQFM with timeout
        result = subprocess.run(cmd, check=True, 
                              stdout=subprocess.DEVNULL, 
                              stderr=subprocess.DEVNULL,
                              timeout=300)  # 5 minute timeout
        
        # Find the output tree file
        tree_files = [f for f in os.listdir(temp_dir) if f.endswith(".tre")]
        if not tree_files:
            return None
        
        # Return the path to the tree file
        return os.path.join(temp_dir, tree_files[0])
    
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        return None

def evaluate_individual(args):
    """Evaluate a single individual by running WQFM and calculating fitness."""
    individual, quartet_file, reference_tree, wqfm_path, output_dir, run_id = args
    
    # Run WQFM with the individual's parameters
    tree_path = run_wqfm(quartet_file, output_dir, wqfm_path, individual, run_id)
    
    if tree_path is None:
        return {'individual': individual, 'fitness': float('inf'), 'tree_path': None}
    
    # Calculate fitness
    if reference_tree and os.path.exists(reference_tree):
        # If reference tree is provided, calculate similarity
        try:
            ref_taxa = read_tree_simple(reference_tree)
            result_taxa = read_tree_simple(tree_path)
            
            if ref_taxa and result_taxa:
                # Calculate Jaccard similarity of taxa sets
                intersection = len(ref_taxa.intersection(result_taxa))
                union = len(ref_taxa.union(result_taxa))
                similarity = intersection / union if union > 0 else 0
                fitness = 1.0 - similarity  # Lower is better
            else:
                fitness = float('inf')
        except:
            fitness = float('inf')
    else:
        # If no reference tree, use tree structure score
        fitness = calculate_tree_score(tree_path)
    
    return {
        'individual': individual,
        'fitness': fitness,
        'tree_path': tree_path
    }

def create_individual():
    """Create a random individual with parameters in valid ranges."""
    individual = {}
    
    for param, range_values in PARAM_RANGES.items():
        if param == 'strategy':
            # Strategy is a discrete choice
            individual[param] = random.choice(range_values)
        else:
            # Other parameters are continuous ranges
            if isinstance(range_values[0], int):
                individual[param] = random.randint(range_values[0], range_values[1])
            else:
                individual[param] = random.uniform(range_values[0], range_values[1])
    
    return individual

def crossover(parent1, parent2):
    """Perform crossover between two parents to create a child."""
    child = {}
    
    for param in PARAM_RANGES.keys():
        # 50% chance to inherit from each parent
        if random.random() < 0.5:
            child[param] = parent1[param]
        else:
            child[param] = parent2[param]
    
    return child

def mutate(individual, mutation_rate):
    """Mutate an individual with the given mutation rate."""
    mutated = individual.copy()
    
    for param, range_values in PARAM_RANGES.items():
        # Mutate with probability mutation_rate
        if random.random() < mutation_rate:
            if param == 'strategy':
                # Strategy is a discrete choice
                mutated[param] = random.choice(range_values)
            else:
                # Other parameters are continuous ranges
                if isinstance(range_values[0], int):
                    mutated[param] = random.randint(range_values[0], range_values[1])
                else:
                    mutated[param] = random.uniform(range_values[0], range_values[1])
    
    return mutated

def selection(population, fitnesses, num_parents):
    """Select parents for the next generation using tournament selection."""
    selected_parents = []
    
    for _ in range(num_parents):
        # Tournament selection (size 3)
        tournament_size = min(3, len(population))
        tournament_indices = random.sample(range(len(population)), tournament_size)
        tournament_fitnesses = [fitnesses[i] for i in tournament_indices]
        
        # Select the best individual from the tournament
        best_idx = tournament_indices[np.argmin(tournament_fitnesses)]
        selected_parents.append(population[best_idx])
    
    return selected_parents

def run_ga_optimization(args):
    """Run the genetic algorithm optimization for WQFM parameters."""
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Initialize population
    population = [create_individual() for _ in range(args.pop_size)]
    
    # Keep track of best individuals and fitness over generations
    best_fitness_history = []
    best_individual_history = []
    all_individuals_history = []
    
    # Run GA for the specified number of generations
    for generation in range(args.generations):
        print(f"\nGeneration {generation+1}/{args.generations}")
        
        # Evaluate all individuals
        results = []
        for i, ind in enumerate(population):
            print(f"  Evaluating individual {i+1}/{len(population)}", end='\r')
            result = evaluate_individual((ind, args.quartet_file, args.reference_tree, 
                                        args.wqfm_path, args.output_dir, 
                                        f"gen{generation}_ind{i}"))
            results.append(result)
        
        # Extract fitnesses and update population with evaluated individuals
        fitnesses = [result['fitness'] for result in results]
        population = [result['individual'] for result in results]
        
        # Find the best individual in this generation
        best_idx = np.argmin(fitnesses)
        best_fitness = fitnesses[best_idx]
        best_individual = population[best_idx]
        
        # Save history
        best_fitness_history.append(best_fitness)
        best_individual_history.append(best_individual)
        
        # Save all individuals and their fitness for this generation
        generation_data = [{'individual': ind, 'fitness': fit} for ind, fit in zip(population, fitnesses)]
        all_individuals_history.append(generation_data)
        
        print(f"\nBest fitness: {best_fitness:.4f}")
        print(f"Best individual: {best_individual}")
        
        # Create new population for next generation
        if generation < args.generations - 1:  # Don't create new pop on last generation
            # Select parents for the next generation
            parents = selection(population, fitnesses, args.pop_size // 2)
            
            # Create new population through crossover and mutation
            new_population = []
            
            while len(new_population) < args.pop_size:
                # Select two parents
                parent1, parent2 = random.sample(parents, 2)
                
                # Crossover with probability crossover_rate
                if random.random() < args.crossover_rate:
                    child = crossover(parent1, parent2)
                else:
                    child = random.choice([parent1, parent2]).copy()
                
                # Mutate
                child = mutate(child, args.mutation_rate)
                
                # Add to new population
                new_population.append(child)
            
            # Replace population with new generation
            population = new_population
    
    # Find the best individual across all generations
    best_gen_idx = np.argmin(best_fitness_history)
    best_individual = best_individual_history[best_gen_idx]
    best_fitness = best_fitness_history[best_gen_idx]
    
    print(f"\n=== Optimization Complete ===")
    print(f"Best fitness: {best_fitness:.4f}")
    print(f"Best individual: {best_individual}")
    
    # Save results
    save_results(args.output_dir, best_individual, best_fitness_history, 
                 best_individual_history, all_individuals_history)
    
    return best_individual

def save_results(output_dir, best_individual, best_fitness_history, 
                best_individual_history, all_individuals_history):
    """Save optimization results to files."""
    # Save best individual as JSON
    with open(os.path.join(output_dir, "best_params.json"), 'w') as f:
        json.dump(best_individual, f, indent=4)
    
    # Save fitness history as CSV
    fitness_df = pd.DataFrame({
        'Generation': range(1, len(best_fitness_history) + 1),
        'Best_Fitness': best_fitness_history
    })
    fitness_df.to_csv(os.path.join(output_dir, "fitness_history.csv"), index=False)
    
    # Save all individuals and their fitness values
    all_data = []
    for gen, gen_data in enumerate(all_individuals_history):
        for ind_data in gen_data:
            row = {
                'Generation': gen + 1,
                'Fitness': ind_data['fitness']
            }
            row.update(ind_data['individual'])
            all_data.append(row)
    
    all_data_df = pd.DataFrame(all_data)
    all_data_df.to_csv(os.path.join(output_dir, "ga_results.csv"), index=False)
    
    # Plot fitness convergence
    plt.figure(figsize=(10, 6))
    plt.plot(range(1, len(best_fitness_history) + 1), best_fitness_history, 'o-')
    plt.xlabel('Generation')
    plt.ylabel('Best Fitness')
    plt.title('GA Optimization Convergence')
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, "fitness_convergence.png"))
    plt.close()
    
    # Plot parameter convergence
    if len(best_individual_history) > 1:
        param_history = {param: [ind[param] for ind in best_individual_history] 
                        for param in PARAM_RANGES.keys()}
        
        plt.figure(figsize=(12, 8))
        for i, (param, values) in enumerate(param_history.items()):
            plt.subplot(2, 2, i+1)
            plt.plot(range(1, len(values) + 1), values, 'o-')
            plt.xlabel('Generation')
            plt.ylabel(f'{param}')
            plt.title(f'{param} Convergence')
            plt.grid(True)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "parameter_convergence.png"))
        plt.close()

def main():
    args = parse_args()
    start_time = time.time()
    
    # Check if quartet file exists
    if not os.path.exists(args.quartet_file):
        print(f"Error: Quartet file {args.quartet_file} not found")
        print("Please run generate_quartets.py first to create quartets")
        return
    
    # Check if WQFM executable exists
    wqfm_exec = os.path.join(args.wqfm_path, "wQFM-2020")
    if not os.path.exists(wqfm_exec):
        print(f"Error: WQFM executable not found at {wqfm_exec}")
        print("Please install WQFM first. See README.md for instructions.")
        return
    
    print("Starting GA optimization for WQFM parameters...")
    print(f"Population size: {args.pop_size}")
    print(f"Generations: {args.generations}")
    print(f"Mutation rate: {args.mutation_rate}")
    print(f"Crossover rate: {args.crossover_rate}")
    
    # Run GA optimization
    best_params = run_ga_optimization(args)
    
    # Print total runtime
    runtime = time.time() - start_time
    print(f"\nTotal runtime: {runtime:.2f} seconds ({runtime/60:.2f} minutes)")
    
    # Save best parameters to a format that can be used by run_wqfm.py
    with open(os.path.join(args.output_dir, "optimized_params.json"), 'w') as f:
        json.dump(best_params, f, indent=4)
    
    print(f"\nOptimized parameters saved to {args.output_dir}/optimized_params.json")

if __name__ == "__main__":
    main()
