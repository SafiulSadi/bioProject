#!/usr/bin/env python3
"""
Run WQFM on the generated quartets to construct a phylogenetic tree.
Can use either default parameters or GA-optimized parameters.
"""

import os
import argparse
import subprocess
import shutil
import json
import random
import matplotlib.pyplot as plt

def parse_args():
    parser = argparse.ArgumentParser(description="Run WQFM to construct a phylogenetic tree")
    parser.add_argument("--input", default="../data/processed/quartets.wqfm",
                        help="Path to quartet file in WQFM format")
    parser.add_argument("--output_tree", default="../results/trees/wqfm_tree.nwk",
                        help="Path to output Newick tree file")
    parser.add_argument("--output_figure", default="../results/figures/final_tree.svg",
                        help="Path to output tree figure")
    parser.add_argument("--threads", type=int, default=4,
                        help="Number of threads to use")
    parser.add_argument("--strategy", type=int, default=3,
                        help="Strategy for WQFM (1-3)")
    parser.add_argument("--weight_threshold", type=float, default=0.0,
                        help="Weight threshold for filtering quartets")
    parser.add_argument("--wqfm_path", default="../../wQFM-2020",
                        help="Path to WQFM installation directory")
    parser.add_argument("--use_optimized_params", action="store_true",
                        help="Use GA-optimized parameters from optimization results")
    parser.add_argument("--optimized_params_file", 
                        default="../results/optimization/optimized_params.json",
                        help="Path to optimized parameters JSON file")
    return parser.parse_args()

def load_optimized_parameters(params_file):
    """Load optimized parameters from JSON file."""
    try:
        with open(params_file, 'r') as f:
            params = json.load(f)
        return params
    except Exception as e:
        print(f"Error loading optimized parameters: {e}")
        return None

def create_sampled_quartets(input_file, sampling_rate, seed, output_dir):
    """Create a sampled quartet file for the given sampling rate."""
    # Create a temporary file for sampled quartets
    sampled_file = os.path.join(output_dir, "sampled_quartets.wqfm")
    
    # Read the input quartet file
    with open(input_file, 'r') as f_in:
        lines = f_in.readlines()
    
    # First line contains the number of quartets
    header = lines[0]
    quartets = lines[1:]
    
    # Sample quartets
    random.seed(seed)
    sampled_count = max(1, int(len(quartets) * sampling_rate))
    sampled_quartets = random.sample(quartets, min(sampled_count, len(quartets)))
    
    # Write sampled quartets to file
    with open(sampled_file, 'w') as f_out:
        f_out.write(f"{len(sampled_quartets)}\n")
        f_out.writelines(sampled_quartets)
    
    return sampled_file

