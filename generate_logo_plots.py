import os
import logomaker
import pandas as pd
import matplotlib.pyplot as plt

# Configuration
base_dir = "outputs/temperature_benchmark"
temp_to_plot = ["1e-4", "0.1", "0.2", "0.3", "0.4", "0.5", "1", "5", "10", "15", "20", "25", "30", "35", "40", "45", "50", "100"]
protein_id = "5L33"
alphabet = 'ACDEFGHIKLMNPQRSTVWY' # Standard 20 AAs

def get_sequences(temp_str):
    filepath = os.path.join(base_dir, f"T_{temp_str}", "seqs", f"{protein_id}.fa")
    seqs = []
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith(">"):
                    # ProteinMPNN output might have multiple chains separated by /
                    # For logo, we take the whole sequence or just first part.
                    # Since 5L33 is a monomer, it's just one string.
                    seqs.append(line.replace("/", ""))
    return seqs

def create_counts_df(seqs):
    # Initialize counts
    L = len(seqs[0])
    counts_dict = {aa: [0]*L for aa in alphabet}
    for seq in seqs:
        for i, aa in enumerate(seq):
            if aa in counts_dict:
                counts_dict[aa][i] += 1
    return pd.DataFrame(counts_dict)

# Create multi-panel plot
fig, axes = plt.subplots(len(temp_to_plot), 1, figsize=(15, 3 * len(temp_to_plot)))

for i, temp_str in enumerate(temp_to_plot):
    seqs = get_sequences(temp_str)
    if not seqs:
        print(f"No sequences found for T={temp_str}")
        continue
    
    counts_df = create_counts_df(seqs)
    
    # Create Logo
    logo = logomaker.Logo(counts_df, ax=axes[i], color_scheme='weblogo_protein')
    
    # Style the plot
    axes[i].set_title(f"Temperature T={temp_str}", fontsize=14)
    axes[i].set_ylabel("Counts")
    
    # Only show x-axis label for the last plot
    if i == len(temp_to_plot) - 1:
        axes[i].set_xlabel("Residue Position")
    else:
        axes[i].set_xticks([])

plt.tight_layout()
plt.savefig("temperature_logos_all.png")
print("Logo plots generated: temperature_logos_all.png")
