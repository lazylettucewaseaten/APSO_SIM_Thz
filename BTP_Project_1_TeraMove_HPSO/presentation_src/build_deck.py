"""Builds Presentation.pptx for Project 1 (TeraMove).

Run from the project root:
    python presentation_src/build_deck.py
    soffice --headless --convert-to pdf Presentation.pptx
"""
from pathlib import Path

from deckkit import DGREY, LGREY, MGREY, Deck

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "presentation_src" / "assets"


def a(name):
    return A / name


d = Deck("TeraMove  ·  B.Tech Project, IIT Bhilai")

# ------------------------------------------------------------------ title
s = d.title_slide(
    "TeraMove",
    "Context-aware reconfiguration of indoor THz access points with a four-tier hierarchical PSO",
    ["Ashish Ranjan (12340370)      ·      Arpit Bhomia (12340340)"],
    "Dr. Anand M. Baswade", "December 2026")
d.notes(s, "Good morning. We present TeraMove, our B.Tech project on keeping indoor terahertz networks working "
           "when crowds block the links. The work was done under the supervision of Dr. Anand Baswade.")

# ------------------------------------------------------------------ outline
s = d.slide("Outline", "Contents")
items = [("I", "Problem", "why crowds break THz links"), ("II", "Baseline", "the MILP placement we start from"),
         ("III", "Related work", "what exists, what is missing"), ("IV", "Problem formulation", "model and goal"),
         ("V", "TeraMove", "four tiers, HPSO, greedy seed, Hungarian"), ("VI", "Simulation", "setup and experiments"),
         ("VII", "Results", "what each tier buys and costs"), ("VIII", "Conclusion", "limits and next steps")]
for i, (num, t, sub) in enumerate(items):
    col, row = i // 4, i % 4
    x, y = 0.9 + col * 6.1, 1.95 + row * 1.15
    d.text(s, x, y, 0.9, 0.6, num, 30, LGREY)
    d.text(s, x + 1.0, y + 0.02, 4.8, 0.5, t, 24)
    d.text(s, x + 1.0, y + 0.5, 4.8, 0.4, sub, 15, DGREY, italic=True)
d.notes(s, "The talk follows the order of the work: the problem, the baseline we built on, related work, "
           "the formulation, our framework, the simulation setup, the results, and the conclusions.")

# ================================================================== I PROBLEM
d.section("I", "The Problem", "Why a fixed THz layout fails when people gather")

s = d.slide("THz links: huge bandwidth, fragile path", "I · Problem")
d.image(s, a("d_spectrum.png"), 0.7, 1.75, 11.9, 3.2)
d.stat(s, 0.9, 5.15, 3.6, 1.55, "10 GHz", "channel width used here")
d.stat(s, 4.85, 5.15, 3.6, 1.55, "300 GHz", "carrier frequency")
d.stat(s, 8.8, 5.15, 3.6, 1.55, "line of sight", "needed for a working link", dark=True)
d.credit(s, "Band ranges: Akyildiz et al., Physical Communication 2014; Rappaport et al., IEEE Access 2019")
d.notes(s, "6G applications need data rates that only very wide channels can give, and wide channels exist only at "
           "THz frequencies. The catch: THz waves behave almost like light. They need a narrow beam and a clear "
           "line of sight between the access point and the user.")

s = d.slide("People are the obstacle", "I · Problem")
d.image(s, a("crowd_terminal_grey.jpg"), 0.7, 1.75, 6.4, 4.95)
d.stat(s, 7.5, 1.85, 5.1, 1.6, "≈ 20 dB", "extra loss from one human body*", dark=True)
d.bullets(s, ["A single person in the beam can cut the link",
              "Crowds form, move and leave all day",
              "A layout planned for an empty floor loses more than half of its coverage under a crowd"],
          7.5, 3.6, 5.2, 3.2, size=19)
d.credit(s, "Body loss: Bilgin et al., IEEE ICC Workshops 2019.  Photo: Larry D. Moore, CC BY 4.0, via Wikimedia Commons")
d.notes(s, "Indoors, the people who use the network are also what blocks it. One body adds about 20 dB of loss. "
           "Because crowds keep moving, a fixed layout that is perfect for an empty floor can fail badly later.")

