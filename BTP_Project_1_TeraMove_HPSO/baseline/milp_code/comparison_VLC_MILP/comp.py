"""
VARIABLE LEGEND:
ws: Walls
o, p, s, e, m, h: Wall attributes (ori, pos, start, end, mat, height)
mx, Mx, my, My: Min and Max X/Y coordinates
ml: Material loss
tbw: Target beamwidth
rcv: Receivers
cnd: Candidates
zlv: Z-levels
dirs: Directions
cid: Candidate ID
prl: Power Received (Linear scale)
fghz: Frequency in GHz
kf: Molecular absorption coefficient
beirp, bang: Base EIRP and Base Angle
eirp_gr: Scaled EIRP + Gr
uc, ac: User and AP coordinates
ad: AP direction
ang, ang_d: Angle and angle difference
dl: Distance of link
pls, pla, plw, plt_val: Path loss (spread, abs, walls, total)
pdb: Power received dBm
ap_locs: AP locations
aname: Algorithm name
sdm: SINR dB matrix
bsl: Best SINR linear
sig, inf: Signal and interference
fn: Filename
st: Start time
ucs, acs: User cells and AP candidates
nl: System Noise Linear
ll: Lambda (Target SINR limit)
eta: Target coverage percentage
tcc: Target coverage count
vac: Valid AP candidates
deps: Deployed APs
bcov: Best coverage count
tal: Test AP list
ccnt: Covered count
tap: Test AP
tmp_al: Temporary AP list
mcfr: Max coverage found this round
bca: Best candidate to add
cur_ang: Current test angle
"""

import math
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

def gen_phys(tbw=120.0):
    print("-> Calculating 3D Volumetric Geometry and THz Beam Physics...")
    ws = gen_walls()
    rcv = {}   
    cnd = {}  
    
    zlv = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0]
    dirs = [0, 45, 90, 135, 180, 225, 270, 315] 
    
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
    
    beirp = 50.0
    bang = 120.0
    eirp_gr = beirp + (10.0 * math.log10(bang / tbw))
    print(f"   [Physics] Angle: {tbw}° -> Scaled EIRP: {eirp_gr:.2f} dBm")
    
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



def plot_2d(ap_locs, cnd, ws, aname="VLC_Heuristic"):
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
    ax.set_xticks(np.arange(0, 33, 1)); ax.set_yticks(np.arange(0, 21, 1))
    ax.grid(color='gray', linestyle=':', linewidth=0.5, alpha=0.7)

    from matplotlib.lines import Line2D
    le = [
        Line2D([0], [0], color='black', lw=3, label='Solid Wall'),
        Line2D([0], [0], color='saddlebrown', lw=3, label='Wood'),
        Line2D([0], [0], color='dodgerblue', lw=2, label='Glass'),
        Line2D([0], [0], marker='o', color='w', label='Placed AP', markerfacecolor='red', markersize=10)
    ]
    ax.legend(handles=le, loc='upper right', bbox_to_anchor=(1.15, 1))
    ax.set_title(f"2D AP Placement ({aname})", fontsize=14, pad=20)
    plt.tight_layout()
    plt.savefig(f"thz_placement_2D_{aname}.png", dpi=300, bbox_inches='tight')



def gen_hm(prl, ap_locs, rcv, cnd, ws, aname="VLC_Heuristic"):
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

    ax.set_xticks(np.arange(0, 33, 1)); ax.set_yticks(np.arange(0, 21, 1))
    ax.grid(color='white', linestyle=':', linewidth=0.5, alpha=0.3)

    xc = [cnd[loc]['coords'][0] for loc in ap_locs]
    yc = [cnd[loc]['coords'][1] for loc in ap_locs]
    ax.scatter(xc, yc, color='fuchsia', s=150, zorder=5, edgecolors='white', marker='^', label='Deployed AP')
    ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1))
    
    ax.set_title(f"Spatial SINR Distribution ({aname})", fontsize=14)
    plt.tight_layout()
    plt.savefig(f"thz_sinr_heatmap_{aname}.png", dpi=300)



