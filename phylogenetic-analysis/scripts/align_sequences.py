#!/usr/bin/env python3
"""
Sequence alignment script for phylogenetic analysis.
This script aligns sequences using MUSCLE for input to WQFM.
"""

import os
import argparse
import subprocess
from Bio import SeqIO, AlignIO
from Bio.Align.Applications import MuscleCommandline

def parse_args():
    parser = argparse.ArgumentParser(description="Align sequences for phylogenetic analysis")
    parser.add_argument("--input", default="../data/raw/sequences.fasta",
                        help="Path to input sequences in FASTA format")
    parser.add_argument("--output", default="../data/processed/aligned.fasta",
                        help="Path to output aligned sequences")
    parser.add_argument("--muscle_exe", default="muscle",
                        help="Path to MUSCLE executable (if not in PATH)")
    parser.add_argument("--method", choices=["muscle", "clustal"], default="muscle",
                        help="Alignment method to use")
    return parser.parse_args()

def check_muscle_installation():
    """Check if MUSCLE is installed and accessible."""
    try:
        subprocess.run(["muscle", "-version"], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL)
        return True
    except FileNotFoundError:
        return False

def align_with_muscle(input_file, output_file, muscle_exe="muscle"):
    """Align sequences using MUSCLE."""
    try:
        # Use MUSCLE command line
        muscle_cline = MuscleCommandline(muscle_exe, input=input_file, out=output_file)
        stdout, stderr = muscle_cline()
        
        print(f"MUSCLE alignment completed successfully")
        print(f"Aligned sequences saved to: {output_file}")
        return True
        
    except Exception as e:
        print(f"Error running MUSCLE: {e}")
        
        # Try alternative approach using subprocess
        try:
            cmd = [muscle_exe, "-align", input_file, "-output", output_file]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"MUSCLE alignment completed successfully")
                print(f"Aligned sequences saved to: {output_file}")
                return True
            else:
                print(f"MUSCLE error: {result.stderr}")
                return False
                
        except Exception as e2:
            print(f"Alternative MUSCLE approach failed: {e2}")
            return False

def simple_alignment_fallback(input_file, output_file):
    """Simple fallback alignment method if MUSCLE is not available."""
    print("MUSCLE not available, using simple alignment fallback...")
    
    # Read sequences
    sequences = list(SeqIO.parse(input_file, "fasta"))
    
    if len(sequences) < 2:
        print("Error: Need at least 2 sequences for alignment")
        return False
    
    # Find the maximum sequence length
    max_length = max(len(seq.seq) for seq in sequences)
    
    # Pad shorter sequences with gaps
    aligned_sequences = []
    for seq in sequences:
        padded_seq = str(seq.seq).ljust(max_length, '-')
        seq.seq = padded_seq
        aligned_sequences.append(seq)
    
    # Write aligned sequences
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    SeqIO.write(aligned_sequences, output_file, "fasta")
    
    print(f"Simple alignment completed")
    print(f"Aligned sequences saved to: {output_file}")
    return True

def validate_alignment(alignment_file):
    """Validate the alignment file."""
    try:
        alignment = AlignIO.read(alignment_file, "fasta")
        
        # Check if all sequences have the same length
        lengths = [len(record.seq) for record in alignment]
        if len(set(lengths)) != 1:
            print("Warning: Sequences in alignment have different lengths")
            return False
        
        print(f"Alignment validation successful:")
        print(f"  Number of sequences: {len(alignment)}")
        print(f"  Alignment length: {alignment.get_alignment_length()}")
        
        return True
        
    except Exception as e:
        print(f"Error validating alignment: {e}")
        return False

def main():
    args = parse_args()
    
    # Check if input file exists
    if not os.path.exists(args.input):
        print(f"Error: Input file {args.input} not found")
        print("Please place your sequences in FASTA format at this location")
        return
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    # Count input sequences
    sequences = list(SeqIO.parse(args.input, "fasta"))
    print(f"Found {len(sequences)} sequences in input file")
    
    if len(sequences) < 2:
        print("Error: Need at least 2 sequences for alignment")
        return
    
    # Perform alignment
    success = False
    
    if args.method == "muscle":
        if check_muscle_installation():
            success = align_with_muscle(args.input, args.output, args.muscle_exe)
        else:
            print("MUSCLE not found. Please install MUSCLE or use fallback alignment.")
            print("Installing MUSCLE: conda install -c bioconda muscle")
            success = simple_alignment_fallback(args.input, args.output)
    else:
        success = simple_alignment_fallback(args.input, args.output)
    
    if success:
        # Validate the alignment
        validate_alignment(args.output)
    else:
        print("Alignment failed")

if __name__ == "__main__":
    main()
