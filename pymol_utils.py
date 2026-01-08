"""
PyMOL utilities for structure alignment and region detection.
Identifies non-aligned regions between original and generated structures.
"""

import json
import os
import sys
from typing import Dict, List, Set, Tuple
from collections import defaultdict

try:
    from pymol import cmd
except ImportError:
    raise ImportError(
        "PyMOL is not installed. Please install it using:\n"
        "  mamba install -c conda-forge pymol-open-source\n"
        "or\n"
        "  pip install pymol-open-source"
    )


def load_structure(filepath: str, object_name: str) -> bool:
    """
    Load a structure file into PyMOL.
    Supports: .pdb, .cif, .pdb.gz, .cif.gz
    
    Args:
        filepath: Path to structure file
        object_name: Name to give the PyMOL object
    
    Returns:
        True if successful, False otherwise
    """
    if not os.path.exists(filepath):
        print(f"Error: File not found: {filepath}")
        return False
    
    try:
        cmd.load(filepath, object_name)
        return True
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return False


def get_all_residues(object_name: str) -> Dict[str, Set[int]]:
    """
    Get all residues in a structure, organized by chain.
    
    Args:
        object_name: PyMOL object name
    
    Returns:
        Dictionary mapping chain IDs to sets of residue numbers
    """
    residues_by_chain = defaultdict(set)
    
    try:
        # Get all residue information from the structure
        cmd.select("temp_sel", f"(obj {object_name})")
        
        # Iterate through all atoms and extract residue info
        cmd.iterate(
            f"{object_name}",
            "residues_data.append((chain, resi))",
            space={"residues_data": []}
        )
        
        # This approach uses PyMOL's iterate function
        # We'll use a different method for better compatibility
        model = cmd.get_model(object_name)
        for atom in model.atom:
            chain = atom.chain
            resi = int(atom.resi)
            residues_by_chain[chain].add(resi)
    
    except Exception as e:
        print(f"Warning: Could not extract residues: {e}")
        # Fallback: use selection-based approach
        residues_by_chain = _get_residues_fallback(object_name)
    
    return dict(residues_by_chain)


def _get_residues_fallback(object_name: str) -> Dict[str, Set[int]]:
    """
    Fallback method to get residues using PyMOL selections.
    """
    residues_by_chain = defaultdict(set)
    
    # Get unique chains
    cmd.select("temp_all", f"(obj {object_name})")
    
    # Use PyMOL's stored data to extract chain info
    chains_list = []
    cmd.iterate(
        f"{object_name}",
        "chains_list.append(chain) if chain not in chains_list else None",
        space={"chains_list": chains_list}
    )
    
    # For each chain, get residue count
    for chain in chains_list:
        if chain:  # Skip empty chain identifiers
            resi_list = []
            cmd.iterate(
                f"({object_name} and chain {chain})",
                "resi_list.append(int(resi))",
                space={"resi_list": resi_list}
            )
            residues_by_chain[chain] = set(resi_list)
    
    return dict(residues_by_chain)


def align_structures(
    mobile: str, target: str, verbose: bool = True
) -> Tuple[float, int, Dict]:
    """
    Align mobile structure to target structure using PyMOL.
    
    Args:
        mobile: PyMOL object name of structure to align
        target: PyMOL object name of reference structure
        verbose: Print alignment statistics
    
    Returns:
        Tuple of (RMSD, n_atoms_aligned, alignment_info_dict)
    """
    try:
        # Perform alignment
        align_result = cmd.align(mobile, target)
        # Returns: (RMSD, n_atoms_aligned, n_cycles, RMSD_before, raw_score, n_residues_aligned, ...)
        
        rmsd = align_result[0]
        n_atoms = align_result[1]
        n_residues = align_result[5] if len(align_result) > 5 else 0
        
        if verbose:
            print(f"Alignment complete:")
            print(f"  RMSD: {rmsd:.4f} Å")
            print(f"  Atoms aligned: {n_atoms}")
            print(f"  Residues aligned: {n_residues}")
        
        alignment_info = {
            "rmsd": float(rmsd),
            "n_atoms_aligned": int(n_atoms),
            "n_residues_aligned": int(n_residues),
            "raw_alignment_score": float(align_result[4]) if len(align_result) > 4 else None,
        }
        
        return rmsd, n_atoms, alignment_info
    
    except Exception as e:
        print(f"Error during alignment: {e}")
        return None, None, {}


