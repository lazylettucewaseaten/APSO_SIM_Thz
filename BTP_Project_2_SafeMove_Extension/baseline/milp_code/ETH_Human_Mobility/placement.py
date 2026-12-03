"""
variables used:
gs: Grid Size
pm: Probability Matrix
dp: Dataset Path
fs: Files list
rx, ry: Raw X and Y coordinates
mnx, mxx, mny, mxy: Min and Max X/Y coordinates
nx, ny: Normalized X and Y coordinates
gx, gy: Grid X and Y indices
mf: Max Footfalls
pts: Parts (line split)
cl: Cells (Bresenham)
er: Error (Bresenham)
rs: Receivers dict
cs: Candidates dict
zl: Z-levels
dirs: Directions
tbw: THz Beamwidth
cid: Cell ID
c_id: Candidate ID
pr: Power Received (Linear)
f_g: Frequency GHz
kf: Molecular absorption coefficient
eirp: EIRP + Gr
hp: Human Penalty
op: Obstacle Penalty
uc: User coordinates
ug: User grid
ac: AP coordinates
ag: AP grid
ad: AP direction
ang: Angle (degrees)
ang_d: Angle difference
dl: 3D Link distance
pls: Path loss (spread)
pla: Path loss (absorption)
cc: Crossed cells
dg: Distance grid
ebl: Expected blockage loss
dfu: Distance from user
zc: Z at cell
prob_v: Probability value
plt_val: Total path loss
pdb: Power received dBm
ct: Coverage Threshold / Target Probability Threshold
ucs: User cells
acs: AP candidates
nl: Noise Linear
ll: Lambda Linear
bm: BigM
mdl: MILP model
Y: Y variables
W: W variables
C: C variables
tc: Target cells
va: Valid APs for j
mi: Meaningful interferers
ts_j: Total signal j
inf: Interference
locs: Final locations
acnt: AP count
tcov: Targets covered
tocov: Total covered
bcov: Bonus covered
eb: Extent bounds
tm: Tick marks
cm: Colormap
pmt: Plot matrix
txc, tyc: Target X/Y coords
le: Legend elements
xc, yc, zc: X, Y, Z coords for plotting
sdm: SINR dB matrix
sl: SINR list
bsl: Best SINR linear
sig: Signal
csl: Current SINR linear
sdb: SINR dB
ps: Plot SINR
ss: Sorted SINR
cct: Cumulative counts
st: Start time
tpt: Target probability threshold
"""

import numpy as np
import os
import math
import pulp
import sys
import time
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d import Axes3D

def generate_eth_matrix():
    print("-> [1/6] Initializing 32m x 32m ETH Plaza Floor Plan...")
    gs = 16
    pm = np.zeros((gs, gs))
    
    dp = "biwi_eth.txt"
    fs = [dp]
    
    if not os.path.exists(dp):
        print(f"   [Warning] '{dp}' not found. Generating a mock probability matrix for testing...")
        for i in range(5, 11):
            for j in range(5, 11):
                pm[i][j] = np.random.uniform(0.1, 1.0)
        pm[8][8] = 1.0
        return pm

    print(f"-> Parsing trajectories from pure ETH dataset...")
    rx, ry = [], []
    
    for file in fs:
        with open(file, 'r') as f:
            for line in f:
                pts = line.strip().split()
                if len(pts) >= 4:
                    ry.append(float(pts[2]))
                    rx.append(float(pts[3]))
                    
    mnx, mxx = min(rx), max(rx)
    mny, mxy = min(ry), max(ry)
    
    for file in fs:
        with open(file, 'r') as f:
            for line in f:
                pts = line.strip().split()
                if len(pts) >= 4:
                    nx = (float(pts[3]) - mnx) / (mxx - mnx)
                    ny = (float(pts[2]) - mny) / (mxy - mny)
                    
                    gx = int(min(nx * gs, gs - 1))
                    gy = int(min(ny * gs, gs - 1))
                    pm[gx][gy] += 1
                    
    mf = np.max(pm)
    if mf > 0:
        pm = pm / mf
        
    np.savetxt("eth_probability_table.csv", pm, delimiter=",", fmt="%.3f")
    print("-> Probability Table saved as 'eth_probability_table.csv'.")
    
    return pm

