#!/usr/bin/env python
"""
Design sequences for RFdiffusion-generated structures using ProteinMPNN.

This script:
1. Loads original and generated structures (supports .pdb, .cif, .pdb.gz, .cif.gz)
2. Uses PyMOL to align structures and identify new/unaligned regions
3. Runs ProteinMPNN soluble model on only the new regions
4. Preserves original sequences in unchanged regions
"""

import argparse
import json
import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False
    print("Note: Install tqdm for progress bars: pip install tqdm")

import pymol_utils
from protein_mpnn_run import main as mpnn_main


def validate_inputs(original_pdb: str, generated_pdb: str) -> bool:
    """Validate that input files exist and are accessible."""
    if not os.path.exists(original_pdb):
        print(f"Error: Original PDB file not found: {original_pdb}")
        return False
    
    if not os.path.exists(generated_pdb):
        print(f"Error: Generated PDB path not found: {generated_pdb}")
        return False
    
    return True


def get_structure_files(path: str) -> list:
    """
    Get structure files from path. If path is a file, return it.
    If path is a directory, return all structure files in it.
    
    Args:
        path: Path to file or directory
    
    Returns:
        List of structure file paths
    """
    if os.path.isfile(path):
        return [path]
    
    if os.path.isdir(path):
        structure_files = []
        extensions = ('.pdb', '.cif', '.pdb.gz', '.cif.gz')
        
        for file in sorted(os.listdir(path)):
            if file.endswith(extensions):
                structure_files.append(os.path.join(path, file))
        
        return structure_files
    
    return []


def align_and_identify_regions(
    original_pdb: str, generated_pdb: str, verbose: bool = True
) -> tuple:
    """
    Use PyMOL to align structures and identify regions to design.
    
    Returns:
        Tuple of (aligned_residues, designable_residues, alignment_stats)
    """
    print("\n" + "="*60)
    print("STEP 1: Aligning structures with PyMOL")
    print("="*60)
    
    # Initialize PyMOL session
    pymol_utils.cleanup_pymol()
    
    # Load structures
    print(f"\nLoading original structure: {original_pdb}")
    if not pymol_utils.load_structure(original_pdb, "original"):
        return None, None, None
    
    print(f"Loading generated structure: {generated_pdb}")
    if not pymol_utils.load_structure(generated_pdb, "generated"):
        return None, None, None
    
    # Perform alignment
    print("\nPerforming structure alignment...")
    rmsd, n_atoms, alignment_stats = pymol_utils.align_structures(
        "generated", "original", verbose=verbose
    )
    
    if rmsd is None:
        print("Error: Alignment failed")
        return None, None, None
    
    # Get aligned and designable residues
    print("\nExtracting aligned regions...")
    aligned_residues = pymol_utils.get_aligned_residues("generated", "original")
    
    print("Identifying designable regions...")
    designable_residues = pymol_utils.get_designable_residues("generated", "original")
    
    # Print summary
    print("\n" + "-"*60)
    print("Alignment Summary:")
    print("-"*60)
    for chain in sorted(set(list(aligned_residues.keys()) + list(designable_residues.keys()))):
        aligned_count = len(aligned_residues.get(chain, []))
        designable_count = len(designable_residues.get(chain, []))
        total = aligned_count + designable_count
        print(f"Chain {chain}: {aligned_count} fixed + {designable_count} designable = {total} total")
    
    print("-"*60)
    
    # Cleanup PyMOL
    pymol_utils.cleanup_pymol()
    
    return aligned_residues, designable_residues, alignment_stats


def create_fixed_positions_file(
    aligned_residues: dict, generated_pdb: str, output_folder: str
) -> str:
    """
    Create fixed positions JSONL file for ProteinMPNN.
    
    Returns:
        Path to created fixed_positions.jsonl file
    """
    print("\n" + "="*60)
    print("STEP 2: Creating fixed positions configuration")
    print("="*60)
    
    # Get structure name from filename
    structure_name = Path(generated_pdb).stem
    
    # Create fixed positions dict
    fixed_dict = pymol_utils.create_fixed_positions_dict(aligned_residues, structure_name)
    
    # Save to file
    fixed_positions_path = os.path.join(output_folder, "fixed_positions.jsonl")
    pymol_utils.save_fixed_positions_jsonl(fixed_dict, fixed_positions_path)
    
    return fixed_positions_path


