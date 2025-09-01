#!/usr/bin/env python3
"""
Main pipeline script for GA-optimized WQFM phylogenetic analysis.
This script runs the complete workflow from sequence alignment to tree construction.
"""

import os
import sys
import argparse
import subprocess
import time
from datetime import datetime

def parse_args():
    parser = argparse.ArgumentParser(description="GA-optimized WQFM phylogenetic analysis pipeline")
    parser.add_argument("--input_sequences", default="data/raw/sequences.fasta",
                        help="Path to input sequences in FASTA format")
    parser.add_argument("--skip_alignment", action="store_true",
                        help="Skip sequence alignment step")
    parser.add_argument("--skip_quartets", action="store_true",
                        help="Skip quartet generation step")
    parser.add_argument("--skip_optimization", action="store_true",
                        help="Skip GA optimization step")
    parser.add_argument("--use_default_params", action="store_true",
                        help="Use default WQFM parameters instead of optimization")
    parser.add_argument("--ga_generations", type=int, default=10,
                        help="Number of GA generations")
    parser.add_argument("--ga_population", type=int, default=15,
                        help="GA population size")
    parser.add_argument("--threads", type=int, default=4,
                        help="Number of threads to use")
    return parser.parse_args()

def run_command(cmd, description, cwd=None):
    """Run a command and handle errors."""
    print(f"\n{'='*50}")
    print(f"Step: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*50}")
    
    start_time = time.time()
    
    try:
        if cwd:
            result = subprocess.run(cmd, check=True, cwd=cwd, capture_output=True, text=True)
        else:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        
        elapsed_time = time.time() - start_time
        print(f"✓ {description} completed successfully in {elapsed_time:.2f} seconds")
        
        if result.stdout:
            print("Output:")
            print(result.stdout)
        
        return True
        
    except subprocess.CalledProcessError as e:
        elapsed_time = time.time() - start_time
        print(f"✗ {description} failed after {elapsed_time:.2f} seconds")
        print(f"Error code: {e.returncode}")
        print(f"Error output: {e.stderr}")
        if e.stdout:
            print(f"Standard output: {e.stdout}")
        return False
    except Exception as e:
        elapsed_time = time.time() - start_time
        print(f"✗ {description} failed after {elapsed_time:.2f} seconds")
        print(f"Unexpected error: {e}")
        return False

def check_dependencies():
    """Check if required tools are available."""
    print("Checking dependencies...")
    
    # Check Python packages
    required_packages = ['numpy', 'matplotlib', 'pandas']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package} is available")
        except ImportError:
            print(f"✗ {package} is missing")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {missing_packages}")
        print("Please install them using:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True

def check_file_exists(filepath, description):
    """Check if a file exists and report."""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description} not found: {filepath}")
        return False