def get_aligned_residues(mobile: str, target: str) -> Dict[str, List[int]]:
    """
    Get residues that were aligned between two structures.
    
    Args:
        mobile: PyMOL object name of aligned structure
        target: PyMOL object name of reference structure
    
    Returns:
        Dictionary mapping chain IDs to lists of aligned residue numbers
    """
    aligned_by_chain = defaultdict(set)
    
    try:
        # Use PyMOL's alignment selection approach
        # After cmd.align(), aligned atoms are in a special selection
        # We'll iterate through CA atoms and check which ones are spatially close
        
        # Get all CA atoms from mobile
        mobile_model = cmd.get_model(f"{mobile} and name CA")
        target_model = cmd.get_model(f"{target} and name CA")
        
        # Build index of target residues by position (approximate matching)
        target_coords = {}
        for atom in target_model.atom:
            key = (atom.chain, int(atom.resi))
            target_coords[key] = (atom.coord[0], atom.coord[1], atom.coord[2])
        
        # For each mobile residue, check if it's close to any target residue
        distance_threshold = 2.0  # Å - residues within this distance are considered aligned
        
        for atom in mobile_model.atom:
            mobile_chain = atom.chain
            mobile_resi = int(atom.resi)
            mobile_coord = (atom.coord[0], atom.coord[1], atom.coord[2])
            
            # Check if this mobile residue is close to any target residue
            for (target_chain, target_resi), target_coord in target_coords.items():
                # Calculate distance
                dist_sq = sum((m - t)**2 for m, t in zip(mobile_coord, target_coord))
                dist = dist_sq ** 0.5
                
                if dist < distance_threshold:
                    # This mobile residue aligns to a target residue
                    aligned_by_chain[mobile_chain].add(mobile_resi)
                    break  # Found a match, move to next mobile residue
    
    except Exception as e:
        print(f"Warning: Could not extract aligned residues: {e}")
        import traceback
        traceback.print_exc()
        return {}
    
    # Convert sets to sorted lists
    return {chain: sorted(list(residues)) for chain, residues in aligned_by_chain.items()}




def get_designable_residues(
    mobile: str, target: str
) -> Dict[str, List[int]]:
    """
    Get residues that should be designed (not aligned).
    These are residues in the mobile structure that don't align to the target.
    
    Args:
        mobile: PyMOL object name of generated structure
        target: PyMOL object name of original structure
    
    Returns:
        Dictionary mapping chain IDs to lists of designable residue numbers
    """
    all_residues = get_all_residues(mobile)
    aligned_residues = get_aligned_residues(mobile, target)
    
    designable_by_chain = {}
    
    for chain, all_resis in all_residues.items():
        aligned_resis = set(aligned_residues.get(chain, []))
        designable_resis = sorted(list(all_resis - aligned_resis))
        designable_by_chain[chain] = designable_resis
    
    return designable_by_chain


def create_fixed_positions_dict(
    aligned_residues: Dict[str, List[int]], structure_name: str
) -> Dict:
    """
    Create fixed positions dictionary in ProteinMPNN format.
    Fixed positions are residues that should NOT be designed (aligned regions).
    
    Args:
        aligned_residues: Dict of chain -> list of aligned residue numbers
        structure_name: Name to use in the output dictionary
    
    Returns:
        Dictionary in ProteinMPNN fixed_positions format
    """
    fixed_dict = {
        structure_name: {}
    }
    
    for chain, residues in aligned_residues.items():
        fixed_dict[structure_name][chain] = residues
    
    return fixed_dict


def save_fixed_positions_jsonl(fixed_dict: Dict, output_path: str) -> bool:
    """
    Save fixed positions dictionary to JSONL file.
    
    Args:
        fixed_dict: Fixed positions dictionary
        output_path: Path to output .jsonl file
    
    Returns:
        True if successful, False otherwise
    """
    try:
        with open(output_path, 'w') as f:
            json.dump(fixed_dict, f)
        print(f"Saved fixed positions to: {output_path}")
        return True
    except Exception as e:
        print(f"Error saving fixed positions: {e}")
        return False


