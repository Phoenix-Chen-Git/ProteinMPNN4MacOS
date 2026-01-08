#!/bin/bash
#
# Batch process all RFdiffusion outputs with ProteinMPNN
# Usage: bash batch_process_rfdiffusion.sh
#

# Configuration
ORIGINAL_PDB="align_with_RFD/HACE550/Original_pdb/slim_550_init.pdb"
GENERATED_DIR="align_with_RFD/HACE550/generated_pdb"
OUTPUT_BASE_DIR="align_with_RFD/HACE550/batch_outputs"
NUM_SEQ=10
TEMP="0.1"
DEVICE="mps"  # Use "cpu" if MPS not available

# Create output directory
mkdir -p "$OUTPUT_BASE_DIR"

# Counter for progress
total_files=$(ls "$GENERATED_DIR"/*.cif.gz 2>/dev/null | wc -l)
current=0

echo "=========================================="
echo "Batch Processing RFdiffusion Outputs"
echo "=========================================="
echo "Original: $ORIGINAL_PDB"
echo "Generated files: $total_files"
echo "Output directory: $OUTPUT_BASE_DIR"
echo "Sequences per structure: $NUM_SEQ"
echo "Temperature: $TEMP"
echo "Device: $DEVICE"
echo "=========================================="
echo ""

# Log file
LOG_FILE="$OUTPUT_BASE_DIR/batch_process.log"
echo "Starting batch processing: $(date)" > "$LOG_FILE"

# Process each file
for cif_file in "$GENERATED_DIR"/*.cif.gz; do
    current=$((current + 1))
    basename=$(basename "$cif_file" .cif.gz)
    output_dir="$OUTPUT_BASE_DIR/$basename"
    
    # Calculate percentage
    percent=$((current * 100 / total_files))
    
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "[$current/$total_files - ${percent}%] Processing: $basename"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Output: $output_dir"
    echo ""
    
    # Run design workflow
    python design_generated_regions.py \
        --original_pdb "$ORIGINAL_PDB" \
        --generated_pdb "$cif_file" \
        --out_folder "$output_dir" \
        --num_seq_per_target "$NUM_SEQ" \
        --sampling_temp "$TEMP" \
        --device "$DEVICE" \
        2>&1 | tee -a "$LOG_FILE"
    
    # Check if successful
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ SUCCESS: $basename"
        echo "SUCCESS: $basename ($(date))" >> "$LOG_FILE"
    else
        echo ""
        echo "❌ FAILED: $basename"
        echo "FAILED: $basename ($(date))" >> "$LOG_FILE"
    fi
done

echo "=========================================="
echo "Batch Processing Complete!"
echo "=========================================="
echo "Processed: $current files"
echo "Log file: $LOG_FILE"
echo "Results: $OUTPUT_BASE_DIR"
echo ""

# Generate summary
echo "Generating summary..."
python -c "
import json
import os
from pathlib import Path

output_dir = '$OUTPUT_BASE_DIR'
summary = {
    'total_processed': 0,
    'successful': 0,
    'failed': 0,
    'structures': []
}

for subdir in Path(output_dir).iterdir():
    if subdir.is_dir() and (subdir / 'alignment_report.json').exists():
        summary['total_processed'] += 1
        
        try:
            with open(subdir / 'alignment_report.json') as f:
                report = json.load(f)
            
            summary['successful'] += 1
            summary['structures'].append({
                'name': subdir.name,
                'fixed_residues': report['summary']['total_aligned_residues'],
                'designable_residues': report['summary']['total_designable_residues'],
                'total_residues': report['summary']['total_residues'],
                'designable_fraction': report['summary']['designable_fraction'],
                'rmsd': report['alignment_statistics']['rmsd']
            })
        except:
            summary['failed'] += 1

# Save summary
with open(Path(output_dir) / 'batch_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print(f\"\\nSummary:\")
print(f\"  Total: {summary['total_processed']}\")
print(f\"  Successful: {summary['successful']}\")
print(f\"  Failed: {summary['failed']}\")
print(f\"\\nSummary saved to: {output_dir}/batch_summary.json\")
"

echo "Done!"
