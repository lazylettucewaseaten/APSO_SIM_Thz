# 3D Volumetric Directional THz AP Deployment

This repository contains the simulation environment, 3D physics engine, and optimization models (MILP) for deploying directional Terahertz (THz) Access Points in indoor environments. 

The project evaluates static architectural layouts, hardware variations, and dynamic human blockage scenarios.

## Repository Structure
```text
├── comparison_VLC_MILP/         # Baseline Heuristic Algorithm
│   ├── comp.py                  # VLC impairment-aware greedy placement model
│   └── README.md
│
├── ED1/                         # Static Indoor Environment (Engineering Building)
│   ├── Beamwidth_variation/     # Evaluates Antenna Beamwidth vs. EIRP tradeoffs
│   ├── Height_variation/        # Evaluates 3D Z-axis elevation (Mixed vs Fixed heights)
│   └── SINR_and_coverage/       # Evaluates Target Coverage (%) vs SINR thresholds
│
└── ETH_Human_Mobility/          # Dynamic Human Blockage Environment
    ├── biwi_eth.txt             # Raw ETH BIWI pedestrian trajectory dataset
    ├── eth_probability_table.csv# Normalized spatial probability grid
    ├── placement.py             # Traffic-aware 3D MILP placement engine
    ├── runner.py                # Batch threshold automation
    └── README.md
```

## Core Dependencies

Ensure Python 3 is installed along with the following primary libraries:
```bash
pip install numpy matplotlib pulp
```

## Execution

Each subfolder operates as an isolated module containing its own specific `README.md` and runner scripts (`.sh` or `.py`). 

To run a specific simulation or analysis, navigate to the desired module directory and follow its local instructions.