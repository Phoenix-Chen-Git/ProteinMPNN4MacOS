import subprocess
import re
import matplotlib.pyplot as plt
import sys
import numpy as np

# Configuration
sequence_counts = [10, 100, 200, 300]
devices = ["cpu", "mps"]
output_dir = "outputs/benchmark_outputs"
jsonl_path = "outputs/example_1_outputs/parsed_pdbs.jsonl"
results = {dev: [] for dev in devices}

def run_trial(num_seqs, device):
    # Adjust batch size: use 100 unless num_seqs is smaller
    batch_size = min(num_seqs, 100)
    
    cmd = [
        "python", "protein_mpnn_run.py",
        "--jsonl_path", jsonl_path,
        "--out_folder", output_dir,
        "--num_seq_per_target", str(num_seqs),
        "--sampling_temp", "0.1",
        "--seed", "37",
        "--batch_size", str(batch_size),
        "--device", device,
        # "--suppress_print", "1" # Reduce noise - DISABLED to capture timing
    ]
    
    print(f"Running: {num_seqs} seqs on {device}...")
    
    # We need to capture stdout to find the timing information
    # The script prints "generated in X seconds"
    process = subprocess.run(cmd, capture_output=True, text=True)
    
    if process.returncode != 0:
        print(f"Error running trial: {process.stderr}")
        return None

    # Parse output for time. 
    # Example output: "100 sequences of length 106 generated in 4.173 seconds"
    # There are 2 proteins in the example file (5L33 and 6MRR). 
    # We will sum the times to get the total processing time for the batch.
    times = re.findall(r"generated in (\d+\.\d+) seconds", process.stdout)
    
    if not times:
        print("Could not parse time from output.")
        print(process.stdout)
        return None
    
    total_time = sum(float(t) for t in times)
    print(f"  -> Total generation time: {total_time:.4f}s")
    return total_time

# Run Benchmarks
for n in sequence_counts:
    for dev in devices:
        time_taken = run_trial(n, dev)
        results[dev].append(time_taken)

# Plotting
print("\nPlotting results...")

x = np.arange(len(sequence_counts))  # the label locations
width = 0.35  # the width of the bars

fig, ax = plt.subplots(figsize=(10, 6))
rects1 = ax.bar(x - width/2, results["cpu"], width, label='CPU')
rects2 = ax.bar(x + width/2, results["mps"], width, label='MPS (Apple Silicon)')

# Add some text for labels, title and custom x-axis tick labels, etc.
ax.set_ylabel('Time (seconds)')
ax.set_xlabel('Number of Sequences Generated')
ax.set_title('ProteinMPNN Performance: CPU vs MPS (M5)')
ax.set_xticks(x)
ax.set_xticklabels(sequence_counts)
ax.legend()

ax.bar_label(rects1, padding=3, fmt='%.1f')
ax.bar_label(rects2, padding=3, fmt='%.1f')

fig.tight_layout()

output_plot = "benchmark_results.png"
plt.savefig(output_plot)
print(f"Benchmark complete. Plot saved to {output_plot}")
