"""
VARIABLE LEGEND:
ws: Walls
rcv: Receivers
cnd: Candidates
zlv: Z-levels
dirs: Directions
tbw: THz Beamwidth
prl: Power Received (Linear)
fghz: Frequency in GHz
kf: Molecular absorption coeff
eirp_gr: EIRP + Gr
uc, ac: User and AP coords
ad: AP direction
ang, ang_d: Angle and angle difference
dl: Link distance
pls, pla, plw, plt_val: Path loss components
pdb: Power received dBm
ap_locs: AP locations
sdm: SINR dB matrix
bsl: Best SINR linear
sig, inf: Signal and interference
fn: Filename
ucs, acs: User cells and AP candidates
nl, ll, bm: Noise, Lambda, BigM
mdl: PuLP Model
ts: Total Signal (RAM optimization variable)
rc: Reachable cells
tcc: Target coverage count
at: Actual target
va: Valid APs for user
mi: Meaningful interferers
acnt: AP count
ccnt: Covered cells count
cov_pct: Coverage percentage
locs: Final locations
"""

import math
import pulp
import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from mpl_toolkits.mplot3d import Axes3D
import pickle
import os

def dist(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2 + (p1[2] - p2[2])**2)

def gen_walls():
    ws = []
    def aw(o, p, s, e, m, h=3.0):
        ws.append({'o': o, 'p': p, 's': s, 'e': e, 'm': m, 'h': h})

    # adding the walls
    aw('h', 0, 0, 32, 'solid')
    aw('h', 20, 0, 32, 'solid')
    aw('v', 0, 0, 20, 'solid')
    aw('v', 32, 0, 20, 'solid')
    aw('v', 3, 0, 4, 'glass')
    aw('v', 3, 4, 6, 'wood')

    aw('v', 3, 6, 10, 'glass')
    aw('v', 4, 12, 15, 'glass')
    aw('v', 4, 15, 17, 'wood')
    aw('v', 4, 17, 20, 'glass')
    aw('v', 29, 0, 4, 'glass')
    aw('v', 29, 4, 6, 'wood')
    aw('v', 29, 6, 10, 'glass')
    aw('v', 28, 12, 15, 'glass')
    
    aw('v', 28, 15, 17, 'wood')
    aw('v', 28, 17, 20, 'glass')
    aw('h', 5, 0, 3, 'solid')
    aw('h', 16, 0, 4, 'solid')
    aw('h', 5, 29, 32, 'solid')
    
    aw('h', 16, 28, 32, 'solid')
    aw('h', 10, 0, 6, 'solid')
    aw('h', 10, 6, 8, 'wood')
    aw('h', 10, 8, 12, 'solid')
    aw('h', 10, 12, 14, 'wood')
    aw('h', 10, 14, 18, 'solid')
    aw('h', 10, 18, 20, 'wood')
    aw('h', 10, 20, 24, 'solid')
    aw('h', 10, 24, 26, 'wood')
    
    aw('h', 10, 26, 32, 'solid')
    aw('h', 12, 0, 6, 'solid')
    aw('h', 12, 6, 8, 'wood')
    aw('h', 12, 8, 10, 'solid')
    aw('h', 12, 10, 12, 'wood')
    aw('h', 12, 12, 20, 'solid')
    aw('h', 12, 20, 22, 'wood')
    aw('h', 12, 22, 24, 'solid')
    
    aw('h', 12, 24, 26, 'wood')
    aw('h', 12, 26, 32, 'solid')
    aw('v', 16, 0, 10, 'solid')
    aw('v', 12, 2, 8, 'wood', 1.0)
    aw('h', 4, 10, 14, 'wood', 1.0)
    aw('h', 6, 10, 14, 'wood', 1.0)
    aw('v', 20, 2, 8, 'wood', 1.0)
    aw('h', 4, 18, 22, 'wood', 1.0)
    aw('h', 6, 18, 22, 'wood', 1.0)
    aw('v', 7, 2, 8, 'wood', 1.0)
    aw('h', 4, 5, 9, 'wood', 1.0)
    
    aw('h', 6, 5, 9, 'wood', 1.0)
    aw('v', 25, 2, 8, 'wood', 1.0)
    aw('h', 4, 23, 27, 'wood', 1.0)
    aw('h', 6, 23, 27, 'wood', 1.0)
    aw('h', 16, 8, 12, 'wood', 1.0)
    aw('v', 10, 14, 18, 'wood', 1.0)
    aw('h', 16, 14, 18, 'wood', 1.0)
    aw('v', 16, 14, 18, 'wood', 1.0)
    aw('h', 16, 20, 24, 'wood', 1.0)
    
    aw('v', 22, 14, 18, 'wood', 1.0)

    return ws