def get_cells_in_line(x0, y0, x1, y1):
    cl = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    x, y = x0, y0
    sx = -1 if x0 > x1 else 1
    sy = -1 if y0 > y1 else 1
    
    if dx > dy:
        er = dx / 2.0
        while x != x1:
            cl.append((x, y))
            er -= dy
            if er < 0:
                y += sy
                er += dx
            x += sx
    else:
        er = dy / 2.0
        while y != y1:
            cl.append((x, y))
            er -= dx
            if er < 0:
                x += sx
                er += dy
            y += sy
    cl.append((x, y))
    return cl

def generate_physics_data(pm):
    print("-> [2/6] Executing 3D Ray-Tracing & Beam Physics...")
    gs = 16
    rs = {}
    cs = {}
    
    zl = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0]
    dirs = [0, 45, 90, 135, 180, 225, 270, 315] 
    tbw = 120.0 
    
    for row in range(gs):
        for col in range(gs):
            if pm[col][row] > 0.0:
                cid = (row * gs) + col + 1
                rs[cid] = {'coords': (1.0 + (col * 2.0), 1.0 + (row * 2.0), 1.0), 'grid': (col, row)}

    c_id = 1
    for row in range(gs):
        for col in range(gs):
            if pm[col][row] == 0.0:
                continue
                
            x, y = 1.0 + (col * 2.0), 1.0 + (row * 2.0)
            for z in zl:
                for d in dirs:
                    cs[c_id] = {'coords': (x, y, z), 'grid': (col, row), 'direction': d}
                    c_id += 1

    pr = {j: {} for j in rs}

    f_g = 300.0
    kf = 0.05
    eirp = 60.0
    hp = 20.0 
    op = 40.0 
    
    for j in rs:
        uc = rs[j]['coords']
        ug = rs[j]['grid']
        
        for a in cs:
            ac = cs[a]['coords']
            ag = cs[a]['grid']
            ad = cs[a]['direction']
            
            dx = uc[0] - ac[0]
            dy = uc[1] - ac[1]
            ang = (450 - math.degrees(math.atan2(dy, dx))) % 360
            ang_d = abs((ang - ad + 180) % 360 - 180)
            
            if ang_d > (tbw / 2.0):
                pr[j][a] = 1e-15 
                continue
            
            dl = math.sqrt((uc[0]-ac[0])**2 + (uc[1]-ac[1])**2 + (uc[2]-ac[2])**2)
            pls = 20.0 * math.log10(dl) + 20.0 * math.log10(f_g) + 32.45
            pla = 4.343 * kf * dl
            
            cc = get_cells_in_line(ug[0], ug[1], ag[0], ag[1])
            dg = math.hypot(ag[0] - ug[0], ag[1] - ug[1])
            
            ebl = 0.0
            
            for (gx, gy) in cc:
                if dg > 0:
                    dfu = math.hypot(gx - ug[0], gy - ug[1])
                    t = dfu / dg
                else:
                    t = 0.0
                    
                zc = uc[2] + t * (ac[2] - uc[2])
                
                if zc <= 1.6:
                    prob_v = pm[gx][gy]
                    if prob_v == 0.0:
                        ebl += op
                    else:
                        ebl += (prob_v * hp)
            
            plt_val = pls + pla + ebl
            pdb = eirp - plt_val
            pr[j][a] = math.pow(10, (pdb - 30.0) / 10.0)
            
    return pr, rs, cs