def step1_save(tbw=120.0):
    fn = f"thz_physics_data_{int(tbw)}.pkl"
    if os.path.exists(fn):
        print(f"-> Found existing data file '{fn}'. Skipping physics calculation.")
        return
        
    print(f"-> No saved data found for {tbw}°. Starting physics calculation...")
    prl, rcv, cnd, ws = gen_phys(tbw=tbw)
    
    print("-> Saving calculated data to disk...")
    with open(fn, 'wb') as f:
        pickle.dump((prl, rcv, cnd, ws), f)


def step2_run(tbw=120.0):
    fn = f"thz_physics_data_{int(tbw)}.pkl"
    if not os.path.exists(fn):
        print("Error: Physics data not found.")
        return
        
    print("\n" + "="*50)
    print("-> INITIALIZING COMPETITOR ALGORITHM: VLC HEURISTIC")
    print("   [Method: Coarse Placement (SNR) + Iterative Fine SINR Placement]")
    print("="*50)
    
    st = time.time()
    with open(fn, 'rb') as f:
        prl, rcv, cnd, ws = pickle.load(f)

    ucs = list(rcv.keys())      
    acs = list(cnd.keys())  
    
    nl = 3.981e-10        
    ll = 1.26 
    eta = 0.95        
    
    tcc = int(eta * len(ucs))
    
    print("-> Phase 1: Coarse Placement (SNR Pruning)...")
    vac = set()
    for j in ucs:
        for a in acs:
            if prl[j][a] >= (ll * nl):
                vac.add(a)
    vac = list(vac)
    
    deps = []
    bcov = 0
    
    def calc_cov(tal):
        if not tal: return 0
        ccnt = 0
        for j in ucs:
            bsl = 0.0
            for a in tal:
                sig = prl[j][a]
                if sig > 1e-12:
                    inf = sum(prl[j][b] for b in tal if b != a)
                    sinr = sig / (nl + inf)
                    if sinr > bsl:
                        bsl = sinr
            if bsl >= ll:
                ccnt += 1
        return ccnt

    print(f"-> Phase 2: Iterative Fine Placement (Target: {tcc} cells)...")
    iteration = 1
    
    while bcov < tcc:
        bca = None
        mcfr = bcov
        
        for tap in vac:
            if tap in deps:
                continue
                
            tmp_al = deps + [tap]
            cov = calc_cov(tmp_al)
            
            if cov > mcfr:
                mcfr = cov
                bca = tap

        if bca is not None:
            deps.append(bca)
            bcov = mcfr
            print(f"   [Iter {iteration}] Deployed AP {bca}. Total Network Coverage: {bcov}/{len(ucs)} ({(bcov/len(ucs))*100:.1f}%)")
            iteration += 1
        else:
            print("   [!] Heuristic Plateau Reached. Adding any further AP causes destructive interference that outweighs coverage gains.")
            break
            
    print("\n" + "="*50)
    print("VLC HEURISTIC RESULTS:")
    print(f"Total APs Deployed: {len(deps)}")
    cov_pct = (bcov / len(ucs)) * 100.0
    print(f"Total Area Covered: {cov_pct:.2f}% ({bcov}/{len(ucs)} sub-regions)")
    
    for loc in deps:
        x, y, z = cnd[loc]['coords']
        d = cnd[loc]['direction']
        print(f" -> AP Deployed (X: {x:4.1f}m, Y: {y:4.1f}m, Z: {z:4.1f}m, Dir: {d:3} deg)")
            
    plot_2d(deps, cnd, ws, aname="VLC_Heuristic")
    gen_hm(prl, deps, rcv, cnd, ws, aname="VLC_Heuristic")
        
    print(f"\nTotal Heuristic Execution Time: {round(time.time() - st, 2)} seconds")
    print("="*50)



if __name__ == "__main__":
    cur_ang = 120.0 
    step1_save(cur_ang)
    step2_run(cur_ang)