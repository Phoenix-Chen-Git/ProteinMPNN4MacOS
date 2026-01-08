#!/usr/bin/env python
"""
Test script for design_generated_regions.py
Tests basic functionality and multiple file format support.
"""

import os
import sys
import tempfile
import shutil
import gzip
from pathlib import Path

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pymol_utils


def test_pymol_loading():
    """Test PyMOL loading of different file formats."""
    print("\n" + "="*60)
    print("TEST 1: PyMOL Structure Loading")
    print("="*60)
    
    test_pdb = "inputs/PDB_monomers/pdbs/5L33.pdb"
    
    if not os.path.exists(test_pdb):
        print(f"Warning: Test PDB not found at {test_pdb}")
        return False
    
    # Test loading PDB file
    print(f"\n1. Loading PDB file: {test_pdb}")
    pymol_utils.cleanup_pymol()
    if pymol_utils.load_structure(test_pdb, "test_struct"):
        print("   ✓ PDB file loaded successfully")
    else:
        print("   ✗ Failed to load PDB file")
        return False
    
    # Test creating .pdb.gz version
    print("\n2. Creating and loading .pdb.gz file")
    with tempfile.TemporaryDirectory() as tmpdir:
        gz_path = os.path.join(tmpdir, "test.pdb.gz")
        with open(test_pdb, 'rb') as f_in:
            with gzip.open(gz_path, 'wb') as f_out:
                f_out.write(f_in.read())
        
        pymol_utils.cleanup_pymol()
        if pymol_utils.load_structure(gz_path, "test_gz"):
            print("   ✓ .pdb.gz file loaded successfully")
        else:
            print("   ✗ Failed to load .pdb.gz file")
            return False
    
    pymol_utils.cleanup_pymol()
    print("\n✓ All loading tests passed")
    return True


def test_alignment():
    """Test structure alignment with identical structures."""
    print("\n" + "="*60)
    print("TEST 2: Structure Alignment (identical structures)")
    print("="*60)
    
    test_pdb = "inputs/PDB_monomers/pdbs/5L33.pdb"
    
    if not os.path.exists(test_pdb):
        print(f"Warning: Test PDB not found at {test_pdb}")
        return False
    
    print(f"\nLoading structure twice: {test_pdb}")
    pymol_utils.cleanup_pymol()
    
    if not pymol_utils.load_structure(test_pdb, "struct1"):
        print("Failed to load first structure")
        return False
    
    if not pymol_utils.load_structure(test_pdb, "struct2"):
        print("Failed to load second structure")
        return False
    
    print("\nAligning identical structures...")
    rmsd, n_atoms, align_info = pymol_utils.align_structures("struct2", "struct1", verbose=True)
    
    if rmsd is None or rmsd > 0.01:
        print("✗ Alignment failed or RMSD too high for identical structures")
        return False
    
    print("✓ Alignment test passed")
    pymol_utils.cleanup_pymol()
    return True


def test_residue_extraction():
    """Test extracting residues from a structure."""
    print("\n" + "="*60)
    print("TEST 3: Residue Extraction")
    print("="*60)
    
    test_pdb = "inputs/PDB_monomers/pdbs/5L33.pdb"
    
    if not os.path.exists(test_pdb):
        print(f"Warning: Test PDB not found at {test_pdb}")
        return False
    
    pymol_utils.cleanup_pymol()
    
    print(f"\nLoading structure: {test_pdb}")
    if not pymol_utils.load_structure(test_pdb, "test_struct"):
        print("Failed to load structure")
        return False
    
    print("\nExtracting residues...")
    residues = pymol_utils.get_all_residues("test_struct")
    
    if not residues:
        print("✗ No residues extracted")
        return False
    
    total_residues = sum(len(r) for r in residues.values())
    print(f"\n✓ Successfully extracted {total_residues} residues")
    print(f"  Chains: {list(residues.keys())}")
    for chain, resis in residues.items():
        print(f"  Chain {chain}: residues {min(resis)}-{max(resis)}")
    
    pymol_utils.cleanup_pymol()
    return True