def solve_milp(pr, rs, cs, pm, ct=0.1):
    print(f"-> [3/6] Initializing PuLP MILP Model (Traffic Threshold >= {ct})...")
    
    ucs = list(rs.keys())
    acs = list(cs.keys())
    
    nl = 3.981e-10       
    ll = 3.16      
    bm = 1.0             
    
    mdl = pulp.LpProblem("THz_3D_Directional_Aware", pulp.LpMinimize)
    
    W = pulp.LpVariable.dicts("W", acs, cat=pulp.LpBinary)
    C = pulp.LpVariable.dicts("C", ucs, cat=pulp.LpBinary)
    
    print("   Pruning impossible variables to prevent solver memory overflow...")
    Y = {}
    for j in ucs:
        for a in acs:
            if pr[j][a] >= (ll * nl):
                Y[(j, a)] = pulp.LpVariable(f"Y_{j}_{a}", cat=pulp.LpBinary)
    
    print(f"   [Reduced solver matrix Y variables from {len(ucs)*len(acs):,} down to {len(Y):,}]")
    
    mdl += pulp.lpSum([W[a] for a in acs]), "Minimize_Total_APs"
    mdl += pulp.lpSum([W[a] for a in acs]) <= 64, "Loose_Budget_Safety"
    
    tc = []
    for j in ucs:
        gx, gy = rs[j]['grid']
        if pm[gx][gy] >= ct:
            if any((j, a) in Y for a in acs):
                tc.append(j)
            else:
                print(f"   [!] Skipping Target Cell {j} - Physically unreachable (Dead Zone)")
            
    print(f"   Found {len(tc)} viable high-priority target cells out of 256.")
    
    print("   Building sparse constraints...")
    for j in ucs:
        va = [a for a in acs if (j, a) in Y]
        
        if va:
            mdl += pulp.lpSum([Y[(j, a)] for a in va]) == C[j], f"Coverage_Logic_{j}"
        else:
            mdl += C[j] == 0, f"Coverage_Logic_Fail_{j}"
        
        if j in tc:
            mdl += C[j] == 1, f"Must_Cover_Target_{j}"
            
        mi = [b for b in acs if pr[j][b] > 1e-12]
        
        if mi:
            ts_j = pulp.lpSum([pr[j][b] * W[b] for b in mi])
        else:
            ts_j = 0.0
        
        for a in va:
            mdl += Y[(j, a)] <= W[a], f"Placement_Logic_{j}_{a}"
            
            if pr[j][a] > 1e-12:
                inf = ts_j - (pr[j][a] * W[a])
            else:
                inf = ts_j
                
            mdl += (bm * (1 - Y[(j, a)]) + pr[j][a]) >= ll * (nl + inf), f"SINR_{j}_{a}"
                
    print(f"-> [4/6] Handing off to HiGHS Solver...")
    mdl.solve(pulp.getSolver('HiGHS', msg=True, gapRel=0.01, timeLimit=9000))
    
    print("\n" + "="*50)
    print(f"Optimization Status: {pulp.LpStatus[mdl.status]}")
    
    locs = []
    if mdl.status in [pulp.LpStatusOptimal, pulp.LpStatusNotSolved]: 
        acnt = sum(1 for a in acs if W[a].varValue is not None and W[a].varValue > 0.5)
        
        tcov = sum(1 for j in tc if C[j].varValue is not None and C[j].varValue > 0.5)
        tocov = sum(1 for j in ucs if C[j].varValue is not None and C[j].varValue > 0.5)
        bcov = tocov - tcov
        
        print(f"Total APs Deployed: {int(acnt)}")
        print(f"High-Priority Targets Covered: {int(tcov)} / {len(tc)}")
        print(f"Bonus 'Don't Care' Cells Covered: {int(bcov)}")
        
        locs = [a for a in acs if W[a].varValue is not None and W[a].varValue > 0.5]
        for loc in locs:
            x, y, z = cs[loc]['coords']
            d = cs[loc]['direction']
            print(f" -> AP Deployed (X: {x:4.1f}m, Y: {y:4.1f}m, Height: {z:4.1f}m, Dir: {d:3} deg)")
    else:
        print("Solver could not find an optimal solution. Check constraints.")
        
    print("="*50)
    return locs, tc