def run_wqfm(args):
    """Run WQFM on the input quartet file."""
    # Create output directories if they don't exist
    os.makedirs(os.path.dirname(args.output_tree), exist_ok=True)
    os.makedirs(os.path.dirname(args.output_figure), exist_ok=True)
    
    # Determine which parameters to use
    input_file = args.input
    temp_processing_dir = None
    
    if args.use_optimized_params:
        params = load_optimized_parameters(args.optimized_params_file)
        if params:
            print("Using GA-optimized parameters:")
            for param, value in params.items():
                print(f"  {param}: {value}")
            
            # Update args with optimized parameters
            args.strategy = params.get('strategy', args.strategy)
            args.weight_threshold = params.get('weight_threshold', args.weight_threshold)
            
            # Handle sampling if needed
            sampling_rate = params.get('sampling_rate', 1.0)
            seed = params.get('seed', 42)
            
            # Create a temporary directory for processing
            temp_processing_dir = "temp_wqfm_processing"
            os.makedirs(temp_processing_dir, exist_ok=True)
            
            # Create sampled quartets if sampling rate < 1.0
            if sampling_rate < 1.0:
                print(f"Sampling quartets at rate {sampling_rate:.3f} with seed {seed}")
                input_file = create_sampled_quartets(args.input, sampling_rate, seed, temp_processing_dir)
            
            # Update output tree name for optimized version
            if "wqfm_tree.nwk" in args.output_tree:
                args.output_tree = args.output_tree.replace("wqfm_tree.nwk", "ga_optimized_tree.nwk")
        else:
            print("Failed to load optimized parameters. Using default parameters.")
    else:
        print("Using default parameters.")
    
    # Prepare WQFM command
    wqfm_exec = os.path.join(args.wqfm_path, "wQFM-2020")
    
    # Check if WQFM executable exists
    if not os.path.exists(wqfm_exec):
        print(f"WQFM executable not found at {wqfm_exec}")
        print("Please compile WQFM first. See README.md for instructions.")
        print("\nTo install WQFM:")
        print("git clone https://github.com/Mahim1997/wQFM-2020")
        print("cd wQFM-2020")
        print("make")
        return False
    
    # Create a temporary directory for WQFM output
    temp_output_dir = "temp_wqfm_output"
    os.makedirs(temp_output_dir, exist_ok=True)
    
    # Build the WQFM command
    cmd = [
        wqfm_exec,
        "-i", input_file,
        "-o", temp_output_dir,
        "-t", str(args.threads),
        "-s", str(args.strategy),
        "-w", str(args.weight_threshold)
    ]
    
    # Add seed if using optimized parameters
    if args.use_optimized_params and 'seed' in (params or {}):
        cmd.extend(["-r", str(params['seed'])])
    
    print(f"Running WQFM with command: {' '.join(cmd)}")
    
    try:
        # Run WQFM
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        
        # Find the output tree file
        tree_files = [f for f in os.listdir(temp_output_dir) if f.endswith(".tre")]
        if not tree_files:
            print("WQFM did not produce any tree files.")
            print("WQFM stdout:", result.stdout)
            print("WQFM stderr:", result.stderr)
            return False
        
        # Copy the tree file to the output location
        tree_source = os.path.join(temp_output_dir, tree_files[0])
        shutil.copy(tree_source, args.output_tree)
        print(f"Tree file saved to {args.output_tree}")
        
        # Clean up temporary directories
        shutil.rmtree(temp_output_dir)
        if temp_processing_dir and os.path.exists(temp_processing_dir):
            shutil.rmtree(temp_processing_dir)
        
        return True
    
    except subprocess.CalledProcessError as e:
        print(f"Error running WQFM: {e}")
        print("WQFM stdout:", e.stdout)
        print("WQFM stderr:", e.stderr)
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def visualize_tree_simple(tree_file, output_file):
    """Simple tree visualization without BioPython dependency."""
    try:
        # Read the tree file
        with open(tree_file, 'r') as f:
            tree_string = f.read().strip()
        
        # Extract taxa from the tree string
        taxa = []
        current_name = ""
        
        for char in tree_string:
            if char in "(),;":
                if current_name.strip():
                    taxa.append(current_name.strip())
                    current_name = ""
            elif char == ":":
                # Branch length follows, add current name and skip to next delimiter
                if current_name.strip():
                    taxa.append(current_name.strip())
                    current_name = ""
                # Skip until next delimiter
                break
            else:
                current_name += char
        
        # Create a simple tree visualization
        plt.figure(figsize=(12, 8))
        plt.text(0.5, 0.9, "Phylogenetic Tree", ha='center', va='center', 
                fontsize=16, fontweight='bold')
        
        # Display tree string
        plt.text(0.5, 0.5, tree_string, ha='center', va='center', 
                fontsize=10, fontfamily='monospace', wrap=True)
        
        # Display taxa list
        if taxa:
            taxa_text = "Taxa found: " + ", ".join(taxa[:10])  # Limit to first 10
            if len(taxa) > 10:
                taxa_text += f" ... and {len(taxa)-10} more"
            plt.text(0.5, 0.1, taxa_text, ha='center', va='center', fontsize=10)
        
        plt.xlim(0, 1)
        plt.ylim(0, 1)
        plt.axis('off')
        
        # Save the figure
        plt.savefig(output_file, format='svg', bbox_inches='tight', dpi=300)
        plt.close()
        
        print(f"Tree visualization saved to {output_file}")
        return True
        
    except Exception as e:
        print(f"Error creating tree visualization: {e}")
        return False

def display_tree_info(tree_file):
    """Display information about the generated tree."""
    try:
        with open(tree_file, 'r') as f:
            tree_string = f.read().strip()
        
        # Count basic tree statistics
        num_taxa = tree_string.count(',') + 1
        num_internal_nodes = tree_string.count('(')
        has_branch_lengths = ':' in tree_string
        
        print(f"\n=== Tree Information ===")
        print(f"Tree file: {tree_file}")
        print(f"Number of taxa: {num_taxa}")
        print(f"Number of internal nodes: {num_internal_nodes}")
        print(f"Has branch lengths: {has_branch_lengths}")
        print(f"Tree string length: {len(tree_string)} characters")
        
        # Show first part of tree string
        if len(tree_string) > 100:
            print(f"Tree string preview: {tree_string[:100]}...")
        else:
            print(f"Tree string: {tree_string}")
        
    except Exception as e:
        print(f"Error reading tree information: {e}")

def main():
    args = parse_args()
    
    # Check if input file exists
    if not os.path.exists(args.input):
        print(f"Error: Input file {args.input} not found")
        print("Please run generate_quartets.py first to create quartets")
        return
    
    # Run WQFM
    if run_wqfm(args):
        # Display tree information
        display_tree_info(args.output_tree)
        
        # Create tree visualization
        visualize_tree_simple(args.output_tree, args.output_figure)
        
        print(f"\n=== Analysis Complete ===")
        print(f"Phylogenetic tree: {args.output_tree}")
        print(f"Tree visualization: {args.output_figure}")
    else:
        print("Failed to run WQFM.")

if __name__ == "__main__":
    main()
