# Heuristic Comparison (VLC Impairment-Aware)

This subfolder contains the heuristic algorithm used to benchmark the performance and hardware-efficiency of our proposed 3D MILP deployment strategy. 

### File Description

*   **`comp.py`**: The execution script. It adapts a state-of-the-art VLC (Visible Light Communication) impairment-aware placement strategy for use in Terahertz frequencies.

### Algorithm Logic
The heuristic attempts to solve the placement problem using a greedy, two-phase approach:
1.  **Phase 1 (Coarse Placement):** Prunes mathematically impossible AP locations based on strict Signal-to-Noise Ratio (SNR) thresholds.
2.  **Phase 2 (Iterative Fine Placement):** Greedily deploys APs one-by-one. In each iteration, it calculates the true SINR (accounting for multi-AP interference) and adds the AP that yields the highest coverage gain until a 95% target is met or a coverage plateau is reached.

### Instructions to Run

**Prerequisites:** 
Ensure you have Python 3 installed along with the required visualization and math libraries:
`pip install numpy matplotlib`

**Execute the Baseline:**
Run the script directly from your terminal. 
```bash
python3 comp.py