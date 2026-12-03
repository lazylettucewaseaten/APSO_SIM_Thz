# ED1 Building Placement (Beamwidth Variation Strategy)

This subfolder contains the proposed 3D Mixed-Integer Linear Programming (MILP) deployment strategy indoor environment (the "ED1 Building"). Specifically, this module focuses on testing the network's resilience when scaling the directional flat-top antenna **Beamwidth vs. Effective Isotropic Radiated Power (EIRP)**.

### File Descriptions

*   **`placement.py`**: The core, memory-optimized PuLP MILP solver. It features a realistic 32m x 20m indoor building floor plan with static attenuation obstacles (solid walls, glass partitions, wooden cubicles). This script dynamically ingests environment variables to test varying antenna hardware capabilities without altering the source code.
*   **`runner.sh`**: A shell script designed to execute `placement.py` in parallel. It handles the dynamic assignment of paired `BEAMWIDTH` and `EIRP_GR` environment variables, creates isolated output directories for each scenario, and captures the HiGHS solver logs.

### Instructions to Run

**Prerequisites:** 
Ensure you have Python 3 installed along with the required libraries:
`pip install numpy pulp matplotlib`

**1. Run the Batch Simulation (Recommended)**
Execute the shell script to automatically spawn isolated directories, run the MILP solver, and generate the plots/logs for your specified antenna pairings:
```bash
bash runner.sh