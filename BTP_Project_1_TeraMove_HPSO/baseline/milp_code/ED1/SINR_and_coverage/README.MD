# ED1 Building Placement (Coverage & SINR Threshold Analysis)

This subfolder contains the proposed 3D Mixed-Integer Linear Programming (MILP) deployment strategy applied to the static ED1 indoor environment. This module is specifically designed to analyze the trade-offs between AP count and network robustness by dynamically varying the **Target Coverage Percentage ($\eta$)** and the **SINR Threshold ($\lambda$)**.

### File Descriptions

*   **`placement.py`**: The core, memory-optimized PuLP MILP solver for the 32m x 20m building environment. It dynamically ingests environment variables (`LAMBDA_LIN` and `ETA`) to adjust the strictness of the optimization constraints without altering the source code.
*   **`runner.sh`**: A shell script designed for batch execution. It automatically iterates through predefined arrays of SINR targets and Coverage percentages, creating isolated output directories for every unique combination and running the solver in parallel.

### Instructions to Run

**Prerequisites:** 
Ensure you have Python 3 installed along with the required libraries:
`pip install numpy pulp matplotlib`

**1. Run the Batch Simulation (Recommended)**
Execute the shell script to automatically spawn isolated directories, run the MILP solver, and generate the plots/logs for all combinations of $\lambda$ and $\eta$:
```bash
bash runner.sh