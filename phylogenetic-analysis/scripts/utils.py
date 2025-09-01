#!/usr/bin/env python3
"""
Utility functions for phylogenetic analysis and data handling.
"""

import os
import json
import csv
import matplotlib.pyplot as plt
import numpy as np

def read_fasta_simple(filename):
    """Simple FASTA reader that doesn't depend on external libraries."""
    sequences = {}
    current_id = None
    current_seq = []
    
    try:
        with open(filename, 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith('>'):
                    if current_id is not None:
                        sequences[current_id] = ''.join(current_seq)
                    current_id = line[1:]  # Remove '>' character
                    current_seq = []
                else:
                    current_seq.append(line)
            
            # Don't forget the last sequence
            if current_id is not None:
                sequences[current_id] = ''.join(current_seq)
    except Exception as e:
        print(f"Error reading FASTA file {filename}: {e}")
        return {}
    
    return sequences

def write_fasta_simple(sequences, filename):
    """Simple FASTA writer."""
    try:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w') as f:
            for seq_id, sequence in sequences.items():
                f.write(f">{seq_id}\n")
                # Write sequence in lines of 80 characters
                for i in range(0, len(sequence), 80):
                    f.write(sequence[i:i+80] + "\n")
        return True
    except Exception as e:
        print(f"Error writing FASTA file {filename}: {e}")
        return False

def validate_sequences(sequences):
    """Validate sequence data and provide statistics."""
    if not sequences:
        print("No sequences found")
        return False
    
    print(f"Sequence validation:")
    print(f"  Number of sequences: {len(sequences)}")
    
    # Check sequence lengths
    lengths = [len(seq) for seq in sequences.values()]
    min_length = min(lengths)
    max_length = max(lengths)
    avg_length = np.mean(lengths)
    
    print(f"  Sequence lengths: min={min_length}, max={max_length}, avg={avg_length:.1f}")
    
    # Check for empty sequences
    empty_seqs = [seq_id for seq_id, seq in sequences.items() if len(seq) == 0]
    if empty_seqs:
        print(f"  Warning: {len(empty_seqs)} empty sequences found: {empty_seqs}")
    
    # Check sequence composition
    all_chars = set()
    for seq in sequences.values():
        all_chars.update(seq.upper())
    
    print(f"  Characters found: {sorted(all_chars)}")
    
    # Check for DNA/RNA/Protein
    dna_chars = {'A', 'T', 'G', 'C', 'N', '-'}
    rna_chars = {'A', 'U', 'G', 'C', 'N', '-'}
    
    if all_chars.issubset(dna_chars):
        print("  Sequence type: DNA")
    elif all_chars.issubset(rna_chars):
        print("  Sequence type: RNA")
    else:
        print("  Sequence type: Protein or other")
    
    return True

def plot_optimization_results(results_dir):
    """Plot GA optimization results."""
    try:
        # Read fitness history
        fitness_file = os.path.join(results_dir, "fitness_history.csv")
        if os.path.exists(fitness_file):
            with open(fitness_file, 'r') as f:
                reader = csv.DictReader(f)
                generations = []
                fitness_values = []
                for row in reader:
                    generations.append(int(row['Generation']))
                    fitness_values.append(float(row['Best_Fitness']))
            
            # Plot fitness convergence
            plt.figure(figsize=(10, 6))
            plt.plot(generations, fitness_values, 'o-', linewidth=2, markersize=6)
            plt.xlabel('Generation')
            plt.ylabel('Best Fitness')
            plt.title('GA Optimization Convergence')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            output_file = os.path.join(results_dir, "fitness_plot.png")
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            print(f"Fitness plot saved to {output_file}")
            return True
            
    except Exception as e:
        print(f"Error plotting optimization results: {e}")
        return False

def compare_parameters(results_dir):
    """Compare different parameter combinations from GA results."""
    try:
        ga_results_file = os.path.join(results_dir, "ga_results.csv")
        if not os.path.exists(ga_results_file):
            print("GA results file not found")
            return False
        
        # Read GA results
        data = []
        with open(ga_results_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        
        if not data:
            print("No data found in GA results")
            return False
        
        # Analyze parameter performance
        print(f"\n=== Parameter Analysis ===")
        print(f"Total evaluations: {len(data)}")
        
        # Find best parameters
        best_row = min(data, key=lambda x: float(x['Fitness']))
        print(f"Best fitness: {best_row['Fitness']}")
        print(f"Best parameters:")
        for key, value in best_row.items():
            if key not in ['Generation', 'Fitness']:
                print(f"  {key}: {value}")
        
        # Analyze strategy performance
        strategies = {}
        for row in data:
            strategy = row.get('strategy', 'unknown')
            fitness = float(row['Fitness'])
            if strategy not in strategies:
                strategies[strategy] = []
            strategies[strategy].append(fitness)
        
        print(f"\nStrategy performance:")
        for strategy, fitness_list in strategies.items():
            avg_fitness = np.mean(fitness_list)
            min_fitness = np.min(fitness_list)
            print(f"  Strategy {strategy}: avg={avg_fitness:.4f}, best={min_fitness:.4f}, n={len(fitness_list)}")
        
        return True
        
    except Exception as e:
        print(f"Error comparing parameters: {e}")
        return False

def create_sample_sequences(output_file, num_sequences=5, sequence_length=1000):
    """Create sample sequences for testing."""
    import random
    
    sequences = {}
    bases = ['A', 'T', 'G', 'C']
    
    for i in range(num_sequences):
        seq_id = f"sequence_{i+1}"
        sequence = ''.join(random.choice(bases) for _ in range(sequence_length))
        sequences[seq_id] = sequence
    
    if write_fasta_simple(sequences, output_file):
        print(f"Sample sequences created: {output_file}")
        return True
    else:
        return False

def summarize_results(project_dir):
    """Summarize all results from the phylogenetic analysis."""
    print(f"\n=== Project Summary ===")
    print(f"Project directory: {project_dir}")
    
    # Check for input data
    raw_data = os.path.join(project_dir, "data", "raw", "sequences.fasta")
    if os.path.exists(raw_data):
        sequences = read_fasta_simple(raw_data)
        print(f"Input sequences: {len(sequences)} sequences")
    else:
        print("Input sequences: Not found")
    
    # Check for aligned data
    aligned_data = os.path.join(project_dir, "data", "processed", "aligned.fasta")
    if os.path.exists(aligned_data):
        aligned_sequences = read_fasta_simple(aligned_data)
        print(f"Aligned sequences: {len(aligned_sequences)} sequences")
    else:
        print("Aligned sequences: Not found")
    
    # Check for quartets
    quartets_file = os.path.join(project_dir, "data", "processed", "quartets.wqfm")
    if os.path.exists(quartets_file):
        with open(quartets_file, 'r') as f:
            first_line = f.readline().strip()
            try:
                num_quartets = int(first_line)
                print(f"Generated quartets: {num_quartets}")
            except:
                print("Generated quartets: File exists but format unclear")
    else:
        print("Generated quartets: Not found")
    
    # Check for optimization results
    opt_dir = os.path.join(project_dir, "results", "optimization")
    if os.path.exists(opt_dir):
        best_params_file = os.path.join(opt_dir, "best_params.json")
        if os.path.exists(best_params_file):
            with open(best_params_file, 'r') as f:
                best_params = json.load(f)
            print(f"GA optimization: Completed")
            print(f"Best parameters: {best_params}")
        else:
            print("GA optimization: Directory exists but no results found")
    else:
        print("GA optimization: Not run")
    
    # Check for final trees
    trees_dir = os.path.join(project_dir, "results", "trees")
    if os.path.exists(trees_dir):
        tree_files = [f for f in os.listdir(trees_dir) if f.endswith('.nwk')]
        print(f"Generated trees: {len(tree_files)} files")
        for tree_file in tree_files:
            print(f"  - {tree_file}")
    else:
        print("Generated trees: None found")
    
    # Check for figures
    figures_dir = os.path.join(project_dir, "results", "figures")
    if os.path.exists(figures_dir):
        figure_files = [f for f in os.listdir(figures_dir) if f.endswith(('.png', '.svg', '.pdf'))]
        print(f"Generated figures: {len(figure_files)} files")
        for fig_file in figure_files:
            print(f"  - {fig_file}")
    else:
        print("Generated figures: None found")

def main():
    """Main function for testing utilities."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Phylogenetic analysis utilities")
    parser.add_argument("--action", choices=["validate", "sample", "summarize", "plot"], 
                        default="summarize", help="Action to perform")
    parser.add_argument("--input", help="Input file for validation")
    parser.add_argument("--output", help="Output file for sample creation")
    parser.add_argument("--project_dir", default="..", help="Project directory for summary")
    parser.add_argument("--results_dir", help="Results directory for plotting")
    
    args = parser.parse_args()
    
    if args.action == "validate" and args.input:
        sequences = read_fasta_simple(args.input)
        validate_sequences(sequences)
    elif args.action == "sample" and args.output:
        create_sample_sequences(args.output)
    elif args.action == "summarize":
        summarize_results(args.project_dir)
    elif args.action == "plot" and args.results_dir:
        plot_optimization_results(args.results_dir)
        compare_parameters(args.results_dir)
    else:
        print("Please specify valid action and required arguments")

if __name__ == "__main__":
    main()