def test_fixed_positions_dict():
    """Test creating fixed positions dictionary."""
    print("\n" + "="*60)
    print("TEST 4: Fixed Positions Dictionary Generation")
    print("="*60)
    
    aligned_residues = {
        "A": [1, 2, 3, 10, 11, 12],
        "B": [5, 6, 7]
    }
    
    print(f"\nCreating fixed positions dict with test data:")
    print(f"  Aligned residues: {aligned_residues}")
    
    fixed_dict = pymol_utils.create_fixed_positions_dict(aligned_residues, "test_structure")
    
    print(f"\nGenerated dictionary:")
    print(f"  {fixed_dict}")
    
    if "test_structure" in fixed_dict and fixed_dict["test_structure"] == aligned_residues:
        print("\n✓ Fixed positions dictionary generation test passed")
        return True
    else:
        print("\n✗ Fixed positions dictionary generation test failed")
        return False


def test_alignment_report():
    """Test creating alignment report."""
    print("\n" + "="*60)
    print("TEST 5: Alignment Report Generation")
    print("="*60)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        aligned = {"A": [1, 2, 3], "B": [5, 6]}
        designable = {"A": [4, 8, 9, 10], "B": [7, 8, 9]}
        stats = {"rmsd": 0.5, "n_atoms_aligned": 100}
        
        report_path = os.path.join(tmpdir, "test_report.json")
        
        print(f"\nCreating alignment report...")
        success = pymol_utils.save_alignment_report(
            "original",
            "generated",
            aligned,
            designable,
            stats,
            report_path
        )
        
        if success and os.path.exists(report_path):
            # Read and validate
            import json
            with open(report_path, 'r') as f:
                report = json.load(f)
            
            print(f"\n✓ Alignment report created successfully")
            print(f"  Total residues: {report['summary']['total_residues']}")
            print(f"  Designable fraction: {report['summary']['designable_fraction']:.2%}")
            return True
        else:
            print("\n✗ Failed to create alignment report")
            return False


def test_pymol_visualization():
    """Test creating PyMOL visualization script."""
    print("\n" + "="*60)
    print("TEST 6: PyMOL Visualization Script Generation")
    print("="*60)
    
    test_pdb = "inputs/PDB_monomers/pdbs/5L33.pdb"
    
    if not os.path.exists(test_pdb):
        print(f"Warning: Test PDB not found at {test_pdb}")
        return False
    
    with tempfile.TemporaryDirectory() as tmpdir:
        aligned = {"A": [1, 2, 3], "B": [5, 6]}
        designable = {"A": [4, 8, 9, 10], "B": [7, 8, 9]}
        
        viz_path = os.path.join(tmpdir, "test_viz.pml")
        
        print(f"\nCreating PyMOL visualization script...")
        success = pymol_utils.create_pymol_visualization_script(
            test_pdb,
            test_pdb,
            aligned,
            designable,
            viz_path
        )
        
        if success and os.path.exists(viz_path):
            with open(viz_path, 'r') as f:
                content = f.read()
            
            print(f"✓ Visualization script created successfully")
            print(f"  File size: {len(content)} bytes")
            print(f"  Contains 'color blue': {'color blue' in content}")
            print(f"  Contains 'color red': {'color red' in content}")
            return True
        else:
            print("\n✗ Failed to create visualization script")
            return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*70)
    print(" "*15 + "DESIGN_GENERATED_REGIONS TEST SUITE")
    print("="*70)
    
    tests = [
        ("PyMOL Structure Loading", test_pymol_loading),
        ("Structure Alignment", test_alignment),
        ("Residue Extraction", test_residue_extraction),
        ("Fixed Positions Dictionary", test_fixed_positions_dict),
        ("Alignment Report", test_alignment_report),
        ("PyMOL Visualization", test_pymol_visualization),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ Test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*70)
    print(" "*25 + "TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print("="*70)
    print(f"Results: {passed}/{total} tests passed")
    print("="*70 + "\n")
    
    return all(result for _, result in results)


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
