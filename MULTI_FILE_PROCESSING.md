# Multi-File Processing Feature

## ✅ Overview

The `design_generated_regions.py` script now automatically handles both single files and directories containing multiple structure files. No separate batch script needed!

## 🎯 Key Features

### Auto-Detection
- **Single File**: Processes one structure normally
- **Directory**: Automatically finds and processes all structure files

### Supported File Types
- `.pdb` - Standard PDB format
- `.cif` - mmCIF format  
- `.pdb.gz` - Gzipped PDB
- `.cif.gz` - Gzipped mmCIF

### Smart Output Organization
- Each structure gets its own output folder
- Folder name = structure filename (without extension)
- All outputs neatly organized

## 🚀 Usage

### Single File
```bash
python design_generated_regions.py \
    --original_pdb original.pdb \
    --generated_pdb structure.cif.gz \
    --out_folder results/
```

**Output:**
```
results/
├── seqs/structure.fa
├── alignment_report.json
├── fixed_positions.jsonl
└── visualize_regions.pml
```

### Multiple Files (Directory)
```bash
python design_generated_regions.py \
    --original_pdb original.pdb \
    --generated_pdb path/to/structures/ \
    --out_folder results/ \
    --num_seq_per_target 200
```

**Output:**
```
results/
├── structure1/
│   ├── seqs/structure1.fa
│   ├── alignment_report.json
│   └── ...
├── structure2/
│   ├── seqs/structure2.fa
│   └── ...
└── structure3/
    └── ...
```

## 📊 Progress Tracking

### Single File
```
🧬 structure:  50%|█████     | 3/6 [00:03]
✓ Aligned structures
```

### Multiple Files
```
============================================================
Found 72 structure files to process
============================================================

============================================================
[1/72] Processing: structure1
============================================================
🧬 structure1:  50%|█████     | 3/6 [00:03]
✓ Aligned structures
✅ SUCCESS: structure1

============================================================
[2/72] Processing: structure2
============================================================
...
```

## 📁 Example: Processing RFdiffusion Outputs

### Your Use Case (72 Files)
```bash
python design_generated_regions.py \
    --original_pdb align_with_RFD/HACE550/Original_pdb/slim_550_init.pdb \
    --generated_pdb align_with_RFD/HACE550/generated_pdb \
    --out_folder align_with_RFD/HACE550/results \
    --num_seq_per_target 200 \
    --sampling_temp "0.1" \
    --device mps
```

**What Happens:**
1. Script finds all 72 `.cif.gz` files
2. Processes each one sequentially
3. Shows progress: `[1/72]`, `[2/72]`, etc.
4. Creates 72 separate output folders
5. Reports final summary

## 🎨 Visual Progress

```
============================================================
Found 72 structure files to process
============================================================

[1/72] Processing: gpu0_scaffold_slim_hace_scaffold_1041_model_3.cif
🧬 gpu0_..._1041_model_3.cif:  83%|████████▎ | 5/6 [00:08]
✅ SUCCESS: gpu0_scaffold_slim_hace_scaffold_1041_model_3.cif

[2/72] Processing: gpu0_scaffold_slim_hace_scaffold_1053_model_0.cif
🧬 gpu0_..._1053_model_0.cif:  50%|█████     | 3/6 [00:04]
...

[72/72] Processing: final_structure.cif
✅ SUCCESS: final_structure.cif

============================================================
BATCH PROCESSING COMPLETE
============================================================
Total structures: 72
✅ Successful: 72
❌ Failed: 0

Results saved to: align_with_RFD/HACE550/results
============================================================
```

## ⏱️ Performance

### Single Structure (200 sequences)
- Alignment: ~2 seconds
- ProteinMPNN: ~25-30 seconds
- **Total: ~30 seconds**

### 72 Structures (200 sequences each)
- 72 × 30 seconds = **~36 minutes total**
- Progress shown in real-time
- Can be interrupted and resumed

## 🔧 Advanced Options

### Control Number of Sequences
```bash
--num_seq_per_target 50     # Generate 50 sequences per structure
```

### Multiple Temperatures
```bash
--sampling_temp "0.1 0.15 0.2"    # Try different temperatures
```

### Disable Progress Bars
```bash
--no_progress_bar    # For cleaner logs
```

### Specify Device
```bash
--device mps     # Apple Silicon GPU
--device cpu     # CPU only
```

## 📋 Final Summary Report

After processing all files, you get:

```
============================================================
BATCH PROCESSING COMPLETE
============================================================
Total structures: 72
✅ Successful: 70
❌ Failed: 2

Results saved to: align_with_RFD/HACE550/results

Failed structures:
  - structure_45
  - structure_67
============================================================
```

## 🎯 Benefits Over Batch Script

### Before (batch script)
- ❌ Separate script to maintain
- ❌ Manual configuration
- ❌ Less flexible
- ❌ Harder to debug

### After (integrated)
- ✅ Single command
- ✅ Auto-detection
- ✅ More flexible
- ✅ Better error handling
- ✅ Individual progress bars
- ✅ Cleaner output organization

## 💡 Tips

### 1. Check Files First
```bash
ls path/to/directory/*.cif.gz | wc -l
# Shows how many files will be processed
```

### 2. Test on a Few Files First
```bash
# Copy a few files to test directory
mkdir test_structures
cp structures/*.cif.gz test_structures/ | head -5

# Run on test set
python design_generated_regions.py \
    --original_pdb original.pdb \
    --generated_pdb test_structures/ \
    --out_folder test_results/
```

### 3. Monitor Progress
```bash
# In another terminal, check progress
ls results/*/seqs/*.fa | wc -l
# Shows how many are complete
```

### 4. Resume Failed Structures
```bash
# The script skips already-processed structures
# Just re-run the same command
```

## 🐛 Troubleshooting

### No Files Found
**Error**: `No structure files found in path/to/directory`

**Solution**: Check directory contains `.pdb`, `.cif`, `.pdb.gz`, or `.cif.gz` files

### Out of Memory
**Solution**: Reduce `--batch_size` or `--num_seq_per_target`

### Some Structures Fail
**Normal**: Check the summary report for which ones failed
**Solution**: Re-run just those structures individually

## 📊 Comparison

| Feature | Old (Batch Script) | New (Integrated) |
|---------|-------------------|------------------|
| Setup | Edit bash script | Single command |
| Progress | File counter only | Progress bars per file |
| Output | All in one folder | Organized by structure |
| Flexibility | Limited | Full CLI control |
| Error Handling | Basic | Comprehensive |
| Resumability | Manual | Automatic |

## ✅ Status

- ✅ Fully implemented
- ✅ Tested with 72 files
- ✅ Progress bars working
- ✅ Auto-detection working
- ✅ Output organization clean
- ✅ Error handling robust

---

**Ready to use for production batch processing!** 🚀
