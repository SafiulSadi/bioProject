#!/usr/bin/env python3
"""
Generate weighted quartets from aligned sequences for WQFM.
This script converts aligned sequences into quartet format for phylogenetic analysis.
"""

import os
import argparse
import random
import numpy as np
from itertools import combinations

def parse_args():
    parser = argparse.ArgumentParser(description="Generate weighted quartets for WQFM")
    parser.add_argument("--input", default="../data/processed/aligned.fasta",
                        help="Path to aligned sequences in FASTA format")
    parser.add_argument("--output", default="../data/processed/quartets.wqfm",
                        help="Path to output file for quartets")
    parser.add_argument("--sampling", type=float, default=1.0,
                        help="Fraction of quartets to sample (0-1)")
    parser.add_argument("--min_weight", type=float, default=0.1,
                        help="Minimum weight for quartets")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility")
    return parser.parse_args()

def read_fasta_simple(filename):
    """Simple FASTA reader that doesn't depend on BioPython."""
    sequences = {}
    current_id = None
    current_seq = []
    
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
    
    return sequences

def hamming_distance(seq1, seq2):
    """Calculate Hamming distance between two sequences."""
    if len(seq1) != len(seq2):
        raise ValueError("Sequences must have the same length")
    
    # Count mismatches, ignoring gaps
    mismatches = 0
    valid_positions = 0
    
    for c1, c2 in zip(seq1, seq2):
        if c1 != '-' and c2 != '-':  # Ignore positions with gaps
            valid_positions += 1
            if c1 != c2:
                mismatches += 1
    
    if valid_positions == 0:
        return 0.0
    
    return mismatches / valid_positions

def evaluate_quartet_topology(seq_dict, taxa):
    """
    Evaluate which quartet topology is best supported by the data.
    Returns the best topology and its weight.
    """
    a, b, c, d = taxa
    
    # Calculate pairwise distances
    try:
        # Three possible quartet topologies: (a,b)|(c,d), (a,c)|(b,d), (a,d)|(b,c)
        topology1_dist = (hamming_distance(seq_dict[a], seq_dict[b]) + 
                         hamming_distance(seq_dict[c], seq_dict[d]))
        
        topology2_dist = (hamming_distance(seq_dict[a], seq_dict[c]) + 
                         hamming_distance(seq_dict[b], seq_dict[d]))
        
        topology3_dist = (hamming_distance(seq_dict[a], seq_dict[d]) + 
                         hamming_distance(seq_dict[b], seq_dict[c]))
        
        # Create list of topologies with their distances
        topologies = [
            (((a, b), (c, d)), topology1_dist),
            (((a, c), (b, d)), topology2_dist),
            (((a, d), (b, c)), topology3_dist)
        ]
        
        # Sort by distance (ascending - smaller distance is better)
        topologies.sort(key=lambda x: x[1])
        
        # Calculate weight based on how much better the best topology is
        best_dist = topologies[0][1]
        second_best_dist = topologies[1][1]
        worst_dist = topologies[2][1]
        
        # Avoid division by zero
        if worst_dist == best_dist:
            weight = 1.0  # All topologies are equally good
        else:
            # Weight proportional to relative improvement
            weight = (second_best_dist - best_dist) / (worst_dist - best_dist)
            weight = max(weight, 0.1)  # Minimum weight
            weight = min(weight, 1.0)  # Maximum weight
        
        return topologies[0][0], weight
        
    except Exception as e:
        print(f"Error evaluating quartet {taxa}: {e}")
        # Return a default topology with minimum weight
        return ((a, b), (c, d)), 0.1

def format_quartet_for_wqfm(topology, weight):
    """Format quartet topology for WQFM input."""
    (group1, group2) = topology
    a, b = group1
    c, d = group2
    return f"(({a},{b}),({c},{d})); {weight:.6f}"

def main():
    args = parse_args()
    
    # Set random seed for reproducibility
    random.seed(args.seed)
    np.random.seed(args.seed)
    
    # Check if input file exists
    if not os.path.exists(args.input):
        print(f"Error: Input file {args.input} not found")
        print("Please run align_sequences.py first to create aligned sequences")
        return
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    # Read aligned sequences
    print(f"Reading aligned sequences from {args.input}")
    try:
        seq_dict = read_fasta_simple(args.input)
    except Exception as e:
        print(f"Error reading sequences: {e}")
        return
    
    taxa = list(seq_dict.keys())
    print(f"Found {len(taxa)} sequences: {taxa}")
    
    if len(taxa) < 4:
        print("Error: Need at least 4 sequences to generate quartets")
        return
    
    # Generate all possible quartets
    all_quartets = list(combinations(taxa, 4))
    total_quartets = len(all_quartets)
    print(f"Total possible quartets: {total_quartets}")
    
    # Sample quartets if requested
    if args.sampling < 1.0:
        num_quartets = max(1, int(total_quartets * args.sampling))
        sampled_quartets = random.sample(all_quartets, num_quartets)
        print(f"Sampling {num_quartets} quartets ({args.sampling*100:.1f}%)")
    else:
        sampled_quartets = all_quartets
        print(f"Using all {total_quartets} quartets")
    
    # Evaluate each quartet and write to output file
    print(f"Evaluating quartets and writing to {args.output}")
    
    valid_quartets = []
    
    with open(args.output, 'w') as f:
        # We'll write the header after we know how many valid quartets we have
        for i, quartet in enumerate(sampled_quartets):
            if (i + 1) % 1000 == 0:
                print(f"Processed {i + 1}/{len(sampled_quartets)} quartets")
            
            try:
                best_topology, weight = evaluate_quartet_topology(seq_dict, quartet)
                
                # Only include quartets with weight above minimum threshold
                if weight >= args.min_weight:
                    quartet_string = format_quartet_for_wqfm(best_topology, weight)
                    valid_quartets.append(quartet_string)
                    
            except Exception as e:
                print(f"Warning: Failed to evaluate quartet {quartet}: {e}")
                continue
    
    # Write the final output file with header
    with open(args.output, 'w') as f:
        f.write(f"{len(valid_quartets)}\n")
        for quartet_string in valid_quartets:
            f.write(quartet_string + "\n")
    
    print(f"Generated {len(valid_quartets)} valid quartets")
    print(f"Quartets written to {args.output}")
    
    # Print some statistics
    if valid_quartets:
        weights = [float(line.split(';')[1].strip()) for line in valid_quartets]
        print(f"Weight statistics:")
        print(f"  Mean: {np.mean(weights):.3f}")
        print(f"  Min: {np.min(weights):.3f}")
        print(f"  Max: {np.max(weights):.3f}")
        print(f"  Std: {np.std(weights):.3f}")

if __name__ == "__main__":
    main()