s = d.slide("Problem statement", "I · Problem")
d.note_box(s, "When a crowd lowers coverage below 90%, find a new AP configuration that restores it, "
              "using the cheapest kind of change that is enough, and move the APs as little as possible.",
           0.7, 1.85, 11.9, 1.45, size=21, title="In one sentence")
d.text(s, 0.9, 3.65, 1.0, 0.8, "Q1", 40, MGREY)
d.text(s, 2.0, 3.75, 10.4, 1.0, "Can cheap changes (re-association, beam steering, height) restore the lost coverage, "
                               "or must the APs move?", 21)
d.text(s, 0.9, 5.1, 1.0, 0.8, "Q2", 40, MGREY)
d.text(s, 2.0, 5.2, 10.4, 1.0, "If they must move, how much movement does it cost, and how can we reduce it?", 21)
d.notes(s, "Our problem in one sentence is on the slide. It leads to two research questions that we answer "
           "with the results: are cheap electronic changes enough, and if not, what does movement cost.")

# ================================================================== II BASELINE
d.section("II", "What Was Present", "The MILP placement study we build on")

s = d.slide("Baseline: MILP placement of THz APs", "II · Baseline")
d.image(s, a("grey_thz_sinr_heatmap.png"), 6.9, 1.7, 5.8, 4.45,
        caption="SINR of the 14-AP MILP layout on the empty floor")
d.bullets(s, ["Earlier study on the same floor (code in baseline/)",
              "Chooses AP positions, heights (2–3 m) and directions",
              "Minimises the number of APs so every user reaches 5 dB SINR",
              "Result: 14 APs give 100% coverage of the empty floor"], 0.7, 1.85, 6.0, 3.6, size=19)
d.text(s, 0.7, 5.45, 6.0, 0.9, "minimise  (number of APs)   subject to   coverage ≥ target,  SINR ≥ 5 dB", 19,
       DGREY, italic=True)
d.credit(s, "MILP solved with HiGHS to a 1% optimality gap (prior MILP study, IIT Bhilai)")
d.notes(s, "Our starting point is an earlier MILP study. It places the smallest number of THz APs so that every "
           "user reaches the SINR threshold. With variable heights it needs 14 APs to cover the whole floor.")

s = d.slide("What the baseline found, and what it cannot do", "II · Baseline")
d.image(s, a("fig_milp.png"), 0.7, 1.8, 6.6, 2.7)
d.bullets(s, ["Stricter SINR → more APs", "Wider beams → fewer APs",
              "Variable heights → 20% higher peak SINR"], 0.7, 4.7, 6.4, 2.0, size=18)
d.image(s, a("grey_fig2d_sinr_before.png"), 7.6, 1.75, 5.0, 3.4, caption="Same layout under a crowd")
d.stat(s, 7.9, 5.6, 4.4, 1.15, "44.0%", "coverage left under a crowd", dark=True)
d.notes(s, "The MILP gives an excellent layout for the empty floor, but it is solved once, offline, and takes "
           "minutes to hours. Under a crowd the same layout keeps only 44 percent coverage. This gap is what "
           "TeraMove addresses.")

# ================================================================== III RELATED
d.section("III", "Related Work", "Placement, swarms, movable radios and sensing")

s = d.slide("Related work", "III · Related work")
rows = [["Work", "Idea", "THz", "Beams", "Moves", "Crowd"],
        ["Baswade et al. 2018", "MILP base-station placement", "–", "–", "–", "–"],
        ["Liu et al. 2022", "LoS coverage, many mmWave APs", "–", "✓", "–", "–"],
        ["Alzenad et al. 2017", "3D UAV base-station placement", "–", "–", "✓", "–"],
        ["Murakami et al. 2018", "Movable indoor WLAN APs", "–", "–", "✓", "–"],
        ["Charan et al. 2021", "Vision-based blockage prediction", "✓", "–", "–", "✓"],
        ["MILP baseline", "Minimum-AP 3D THz placement", "✓", "✓", "–", "–"],
        ["TeraMove (ours)", "Escalating beams → height → 3D move", "✓", "✓", "✓", "✓"]]