def save_alignment_report(
    original_name: str,
    generated_name: str,
    aligned_residues: Dict[str, List[int]],
    designable_residues: Dict[str, List[int]],
    alignment_stats: Dict,
    output_path: str,
) -> bool:
    """
    Save detailed alignment report to JSON file.
    
    Args:
        original_name: Name of original structure
        generated_name: Name of generated structure
        aligned_residues: Dict of aligned residues by chain
        designable_residues: Dict of designable residues by chain
        alignment_stats: Alignment statistics
        output_path: Path to output .json file
    
    Returns:
        True if successful, False otherwise
    """
    report = {
        "original_structure": original_name,
        "generated_structure": generated_name,
        "alignment_statistics": alignment_stats,
        "aligned_residues": aligned_residues,
        "designable_residues": designable_residues,
    }
    
    # Add summary statistics
    total_aligned = sum(len(r) for r in aligned_residues.values())
    total_designable = sum(len(r) for r in designable_residues.values())
    
    report["summary"] = {
        "total_aligned_residues": total_aligned,
        "total_designable_residues": total_designable,
        "total_residues": total_aligned + total_designable,
        "designable_fraction": total_designable / (total_aligned + total_designable) if (total_aligned + total_designable) > 0 else 0,
    }
    
    try:
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"Saved alignment report to: {output_path}")
        return True
    except Exception as e:
        print(f"Error saving alignment report: {e}")
        return False


def create_pymol_visualization_script(
    original_path: str,
    generated_path: str,
    aligned_residues: Dict[str, List[int]],
    designable_residues: Dict[str, List[int]],
    output_path: str,
) -> bool:
    """
    Create a PyMOL script (.pml) to visualize aligned vs designable regions.
    
    Args:
        original_path: Path to original structure file
        generated_path: Path to generated structure file
        aligned_residues: Dict of aligned residues by chain
        designable_residues: Dict of designable residues by chain
        output_path: Path to output .pml file
    
    Returns:
        True if successful, False otherwise
    """
    try:
        lines = [
            "# PyMOL visualization script",
            "# Aligned regions (fixed) in blue, designable regions in red",
            "",
            f"load {original_path}, original",
            f"load {generated_path}, generated",
            "",
            "# Align structures",
            "align generated, original",
            "",
            "# Color all atoms gray by default",
            "color gray, generated",
            "",
        ]
        
        # Color aligned residues blue
        if aligned_residues:
            aligned_selections = []
            for chain, residues in aligned_residues.items():
                if residues:
                    resi_str = "+".join(str(r) for r in residues)
                    aligned_selections.append(f"(generated and chain {chain} and resi {resi_str})")
            
            if aligned_selections:
                selection_str = " or ".join(aligned_selections)
                lines.append(f"select aligned_regions, {selection_str}")
                lines.append("color blue, aligned_regions")
                lines.append("")
        
        # Color designable residues red
        if designable_residues:
            designable_selections = []
            for chain, residues in designable_residues.items():
                if residues:
                    resi_str = "+".join(str(r) for r in residues)
                    designable_selections.append(f"(generated and chain {chain} and resi {resi_str})")
            
            if designable_selections:
                selection_str = " or ".join(designable_selections)
                lines.append(f"select designable_regions, {selection_str}")
                lines.append("color red, designable_regions")
                lines.append("")
        
        lines.extend([
            "# Display settings",
            "show cartoon",
            "show sticks, (original and ca)",
            "show sticks, (generated and ca)",
            "",
            "# Alignment info",
            "set label_bg_color, -1",
            "set label_color, white",
        ])
        
        with open(output_path, 'w') as f:
            f.write("\n".join(lines))
        
        print(f"Saved PyMOL visualization script to: {output_path}")
        return True
    
    except Exception as e:
        print(f"Error creating visualization script: {e}")
        return False


def convert_to_pdb(input_path: str, output_path: str) -> bool:
    """
    Convert any structure format to PDB using PyMOL.
    
    Args:
        input_path: Path to input structure (.cif, .cif.gz, .pdb, .pdb.gz)
        output_path: Path to output PDB file
    
    Returns:
        True if successful, False otherwise
    """
    try:
        cmd.reinitialize()
        cmd.load(input_path, "temp_struct")
        cmd.save(output_path, "temp_struct")
        cmd.reinitialize()
        print(f"Converted {input_path} to PDB format: {output_path}")
        return True
    except Exception as e:
        print(f"Error converting to PDB: {e}")
        return False


def cleanup_pymol():
    """Clean up PyMOL session."""
    try:
        cmd.reinitialize()
    except Exception as e:
        print(f"Warning: Could not cleanup PyMOL: {e}")