def plot_heatmaps_2d(pm, locs, rs, cs, tc, ct):
    
    print("-> [5/6] Generating 2D Layout & 3D Scatter Visualizations...")
    eb = [0, 32, 0, 32]
    tm = np.arange(0, 33, 4)
    
    cm = plt.cm.YlOrRd
    cm.set_under('black')
    
    pmt = np.copy(pm)
    pmt[pmt == 0] = -0.1 
    
    if locs:
        f2, a2 = plt.subplots(figsize=(8, 8))
        cx2 = a2.imshow(pmt.T, cmap=cm, vmin=0.0, vmax=1.0, origin='lower', extent=eb)
        a2.set_xticks(tm)
        a2.set_yticks(tm)
        a2.grid(color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        
        txc = [rs[loc]['coords'][0] for loc in tc]
        tyc = [rs[loc]['coords'][1] for loc in tc]
        a2.scatter(txc, tyc, color='none', s=50, zorder=4, edgecolors='blue', linewidths=0.5, marker='s', alpha=0.5)
        
        for loc in locs:
            x, y, z = cs[loc]['coords']
            d = cs[loc]['direction']
            a2.scatter(x, y, color='#00FFFF', s=150, zorder=5, edgecolors='black', marker='^')
            a2.text(x + 0.6, y + 0.6, f'({x:.0f}, {y:.0f}, {z:.1f}, {d}°)', 
                    color='black', fontsize=8, weight='bold', 
                    bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1), zorder=6)
        
        le = [Patch(facecolor='black', edgecolor='black', label='Physical Obstacle / Empty'),
                           plt.Line2D([0], [0], marker='s', color='w', label='Target Zone', markeredgecolor='blue', markersize=10),
                           plt.Line2D([0], [0], marker='^', color='w', label='Placed AP (X, Y, Z, Dir)', markerfacecolor='#00FFFF', markersize=12, markeredgecolor='black')]
        a2.legend(handles=le, loc='upper right', bbox_to_anchor=(1.45, 1))
        
        a2.set_title(f"3D Directional AP Placement (Threshold: {ct})", fontsize=14)
        plt.tight_layout()
        plt.savefig(f"eth_3D_ap_placement_2D_View_{ct}.png", dpi=300)
        print(f"-> Saved 'eth_3D_ap_placement_2D_View_{ct}.png'")

def plot_environment_3d(locs, cs, ct):
    f = plt.figure(figsize=(10, 8))
    a = f.add_subplot(111, projection='3d')
    
    for i in range(0, 33, 4):
        a.plot([i, i], [0, 32], [0, 0], color='lightgray', linestyle='--', linewidth=0.5)
        a.plot([0, 32], [i, i], [0, 0], color='lightgray', linestyle='--', linewidth=0.5)

    xc = [cs[loc]['coords'][0] for loc in locs]
    yc = [cs[loc]['coords'][1] for loc in locs]
    zc = [cs[loc]['coords'][2] for loc in locs]
    
    sct = a.scatter(xc, yc, zc, color='#00FFFF', s=100, edgecolors='black', label='Deployed AP', depthshade=False)
    
    for x, y, z in zip(xc, yc, zc):
        a.plot([x, x], [y, y], [0, z], color='#00FFFF', linestyle=':', linewidth=1)
        a.text(x, y, z + 0.1, f'{z}m', color='black', fontsize=9, weight='bold')

    a.set_xlim(0, 32)
    a.set_ylim(0, 32)
    a.set_zlim(0, 3.5)
    
    a.set_xlabel("X Coordinate (m)")
    a.set_ylabel("Y Coordinate (m)")
    a.set_zlabel("Z Height (m)")
    a.set_title(f"Optimal 3D Directional THz AP Placement (Threshold: {ct})", fontsize=14, pad=20)
    
    plt.tight_layout()
    plt.savefig(f"eth_3D_volumetric_view_{ct}.png", dpi=300, bbox_inches='tight')
    print(f"-> Saved 'eth_3D_volumetric_view_{ct}.png'")