def main():
    args = parse_args()
    
    print("GA-Optimized WQFM Phylogenetic Analysis Pipeline")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Working directory: {os.getcwd()}")
    
    # Check dependencies
    if not check_dependencies():
        print("Please install missing dependencies before running the pipeline.")
        return 1
    
    # Check input file
    if not check_file_exists(args.input_sequences, "Input sequences"):
        print(f"Please place your sequences in FASTA format at: {args.input_sequences}")
        return 1
    
    # Change to scripts directory for running scripts
    scripts_dir = "scripts"
    if not os.path.exists(scripts_dir):
        print(f"Scripts directory not found: {scripts_dir}")
        return 1
    
    success_count = 0
    total_steps = 0
    
    # Step 1: Sequence Alignment
    total_steps += 1
    if not args.skip_alignment:
        print(f"\n🧬 Step 1: Sequence Alignment")
        cmd = [sys.executable, "align_sequences.py", 
               "--input", f"../{args.input_sequences}",
               "--output", "../data/processed/aligned.fasta"]
        
        if run_command(cmd, "Sequence alignment", cwd=scripts_dir):
            success_count += 1
        else:
            print("Sequence alignment failed. Stopping pipeline.")
            return 1
    else:
        print("🧬 Step 1: Sequence Alignment (SKIPPED)")
        if check_file_exists("data/processed/aligned.fasta", "Aligned sequences"):
            success_count += 1
        else:
            print("Aligned sequences not found and alignment was skipped.")
            return 1
    
    # Step 2: Quartet Generation
    total_steps += 1
    if not args.skip_quartets:
        print(f"\n🔢 Step 2: Quartet Generation")
        cmd = [sys.executable, "generate_quartets.py",
               "--input", "../data/processed/aligned.fasta",
               "--output", "../data/processed/quartets.wqfm"]
        
        if run_command(cmd, "Quartet generation", cwd=scripts_dir):
            success_count += 1
        else:
            print("Quartet generation failed. Stopping pipeline.")
            return 1
    else:
        print("🔢 Step 2: Quartet Generation (SKIPPED)")
        if check_file_exists("data/processed/quartets.wqfm", "Generated quartets"):
            success_count += 1
        else:
            print("Quartets not found and generation was skipped.")
            return 1
    
    # Step 3: GA Optimization (optional)
    total_steps += 1
    if not args.skip_optimization and not args.use_default_params:
        print(f"\n🧠 Step 3: GA Optimization")
        cmd = [sys.executable, "ga_optimize_wqfm.py",
               "--quartet_file", "../data/processed/quartets.wqfm",
               "--output_dir", "../results/optimization",
               "--generations", str(args.ga_generations),
               "--pop_size", str(args.ga_population),
               "--threads", str(args.threads)]
        
        if run_command(cmd, "GA optimization", cwd=scripts_dir):
            success_count += 1
        else:
            print("GA optimization failed. Continuing with default parameters.")
            args.use_default_params = True
    else:
        if args.use_default_params:
            print("🧠 Step 3: GA Optimization (SKIPPED - using default parameters)")
        else:
            print("🧠 Step 3: GA Optimization (SKIPPED)")
        
        if not args.use_default_params and check_file_exists("results/optimization/optimized_params.json", "Optimized parameters"):
            success_count += 1
        elif args.use_default_params:
            success_count += 1
    
    # Step 4: Tree Construction
    total_steps += 1
    print(f"\n🌳 Step 4: Tree Construction with WQFM")
    
    cmd = [sys.executable, "run_wqfm.py",
           "--input", "../data/processed/quartets.wqfm",
           "--threads", str(args.threads)]
    
    if not args.use_default_params and not args.skip_optimization:
        cmd.extend(["--use_optimized_params",
                   "--optimized_params_file", "../results/optimization/optimized_params.json"])
    
    if run_command(cmd, "Tree construction", cwd=scripts_dir):
        success_count += 1
    else:
        print("Tree construction failed.")
        return 1
    
    # Pipeline Summary
    print(f"\n{'='*60}")
    print("PIPELINE SUMMARY")
    print(f"{'='*60}")
    print(f"Total steps: {total_steps}")
    print(f"Successful steps: {success_count}")
    print(f"Success rate: {success_count/total_steps*100:.1f}%")
    
    if success_count == total_steps:
        print("✓ Pipeline completed successfully!")
        
        # Show results
        print(f"\n📊 Results:")
        if check_file_exists("results/trees/wqfm_tree.nwk", "Standard WQFM tree"):
            pass
        if check_file_exists("results/trees/ga_optimized_tree.nwk", "GA-optimized tree"):
            pass
        if check_file_exists("results/figures/final_tree.svg", "Tree visualization"):
            pass
        if check_file_exists("results/optimization/ga_results.csv", "GA optimization results"):
            pass
        
        print(f"\n🎉 Phylogenetic analysis complete!")
        print(f"Check the 'results' directory for output files.")
        
    else:
        print(f"✗ Pipeline completed with {total_steps - success_count} failed steps.")
        return 1
    
    print(f"\nFinished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
