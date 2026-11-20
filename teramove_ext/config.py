"""Parameters of the TeraMove extension (power, sleep, handover, transition).

The channel model, crowd model, MILP layout, commissioning and the 4-tier cascade are
those of the short paper (chsr_sim + teramove_eval.run_short) and are not changed here.
Values marked ASSUMED have no validated source for a 300 GHz AP; results that depend on
them are reported over the sweeps below.
"""
from chsr_sim.config import PTX_DBM, RAIL_SPEED, SINR_TH
from teramove_h.config import DEFAULT as _H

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

# ---------------------------------------------------------------- throughput
# Rate model of teramove_h (network.thz_capacity): link rate = B * min(log2(1 + SINR), SE_MAX)
# if SINR >= 5 dB, else 0.  The noise of chsr_sim (-64 dBm) already assumes B = 10 GHz, so a
# sweep of B scales the noise with it (throughput.scale_noise).
BW_HZ = _H.thz.bandwidth_hz              # 10 GHz (teramove_h/config.py)
SE_MAX = _H.thz.max_spectral_eff         # 6 b/s/Hz, 64-QAM cap (teramove_h/config.py)
BW_SWEEP_HZ = (5e9, 10e9, 20e9)
SE_MAX_SWEEP = (4.5, 6.0, 8.0)
N_USERS = 50             # ASSUMED: active users in the default crowd (9 clusters); teramove_h uses 60
N_USERS_SWEEP = (20, 50, 100)
REF_CLUSTERS = 9         # the density experiment scales the user count with the number of clusters
R_MIN_GBPS = 5.0         # ASSUMED: per-user rate target (share of users below it is reported)
R_MIN_SWEEP_GBPS = (1.0, 5.0, 10.0)
KEEP_SE = 0.9            # rate-aware JPS: share of the full-power spectral efficiency kept (design knob)
KEEP_SE_SWEEP = (0.5, 0.7, 0.8, 0.9, 0.95)
ASSOC_TH_DB = (5.0, 0.0, -5.0)   # association check: 5 dB is the model; lower values are ASSUMED
# ASSUMED traffic: full buffer, users spread over the crowd cells in proportion to the density
# weight, every AP time-shares its airtime equally among its users (main metric).