def wall_loss(p1, p2, ws):
    loss = 0.0
    mx, Mx = min(p1[0], p2[0]), max(p1[0], p2[0])
    my, My = min(p1[1], p2[1]), max(p1[1], p2[1])
    
    for w in ws:
        ml = 30.0 if w['m'] == 'solid' else 20.0 if w['m'] == 'wood' else 15.0
        if w['o'] == 'h': 
            yw = w['p']
            if my < yw < My:
                t = (yw - p1[1]) / (p2[1] - p1[1])
                xi = p1[0] + t * (p2[0] - p1[0])
                if w['s'] <= xi <= w['e']:
                    zi = p1[2] + t * (p2[2] - p1[2])
                    if zi <= w['h']: loss += ml
        elif w['o'] == 'v': 
            xw = w['p']
            if mx < xw < Mx:
                t = (xw - p1[0]) / (p2[0] - p1[0])
                yi = p1[1] + t * (p2[1] - p1[1])
                if w['s'] <= yi <= w['e']:
                    zi = p1[2] + t * (p2[2] - p1[2])
                    if zi <= w['h']: loss += ml
    return loss




def gen_phys():
    print("-> Calculating 3D Volumetric Geometry and THz Beam Physics...")
    ws = gen_walls()
    rcv = {}   
    cnd = {}  
    
    zlv = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0]
    dirs = [0, 45, 90, 135, 180, 225, 270, 315] 
    tbw = float(os.environ.get("BEAMWIDTH", 120.0)) 
    
    for row in range(20):
        for col in range(32):
            cid = (row * 32) + col + 1
            x, y = 0.5 + col, 0.5 + row
            rcv[cid] = {'coords': (x, y, 1.0), 'grid': (col, row)}

    cid = 1
    for row in range(20):
        for col in range(32):
            x, y = 0.5 + col, 0.5 + row
            for z in zlv:
                for d in dirs:
                    cnd[cid] = {'coords': (x, y, z), 'grid': (col, row), 'direction': d}
                    cid += 1

    prl = {j: {} for j in rcv}
    fghz = 300.0
    kf = 0.05
    eirp_gr = float(os.environ.get("EIRP_GR", 50.0))
    
    print(f"   [Evaluating {len(rcv) * len(cnd):,} potential directional links...]")
    
    for j in rcv:
        uc = rcv[j]['coords']
        for a in cnd:
            ac = cnd[a]['coords']
            ad = cnd[a]['direction']
            
            dx = uc[0] - ac[0]
            dy = uc[1] - ac[1]
            
            ang = (450 - math.degrees(math.atan2(dy, dx))) % 360
            ang_d = abs((ang - ad + 180) % 360 - 180)
            
            if ang_d > (tbw / 2.0):
                prl[j][a] = 1e-15  
                continue
            
            dl = dist(uc, ac)
            pls = 20.0 * math.log10(dl) + 20.0 * math.log10(fghz) + 32.45
            pla = 4.343 * kf * dl
            plw = wall_loss(uc, ac, ws)
            
            plt_val = pls + pla + plw
            pdb = eirp_gr - plt_val
            prl[j][a] = math.pow(10, (pdb - 30.0) / 10.0)
            
    return prl, rcv, cnd, ws