d.table(s, rows, 0.7, 1.85, 11.9, 3.9, col_w=[2.9, 4.6, 1.1, 1.1, 1.1, 1.1], size=16, bold_rows=(7,))
d.note_box(s, "No earlier work escalates from beams to height to full 3D moves of indoor THz APs, driven by the crowd map.",
           0.7, 6.0, 11.9, 0.75, size=17)
d.credit(s, "References listed on the last slides and in Chapter 3 of the report")
d.notes(s, "Earlier work either plans the layout once, optimises in one step, or moves radios without THz "
           "beams and blockage in mind. None combines electronic and physical adaptation in one escalating scheme.")

# ================================================================== IV FORMULATION
d.section("IV", "Problem Formulation", "How the simulator sees the floor")

s = d.slide("System model", "IV · Formulation")
d.image(s, a("d_blockage.png"), 0.7, 1.7, 7.4, 3.2)
d.bullets(s, ["Floor 32 × 20 × 3 m, 1 m cells, 14 APs",
              "Loss = free space + absorption + walls + people",
              "A person blocks only the low part of the ray",
              "Covered if SINR ≥ 5 dB; coverage counts people"], 8.3, 1.85, 4.5, 3.6, size=17)
d.text(s, 0.7, 5.15, 11.9, 0.5, "SINR = signal of serving AP  ÷  (noise + signals of all other APs)", 20)
d.text(s, 0.7, 5.75, 11.9, 0.5, "Coverage = people in cells with SINR ≥ 5 dB  ÷  all people", 20)
d.credit(s, "Absorption 6.68 dB/km at 300 GHz: ITU-R P.676-13 (2022).  Body loss 20 dB: Bilgin et al. 2019")
d.notes(s, "The simulator computes the signal of every AP at every cell: free-space loss, a small absorption term, "
           "wall losses and a blockage loss from the crowd map. Because the AP is high and the user is low, only "
           "the part of the ray near the user can hit a person. Coverage is weighted by where people are.")

s = d.slide("What we want to find", "IV · Formulation")
boxes = [("Goal", "≥ 90% of people covered after adapting"),
         ("Cost", "smallest total AP movement"),
         ("Order", "beams before height, height before moving"),
         ("Limits", "heights 2–3 m, 45° steps, 6 beamwidths, APs ≥ 3 m apart")]
