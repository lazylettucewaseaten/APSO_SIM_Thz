import subprocess
import re
import matplotlib.pyplot as plt

sr = "placement.py" 
ts = [0.001, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]

ac = []
cp = []

print("Starting batch execution...")

for t in ts:
    res = subprocess.run(['python3', sr, str(t)], capture_output=True, text=True)
    
    out = res.stdout
    err = res.stderr
    
    if res.returncode != 0:
        print(f"[!] CRITICAL CRASH for threshold {t}:")
        print(err) 
        ac.append(0)
        cp.append(0.0)
        continue 
        
    am = re.search(r"Total APs Deployed:\s*(\d+)", out)
    tm = re.search(r"High-Priority Targets Covered:\s*(\d+)", out)
    bm = re.search(r"Bonus 'Don't Care' Cells Covered:\s*(\d+)", out)
    
    if am and tm and bm:
        ap = int(am.group(1))
        tc = int(tm.group(1))
        bc = int(bm.group(1))
        
        toc = tc + bc
        pc = (toc / 256.0) * 100
        
        ac.append(ap)
        cp.append(pc)
        print(f"Result: {ap} APs placed, {pc:.1f}% total coverage.")
    else:
        print(f"[!] Failed to parse output for threshold {t}. Output was:\n{out}")
        ac.append(0)
        cp.append(0.0)

print("\nGenerating final graph...")
plt.figure(figsize=(10, 6))

plt.plot(ts, ac, marker='o', linestyle='-', color='blue', linewidth=2, markersize=8)

for i, pct in enumerate(cp):
    plt.annotate(f"{pct:.1f}%", 
                 (ts[i], ac[i]), 
                 textcoords="offset points", 
                 xytext=(0, 12), 
                 ha='center', 
                 fontsize=9, 
                 fontweight='bold')

plt.xlabel("Traffic Probability Threshold", fontsize=12)
plt.ylabel("No. of APs Placed", fontsize=12)
plt.title("Number of APs Placed vs. Threshold (Annotated with % Area Covered)", fontsize=14, fontweight='bold')
plt.grid(True, linestyle='--', alpha=0.7)
plt.xticks(ts) 

plt.tight_layout()
plt.savefig("Experiment_Results_Graph.png", dpi=300)
print("Graph saved as 'Experiment_Results_Graph.png'")
plt.show()
