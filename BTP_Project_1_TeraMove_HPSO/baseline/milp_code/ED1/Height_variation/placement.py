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
nl: Noise Linear
apl1, apl2, apl3: AP locations sets 1, 2, 3
ss1, ss2, ss3: Sorted SINR sets
cc1, cc2, cc3: Cumulative counts sets
tds1, tds2, tds3: Target deployments sets
map1, map2, map3: My AP placements sets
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

    # adding teh walls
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
    
    zlv = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 6.0]
    dirs = [0, 45, 90, 135, 180, 225, 270, 315] 
    tbw = 120.0 
    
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
    eirp_gr = 50.0 
    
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

    ax.set_xlim(0, 32); ax.set_ylim(0, 20); ax.set_zlim(0, 7.0)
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


def gen_cdf_3(prl, apl1, apl2, apl3, rcv):
    print("-> Generating 3-Way Comparative SINR Cumulative Count graph...")
    nl = 3.981e-10
    
    def get_act_sinr(ap_locs):
        sdb_l = []
        for j in rcv:
            bsl = 0.0
            for a in ap_locs:
                sig = prl[j][a]
                inf = sum(prl[j][b] for b in ap_locs if b != a and prl[j][b] > 1e-12)
                slin = sig / (nl + inf)
                if slin > bsl:
                    bsl = slin

            if bsl > 0:
                sdb = 10.0 * math.log10(bsl)
                if sdb > -20.0:
                    sdb_l.append(sdb)
        return np.sort(sdb_l)

    ss1 = get_act_sinr(apl1)
    ss2 = get_act_sinr(apl2)
    ss3 = get_act_sinr(apl3)

    cc1 = np.arange(1, len(ss1) + 1)
    cc2 = np.arange(1, len(ss2) + 1)
    cc3 = np.arange(1, len(ss3) + 1)

    fig, ax = plt.subplots(figsize=(12, 7))
    
    ax.plot(ss1, cc1, linewidth=3, color='teal', label=f'Set 1 (Mixed Heights, Active: {len(ss1)})')
    ax.plot(ss2, cc2, linewidth=3, color='darkorange', label=f'Set 2 (All Z=3.0m, Active: {len(ss2)})')
    ax.plot(ss3, cc3, linewidth=3, color='purple', label=f'Set 3 (All Z=6.0m, Active: {len(ss3)})')
    
    ax.axvline(x=5.0, color='red', linestyle='--', linewidth=2, label='Coverage Threshold (5 dB)')
    
    ax.set_title("3-Way Comparative Cumulative Grid Count vs. Received SINR", fontsize=14, pad=15)
    ax.set_xlabel("SINR (dB)", fontsize=12)
    ax.set_ylabel("Cumulative Count of Grids", fontsize=12)
    
    mg = max(len(ss1), len(ss2), len(ss3))
    ax.set_ylim(0, mg + (mg * 0.05))
    
    ax.grid(True, linestyle=':', alpha=0.7, color='gray')
    ax.legend(loc="lower right")
    
    plt.tight_layout()
    plt.savefig("thz_sinr_cdf_comparison_3_sets.png", dpi=300)
    print("-> Saved Comparative CDF plot as 'thz_sinr_cdf_comparison_3_sets.png'")


def eval_custom_3(apl1, apl2, apl3):
    fn = "thz_physics_data.pkl"
    if not os.path.exists(fn):
        print("Error: Physics data not found. Run step1_save() first.")
        return
        
    print(f"-> Evaluating Layout 1 ({len(apl1)} APs) vs Layout 2 ({len(apl2)} APs) vs Layout 3 ({len(apl3)} APs)...")
    with open(fn, 'rb') as f:
        prl, rcv, cnd, ws = pickle.load(f)

    gen_cdf_3(prl, apl1, apl2, apl3, rcv)


if __name__ == "__main__":
    fn = "thz_physics_data.pkl"
    
    if not os.path.exists(fn):
        step1_save()
    
    print("-> Loading physics data to translate coordinates...")
    with open(fn, 'rb') as f:
        prl, rcv, cnd, ws = pickle.load(f)

    tds1 = [
        (3.5, 0.5, 2.2, 45), (16.5, 0.5, 2.4, 45), (0.5, 4.5, 2.8, 135), 
        (29.5, 4.5, 3.0, 135), (0.5, 9.5, 2.8, 135), (29.5, 9.5, 2.6, 135), 
        (0.5, 10.5, 3.0, 45), (16.5, 11.5, 2.4, 135), (14.5, 12.5, 3.0, 45), 
        (28.5, 12.5, 2.8, 45), (0.5, 15.5, 2.2, 135), (28.5, 16.5, 2.2, 45), 
        (17.5, 18.5, 2.6, 270), (0.5, 19.5, 2.4, 135)
    ]

    tds2 = [(x, y, 3.0, d) for x, y, z, d in tds1]
    tds3 = [(x, y, 6.0, d) for x, y, z, d in tds1]

    def trans_c_ids(tds, nm):
        ap_ids = []
        for trg in tds:
            tx, ty, tz, tdir = trg
            fnd = False
            for cid, dat in cnd.items():
                cx, cy, cz = dat['coords']
                cdir = dat['direction']
                if abs(cx - tx) < 0.1 and abs(cy - ty) < 0.1 and abs(cz - tz) < 0.1 and cdir == tdir:
                    ap_ids.append(cid)
                    fnd = True
                    break
            if not fnd:
                print(f"Warning in {nm}: Could not find candidate matching (X:{tx}, Y:{ty}, Z:{tz}, Dir:{tdir})")
        return ap_ids

    map1 = trans_c_ids(tds1, "Set 1 (Original)")
    map2 = trans_c_ids(tds2, "Set 2 (Z=3.0)")
    map3 = trans_c_ids(tds3, "Set 3 (Z=6.0)")
    
    if map1 and map2 and map3:
        eval_custom_3(map1, map2, map3)
    else:
        print("Error: Coordinate matching failed. Did you forget to delete the old thz_physics_data.pkl file?")