def plot_2d(ap_locs, cnd, ws):
    print("-> Generating 2D layout visualization...")
    fig, ax = plt.subplots(figsize=(16, 10))
    

    for w in ws:
        color, lw = ('black', 3.0) if w['m'] == 'solid' else ('saddlebrown', 3.0) if w['m'] == 'wood' else ('dodgerblue', 2.0)
        alpha = 0.4 if w['h'] <= 1.0 else 1.0 
        if w['o'] == 'h': ax.plot([w['s'], w['e']], [w['p'], w['p']], color=color, linewidth=lw, alpha=alpha)
        else: ax.plot([w['p'], w['p']], [w['s'], w['e']], color=color, linewidth=lw, alpha=alpha)


    for loc in ap_locs:
        x, y, z = cnd[loc]['coords']
        d = cnd[loc]['direction']
        ax.scatter(x, y, color='red', s=100, zorder=5)
        ax.text(x + 0.3, y + 0.3, f'({x:.0f}, {y:.0f}, {z:.1f}, {d}°)', fontsize=9, weight='bold', bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1), zorder=6)


    ax.set_xlim(-1, 33); ax.set_ylim(-1, 21); ax.set_aspect('equal')
    ax.set_xticks(np.arange(0, 33, 1))
    ax.set_yticks(np.arange(0, 21, 1))
    ax.grid(color='gray', linestyle=':', linewidth=0.5, alpha=0.7)


    from matplotlib.lines import Line2D
    le = [
        Line2D([0], [0], color='black', lw=3, label='Solid Wall (30 dB)'),
        Line2D([0], [0], color='saddlebrown', lw=3, label='Wooden Door/Obstacle (20 dB)'),
        Line2D([0], [0], color='dodgerblue', lw=2, label='Glass Window (15 dB)'),
        Line2D([0], [0], marker='o', color='w', label='Placed AP (X, Y, Z, Dir)', markerfacecolor='red', markersize=10)
    ]

    ax.legend(handles=le, loc='upper right', bbox_to_anchor=(1.25, 1))
    ax.set_title("Optimal 2D Directional THz AP Placement", fontsize=14, pad=20)
    ax.set_xlabel("X Coordinate (meters)")
    ax.set_ylabel("Y Coordinate (meters)")
    plt.tight_layout()
    plt.savefig("thz_placement_2D.png", dpi=300, bbox_inches='tight')





def plot_3d(ap_locs, cnd):
    print("-> Generating 3D volumetric visualization...")
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')
    ax.plot([0, 32], [0, 0], [0, 0], color='gray', linestyle='-')
    ax.plot([0, 0], [0, 20], [0, 0], color='gray', linestyle='-')


    xc, yc, zc = [], [], []
    for loc in ap_locs:
        xc.append(cnd[loc]['coords'][0])
        yc.append(cnd[loc]['coords'][1])
        zc.append(cnd[loc]['coords'][2])


    ax.scatter(xc, yc, zc, color='red', s=150, edgecolors='black')
    for x, y, z in zip(xc, yc, zc):
        ax.plot([x, x], [y, y], [0, z], color='red', linestyle=':', linewidth=1)
        ax.text(x, y, z + 0.1, f'{z}m', color='black', fontsize=10, weight='bold')


    ax.set_xlim(0, 32); ax.set_ylim(0, 20); ax.set_zlim(0, 3.5)
    ax.set_title("Optimal 3D Directional THz AP Placement", fontsize=14, pad=20)
    ax.set_xlabel("X Coordinate (m)")
    ax.set_ylabel("Y Coordinate (m)")
    ax.set_zlabel("Z Height (m)")

    plt.tight_layout()
    plt.savefig("thz_placement_3D.png", dpi=300, bbox_inches='tight')






