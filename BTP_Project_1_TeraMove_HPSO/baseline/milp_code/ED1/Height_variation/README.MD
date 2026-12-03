# ED1 Building Placement (Height Variation Analysis)

This subfolder contains the proposed 3D Mixed-Integer Linear Programming (MILP) deployment strategy applied to the static ED1 indoor environment. Specifically, this module evaluates the critical impact of Access Point **Elevation (Z-axis)** on Terahertz signal reliability by comparing a mathematically optimized mixed-height deployment against traditional fixed-height baselines.

### File Descriptions

*   **`placement.py`**: The core optimization and evaluation script. It formulates the 3D physics environment, runs the MILP solver, and explicitly evaluates three distinct deployment layouts:
    *   Set 1: The optimally proposed mixed-height layout.
    *   Set 2: A forced 2D planar deployment at Z = 3.0m.
    *   Set 3: A forced 2D planar deployment at Z = 6.0m.
*   **`output.log`**: Captured terminal execution logs showing the HiGHS solver status, deployed AP coordinates, and coverage metrics.

### Instructions to Run

**Prerequisites:** 
Ensure you have Python 3 installed along with the required libraries:
`pip install numpy pulp matplotlib`

**Execute the Simulation:**
Run the script directly from your terminal. It will automatically handle the physics caching, solver execution, coordinate translation, and 3-way evaluation.
```bash
python3 placement.py