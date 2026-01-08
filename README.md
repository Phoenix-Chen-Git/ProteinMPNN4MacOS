# ProteinMPNN
![ProteinMPNN](https://docs.google.com/drawings/d/e/2PACX-1vTtnMBDOq8TpHIctUfGN8Vl32x5ISNcPKlxjcQJF2q70PlaH2uFlj2Ac4s3khnZqG1YxppdMr0iTyk-/pub?w=889&h=358)
Read [ProteinMPNN paper](https://www.biorxiv.org/content/10.1101/2022.06.03.494563v1).

To run ProteinMPNN clone this github repo and install Python>=3.0, PyTorch, Numpy. 

Full protein backbone models: `vanilla_model_weights/v_48_002.pt, v_48_010.pt, v_48_020.pt, v_48_030.pt`, `soluble_model_weights/v_48_010.pt, v_48_020.pt`.

CA only models: `ca_model_weights/v_48_002.pt, v_48_010.pt, v_48_020.pt`. Enable flag `--ca_only` to use these models.

Helper scripts: `helper_scripts` - helper functions to parse PDBs, assign which chains to design, which residues to fix, adding AA bias, tying residues etc.

Code organization:
* `protein_mpnn_run.py` - the main script to initialialize and run the model.
* `protein_mpnn_utils.py` - utility functions for the main script.
* `examples/` - simple code examples.
* `inputs/` - input PDB files for examples
* `outputs/` - outputs from examples
* `colab_notebooks/` - Google Colab examples
* `training/` - code and data to retrain the model

## Apple Silicon (M-Series) Optimizations
This repository has been optimized for **Apple Silicon (M1/M2/M3/M4/M5)** using the PyTorch MPS (Metal Performance Shaders) backend.

### Key Enhancements:
- **MPS Support:** Automatically detects and uses the Apple GPU for inference.
- **Dtype Fixes:** Optimized for `float32` to ensure compatibility with the MPS framework.
- **Manual Device Selection:** Added a `--device` flag to `protein_mpnn_run.py` (options: `mps`, `cpu`).

### Performance Benchmark
On an M5 chip, MPS provides a significant speedup over CPU for batch processing:
- **CPU:** ~7.6 seconds for 100 sequences (batch size 100).
- **MPS:** ~4.1 seconds for 100 sequences (batch size 100).

## New Analysis Tools
We have added several scripts to analyze how hyperparameters impact design:

1. **`benchmark.py`**: Compares CPU vs. MPS performance across different sequence counts and generates `benchmark_results.png`.
2. **`temperature_benchmark.py`**: Runs inference across a wide range of temperatures (T=0 to T=100) to study diversity.
3. **`plot_temperature_results.py`**: Generates `temperature_analysis.png` showing Score and Sequence Recovery trends.
4. **`generate_logo_plots.py`**: Creates Sequence Logo plots (`temperature_logos_all.png`) to visualize amino acid conservation vs. diversity.

## 🧬 RFdiffusion-ProteinMPNN Integration Tutorial

### Overview
Design sequences for **RFdiffusion-generated structures** using ProteinMPNN's soluble model. This workflow:
1. Aligns original and generated structures using **PyMOL**
2. Identifies **new regions** added by RFdiffusion
3. Designs sequences **only for the new regions**
4. **Preserves original sequences** in unchanged regions

### Quick Start

#### Installation
```bash
# Install PyMOL (required for alignment)
mamba install -c conda-forge pymol-open-source

# Or with conda
conda install -c conda-forge pymol-open-source
```

#### Basic Usage
```bash
python design_generated_regions.py \
    --original_pdb path/to/original.pdb \
    --generated_pdb path/to/rfdiffusion_output.cif.gz \
    --out_folder results/ \
    --num_seq_per_target 10 \
    --device mps
```

### Supported File Formats
- `.pdb` - Standard PDB format
- `.cif` - mmCIF format
- `.pdb.gz` - Gzipped PDB
- `.cif.gz` - Gzipped mmCIF (RFdiffusion default)

**No manual decompression needed!** Formats are auto-detected and converted as necessary.

### Command-Line Arguments

**Required:**
- `--original_pdb` - Path to original structure (before RFdiffusion)
- `--generated_pdb` - Path to RFdiffusion output with new backbone
- `--out_folder` - Output directory for results

**Optional:**
- `--num_seq_per_target` - Number of sequences to generate (default: 10)
- `--sampling_temp` - Temperature for sampling (default: "0.1")
  - Single: `"0.1"`
  - Multiple: `"0.1 0.15 0.2"` for diversity
- `--model_name` - Soluble model to use (default: v_48_020)
- `--device` - Device: `mps` (Apple Silicon), `cpu`, or auto-detect
- `--batch_size` - Batch size for inference (default: 1)

### Output Files

Each run creates:
```
output_folder/
├── seqs/
│   └── structure.fa              # Designed sequences (FASTA)
├── alignment_report.json         # Alignment statistics
├── fixed_positions.jsonl         # ProteinMPNN configuration
└── visualize_regions.pml         # PyMOL visualization script
```

**Alignment Report** includes:
- RMSD between structures
- Number of fixed vs. designable residues
- List of designable regions
- Sequence recovery statistics

**Visualization Script**: Open in PyMOL to see:
- Blue regions = **Fixed** (preserved sequence)
- Red regions = **Designable** (new backbone)

### Example Workflow

#### Step 1: Single Structure
```bash
# Design sequences for one RFdiffusion output
python design_generated_regions.py \
    --original_pdb receptor.pdb \
    --generated_pdb binder_complex.cif.gz \
    --out_folder results/binder1/ \
    --num_seq_per_target 20 \
    --sampling_temp "0.1 0.15" \
    --device mps
```

#### Step 2: Check Results
```bash
# View designed sequences
cat results/binder1/seqs/*.fa

# Check alignment statistics
cat results/binder1/alignment_report.json

# Visualize in PyMOL (shows fixed=blue, designable=red)
pymol results/binder1/visualize_regions.pml
```

#### Step 3: Batch Processing
For multiple RFdiffusion outputs:
```bash
# Use the batch processing script
bash batch_process_rfdiffusion.sh
```

Edit `batch_process_rfdiffusion.sh` to configure:
- Input/output directories
- Number of sequences
- Sampling temperature
- Device (mps/cpu)

### Real-World Example

**Input:**
- Original: `slim_550_init.pdb` (479 residues)
- Generated: `rfdiffusion_output.cif.gz` (529 residues)

**Alignment Results:**
```json
{
  "alignment_statistics": {
    "rmsd": 0.0397,
    "n_atoms_aligned": 3845
  },
  "summary": {
    "total_aligned_residues": 479,
    "total_designable_residues": 50,
    "designable_regions": [[182, 206], [401, 425]]
  }
}
```

**Interpretation:**
- RFdiffusion added **50 new residues**
- 2 regions designed: residues 182-206 and 401-425
- Original 479 residues preserved
- Excellent alignment (RMSD < 0.04Å)

**Sequences Generated:**
```
>T=0.1, sample=1, score=1.1315, seq_recovery=0.3200
MRERVQSLLGGAAEDVWIST...AETPFGKAAAAAAAAAAAAAAAAD...
```
- Lower score = higher confidence
- Sequence recovery shows designed region diversity

### Testing
Verify installation:
```bash
python test_design_regions.py
```
Should show: `Results: 6/6 tests passed`

### Performance
**On Apple Silicon (M-series):**
- PyMOL alignment: ~1-2 seconds
- CIF-to-PDB conversion: <1 second
- ProteinMPNN design: ~9 seconds for 3 sequences
- **Total: ~12 seconds per structure**

**Batch processing 72 structures:** ~15 minutes

### How It Works

1. **Load Structures** - PyMOL loads original and generated structures (any format)
2. **Align** - Structural superposition using PyMOL's alignment algorithm
3. **Detect Regions** - Residues within 2Å are "aligned" (fixed), others are "designable"
4. **Convert Format** - CIF files automatically converted to PDB for ProteinMPNN
5. **Design Sequences** - ProteinMPNN soluble model designs only new regions
6. **Generate Outputs** - FASTA sequences + alignment reports + visualization

### Tips & Best Practices

**1. Choose Temperature Wisely:**
- `0.05-0.1` - Conservative, high confidence
- `0.15-0.2` - Balanced diversity
- `0.25-0.3` - High diversity, explore sequence space

**2. Generate Multiple Sequences:**
- Start with 10-20 sequences per structure
- Compare scores (lower is better)
- Check sequence diversity in designed regions

**3. Validate Results:**
- Check `alignment_report.json` for correct regions
- Use `visualize_regions.pml` to confirm
- Consider structure prediction (AlphaFold2) for top sequences

**4. Batch Processing:**
- Edit batch script for your directory structure
- Monitor `batch_process.log` for errors
- Review `batch_summary.json` for overview

### Troubleshooting

**PyMOL not found:**
```bash
mamba install -c conda-forge pymol-open-source
```

**No designable regions found:**
- Structures may be too similar
- Check if RFdiffusion actually added new residues
- Review alignment_report.json

**Out of memory:**
- Reduce `--batch_size`
- Reduce `--num_seq_per_target`
- Use `--device cpu` instead of `mps`

**CIF format issues:**
- Automatic conversion should handle this
- If issues persist, manually convert: `pymol -c input.cif -d "save output.pdb"`

### Documentation

For more details, see:
- **`QUICKSTART.md`** - Quick reference guide
- **`DESIGN_REGIONS_README.md`** - Complete manual
- **`TEST_RESULTS.md`** - Validation results
- **`IMPLEMENTATION_SUMMARY.md`** - Technical details

### Citation

If you use this workflow, please cite:
- **ProteinMPNN**: Dauparas et al., Science 378(6615):49-56 (2022)
- **RFdiffusion**: Watson et al., Nature (2023)
- **PyMOL**: Schrödinger, LLC

-----------------------------------------------------------------------------------------------------
Input flags for `protein_mpnn_run.py`:
```
    argparser.add_argument("--suppress_print", type=int, default=0, help="0 for False, 1 for True")
    argparser.add_argument("--ca_only", action="store_true", default=False, help="Parse CA-only structures and use CA-only models (default: false)")
    argparser.add_argument("--path_to_model_weights", type=str, default="", help="Path to model weights folder;")
    argparser.add_argument("--model_name", type=str, default="v_48_020", help="ProteinMPNN model name: v_48_002, v_48_010, v_48_020, v_48_030; v_48_010=version with 48 edges 0.10A noise")
    argparser.add_argument("--use_soluble_model", action="store_true", default=False, help="Flag to load ProteinMPNN weights trained on soluble proteins only.")
    argparser.add_argument("--seed", type=int, default=0, help="If set to 0 then a random seed will be picked;")
    argparser.add_argument("--save_score", type=int, default=0, help="0 for False, 1 for True; save score=-log_prob to npy files")
    argparser.add_argument("--path_to_fasta", type=str, default="", help="score provided input sequence in a fasta format; e.g. GGGGGG/PPPPS/WWW for chains A, B, C sorted alphabetically and separated by /")
    argparser.add_argument("--save_probs", type=int, default=0, help="0 for False, 1 for True; save MPNN predicted probabilites per position")
    argparser.add_argument("--score_only", type=int, default=0, help="0 for False, 1 for True; score input backbone-sequence pairs")
    argparser.add_argument("--conditional_probs_only", type=int, default=0, help="0 for False, 1 for True; output conditional probabilities p(s_i given the rest of the sequence and backbone)")
    argparser.add_argument("--conditional_probs_only_backbone", type=int, default=0, help="0 for False, 1 for True; if true output conditional probabilities p(s_i given backbone)")
    argparser.add_argument("--unconditional_probs_only", type=int, default=0, help="0 for False, 1 for True; output unconditional probabilities p(s_i given backbone) in one forward pass")
    argparser.add_argument("--backbone_noise", type=float, default=0.00, help="Standard deviation of Gaussian noise to add to backbone atoms")
    argparser.add_argument("--num_seq_per_target", type=int, default=1, help="Number of sequences to generate per target")
    argparser.add_argument("--batch_size", type=int, default=1, help="Batch size; can set higher for titan, quadro GPUs, reduce this if running out of GPU memory")
    argparser.add_argument("--max_length", type=int, default=200000, help="Max sequence length")
    argparser.add_argument("--sampling_temp", type=str, default="0.1", help="A string of temperatures, 0.2 0.25 0.5. Sampling temperature for amino acids. Suggested values 0.1, 0.15, 0.2, 0.25, 0.3. Higher values will lead to more diversity.")
    argparser.add_argument("--out_folder", type=str, help="Path to a folder to output sequences, e.g. /home/out/")
    argparser.add_argument("--pdb_path", type=str, default='', help="Path to a single PDB to be designed")
    argparser.add_argument("--pdb_path_chains", type=str, default='', help="Define which chains need to be designed for a single PDB ")
    argparser.add_argument("--jsonl_path", type=str, help="Path to a folder with parsed pdb into jsonl")
    argparser.add_argument("--chain_id_jsonl",type=str, default='', help="Path to a dictionary specifying which chains need to be designed and which ones are fixed, if not specied all chains will be designed.")
    argparser.add_argument("--fixed_positions_jsonl", type=str, default='', help="Path to a dictionary with fixed positions")
    argparser.add_argument("--omit_AAs", type=list, default='X', help="Specify which amino acids should be omitted in the generated sequence, e.g. 'AC' would omit alanine and cystine.")
    argparser.add_argument("--bias_AA_jsonl", type=str, default='', help="Path to a dictionary which specifies AA composion bias if neededi, e.g. {A: -1.1, F: 0.7} would make A less likely and F more likely.")
    argparser.add_argument("--bias_by_res_jsonl", default='', help="Path to dictionary with per position bias.")
    argparser.add_argument("--omit_AA_jsonl", type=str, default='', help="Path to a dictionary which specifies which amino acids need to be omited from design at specific chain indices")
    argparser.add_argument("--pssm_jsonl", type=str, default='', help="Path to a dictionary with pssm")
    argparser.add_argument("--pssm_multi", type=float, default=0.0, help="A value between [0.0, 1.0], 0.0 means do not use pssm, 1.0 ignore MPNN predictions")
    argparser.add_argument("--pssm_threshold", type=float, default=0.0, help="A value between -inf + inf to restric per position AAs")
    argparser.add_argument("--pssm_log_odds_flag", type=int, default=0, help="0 for False, 1 for True")
    argparser.add_argument("--pssm_bias_flag", type=int, default=0, help="0 for False, 1 for True")
    argparser.add_argument("--tied_positions_jsonl", type=str, default='', help="Path to a dictionary with tied positions")
    argparser.add_argument("--device", type=str, default='', help="Manually specify device (cpu or mps). If not specified, auto-detects.")
```
-----------------------------------------------------------------------------------------------------
For example to make a conda environment to run ProteinMPNN:
* `conda create --name mlfold` - this creates conda environment called `mlfold`
* `source activate mlfold` - this activate environment
* `conda install pytorch torchvision torchaudio cudatoolkit=11.3 -c pytorch` - install pytorch following steps from https://pytorch.org/
-----------------------------------------------------------------------------------------------------
These are provided `examples/`:
* `submit_example_1.sh` - simple monomer example 
* `submit_example_2.sh` - simple multi-chain example
* `submit_example_3.sh` - directly from the .pdb path
* `submit_example_3_score_only.sh` - return score only (model's uncertainty)
* `submit_example_3_score_only_from_fasta.sh` - return score only (model's uncertainty) loading sequence from fasta files
* `submit_example_4.sh` - fix some residue positions
* `submit_example_4_non_fixed.sh` - specify which positions to design
* `submit_example_5.sh` - tie some positions together (symmetry)
* `submit_example_6.sh` - homooligomer example
* `submit_example_7.sh` - return sequence unconditional probabilities (PSSM like)
* `submit_example_8.sh` - add amino acid bias
* `submit_example_pssm.sh` - use PSSM bias when designing sequences
-----------------------------------------------------------------------------------------------------
Output example:
```
>3HTN, score=1.1705, global_score=1.2045, fixed_chains=['B'], designed_chains=['A', 'C'], model_name=v_48_020, git_hash=015ff820b9b5741ead6ba6795258f35a9c15e94b, seed=37
NMYSYKKIGNKYIVSINNHTEIVKALNAFCKEKGILSGSINGIGAIGELTLRFFNPKTKAYDDKTFREQMEISNLTGNISSMNEQVYLHLHITVGRSDYSALAGHLLSAIQNGAGEFVVEDYSERISRTYNPDLGLNIYDFER/NMYSYKKIGNKYIVSINNHTEIVKALNAFCKEKGILSGSINGIGAIGELTLRFFNPKTKAYDDKTFREQMEISNLTGNISSMNEQVYLHLHITVGRSDYSALAGHLLSAIQNGAGEFVVEDYSERISRTYNPDLGLNIYDFER
>T=0.1, sample=1, score=0.7291, global_score=0.9330, seq_recovery=0.5736
NMYSYKKIGNKYIVSINNHTEIVKALKKFCEEKNIKSGSVNGIGSIGSVTLKFYNLETKEEELKTFNANFEISNLTGFISMHDNKVFLDLHITIGDENFSALAGHLVSAVVNGTCELIVEDFNELVSTKYNEELGLWLLDFEK/NMYSYKKIGNKYIVSINNHTDIVTAIKKFCEDKKIKSGTINGIGQVKEVTLEFRNFETGEKEEKTFKKQFTISNLTGFISTKDGKVFLDLHITFGDENFSALAGHLISAIVDGKCELIIEDYNEEINVKYNEELGLYLLDFNK
>T=0.1, sample=2, score=0.7414, global_score=0.9355, seq_recovery=0.6075
NMYKYKKIGNKYIVSINNHTEIVKAIKEFCKEKNIKSGTINGIGQVGKVTLRFYNPETKEYTEKTFNDNFEISNLTGFISTYKNEVFLHLHITFGKSDFSALAGHLLSAIVNGICELIVEDFKENLSMKYDEKTGLYLLDFEK/NMYKYKKIGNKYVVSINNHTEIVEALKAFCEDKKIKSGTVNGIGQVSKVTLKFFNIETKESKEKTFNKNFEISNLTGFISEINGEVFLHLHITIGDENFSALAGHLLSAVVNGEAILIVEDYKEKVNRKYNEELGLNLLDFNL
```
* `score` - average over residues that were designed negative log probability of sampled amino acids
* `global score` - average over all residues in all chains negative log probability of sampled/fixed amino acids
* `fixed_chains` - chains that were not designed (fixed)
* `designed_chains` - chains that were redesigned
* `model_name/CA_model_name` - model name that was used to generate results, e.g. `v_48_020`
* `git_hash` - github version that was used to generate outputs
* `seed` - random seed
* `T=0.1` - temperature equal to 0.1 was used to sample sequences
* `sample` - sequence sample number 1, 2, 3...etc
-----------------------------------------------------------------------------------------------------
```
@article{dauparas2022robust,
  title={Robust deep learning--based protein sequence design using ProteinMPNN},
  author={Dauparas, Justas and Anishchenko, Ivan and Bennett, Nathaniel and Bai, Hua and Ragotte, Robert J and Milles, Lukas F and Wicky, Basile IM and Courbet, Alexis and de Haas, Rob J and Bethel, Neville and others},
  journal={Science},
  volume={378},
  number={6615},  
  pages={49--56},
  year={2022},
  publisher={American Association for the Advancement of Science}
}
```
-----------------------------------------------------------------------------------------------------
