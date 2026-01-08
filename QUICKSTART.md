QUICK START GUIDE: Design Generated Regions
============================================

## 30-Second Setup

```bash
# 1. Install PyMOL
mamba install -c conda-forge pymol-open-source

# 2. You're ready! (ProteinMPNN4Mac already has torch/numpy)
```

## 5-Minute Usage

```bash
# Run the design workflow
python design_generated_regions.py \
    --original_pdb original.pdb \
    --generated_pdb generated.pdb \
    --out_folder results/

# View results
cat results/seqs/generated.fa        # Designed sequences
cat results/alignment_report.json     # Statistics
pymol results/visualize_regions.pml   # Visualize in PyMOL
```

## What It Does

1. Loads your structures (any format: .pdb, .cif, .pdb.gz, .cif.gz)
2. Aligns original vs. generated using PyMOL
3. Identifies new regions (not in original)
4. Runs ProteinMPNN soluble model on NEW regions only
5. Keeps original sequences in conserved regions
6. Outputs designed sequences + analysis

## Input Requirements

- **original_pdb**: Your starting protein structure (pre-RFdiffusion)
- **generated_pdb**: RFdiffusion output with new backbone
- Both must be valid PDB/CIF files with reasonable atom coordinates

## Output Files

```
results/
├── seqs/
│   └── generated.fa              ← Your designed sequences!
├── alignment_report.json         ← How well they align
├── fixed_positions.jsonl         ← ProteinMPNN config (for reference)
└── visualize_regions.pml         ← Open in PyMOL to visualize
```

## Common Commands

### Basic (one temperature)
```bash
python design_generated_regions.py \
    --original_pdb orig.pdb \
    --generated_pdb gen.pdb \
    --out_folder results/
```

### Multiple temperatures (sampling diversity)
```bash
python design_generated_regions.py \
    --original_pdb orig.pdb \
    --generated_pdb gen.pdb \
    --out_folder results/ \
    --sampling_temp "0.1 0.15 0.2"
```

### More sequences
```bash
python design_generated_regions.py \
    --original_pdb orig.pdb \
    --generated_pdb gen.pdb \
    --out_folder results/ \
    --num_seq_per_target 50
```

### With Apple GPU (MPS)
```bash
python design_generated_regions.py \
    --original_pdb orig.pdb \
    --generated_pdb gen.pdb \
    --out_folder results/ \
    --device mps
```

### Gzipped structures (automatic decompression)
```bash
python design_generated_regions.py \
    --original_pdb orig.pdb.gz \
    --generated_pdb gen.pdb.gz \
    --out_folder results/
```

## Testing Your Setup

```bash
# Verify everything works
python test_design_regions.py

# Should show: Results: 6/6 tests passed
```

## Understanding the Output

### alignment_report.json
```json
{
  "alignment_statistics": {
    "rmsd": 0.85,           // Alignment quality
    "n_atoms_aligned": 245  // Number of aligned atoms
  },
  "summary": {
    "total_aligned_residues": 67,        // Fixed regions
    "total_designable_residues": 23,     // Regions to design
    "designable_fraction": 0.256         // % of protein to design
  }
}
```

### FASTA Header
```
>generated, score=1.23, designed_regions=[[5-20]], fixed_regions=[[1-4],[21-67]], model=soluble_v_48_020
```
- **score**: Lower is better (confidence of ProteinMPNN)
- **designed_regions**: Which residues were designed
- **fixed_regions**: Which residues were preserved
- **model**: Which soluble model was used

## Visualization in PyMOL

```bash
# Open the visualization script
pymol results/visualize_regions.pml

# You'll see:
# - Original structure (gray background)
# - Generated structure overlaid
# - Blue = aligned regions (fixed)
# - Red = new regions (designed)
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "PyMOL not found" | Run: `mamba install -c conda-forge pymol-open-source` |
| "No designable regions" | Both structures aligned perfectly. Verify modifications were made. |
| "Alignment failed" | Check PDB validity: open in PyMOL manually first |
| "MPS not available" | Use `--device cpu` instead |
| "Out of memory" | Reduce `--batch_size` or `--num_seq_per_target` |

## Next Steps

1. **Try it**: Run on your first RFdiffusion output
2. **Inspect**: Check alignment_report.json to verify correct regions
3. **Visualize**: Use visualize_regions.pml in PyMOL
4. **Analyze**: Open the FASTA file to see designed sequences
5. **Iterate**: Adjust temperature/num_seq as needed

## Questions?

See full documentation in: `DESIGN_REGIONS_README.md`

Full implementation details in: `IMPLEMENTATION_SUMMARY.md`

## Citation

If published, cite:
- ProteinMPNN: Dauparas et al., Science 378(6615):49-56 (2022)
- RFdiffusion: Watson et al., ICLR (2023)

Enjoy designing! 🧬