def gen_hm(prl, ap_locs, rcv, cnd, ws):
    print("-> Generating SINR heatmap with wall overlay...")
    nl = 3.981e-10
    sdm = np.full((32, 20), -20.0) 
    
    for j in rcv:
        gx, gy = rcv[j]['grid']
        bsl = 0.0
        for a in ap_locs:
            sig = prl[j][a]
            inf = sum(prl[j][b] for b in ap_locs if b != a)
            if (sig / (nl + inf)) > bsl:
                bsl = sig / (nl + inf)
                
        if bsl > 0:
            sdm[gx][gy] = 10.0 * math.log10(bsl)

    fig, ax = plt.subplots(figsize=(16, 10))
    cax = ax.imshow(sdm.T, cmap='viridis', vmin=-5.0, vmax=30.0, origin='lower', extent=[0, 32, 0, 20])
    fig.colorbar(cax, ax=ax, shrink=0.8, label='Final Received SINR (dB)')
    
    for w in ws:
        color, lw = ('white', 3.0) if w['m'] == 'solid' else ('orange', 3.0) if w['m'] == 'wood' else ('cyan', 2.0)
        alpha = 0.4 if w['h'] <= 1.0 else 1.0 
        if w['o'] == 'h': ax.plot([w['s'], w['e']], [w['p'], w['p']], color=color, linewidth=lw, alpha=alpha)
        else: ax.plot([w['p'], w['p']], [w['s'], w['e']], color=color, linewidth=lw, alpha=alpha)


    ax.set_xticks(np.arange(0, 33, 1))
    ax.set_yticks(np.arange(0, 21, 1))
    ax.grid(color='white', linestyle=':', linewidth=0.5, alpha=0.3)


    xc = [cnd[loc]['coords'][0] for loc in ap_locs]
    yc = [cnd[loc]['coords'][1] for loc in ap_locs]
    ax.scatter(xc, yc, color='fuchsia', s=150, zorder=5, edgecolors='white', marker='^', label='Deployed AP')
    ax.legend(loc='upper right', bbox_to_anchor=(1.2, 1))


    ax.set_title("Engineering Building: Spatial SINR Distribution (Directional)", fontsize=14)
    plt.tight_layout()
    plt.savefig("thz_sinr_heatmap.png", dpi=300)





def step1_save():
    fn = "thz_physics_data.pkl"
    
    if os.path.exists(fn):
        print(f"-> Found existing data file '{fn}'. Skipping physics calculation.")
        return
        
    print("-> No saved data found. Starting physics calculation...")
    prl, rcv, cnd, ws = gen_phys()
    
    print("-> Saving calculated data to disk...")
    with open(fn, 'wb') as f:
        pickle.dump((prl, rcv, cnd, ws), f)
    print("-> Data saved successfully!")





