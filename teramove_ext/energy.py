"""Energy of one adaptation event, from the quantities stored by run.py.

Horizon: from the start of the move until H seconds later (the crowd dwell time, or longer
if a move lasts longer, so that every arm of an event is compared over the same horizon).
  during the move   awake APs draw P_STATIC + p * P_MAX / ETA_PA (p = power factor at each
                    time point), sleeping APs draw P_SLEEP
  after the move    the final network (full power, or the JPS powers and sleep) runs for H - T
  actuation         P_ACT for every second an AP motor runs
"""
from . import config as X
from .power import network_power

N_AP = 14


def event_energy(tr, final, H, eta_pa=X.ETA_PA, p_static=X.P_STATIC_W, p_sleep=X.P_SLEEP_W,
                 p_act=X.P_ACT_W):
    """tr: transition metrics of the arm; final: (n_awake, sum of power factors) after the
    move.  Returns a dict of energy terms in joules."""
    T = tr["T"]
    on = tr["on_time_s"]
    move_radio = on * p_static + tr["p_time_s"] * X.P_MAX_W / eta_pa + (N_AP * T - on) * p_sleep
    after = (H - T) * network_power(final[0], final[1], N_AP, eta_pa, p_static, p_sleep)
    act = p_act * tr["move_time_s"]
    return {"move_radio": move_radio, "after": after, "act": act,
            "total": move_radio + after + act}