def create_alignment_report(
    original_pdb: str,
    generated_pdb: str,
    aligned_residues: dict,
    designable_residues: dict,
    alignment_stats: dict,
    output_folder: str,
) -> str:
    """
    Create detailed alignment report.
    
    Returns:
        Path to created alignment_report.json file
    """
    print("Creating alignment report...")
    
    original_name = Path(original_pdb).stem
    generated_name = Path(generated_pdb).stem
    
    report_path = os.path.join(output_folder, "alignment_report.json")
    pymol_utils.save_alignment_report(
        original_name,
        generated_name,
        aligned_residues,
        designable_residues,
        alignment_stats,
        report_path,
    )
    
    return report_path


def create_visualization_script(
    original_pdb: str,
    generated_pdb: str,
    aligned_residues: dict,
    designable_residues: dict,
    output_folder: str,
) -> str:
    """
    Create PyMOL visualization script.
    
    Returns:
        Path to created visualization script
    """
    print("Creating PyMOL visualization script...")
    
    viz_path = os.path.join(output_folder, "visualize_regions.pml")
    pymol_utils.create_pymol_visualization_script(
        original_pdb,
        generated_pdb,
        aligned_residues,
        designable_residues,
        viz_path,
    )
    
    return viz_path


def run_protein_mpnn(
    generated_pdb: str,
    fixed_positions_path: str,
    output_folder: str,
    num_seq_per_target: int = 10,
    sampling_temp: str = "0.1",
    model_name: str = "v_48_020",
    device: str = "",
    batch_size: int = 1,
) -> bool:
    """
    Run ProteinMPNN on the generated structure.
    
    Returns:
        True if successful, False otherwise
    """
    print("\n" + "="*60)
    print("STEP 3: Running ProteinMPNN sequence design")
    print("="*60)
    
    # ProteinMPNN only supports PDB format, so convert CIF to PDB if needed
    if generated_pdb.endswith('.cif') or generated_pdb.endswith('.cif.gz'):
        print("\nDetected CIF format. Converting to PDB for ProteinMPNN...")
        pdb_for_mpnn = os.path.join(output_folder, Path(generated_pdb).stem.replace('.cif', '') + '_converted.pdb')
        if not pymol_utils.convert_to_pdb(generated_pdb, pdb_for_mpnn):
            print("Error: Failed to convert CIF to PDB")
            return False
        generated_pdb = pdb_for_mpnn
        
        # Update fixed positions file with new structure name
        with open(fixed_positions_path, 'r') as f:
            fixed_dict = json.load(f)
        
        # Get the new basename
        new_basename = Path(pdb_for_mpnn).stem
        old_keys = list(fixed_dict.keys())
        if old_keys:
            fixed_dict[new_basename] = fixed_dict.pop(old_keys[0])
            with open(fixed_positions_path, 'w') as f:
                json.dump(fixed_dict, f)
            print(f"Updated fixed positions for: {new_basename}")
    
    print(f"\nUsing structure: {generated_pdb}")
    
    # Create argparse.Namespace object with ProteinMPNN arguments
    args = argparse.Namespace(
        suppress_print=0,
        ca_only=False,
        path_to_model_weights="",
        model_name=model_name,
        use_soluble_model=True,  # Use soluble model
        seed=0,
        save_score=0,
        path_to_fasta="",
        save_probs=0,
        score_only=0,
        conditional_probs_only=0,
        conditional_probs_only_backbone=0,
        unconditional_probs_only=0,
        backbone_noise=0.0,
        num_seq_per_target=num_seq_per_target,
        batch_size=batch_size,
        max_length=200000,
        sampling_temp=sampling_temp,
        out_folder=output_folder,
        pdb_path=generated_pdb,
        pdb_path_chains="",
        jsonl_path="",
        chain_id_jsonl="",
        fixed_positions_jsonl=fixed_positions_path,
        omit_AAs="X",
        bias_AA_jsonl="",
        bias_by_res_jsonl="",
        omit_AA_jsonl="",
        pssm_jsonl="",
        pssm_multi=0.0,
        pssm_threshold=0.0,
        pssm_log_odds_flag=0,
        pssm_bias_flag=0,
        tied_positions_jsonl="",
        device=device,
    )
    
    try:
        mpnn_main(args)
        print("\nProteinMPNN design completed successfully!")
        return True
    except Exception as e:
        print(f"Error running ProteinMPNN: {e}")
        return False