def generate_sinr_heatmap(pr, locs, rs, pm, ct):
    print("-> [6/6] Calculating final SINR for all cells...")
    gs = 16
    nl = 3.981e-10  
    sdm = np.full((gs, gs), -20.0)
    sl = []  
    
    sdm = np.full((gs, gs), -20.0)
    
    for j in rs:
        gx, gy = rs[j]['grid']
        bsl = 0.0
        
        for a in locs:
            sig = pr[j][a]
            inf = sum(pr[j][b] for b in locs if b != a)
            csl = sig / (nl + inf)
            
            if csl > bsl:
                bsl = csl
                
        if bsl > 0:
            sdb = 10.0 * math.log10(bsl)
        else:
            sdb = -20.0 
            
        sdm[gx][gy] = sdb
        if bsl > 0:
            sdb = 10.0 * math.log10(bsl)
        else:
            sdb = -20.0 
            
        sdm[gx][gy] = sdb
        sl.append(sdb)  
    
    eb = [0, 32, 0, 32]
    tm = np.arange(0, 33, 4)
    cm = plt.cm.viridis 
    cm.set_under('black')
    
    ps = np.copy(sdm)
    for x in range(gs):
        for y in range(gs):
            if pm[x][y] == 0.0:
                ps[x][y] = -999.0 
                
    f3, a3 = plt.subplots(figsize=(8, 8))
    cx3 = a3.imshow(ps.T, cmap=cm, vmin=-5.0, vmax=30.0, origin='lower', extent=eb)
    a3.set_xticks(tm)
    a3.set_yticks(tm)
    a3.grid(color='white', linestyle='--', linewidth=0.5, alpha=0.3)
    
    f3.colorbar(cx3, ax=a3, shrink=0.8, label='Final Received SINR (dB)')
    
    a3.set_title(f"Spatial SINR Distribution (Directional | Threshold: {ct})", fontsize=14)
    plt.tight_layout()
    plt.savefig(f"eth_3D_sinr_heatmap_{ct}.png", dpi=300)
    print(f"-> Saved 'eth_3D_sinr_heatmap_{ct}.png'")
    
    print("-> [7/7] Generating SINR CDF Plot...")
    
    f4, a4 = plt.subplots(figsize=(8, 6))
    
    ss = np.sort(sl)
    cct = np.arange(1, len(ss) + 1)
    
    a4.plot(ss, cct, color='dodgerblue', linewidth=2)
    
    a4.set_xlabel("Received SINR (dB)", fontsize=12)
    a4.set_ylabel("Cumulative Number of Cells", fontsize=12)
    a4.set_title(f"CDF of Received SINR (Threshold: {ct})", fontsize=14)
    
    a4.grid(True, linestyle=':', alpha=0.7)
    
    plt.tight_layout()
    plt.savefig(f"eth_3D_sinr_cdf_{ct}.png", dpi=300)
    print(f"-> Saved 'eth_3D_sinr_cdf_{ct}.png'")
    np.savetxt(f"raw_sinr_data_{ct}.csv", ss, delimiter=",", header="SINR_dB", comments="")
    print(f"-> Saved raw SINR data to 'raw_sinr_data_{ct}.csv'")

if __name__ == "__main__":
    st = time.time()
    
    tpt = float(sys.argv[1]) if len(sys.argv) > 1 else 0.1
    
    pm = generate_eth_matrix()
    if pm is not None:
        pr, rs, cs = generate_physics_data(pm)
        
        locs, tc = solve_milp(pr, rs, cs, pm, ct=tpt)
        
        if locs:
            plot_heatmaps_2d(pm, locs, rs, cs, tc, tpt)
            plot_environment_3d(locs, cs, tpt)
            generate_sinr_heatmap(pr, locs, rs, pm, tpt)
            
    print(f"\nTotal script execution time: {round(time.time() - st, 2)} seconds")
