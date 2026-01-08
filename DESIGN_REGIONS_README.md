# Design Generated Regions

This tool automates the workflow for designing sequences in RFdiffusion-generated protein structures using ProteinMPNN's soluble model.

## Overview

The script:
1. **Aligns** original and generated structures using PyMOL
2. **Identifies** new/modified regions that don't align
3. **Preserves** original sequences in conserved regions (aligned parts)
4. **Designs** new sequences only in the new regions using ProteinMPNN soluble model
5. **Outputs** designed sequences with detailed alignment reports

## Installation

### Prerequisites
- Python 3.7+
- PyMOL (for structure alignment)
- PyTorch (already included in ProteinMPNN4Mac)

### Setup with Mamba (Recommended)

```bash
# Install PyMOL with mamba
mamba install -c conda-forge pymol-open-source

# Or install all dependencies from requirements.txt
mamba install -c conda-forge --file requirements.txt
```

### Alternative with Conda
```bash
conda install -c conda-forge pymol-open-source
```

### Using pip
```bash
pip install pymol-open-source
```

## Usage

### Basic Usage

```bash
python design_generated_regions.py \
    --original_pdb path/to/original.pdb \
    --generated_pdb path/to/generated.pdb \
    --out_folder path/to/output/
```

### Advanced Usage

```bash
python design_generated_regions.py \
    --original_pdb path/to/original.pdb.gz \
    --generated_pdb path/to/generated.pdb.gz \
    --out_folder path/to/output/ \
    --num_seq_per_target 20 \
    --sampling_temp "0.1" \
    --model_name v_48_020 \
    --device mps \
    --batch_size 2
```

### Command-Line Arguments

#### Required Arguments
- `--original_pdb`: Path to original structure (input for RFdiffusion)
- `--generated_pdb`: Path to RFdiffusion-generated structure (with new backbone)
- `--out_folder`: Output directory for results

#### Optional Arguments
- `--num_seq_per_target`: Number of sequences to generate (default: 10)
- `--sampling_temp`: Sampling temperature as a string (default: "0.1")
  - Single value: `"0.1"`
  - Multiple values: `"0.1 0.15 0.2"`
- `--model_name`: Soluble model to use (default: v_48_020)
  - Options: v_48_002, v_48_010, v_48_020, v_48_030
- `--device`: Device to use (default: auto-detect)
  - Options: `mps` (Apple Silicon), `cpu`, or leave empty for auto-detection
- `--batch_size`: Batch size for ProteinMPNN (default: 1)
- `--save_alignment_report`: Save detailed alignment analysis (default: enabled)

## Supported File Formats

The script automatically detects and handles:
- `.pdb` - Standard PDB format
- `.pdb.gz` - Gzipped PDB
- `.cif` - mmCIF format
- `.cif.gz` - Gzipped mmCIF

No manual decompression or format conversion needed!

## Output Files

### Sequences
- `seqs/{structure_name}.fa` - FASTA file with designed sequences
  - Headers include metadata: score, designed regions, fixed regions, model name

### Analysis
- `alignment_report.json` - Detailed alignment statistics
  - RMSD values
  - List of aligned vs. designable residues per chain
  - Summary statistics (designable fraction, etc.)

### Configuration
- `fixed_positions.jsonl` - ProteinMPNN fixed positions configuration
  - Used to constrain design to only new regions

### Visualization
- `visualize_regions.pml` - PyMOL script to visualize results
  - Aligned regions (fixed) shown in blue
  - Designable regions shown in red
  - Usage: `pymol visualize_regions.pml`

## Example Workflow

### Step 1: Prepare Structures
```bash
# Have an original protein structure
# Use RFdiffusion to generate a complex with modifications
# Output: generated_complex.pdb
```

### Step 2: Run Design
```bash
python design_generated_regions.py \
    --original_pdb original_protein.pdb \
    --generated_pdb generated_complex.pdb \
    --out_folder results_rfdiff_design/
```

### Step 3: Examine Results
```bash
# Check the designed sequences
cat results_rfdiff_design/seqs/generated_complex.fa

# Review alignment statistics
cat results_rfdiff_design/alignment_report.json

# Visualize in PyMOL
pymol results_rfdiff_design/visualize_regions.pml
```

## How It Works

### Alignment Algorithm
1. **PyMOL Alignment**: Uses PyMOL's professional alignment algorithm
   - Aligns CA atoms by default
   - Identifies structurally similar regions
   - Handles insertions/deletions automatically

2. **Region Detection**:
   - **Fixed Regions**: Residues that align to original structure
   - **Designable Regions**: Residues not in alignment (new backbone)

3. **Sequence Design**:
   - ProteinMPNN soluble model runs on designable regions
   - Original sequences kept in fixed regions
   - Output preserves the structural context

### Why Soluble Model?

The script uses the **soluble model** by default because:
- RFdiffusion typically designs soluble proteins or protein complexes
- Soluble models are trained on proteins without membrane/interface bias
- Better for general-purpose sequence design

## Testing

Run the test suite to verify installation:

```bash
python test_design_regions.py
```

Tests cover:
- PyMOL structure loading (all formats)
- Structure alignment
- Residue extraction
- Fixed positions generation
- Alignment report creation
- Visualization script generation

## Troubleshooting

### PyMOL Import Error
```
ImportError: cannot import name 'cmd' from 'pymol'
```
**Solution**: Ensure PyMOL is properly installed:
```bash
mamba install -c conda-forge pymol-open-source
```

### Alignment Failed
- Check that both structures have compatible coordinate systems
- Ensure structures are valid PDB/CIF files
- Try loading in PyMOL manually to verify: `pymol original.pdb generated.pdb`

### No Designable Regions Found
- This means all residues aligned with the original structure
- Check if the structures are too similar
- Verify the generated structure actually has modifications

### Device Not Found
- If `--device mps` fails, use `--device cpu`
- For Apple Silicon: ensure you have PyTorch with MPS support
- Check device availability: `python -c "import torch; print(torch.backends.mps.is_available())"`

## Citation

If you use this workflow, please cite:
- ProteinMPNN: Dauparas et al., Science 378(6615):49-56 (2022)
- RFdiffusion: Watson et al., bioRxiv (2023)

## License

This tool builds on ProteinMPNN (MIT License). See LICENSE file for details.