def create_progress_bar(total_steps, desc="Progress"):
    """Create a progress bar if tqdm is available."""
    if TQDM_AVAILABLE:
        return tqdm(total=total_steps, desc=desc, bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}]')
    return None


def update_progress(pbar, desc=None):
    """Update progress bar if available."""
    if pbar is not None:
        if desc:
            pbar.set_description(desc)
        pbar.update(1)


def process_single_structure(
    original_pdb: str,
    generated_pdb: str,
    output_folder: str,
    num_seq_per_target: int,
    sampling_temp: str,
    model_name: str,
    device: str,
    batch_size: int,
    save_alignment_report: bool,
    show_progress: bool = True,
) -> bool:
    """
    Process a single structure through the complete workflow.
    
    Returns:
        True if successful, False otherwise
    """
    # Create progress bar (6 main steps)
    pbar = None
    if show_progress:
        pbar = create_progress_bar(6, desc=f"🧬 {Path(generated_pdb).stem}")
    
    try:
        # Create output folder
        os.makedirs(output_folder, exist_ok=True)
        update_progress(pbar, "✓ Created output folder")
        
        # Step 1: Align structures and identify regions
        aligned_residues, designable_residues, alignment_stats = align_and_identify_regions(
            original_pdb, generated_pdb, verbose=False
        )
        
        if aligned_residues is None:
            print(f"Error: Alignment failed for {generated_pdb}")
            if pbar:
                pbar.close()
            return False
        update_progress(pbar, "✓ Aligned structures")
        
        # Step 2: Create fixed positions file
        fixed_positions_path = create_fixed_positions_file(
            aligned_residues, generated_pdb, output_folder
        )
        update_progress(pbar, "✓ Created fixed positions")
        
        # Step 3: Create alignment report and visualization
        if save_alignment_report:
            create_alignment_report(
                original_pdb,
                generated_pdb,
                aligned_residues,
                designable_residues,
                alignment_stats,
                output_folder,
            )
            create_visualization_script(
                original_pdb,
                generated_pdb,
                aligned_residues,
                designable_residues,
                output_folder,
            )
        update_progress(pbar, "✓ Generated reports")
        
        # Step 4: Run ProteinMPNN
        success = run_protein_mpnn(
            generated_pdb,
            fixed_positions_path,
            output_folder,
            num_seq_per_target=num_seq_per_target,
            sampling_temp=sampling_temp,
            model_name=model_name,
            device=device,
            batch_size=batch_size,
        )
        
        if not success:
            print(f"Error: ProteinMPNN failed for {generated_pdb}")
            if pbar:
                pbar.close()
            return False
        update_progress(pbar, "✓ Generated sequences")
        
        # Close progress bar
        if pbar:
            pbar.close()
        
        return True
    
    except Exception as e:
        print(f"Error processing {generated_pdb}: {e}")
        if pbar:
            pbar.close()
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Design sequences for RFdiffusion-generated structures using ProteinMPNN"
    )
    
    # Input/output arguments
    parser.add_argument(
        "--original_pdb",
        type=str,
        required=True,
        help="Path to original structure (supports .pdb, .cif, .pdb.gz, .cif.gz)"
    )
    parser.add_argument(
        "--generated_pdb",
        type=str,
        required=True,
        help="Path to RFdiffusion-generated structure (file or directory). Supports .pdb, .cif, .pdb.gz, .cif.gz. If directory, processes all structure files in it."
    )
    parser.add_argument(
        "--out_folder",
        type=str,
        required=True,
        help="Output folder for results"
    )
    
    # ProteinMPNN arguments
    parser.add_argument(
        "--num_seq_per_target",
        type=int,
        default=10,
        help="Number of sequences to generate per target (default: 10)"
    )
    parser.add_argument(
        "--sampling_temp",
        type=str,
        default="0.1",
        help="Sampling temperature (default: 0.1)"
    )
    parser.add_argument(
        "--model_name",
        type=str,
        default="v_48_020",
        help="Soluble model name to use (default: v_48_020)"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="Device to use (mps, cpu, or auto-detect if not specified)"
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=1,
        help="Batch size for ProteinMPNN (default: 1)"
    )
    parser.add_argument(
        "--save_alignment_report",
        action="store_true",
        default=True,
        help="Save detailed alignment report (default: True)"
    )
    parser.add_argument(
        "--no_progress_bar",
        action="store_true",
        default=False,
        help="Disable progress bar (default: False)"
    )
    
    args = parser.parse_args()
    
    # Validate inputs
    if not validate_inputs(args.original_pdb, args.generated_pdb):
        sys.exit(1)
    
    # Get list of structure files to process
    structure_files = get_structure_files(args.generated_pdb)
    
    if not structure_files:
        print(f"Error: No structure files found in {args.generated_pdb}")
        sys.exit(1)
    
    # Determine if processing multiple files
    multiple_files = len(structure_files) > 1
    
    if multiple_files:
        print(f"\n{'='*60}")
        print(f"Found {len(structure_files)} structure files to process")
        print(f"{'='*60}\n")
    
    # Process each structure
    results = []
    successful = 0
    failed = 0
    
    # Create overall progress bar for multiple files
    overall_pbar = None
    if multiple_files and not args.no_progress_bar and TQDM_AVAILABLE:
        overall_pbar = tqdm(
            total=len(structure_files),
            desc="🧬 Overall Progress",
            bar_format='{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]',
            position=0,
            leave=True
        )
    
    for idx, generated_pdb in enumerate(structure_files, 1):
        structure_name = Path(generated_pdb).stem
        
        # Create output folder for this structure
        if multiple_files:
            output_folder = os.path.join(args.out_folder, structure_name)
            if overall_pbar:
                overall_pbar.set_description(f"🧬 [{idx}/{len(structure_files)}] {structure_name[:40]}")
            else:
                print(f"\n{'='*60}")
                print(f"[{idx}/{len(structure_files)}] Processing: {structure_name}")
                print(f"{'='*60}")
        else:
            output_folder = args.out_folder
            print(f"\nOutput folder: {output_folder}")
        
        # Process the structure (disable individual progress bar if overall bar is shown)
        success = process_single_structure(
            original_pdb=args.original_pdb,
            generated_pdb=generated_pdb,
            output_folder=output_folder,
            num_seq_per_target=args.num_seq_per_target,
            sampling_temp=args.sampling_temp,
            model_name=args.model_name,
            device=args.device,
            batch_size=args.batch_size,
            save_alignment_report=args.save_alignment_report,
            show_progress=False if overall_pbar else not args.no_progress_bar,
        )
        
        results.append((structure_name, success))
        if success:
            successful += 1
        else:
            failed += 1
        
        # Update overall progress bar
        if overall_pbar:
            overall_pbar.update(1)
            overall_pbar.set_postfix({'✅': successful, '❌': failed})
        else:
            if multiple_files:
                print(f"{'✅ SUCCESS' if success else '❌ FAILED'}: {structure_name}\n")
    
    # Close overall progress bar
    if overall_pbar:
        overall_pbar.close()
    
    # Summary
    print("\n" + "="*60)
    if multiple_files:
        print(f"BATCH PROCESSING COMPLETE")
        print("="*60)
        print(f"Total structures: {len(structure_files)}")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")
        print(f"\nResults saved to: {args.out_folder}")
        
        # Show failed files if any
        if failed > 0:
            print("\nFailed structures:")
            for name, success in results:
                if not success:
                    print(f"  - {name}")
    else:
        print("COMPLETE: Sequence design workflow finished")
        print("="*60)
        print(f"Results saved to: {args.out_folder}")
        print("\nOutput files:")
        print(f"  - seqs/{Path(args.generated_pdb).stem}.fa - Designed sequences")
        print(f"  - alignment_report.json - Detailed alignment info")
        print(f"  - fixed_positions.jsonl - ProteinMPNN configuration")
        print(f"  - visualize_regions.pml - PyMOL visualization script")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