def step2_run():
    fn = "thz_physics_data.pkl"
    
    if not os.path.exists(fn):
        print("Error: Physics data not found. Run Step 1 first.")
        return
        
    print("-> Loading physics data from disk...")
    st = time.time()
    with open(fn, 'rb') as f:
        prl, rcv, cnd, ws = pickle.load(f)

    ucs = list(rcv.keys())      
    acs = list(cnd.keys())  
    
    nl = 3.981e-10        
    ll = 3.16        
    bm = 1.0 
    
    print("-> Initializing PuLP MILP Model (RAM Optimized)...")
    mdl = pulp.LpProblem("THz_Eng_Building_3D", pulp.LpMinimize)
    
    W = pulp.LpVariable.dicts("W", acs, cat=pulp.LpBinary)
    
    ts = pulp.LpVariable.dicts("Total_Sig", ucs, lowBound=0, cat=pulp.LpContinuous)
    
    print("-> Pruning variables (Applying Sector Limits)...")
    Y = {}
    for j in ucs:
        for a in acs:
            if prl[j][a] >= (ll * nl):
                Y[(j, a)] = pulp.LpVariable(f"Y_{j}_{a}", cat=pulp.LpBinary)
                
    print(f"   [Reduced solver matrix Y variables down to {len(Y):,}]")
    
    mdl += pulp.lpSum([W[a] for a in acs]), "Minimize_Total_APs"
    mdl += pulp.lpSum([W[a] for a in acs]) <= 64, "Loose_Budget_Safety"
    
    eta = 1.0 
    
    rc = [j for j in ucs if any((j, a) in Y for a in acs)]
    
    tcc = int(eta * len(ucs))
    
    at = min(tcc, len(rc))
    
    print(f"   [Found {len(rc)} / {len(ucs)} target cells physically reachable]")
    print(f"   [Coverage Constraint: Demanding {at} cells to achieve {eta*100}% coverage]")
    
    mdl += pulp.lpSum(Y.values()) >= at, "Coverage_Constraint"
    
    print("-> Building highly sparse memory-safe constraints...")
    
    for j in ucs:
        va = [a for a in acs if (j, a) in Y]
        
        if va:
            mdl += pulp.lpSum([Y[(j, a)] for a in va]) <= 1, f"Single_Assoc_{j}"
        
        mi = [b for b in acs if prl[j][b] > 1e-12]
        
        if mi:
            mdl += ts[j] == pulp.lpSum([prl[j][b] * W[b] for b in mi]), f"Def_Total_Sig_{j}"
        else:
            mdl += ts[j] == 0, f"Def_Total_Sig_{j}"
        
        for a in va:
            mdl += Y[(j, a)] <= W[a], f"Placement_Logic_{j}_{a}"
            
            if prl[j][a] > 1e-12:
                inf = ts[j] - (prl[j][a] * W[a])
            else:
                inf = ts[j]
                
            mdl += (bm * (1 - Y[(j, a)]) + prl[j][a]) >= ll * (nl + inf), f"SINR_{j}_{a}"

    print("-> Handing off to HiGHS Solver...")
    mdl.solve(pulp.getSolver('HiGHS', msg=True, gapRel=0.01, timeLimit=900000))

    print("\n"+"="*50)
    print(f"Optimization Status: {pulp.LpStatus[mdl.status]}")




    if mdl.status in [pulp.LpStatusOptimal, pulp.LpStatusNotSolved]: 
        acnt = sum(1 for a in acs if W[a].varValue is not None and W[a].varValue > 0.5)
        print(f"Total APs Deployed: {int(acnt)}")

        ccnt = 0
        for j in ucs:
            for a in acs:
                if (j, a) in Y and Y[(j, a)].varValue is not None and Y[(j, a)].varValue > 0.5:
                    ccnt += 1
                    break

        cov_pct = (ccnt / 640.0) * 100.0
        print(f"Total Area Covered: {cov_pct:.2f}% ({ccnt}/640 sub-regions)")

        locs = [a for a in acs if W[a].varValue is not None and W[a].varValue > 0.5]
        
        for loc in locs:
            x, y, z = cnd[loc]['coords']
            d = cnd[loc]['direction']
            print(f" -> AP Deployed (X: {x:4.1f}m, Y: {y:4.1f}m, Z: {z:4.1f}m, Dir: {d:3} deg)")
        
        plot_2d(locs, cnd, ws)
        plot_3d(locs, cnd)
        gen_hm(prl, locs, rcv, cnd, ws)
            
    else:
        print("Solver could not find an optimal solution. Verify constraints.")
        
    print(f"\nTotal solver execution time: {round(time.time() - st, 2)} seconds")
    print("="*50)



if __name__ == "__main__":
    step1_save()
    step2_run()
    
    fn = "thz_physics_data.pkl"
    if os.path.exists(fn):
        os.remove(fn)
        print(f"-> Cleanup: Deleted '{fn}' to ensure fresh data for the next run.")