import subprocess
import os

# Configuration
temperatures = ["1e-4", "0.1", "0.2", "0.3", "0.4", "0.5", "1", "5", "10", "15", "20", "25", "30", "35", "40", "45", "50", "100"]
num_seqs = 20
device = "mps"
base_output_dir = "outputs/temperature_benchmark"
jsonl_path = "outputs/example_1_outputs/parsed_pdbs.jsonl" # Re-using the parsed PDBs from example 1

# Ensure base directory exists
if not os.path.exists(base_output_dir):
    os.makedirs(base_output_dir)

def run_temp_trial(temp):
    # Create a specific folder for this temperature
    out_folder = os.path.join(base_output_dir, f"T_{temp}")
    if not os.path.exists(out_folder):
        os.makedirs(out_folder)
        
    cmd = [
        "python", "protein_mpnn_run.py",
        "--jsonl_path", jsonl_path,
        "--out_folder", out_folder,
        "--num_seq_per_target", str(num_seqs),
        "--sampling_temp", temp,
        "--seed", "37",
        "--batch_size", "20", # Do all 20 in one batch for speed
        "--device", device,
        "--suppress_print", "1" # We don't need verbose output for this
    ]
    
    print(f"Running for T={temp} on {device}...")
    
    process = subprocess.run(cmd, capture_output=True, text=True)
    
    if process.returncode != 0:
        print(f"  Error running T={temp}: {process.stderr}")
    else:
        # Check if files were created
        files = os.listdir(os.path.join(out_folder, "seqs"))
        print(f"  -> Done. Generated {len(files)} FASTA files in {out_folder}/seqs")

# Run Benchmarks
print(f"Starting temperature benchmark for: {temperatures}")
for t in temperatures:
    run_temp_trial(t)

print("\nAll temperature trials complete.")
