import os
import re
import matplotlib.pyplot as plt
import numpy as np

# Configuration
base_dir = "outputs/temperature_benchmark"
# Map "1e-4" back to "0" for plotting if you prefer, or keep it as is. 
# Let's keep it as float for sorting.
temperatures_str = ["1e-4", "0.1", "0.2", "0.3", "0.4", "0.5", "1", "10", "15", "20", "25", "30", "35", "40", "45", "50", "100"]
temperatures = [float(t) for t in temperatures_str]

# Data storage
avg_scores = []
avg_recoveries = []
std_scores = []
std_recoveries = []

for temp_str in temperatures_str:
    dir_path = os.path.join(base_dir, f"T_{temp_str}", "seqs")
    
    scores = []
    recoveries = []
    
    if os.path.exists(dir_path):
        for filename in os.listdir(dir_path):
            if filename.endswith(".fa"):
                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r") as f:
                    for line in f:
                        if line.startswith(">T="):
                            # Parse score
                            score_match = re.search(r"score=(\d+\.\d+)", line)
                            if score_match:
                                scores.append(float(score_match.group(1)))
                            
                            # Parse seq_recovery
                            rec_match = re.search(r"seq_recovery=(\d+\.\d+)", line)
                            if rec_match:
                                recoveries.append(float(rec_match.group(1)))
    
    if scores:
        avg_scores.append(np.mean(scores))
        std_scores.append(np.std(scores))
    else:
        avg_scores.append(0)
        std_scores.append(0)
        
    if recoveries:
        avg_recoveries.append(np.mean(recoveries))
        std_recoveries.append(np.std(recoveries))
    else:
        avg_recoveries.append(0)
        std_recoveries.append(0)

# Plotting
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 10), sharex=True)

# Plot Scores
ax1.errorbar(temperatures, avg_scores, yerr=std_scores, fmt='-o', capsize=5, label='Average Score')
ax1.set_ylabel('Score (Negative Log Probability)')
ax1.set_title('ProteinMPNN Score vs Temperature')
ax1.set_xscale('log') # Log scale is often better for temperature ranges like this
ax1.grid(True)

# Plot Recovery
ax2.errorbar(temperatures, avg_recoveries, yerr=std_recoveries, fmt='-o', color='orange', capsize=5, label='Sequence Recovery')
ax2.set_ylabel('Sequence Recovery Rate')
ax2.set_xlabel('Temperature (Log Scale)')
ax2.set_title('Sequence Recovery vs Temperature')
ax2.set_xscale('log')
ax2.grid(True)

plt.tight_layout()
plt.savefig("temperature_analysis.png")
print("Analysis complete. Plot saved to temperature_analysis.png")
