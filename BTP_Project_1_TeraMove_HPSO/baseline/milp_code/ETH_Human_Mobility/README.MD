# ETH Dataset Comparison & 3D AP Placement

This subfolder contains the core optimization engine, automation scripts, and empirical data used to evaluate the 3D MILP Access Point (AP) placement strategy against real-world human mobility data.

### File Descriptions

*   **`biwi_eth.txt`**: The raw pedestrian trajectory data from the ETH BIWI dataset.
*   **`eth_probability_table.csv`**: The normalized 16 x 16 spatial probability matrix, generated from the raw trajectory data.
*   **`output.log`**: Captured terminal execution logs, including the HiGHS solver status and AP deployment metrics.
*   **`placement.py`**: The core optimization script. It calculates the 3D THz physics, runs the MILP solver via PuLP, and generates the 2D heatmaps, 3D spatial plots, and SINR CDF graphs for a single threshold.
*   **`runner.py`**: The batch automation script. It executes `placement.py` across 11 different probability thresholds (0.001 to 1.0) and generates the final summary graph (APs Placed vs. Threshold).

---

### Instructions to Run

**Prerequisites:** 
Ensure you have Python 3 installed along with the required libraries:
`pip install numpy pulp matplotlib`

**1. Run the Full Batch (Recommended)**
To automatically run the simulation across all thresholds and generate the final comparison graph, simply execute the runner:
```bash
python3 runner.py
```

**2. Run a Single Threshold**
To test a specific human traffic probability threshold (e.g., 0.1) and generate its specific 3D/2D plots, pass the threshold as an argument to the core script:
```bash
python3 placement.py 0.1
```