#!/usr/bin/env python3
"""
Compare baseline WQFM results with GA-optimized WQFM results.
This script analyzes tree topology differences and parameter performance.
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from Bio import Phylo
from io import StringIO
import matplotlib.pyplot as plt
import seaborn as sns

def load_tree(tree_file):
    """Load and parse a Newick tree file."""
    try:
        with open(tree_file, 'r') as f:
            tree_string = f.read().strip()
        
        # Parse the tree
        tree = Phylo.read(StringIO(tree_string), "newick")
        return tree, tree_string
    except Exception as e:
        print(f"Error loading tree {tree_file}: {e}")
        return None, None

def get_taxa_groups(tree_string):
    """Extract taxonomic groups from tree structure."""
    groups = {
        'Primates': [],
        'Rodents': [],
        'Carnivores': [],
        'Ungulates': [],
        'Marine mammals': [],
        'Other mammals': []
    }
    
    # Define taxonomic classifications
    primate_taxa = ['Homo_sapiens', 'Pan_troglodytes', 'Gorilla_gorilla', 'Pongo_abelii', 
                   'Hylobates_lar', 'Macaca_mulatta', 'Papio_anubis', 'Chlorocebus_sabaeus',
                   'Callithrix_jacchus', 'Tarsius_syrichta', 'Lemur_catta', 'Otolemur_garnettii']
    
    rodent_taxa = ['Mus_musculus', 'Rattus_norvegicus', 'Sciurus_vulgaris']
    
    carnivore_taxa = ['Canis_lupus', 'Felis_catus', 'Ursus_americanus', 'Ailuropoda_melanoleuca']
    
    ungulate_taxa = ['Equus_caballus', 'Rhinoceros_unicornis', 'Sus_scrofa', 'Bos_taurus', 
                    'Ovis_aries', 'Capra_hircus']
    
    marine_taxa = ['Tursiops_truncatus', 'Balaena_mysticetus']
    
    # Count occurrences in tree string
    for taxon in primate_taxa:
        if taxon in tree_string:
            groups['Primates'].append(taxon)
    
    for taxon in rodent_taxa:
        if taxon in tree_string:
            groups['Rodents'].append(taxon)
    
    for taxon in carnivore_taxa:
        if taxon in tree_string:
            groups['Carnivores'].append(taxon)
    
    for taxon in ungulate_taxa:
        if taxon in tree_string:
            groups['Ungulates'].append(taxon)
    
    for taxon in marine_taxa:
        if taxon in tree_string:
            groups['Marine mammals'].append(taxon)
    
    # Find remaining taxa
    all_classified = (primate_taxa + rodent_taxa + carnivore_taxa + 
                     ungulate_taxa + marine_taxa)
    
    # Extract all taxa from tree string (simple approach)
    import re
    taxa_pattern = r'([A-Z][a-z]+_[a-z]+)'
    all_taxa = set(re.findall(taxa_pattern, tree_string))
    
    for taxon in all_taxa:
        if taxon not in all_classified:
            groups['Other mammals'].append(taxon)
    
    return groups

def calculate_tree_distance(tree1_string, tree2_string):
    """Calculate a simple topological distance between two trees."""
    # This is a simplified distance metric
    # Count differences in adjacent taxa relationships
    
    def get_adjacency_pairs(tree_string):
        """Extract adjacent taxa pairs from tree structure."""
        pairs = set()
        # Simple approach: find taxa that appear close together in string
        import re
        taxa = re.findall(r'([A-Z][a-z]+_[a-z]+)', tree_string)
        
        # Look for taxa within the same parenthetical groups
        groups = re.findall(r'\([^()]+\)', tree_string)
        for group in groups:
            group_taxa = re.findall(r'([A-Z][a-z]+_[a-z]+)', group)
            if len(group_taxa) > 1:
                for i in range(len(group_taxa)):
                    for j in range(i+1, len(group_taxa)):
                        pairs.add(tuple(sorted([group_taxa[i], group_taxa[j]])))
        
        return pairs
    
    pairs1 = get_adjacency_pairs(tree1_string)
    pairs2 = get_adjacency_pairs(tree2_string)
    
    # Calculate Jaccard distance
    intersection = len(pairs1.intersection(pairs2))
    union = len(pairs1.union(pairs2))
    
    if union == 0:
        return 0.0
    
    jaccard_similarity = intersection / union
    jaccard_distance = 1 - jaccard_similarity
    
    return jaccard_distance, len(pairs1), len(pairs2), intersection, union

def analyze_ga_performance():
    """Analyze genetic algorithm optimization performance."""
    try:
        # Load GA results
        ga_file = "../results/optimization/ga_results.csv"
        if os.path.exists(ga_file):
            ga_results = pd.read_csv(ga_file)
            
            print("=== GA Optimization Performance ===")
            print(f"Total generations: {ga_results['generation'].max() + 1}")
            print(f"Total evaluations: {len(ga_results)}")
            print(f"Best fitness achieved: {ga_results['fitness'].min():.3f}")
            print(f"Final generation best: {ga_results[ga_results['generation'] == ga_results['generation'].max()]['fitness'].min():.3f}")
            
            # Strategy performance
            strategy_stats = ga_results.groupby('strategy')['fitness'].agg(['min', 'mean', 'count'])
            print("\nStrategy Performance:")
            for strategy in strategy_stats.index:
                stats = strategy_stats.loc[strategy]
                print(f"  Strategy {strategy}: Best={stats['min']:.3f}, Mean={stats['mean']:.3f}, Evaluations={stats['count']}")
            
            return ga_results
        else:
            print("GA results file not found")
            return None
    
    except Exception as e:
        print(f"Error analyzing GA performance: {e}")
        return None

def main():
    """Main comparison analysis."""
    print("🔬 Baseline vs GA-Optimized WQFM Comparison")
    print("=" * 60)
    
    # File paths
    baseline_tree = "../results/trees/baseline_tree.nwk"
    optimized_tree = "../results/trees/ga_optimized_tree.nwk"
    optimized_params = "../results/optimization/optimized_params.json"
    
    # Load trees
    print("Loading trees...")
    baseline_tree_obj, baseline_string = load_tree(baseline_tree)
    optimized_tree_obj, optimized_string = load_tree(optimized_tree)
    
    if not baseline_string or not optimized_string:
        print("❌ Failed to load one or both trees")
        return
    
    print("✅ Both trees loaded successfully")
    
    # Basic tree statistics
    print("\n=== Tree Statistics ===")
    print(f"Baseline tree length: {len(baseline_string)} characters")
    print(f"Optimized tree length: {len(optimized_string)} characters")
    
    # Load optimized parameters
    try:
        with open(optimized_params, 'r') as f:
            opt_params = json.load(f)
        
        print("\n=== Parameter Comparison ===")
        print("Baseline parameters:")
        print("  Strategy: 1")
        print("  Weight threshold: 0.5")
        print("  Sampling rate: 1.0 (no sampling)")
        
        print("\nGA-optimized parameters:")
        print(f"  Strategy: {opt_params['strategy']}")
        print(f"  Weight threshold: {opt_params['weight_threshold']:.3f}")
        print(f"  Sampling rate: {opt_params['sampling_rate']:.3f}")
        print(f"  Seed: {opt_params['seed']}")
        
    except Exception as e:
        print(f"Could not load optimized parameters: {e}")
        opt_params = None
    
    # Tree topology comparison
    print("\n=== Tree Topology Comparison ===")
    distance, pairs1, pairs2, intersection, union = calculate_tree_distance(baseline_string, optimized_string)
    
    print(f"Topological distance (Jaccard): {distance:.3f}")
    print(f"Baseline tree relationships: {pairs1}")
    print(f"Optimized tree relationships: {pairs2}")
    print(f"Shared relationships: {intersection}")
    print(f"Total unique relationships: {union}")
    
    if distance < 0.1:
        print("✅ Trees are very similar topologically")
    elif distance < 0.3:
        print("⚠️  Trees have moderate differences")
    else:
        print("❌ Trees have significant topological differences")
    
    # Taxonomic group analysis
    print("\n=== Taxonomic Group Analysis ===")
    baseline_groups = get_taxa_groups(baseline_string)
    optimized_groups = get_taxa_groups(optimized_string)
    
    print("Group counts:")
    for group in baseline_groups:
        baseline_count = len(baseline_groups[group])
        optimized_count = len(optimized_groups[group])
        print(f"  {group}: Baseline={baseline_count}, Optimized={optimized_count}")
    
    # GA performance analysis
    print("\n=== GA Optimization Analysis ===")
    ga_results = analyze_ga_performance()
    
    # Summary and recommendations
    print("\n=== Summary ===")
    if opt_params:
        strategy_change = "✅ Strategy changed" if opt_params['strategy'] != 1 else "➡️  Strategy unchanged"
        threshold_change = "✅ Threshold optimized" if abs(opt_params['weight_threshold'] - 0.5) > 0.01 else "➡️  Threshold similar"
        sampling_used = "✅ Quartet sampling applied" if opt_params['sampling_rate'] < 1.0 else "➡️  No sampling used"
        
        print(f"{strategy_change}: {opt_params['strategy']} vs baseline 1")
        print(f"{threshold_change}: {opt_params['weight_threshold']:.3f} vs baseline 0.5")
        print(f"{sampling_used}: {opt_params['sampling_rate']:.1%} vs baseline 100%")
    
    print(f"Tree similarity: {(1-distance)*100:.1f}%")
    
    if distance < 0.2 and opt_params and opt_params['sampling_rate'] < 1.0:
        print("\n🎯 Conclusion: GA optimization successfully found parameters that")
        print("   produce similar tree quality with improved computational efficiency")
        print("   through quartet sampling.")
    elif distance < 0.2:
        print("\n🎯 Conclusion: GA optimization confirmed that the baseline parameters")
        print("   are already quite good for this dataset.")
    else:
        print("\n🎯 Conclusion: GA optimization found significantly different parameters")
        print("   that may better capture the evolutionary relationships in this dataset.")

if __name__ == "__main__":
    # Change to the scripts directory to ensure relative paths work
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()