for i, (t, txt) in enumerate(boxes):
    x = 0.7 + (i % 2) * 6.05
    y = 1.85 + (i // 2) * 1.75
    d.note_box(s, txt, x, y, 5.85, 1.5, size=19, title=t)
d.note_box(s, "14 APs × 5 settings = 70 mixed variables, non-convex, with interference between all APs. "
              "Exact solving (like the MILP) is far too slow to repeat at every crowd change.",
           0.7, 5.5, 11.9, 1.2, size=18, title="Why it is hard")
d.notes(s, "Formally we look for a new configuration that covers at least 90 percent of the people, with the "
           "least movement, using the cheapest kind of change. The search space has 70 dimensions, so we need a "
           "fast restricted search instead of an exact solver.")

# ================================================================== V TERAMOVE
d.section("V", "TeraMove", "Four tiers, a tier-constrained swarm, a greedy seed and Hungarian matching")

s = d.slide("TeraMove at a glance", "V · Proposed framework")
d.image(s, a("d_overview.png"), 0.7, 1.75, 11.9, 3.6)
d.image(s, a("lidar_pointcloud_grey.jpg"), 0.7, 5.45, 2.6, 1.4)
d.text(s, 3.5, 5.55, 9.0, 1.2, "Ceiling LiDAR counts moving points per 1 m column → human-density map. "
                              "Our evaluation uses a synthetic crowd model.", 18, DGREY,
       italic=True)
d.credit(s, "Point cloud: Daniel L. Lu, CC BY 4.0, via Wikimedia Commons.  LiDAR people tracking: Yoon et al. 2020; Romero-González et al. 2017")
d.notes(s, "The MILP layout is installed first. Each time the crowd map is updated, TeraMove checks coverage. If "
           "it is below 90 percent, the cascade runs, the Hungarian step decides which AP goes where, and the "
           "actuators carry out the move.")

s = d.slide("Four tiers: cheapest change first", "V · Proposed framework")
d.image(s, a("d_ladder.png"), 0.7, 1.8, 11.9, 3.9)
d.note_box(s, "Each tier starts from the previous result and stops as soon as coverage ≥ 90%.", 0.7, 5.95, 11.9, 0.8,
           size=19)
d.notes(s, "Tier 1 only checks. Tier 2 changes beam direction and width, which is electronic and instant. Tier 3 "
           "also changes height, a small vertical move. Tier 4 moves APs anywhere on the ceiling rails. Each step "
           "gives more freedom at more cost.")

s = d.slide("The cascade as a flowchart", "V · Proposed framework")
d.image(s, a("d_cascade.png"), 0.7, 1.65, 6.6, 5.2)
d.bullets(s, ["Stop at the first tier that meets the target",
              "A tier never returns a worse layout: the current layout is always one of its particles",
              "After Tiers 3 and 4, Hungarian matching assigns APs to new spots"], 7.6, 2.0, 5.1, 4.5, size=19)
d.notes(s, "This is the same cascade as a flowchart. The important property is that every tier keeps the "
           "current layout as one candidate, so escalating can only help.")

s = d.slide("HPSO: one swarm, locked dimensions", "V · Proposed framework")
d.image(s, a("d_particle.png"), 0.7, 1.75, 7.2, 3.3)
d.image(s, a("d_pso.png"), 8.3, 1.6, 4.3, 5.25)
d.text(s, 0.7, 5.25, 7.4, 0.5, "F = 0.4 · cells + 0.6 · people + bonus − 0.25 · movement − 0.3 · clustering", 18)
d.bullets(s, ["Particle = all 14 APs × (x, y, z, azimuth, beamwidth)", "Locked dimensions get zero velocity",
              "S = 50 particles, T = 20 iterations per tier"], 0.7, 5.7, 7.4, 1.2, size=16, gap=3)
d.credit(s, "PSO: Kennedy and Eberhart 1995; inertia schedule: Shi and Eberhart 1998")
d.notes(s, "Every tier uses the same particle swarm. A particle holds the full configuration of all APs. A tier is "
           "simply a set of unlocked dimensions; locked dimensions get zero velocity. The fitness rewards "
           "covering cells and people and penalises movement and APs bunching together.")

s = d.slide("Crowd-aware greedy seed", "V · Proposed framework")
d.image(s, a("d_greedy.png"), 0.7, 1.65, 5.6, 5.2)
d.bullets(s, ["Random swarms rarely find a good full-floor layout in 20 iterations",
              "Greedy: add APs one by one, each time the one that covers the most people",
              "Used as one particle of Tier 4; the swarm may improve on it or ignore it"],
          6.7, 2.0, 6.0, 4.5, size=19)
d.notes(s, "Tier 4 has a huge search space. We give it one well-informed starting point: a greedy layout that "
           "adds the AP covering the most people at each step. It is only a seed, not the answer.")

s = d.slide("Hungarian matching: move as little as possible", "V · Proposed framework")
d.image(s, a("d_hungarian.png"), 0.7, 1.9, 11.9, 3.6)
d.note_box(s, "Which AP goes to which new spot does not change coverage, only the travel. "
              "The Hungarian method finds the matching with the least total distance.", 0.7, 5.75, 11.9, 1.0, size=18)
d.credit(s, "Hungarian method: H. W. Kuhn, Naval Research Logistics Quarterly 1955")
d.notes(s, "Tiers 3 and 4 return new positions but not which physical AP takes which one. The Hungarian "
           "algorithm solves this assignment exactly and cheaply, so coverage is unchanged but travel is minimal.")

# ================================================================== VI SIMULATION
d.section("VI", "Simulation", "Setup, experiments and implementation")

s = d.slide("Simulation setup", "VI · Simulation")
rows = [["Parameter", "Value"], ["Floor", "IIT Bhilai engg. floor, 32 × 20 × 3 m"],
        ["Frequency / bandwidth", "300 GHz / 10 GHz"], ["Transmit power", "20 dBm"],
        ["Beamwidths", "30° – 120° (6 values)"], ["Heights", "2.0 – 3.0 m, 0.2 m steps"],
        ["SINR threshold / target", "5 dB / 90%"], ["Body loss, head height", "20 dB, 1.6 m"],
        ["Actuator speed", "0.2 m/s"]]
d.table(s, rows, 0.7, 1.85, 6.6, 4.6, col_w=[2.9, 3.7], size=15)
d.image(s, a("grey_fig2c_density.png"), 7.7, 1.8, 4.9, 3.3, caption="A synthetic crowd: 9 clusters of radius 2 m")
d.bullets(s, ["Python + Numba, 30 random seeds per experiment", "Mean ± 95% CI, Wilcoxon tests"],
          7.7, 5.5, 5.0, 1.2, size=16, gap=4)
d.credit(s, "Absorption: ITU-R P.676-13.  SINR threshold for low-order THz modulation: Akyildiz et al. 2014")
d.notes(s, "These are the main parameters. Crowds are drawn from a cluster model, and every method is run on "
           "exactly the same crowds. Each result is the mean of 30 runs with a 95 percent confidence interval.")

s = d.slide("Three experiments, six methods", "VI · Simulation")
d.image(s, a("d_experiments.png"), 0.7, 1.75, 11.9, 4.0)
d.text(s, 0.7, 5.95, 11.9, 0.8, "Code: chsr_sim (simulator + optimizers), teramove_eval (experiments, 30 seeds, "
                              "about 40 min on 16 cores), FastAPI + React demo dashboard", 15,
       DGREY, italic=True)
d.notes(s, "Three experiments: all tiers on 30 crowds, three crowd shifts in a row, and four crowd sizes. We "
           "compare static layouts, re-association, beam steering only, TeraMove, standard PSO and a genetic "
           "algorithm with the same worst-case budget.")

# ================================================================== VII RESULTS
d.section("VII", "Results", "What each tier buys, and what it costs")

s = d.slide("Beams and heights barely help; moving does", "VII · Results")
d.image(s, a("fig_tiers.png"), 0.7, 1.7, 8.6, 3.5)
d.stat(s, 9.6, 1.8, 3.0, 1.5, "+6.8 pp", "Tiers 2 + 3 together")
d.stat(s, 9.6, 3.45, 3.0, 1.5, "99.0%", "after Tier 4", dark=True)
d.stat(s, 9.6, 5.1, 3.0, 1.5, "100%", "of crowds meet 90%")
d.note_box(s, "Answer to Q1: in dense crowds the APs must move.", 0.7, 5.6, 8.6, 0.9, size=19)
d.notes(s, "Under a crowd the layout keeps 44 percent. Beam steering adds 4.3 points, height adds 2.5. Only "
           "full repositioning reaches 99 percent and meets the target for every crowd, at 83.5 metres of total "
           "movement.")

s = d.slide("Why: the people around the user", "VII · Results")
d.image(s, a("d_blockage.png"), 0.7, 1.75, 7.6, 3.3)
d.stat(s, 8.7, 1.85, 3.9, 1.5, "60%", "of the link can be blocked (AP at 2 m)")
d.stat(s, 8.7, 3.5, 3.9, 1.5, "30%", "still blockable (AP at 3 m)")
d.bullets(s, ["Turning the beam cannot remove people from the path",
              "Raising the AP helps a little; the ceiling stops it",
              "Only an AP moved next to the crowd clears the ray"], 0.7, 5.2, 11.9, 1.6, size=18, gap=4)
d.notes(s, "The geometry explains it. The ray is below head height near the user. A user inside a crowd is "
           "surrounded, so every ray towards the current APs crosses someone. Only moving an AP close to the "
           "crowd fixes it.")

s = d.slide("The cost of moving, and how we cut it", "VII · Results")
d.image(s, a("fig_hungarian.png"), 0.7, 1.75, 5.9, 3.6)
d.image(s, a("fig_runtime.png"), 6.9, 1.75, 5.7, 3.6)
d.stat(s, 0.9, 5.55, 3.7, 1.25, "−20.5%", "movement with Hungarian", dark=True)
d.stat(s, 4.85, 5.55, 3.7, 1.25, "≈ 74 s", "actuation at 0.2 m/s")
d.stat(s, 8.8, 5.55, 3.7, 1.25, "≈ 67 s", "Tier-4 planning, 1 core")
d.notes(s, "Answer to Q2: about 80 to 90 metres of total movement and about a minute of motion per adaptation. "
           "The Hungarian matching removes one fifth of the movement at no cost in coverage (p < 0.001).")

s = d.slide("Over three crowd shifts", "VII · Results")
d.image(s, a("fig_temporal.png"), 0.7, 1.7, 8.9, 3.4)
d.stat(s, 9.9, 1.8, 2.7, 1.5, "98.9%", "TeraMove mean", dark=True)
d.stat(s, 9.9, 3.45, 2.7, 1.5, "59.8%", "standard PSO")
d.stat(s, 9.9, 5.1, 2.7, 1.5, "61.5%", "genetic algorithm")
d.note_box(s, "A layout tuned for one crowd can be worse than the original for the next: adapt every time.",
           0.7, 5.45, 8.9, 1.25, size=18)
d.notes(s, "With three crowd shifts in a row, TeraMove restores about 99 percent every time. Standard PSO and "
           "GA with the same budget stay near 60 percent. TeraMove moves more, 265 metres in total, which is "
           "the price of meeting the target.")

s = d.slide("Against other optimizers, all crowd sizes", "VII · Results")
d.image(s, a("fig_density.png"), 0.7, 1.7, 11.9, 4.4)
d.bullets(s, ["Re-association alone: no gain (98.9% keep the same best AP)",
              "TeraMove ≥ 95% at every crowd size; PSO 62.9%, GA 64.5% (p < 0.001)"], 0.7, 6.05, 11.9, 0.8,
          size=17, gap=2)
d.notes(s, "Across crowd sizes, the static, re-association and beam-only methods fall as the crowd grows. "
           "TeraMove stays above 95 percent. The flat optimizers cannot search 70 dimensions from a random start "
           "within the budget.")

s = d.slide("Coverage versus movement", "VII · Results")
d.image(s, a("fig_tradeoff.png"), 0.7, 1.7, 7.0, 5.1)
d.bullets(s, ["Cheap methods sit bottom-left and never reach 90%",
              "Only TeraMove reaches the target",
              "Its extra movement (≈ 102 m per event) buys ≈ 35 pp over PSO"], 8.0, 2.0, 4.7, 4.5, size=19)
d.notes(s, "This plot summarises the trade-off. Every cheaper method stays below the target. TeraMove is the "
           "only one above it, and its extra movement is what buys the coverage.")

s = d.slide("One adaptation, start to end", "VII · Results")
maps = [("grey_fig2a_aps_before.png", "(a) commissioned APs"), ("grey_fig2b_sinr_prev.png", "(b) SINR, empty floor"),
        ("grey_fig2c_density.png", "(c) new crowd"), ("grey_fig2d_sinr_before.png", "(d) 41.2% covered"),
        ("grey_fig2e_aps_after.png", "(e) APs moved 75.4 m"), ("grey_fig2f_sinr_after.png", "(f) 97.6% covered")]
for i, (f, cap) in enumerate(maps):
    x = 0.7 + (i % 3) * 4.0
    y = 1.7 + (i // 3) * 2.6
    d.image(s, a(f), x, y, 3.85, 2.05, caption=cap)
d.notes(s, "One real run: the commissioned layout, its SINR, the crowd arrives, coverage drops to 41 percent, "
           "TeraMove moves the APs by 75 metres, and coverage returns to almost 98 percent.")

# ================================================================== VIII CONCLUSION
d.section("VIII", "Conclusion", "Limits, next steps and summary")

s = d.slide("Limitations and future work", "VIII · Conclusion")
d.text(s, 0.7, 1.75, 5.8, 0.4, "Limitations", 14, MGREY, spacing=2, caps=True)
d.bullets(s, ["Synthetic crowds, simulation only", "≈ 80–90 m of movement per adaptation",
              "Service while APs travel not modelled", "All APs always at full power",
              "Association by strongest AP only"], 0.7, 2.1, 5.8, 4.6, size=18)
d.text(s, 6.9, 1.75, 5.8, 0.4, "Future work", 14, MGREY, spacing=2, caps=True)
d.bullets(s, ["Schedule moves so coverage never drops", "Power control and sleep for idle APs",
              "Rate-aware association and throughput", "Predict crowds from footfall history",
              "LiDAR recordings and a rail prototype"], 6.9, 2.1, 5.8, 4.6, size=18)
d.notes(s, "Our main limits are synthetic crowds, the size of the movement, and that we ignore what happens "
           "during the move and the power of idle APs. The first three future directions were taken up by the "
           "follow-on SafeMove project.")

s = d.slide("Conclusion", "VIII · Conclusion")
d.stat(s, 0.7, 1.85, 3.8, 1.7, "44.0%", "coverage left by a crowd")
d.stat(s, 4.75, 1.85, 3.8, 1.7, "+6.8 pp", "beams + height only")
d.stat(s, 8.8, 1.85, 3.8, 1.7, "99.0%", "with full repositioning", dark=True)
d.bullets(s, ["Electronic adaptation saturates in dense crowds: the APs must move (Q1)",
              "Movement costs ≈ 83.5 m; Hungarian matching cuts it by 20.5% (Q2)",
              "98.9% over three crowd shifts vs ≈ 60% for flat PSO and GA",
              "Delivered: simulator, tiered optimizer, evaluation pipeline, dashboard, paper"],
          0.7, 3.85, 11.9, 3.0, size=19)
d.notes(s, "To conclude: a crowd removes more than half the coverage, beams and height recover little, full "
           "repositioning restores it at a clear and reducible movement cost, and TeraMove stays near 99 percent "
           "as crowds change.")

s = d.slide("References", "References")
refs = ["Akyildiz, Jornet, Han, “Terahertz band: next frontier for wireless communications,” Phys. Commun., 2014.",
        "Rappaport et al., “Wireless communications and applications above 100 GHz,” IEEE Access, 2019.",
        "Bilgin, Ramezani, Akan, “Human blockage model for indoor THz band communication,” IEEE ICC Workshops, 2019.",
        "ITU-R P.676-13, “Attenuation by atmospheric gases and related effects,” 2022.",
        "Baswade et al., “On placement of LAA/LTE-U base stations in HetNets,” ICDCN, 2018.",
        "Liu et al., “Maximizing LoS coverage for mmWave WLANs with multiple APs,” IEEE/ACM ToN, 2022.",
        "Kennedy, Eberhart, “Particle swarm optimization,” IEEE ICNN, 1995;  Shi, Eberhart, IEEE ICEC, 1998.",
        "Kuhn, “The Hungarian method for the assignment problem,” Naval Res. Logist. Q., 1955.",
        "Alzenad et al., “3-D placement of a UAV base station,” IEEE WCL, 2017;  Murakami et al., IEICE Trans., 2018.",
        "Charan et al., “Vision-aided 6G wireless communications,” IEEE TVT, 2021.",
        "Yoon et al., ICCAS 2020;  Romero-González et al., VISAPP 2017 (3D LiDAR people tracking).",
        "Images: Wikimedia Commons (Larry D. Moore, CC BY 4.0; Daniel L. Lu, CC BY 4.0)."]
d.text(s, 0.7, 1.8, 11.9, 5.0, refs, 14, DGREY, line=1.15)
d.notes(s, "Full references are in the report and the paper.")

s = d.closing("Thank you", "Questions and discussion",
              ["Ashish Ranjan (12340370)  ·  Arpit Bhomia (12340340)",
               "Supervisor: Dr. Anand M. Baswade  ·  Department of CSE, IIT Bhilai"])
d.notes(s, "Thank you. We are happy to take questions.")

d.save(ROOT / "Presentation.pptx", title="TeraMove: Context-Aware Reconfiguration of Indoor THz Access Points", author="Ashish Ranjan, Arpit Bhomia")
print("slides:", len(d.prs.slides))
