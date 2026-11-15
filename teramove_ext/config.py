"""Parameters of the TeraMove extension (power, sleep, handover, transition).

The channel model, crowd model, MILP layout, commissioning and the 4-tier cascade are
those of the short paper (chsr_sim + teramove_eval.run_short) and are not changed here.
Values marked ASSUMED have no validated source for a 300 GHz AP; results that depend on
them are reported over the sweeps below.
"""
from chsr_sim.config import PTX_DBM, RAIL_SPEED, SINR_TH

# ---------------------------------------------------------------- power control (JPS)
P_MAX_W = 10 ** (PTX_DBM / 10) / 1000.0     # 20 dBm = 0.1 W radiated per AP (short paper)
SINR_TH_DB = SINR_TH                        # 5 dB coverage threshold (short paper)
MARGIN_DB = 3.0                             # SINR margin kept by power control (main setting)
MARGIN_SWEEP_DB = (0.0, 3.0, 6.0)
YATES_TOL = 1e-9
YATES_MAX_ITERS = 1000

# ---------------------------------------------------------------- energy model
# AP power draw: awake  P_STATIC + p_tx / ETA_PA ;  asleep  P_SLEEP
ETA_PA = 0.02            # ASSUMED: 300 GHz CMOS PA efficiency is about 0.1-4 % in published circuits
P_STATIC_W = 2.0         # ASSUMED: baseband, LO and converters of a 10 GHz THz AP
P_SLEEP_W = 0.2          # ASSUMED: 10 % of P_STATIC
P_ACT_W = 10.0           # ASSUMED: ceiling actuator power while moving
T_DWELL_S = 600.0        # ASSUMED: time the crowd stays after an adaptation (energy horizon)
ETA_PA_SWEEP = (0.01, 0.02, 0.05, 0.2)
P_STATIC_SWEEP_W = (0.5, 2.0, 5.0)
P_ACT_SWEEP_W = (2.0, 10.0, 30.0)
T_DWELL_SWEEP_S = (120.0, 600.0, 3600.0)

# ---------------------------------------------------------------- handover
T_HO_S = 0.02            # ASSUMED: beam re-training interruption per handover (20 ms)
T_HO_SWEEP_S = (0.005, 0.02, 0.1)

# ---------------------------------------------------------------- transition
SPEED = RAIL_SPEED       # 0.2 m/s (short paper)
DT_S = 1.0               # time step of the transition simulation
