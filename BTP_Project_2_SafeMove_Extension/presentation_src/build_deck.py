"""Builds Presentation.pptx for Project 2 (SafeMove, an extension of TeraMove).

Run from the project root (after report_src/make_figures.py and presentation_src/build_diagrams.sh):
    python presentation_src/build_deck.py
    soffice --headless --convert-to pdf Presentation.pptx
"""
from pathlib import Path

from deckkit import DGREY, INK, LGREY, MGREY, WHITE, Deck

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "presentation_src"
C, D, P = HERE / "charts", HERE / "diagrams", HERE / "images"

d = Deck("SafeMove  ·  B.Tech Project, IIT Bhilai")

# ------------------------------------------------------------------ 1 title
s = d.title_slide(
    "SafeMove",
    "User association, power control and move scheduling for movable indoor THz access points",
    ["Arpit Kumar (12340350)      ·      Saurav Gupta (12341940)"],
    "Dr. Anand M. Baswade", "December 2026")
d.notes(s, "Good morning. We present SafeMove, our B.Tech project. It extends TeraMove, the movable THz access "
           "point work of Project 1, with user association, power control and safe move scheduling. "
           "The work was supervised by Dr. Anand Baswade.")

# ------------------------------------------------------------------ 2 outline
s = d.slide("Outline", "Contents")
items = [("I", "Problem", "why crowds break THz links"), ("II", "Baseline", "MILP placement and TeraMove"),
         ("III", "Related work", "what exists, what is missing"), ("IV", "Formulation", "model and three problems"),
         ("V", "Methods", "TeraMove-H, proof, RA-JPS, ESS"), ("VI", "Simulation", "setup and experiments"),
         ("VII", "Results", "association, power, safe moves"), ("VIII", "Conclusion", "limits and next steps")]
for i, (num, t, sub) in enumerate(items):
    col, row = i // 4, i % 4
    x, y = 0.9 + col * 6.1, 1.95 + row * 1.15
    d.text(s, x, y, 0.9, 0.6, num, 30, LGREY)
    d.text(s, x + 1.0, y + 0.02, 4.8, 0.5, t, 24)
    d.text(s, x + 1.0, y + 0.5, 4.8, 0.4, sub, 15, DGREY, italic=True)
d.notes(s, "The talk follows the order of the work: the problem, the baseline we build on, related work, "
           "the formulation, our methods in two stages, the simulation setup, the results and the conclusions.")

# ------------------------------------------------------------------ 3 problem
s = d.slide("People block THz links", "I · Problem")
d.image(s, P / "crowd_terminal_grey.jpg", 0.7, 1.75, 6.4, 4.95)
d.stat(s, 7.5, 1.85, 5.1, 1.6, "≈ 20 dB", "extra loss from one human body", dark=True)
d.bullets(s, ["300 GHz links need a clear line of sight",
              "Users are also the blockers",
              "A crowd leaves a fixed layout with 44% coverage"],
          7.5, 3.65, 5.2, 3.0, size=19)
d.credit(s, "Body loss: Bilgin et al., IEEE ICC Workshops 2019.  Photo: Larry D. Moore, CC BY 4.0, via Wikimedia Commons")
d.notes(s, "Terahertz links give huge bandwidth but behave almost like light. One body in the path adds about "
           "20 dB of loss, and indoors the people who use the network are the ones who block it. Under a crowd, "
           "a layout planned for an empty floor keeps only 44 percent coverage.")

# ------------------------------------------------------------------ 4 problem statement
s = d.slide("Problem statement", "I · Problem")
d.note_box(s, "When a crowd blocks THz links, serve as many users as possible with cheap electronic steps first, "
              "and when APs must move, keep users served during the move while using little energy.",
           0.7, 1.85, 11.9, 1.45, size=20, title="In one sentence")
qs = (("Q1", "Can association, Wi-Fi and power control avoid moving APs?"),
      ("Q2", "Can APs move without making users worse off on the way?"),
      ("Q3", "How much power can be saved, and what does it cost in throughput?"))
for i, (q, t) in enumerate(qs):
    d.text(s, 0.9, 3.55 + i * 1.05, 1.0, 0.8, q, 36, MGREY)
    d.text(s, 2.0, 3.68 + i * 1.05, 10.4, 0.8, t, 21)
d.notes(s, "Our problem has three parts. First, can cheap electronic steps solve the crowd problem without "
           "moving hardware. Second, when APs must move, can they move safely. Third, how much power can be "
           "saved, and what does it cost the users in data rate.")

# ------------------------------------------------------------------ 5 baseline
s = d.slide("What was present: MILP and TeraMove", "II · Baseline")
d.image(s, D / "chain.png", 0.7, 1.75, 11.9, 1.9)
d.stat(s, 0.7, 4.05, 2.8, 1.5, "14 APs", "MILP layout, empty floor")
d.stat(s, 3.7, 4.05, 2.8, 1.5, "44.0%", "coverage under a crowd")
d.stat(s, 6.7, 4.05, 2.8, 1.5, "99.0%", "after Tier-4 move", dark=True)
d.stat(s, 9.7, 4.05, 2.9, 1.5, "83.5 m", "total AP movement")
d.text(s, 0.7, 5.85, 11.9, 0.8, "TeraMove tiers: beams (+4.3 pp) → heights (+2.5 pp) → full 3D move (+48.2 pp), "
                                "Hungarian matching cuts movement by 20.5%", 17, DGREY, italic=True)
d.credit(s, "Numbers: TeraMove paper (Project 1), 30 crowds of 9 clusters")
d.notes(s, "We start from two earlier works. The MILP places 14 APs for the empty floor. TeraMove, Project 1, "
           "reacts to crowds with a four-tier cascade searched by a tiered particle swarm. Only moving the APs "
           "restores coverage, from 44 to 99 percent, at 83.5 metres of total movement.")

# ------------------------------------------------------------------ 7 related work
s = d.slide("Related work", "III · Related work")
rows = [["Work", "Idea", "Blockage", "Moves", "Assoc.", "Power", "In move"],
        ["Petrov et al. 2017", "THz SINR, multi-connectivity", "✓", "–", "(✓)", "–", "–"],
        ["Liu et al. 2022", "LoS coverage of mmWave APs", "✓", "–", "–", "–", "–"],
        ["Murakami et al. 2018", "Movable indoor WLAN APs", "(✓)", "✓", "–", "–", "–"],
        ["Ye et al. 2013", "Load-aware association", "–", "–", "✓", "–", "–"],
        ["Yates 1995; Feng 2017", "Power control; BS sleep", "–", "–", "–", "✓", "–"],
        ["Wang et al. 2005", "Sensor relocation cascades", "–", "✓", "–", "–", "✓"],
        ["TeraMove (Project 1)", "4-tier HPSO, Hungarian", "✓", "✓", "(✓)", "–", "–"],
        ["This project", "TeraMove-H + SafeMove", "✓", "✓", "✓", "✓", "✓"]]
d.table(s, rows, 0.7, 1.8, 11.9, 4.2, col_w=[2.8, 3.9, 1.05, 1.05, 1.05, 1.0, 1.05], size=15, bold_rows=(8,))
d.note_box(s, "No earlier work schedules THz AP moves to protect service, together with association and power.",
           0.7, 6.15, 11.9, 0.68, size=17)
d.credit(s, "Full references: last slides and Chapter 3 of the report")
d.notes(s, "Earlier work treats blockage, movable platforms, association and power control separately, and "
           "judges movable platforms by where they end up. None looks at the service while the APs travel.")

# ------------------------------------------------------------------ 8 gap
s = d.slide("The gap TeraMove leaves open", "III · Related work")
gaps = (("Before moving", "Re-association, Wi-Fi and power take milliseconds; a move takes a minute"),
        ("During the move", "All APs leave at once: coverage first drops below its start"),
        ("After the move", "Idle APs transmit at full power and add interference"))
for i, (h, t) in enumerate(gaps):
    y = 1.95 + i * 1.5
    d.box(s, 0.7, y, 3.6, 1.2, fill=LGREY if i != 1 else DGREY, line=None)
    d.text(s, 0.85, y + 0.35, 3.3, 0.6, h, 22, WHITE if i == 1 else INK)
    d.text(s, 4.6, y + 0.3, 8.0, 0.9, t, 20)
d.note_box(s, "TeraMove answers where the APs go. We ask what happens before, during and after.", 0.7, 6.15, 11.9, 0.68, size=17)
d.notes(s, "TeraMove answers where the APs should go. Three questions remain: can we avoid moving by using "
           "cheap electronic steps, what happens to users during the move, and how much power do idle APs waste.")

# ------------------------------------------------------------------ 9 formulation
s = d.slide("System model", "IV · Formulation")
d.image(s, D / "sysmodel.png", 0.7, 1.7, 7.9, 3.1)
d.image(s, P / "lidar_pointcloud_grey.jpg", 8.9, 1.75, 3.7, 2.1, caption="crowd map from LiDAR")
d.text(s, 0.7, 5.0, 11.9, 0.5, "SINR  =  signal of serving AP  ÷  (noise + signals of all other APs)", 20)
d.text(s, 0.7, 5.55, 11.9, 0.5, "Coverage  =  crowd in cells with SINR ≥ 5 dB  ÷  whole crowd", 20)
d.text(s, 0.7, 6.1, 11.9, 0.5, "User rate  =  10 GHz × log2(1 + SINR), capped at 6 b/s/Hz, shared by the AP's users", 20)
d.credit(s, "Photo: Daniel L. Lu, CC BY 4.0, via Wikimedia Commons.  Floor 32 × 20 × 3 m, 14 APs, 300 GHz")
d.notes(s, "APs hang on ceiling rails and move at 0.2 metres per second. A link is blocked when a person stands "
           "below head height on the ray. The crowd map can come from a LiDAR sensor. We measure coverage, and "
           "also the data rate each user gets when its AP shares airtime among its users.")

# ------------------------------------------------------------------ 10 problems
s = d.slide("Three problems", "IV · Formulation")
probs = (("P1", "Association + power + layout", "serve most users at their demanded rate, within each AP's airtime"),
         ("P2", "Power and sleep", "least network power, every covered user keeps its target SINR"),
         ("P3", "Move schedule", "earliest finish, coverage never below its value before the move"))
for i, (n, h, t) in enumerate(probs):
    y = 1.95 + i * 1.45
    d.text(s, 0.9, y, 1.0, 0.8, n, 36, MGREY)
    d.text(s, 2.1, y + 0.02, 10.2, 0.5, h, 23)
    d.text(s, 2.1, y + 0.55, 10.2, 0.5, t, 18, DGREY, italic=True)
d.note_box(s, "P1 is NP-complete even with fixed layout and powers.", 0.7, 6.25, 11.9, 0.6, size=17)
d.notes(s, "We state three problems. P1 chooses association, power and layout to serve the most users; even its "
           "association part alone is NP-complete. P2 minimizes power without losing coverage. P3 schedules the "
           "moves so that coverage never drops below its value before the move.")

# ------------------------------------------------------------------ 11 pipeline
s = d.slide("Proposed system", "V · Methods")
d.image(s, D / "pipeline.png", 0.9, 1.7, 11.5, 5.1)
d.notes(s, "Here is the whole pipeline. Stage A, TeraMove-H, tries electronic steps first: re-association with "
           "PACE, sleep and power control, then beams. Only if they fail do APs move. Stage B, SafeMove, then "
           "decides when each AP starts, which beam it uses on the way, and how much power every AP uses.")

# ------------------------------------------------------------------ 12 escalation
s = d.slide("Stage A: TeraMove-H escalation", "V · Methods")
d.image(s, D / "escalation.png", 0.7, 1.7, 7.0, 5.1)
d.bullets(s, ["4 fixed Wi-Fi APs back up blocked THz users",
              "Cheapest step first; stop when 90% are served",
              "Search: genetic algorithm on per-room rails"], 8.0, 1.95, 4.7, 4.5, size=19)
d.notes(s, "TeraMove-H adds four Wi-Fi APs and an escalation ladder. It re-associates users, then puts idle APs "
           "to sleep and lowers power, then changes beams, and only then moves APs along per-room rails.")

# ------------------------------------------------------------------ 13 PACE + power
s = d.slide("Association (PACE) and minimum power", "V · Methods")
d.image(s, D / "pace.png", 0.7, 1.7, 7.4, 3.2)
d.bullets(s, ["Airtime prices make busy APs expensive",
              "Bound below n + 1 users proves optimality",
              "Yates power: lowest powers, no user lost"], 8.4, 1.9, 4.3, 3.2, size=18)
d.text(s, 0.7, 5.25, 11.9, 0.5, "airtime of user on AP  =  demanded rate ÷ link rate;   each AP's airtime ≤ 1", 19, DGREY, italic=True)
d.text(s, 0.7, 5.8, 11.9, 0.5, "new power  =  max over its users of  target × (noise + interference) ÷ gain", 19, DGREY, italic=True)
d.credit(s, "Methods: Yates, IEEE JSAC 1995; Yagiura et al., INFORMS J. Comput. 2004")
d.notes(s, "Association with airtime budgets is a generalized assignment problem. PACE starts from a greedy answer, "
           "improves it with ejection chains, and uses airtime prices to compute an upper bound that can prove "
           "the answer optimal. Then a Yates iteration finds the smallest powers that keep every served user.")

# ------------------------------------------------------------------ 14 proof
s = d.slide("Stage B: association needs no optimizer", "V · Methods")
d.image(s, D / "assoc_proof.png", 0.7, 1.7, 7.4, 4.2)
d.bullets(s, ["One THz channel, threshold 5 dB",
              "Two APs cannot each beat the other",
              "Strongest AP is optimal for every layout and power"], 8.4, 1.9, 4.3, 3.6, size=18)
d.note_box(s, "Simulation agrees: 0.00% of the crowd ever has two usable APs.", 0.7, 6.1, 11.9, 0.7, size=17)
d.notes(s, "In the THz-only model, to be covered an AP must be stronger than all others put together. Two APs "
           "cannot both be stronger than each other, so at most one AP can serve a spot, and it is the "
           "strongest one. Association therefore needs no algorithm here; Wi-Fi in Stage A is what creates choice.")

# ------------------------------------------------------------------ 15 RA-JPS
s = d.slide("RA-JPS: rate-aware power control and sleep", "V · Methods")
d.image(s, D / "rajps.png", 0.7, 1.7, 8.2, 3.6)
d.bullets(s, ["Never lowers coverage", "Causes no handover",
              "Keeps 100% of rate in a move, 90% after"], 9.2, 1.9, 3.5, 3.4, size=18)
d.text(s, 0.7, 5.6, 11.9, 0.5, "target  =  largest of: 5 dB,  SINR for 90% of the user's rate,  SINR for 5 Gb/s floor", 19, DGREY, italic=True)
d.text(s, 0.7, 6.1, 11.9, 0.5, "and never above the SINR at full power", 19, DGREY, italic=True)
d.notes(s, "RA-JPS sleeps idle APs, gives each user its own SINR target that keeps a share of its rate, and runs "
           "Yates power control. A uniform margin cuts some APs deeply; per-user targets cut every AP a little, "
           "which saves the same power for a smaller loss of rate.")

# ------------------------------------------------------------------ 16 smart transit
s = d.slide("Smart transit: during the move", "V · Methods")
d.image(s, D / "transit.png", 0.7, 1.7, 8.4, 3.9)
d.bullets(s, ["Old beam points at the area the AP leaves",
              "Switch to the new beam once, if it helps",
              "Power re-set every second"], 9.3, 1.9, 3.4, 4.0, size=18)
d.notes(s, "While an AP travels, its old beam points at the area it is leaving. Smart transit lets each moving "
           "AP switch to its new beam once, when that raises coverage, and re-runs power control every second.")

# ------------------------------------------------------------------ 17 ESS
s = d.slide("ESS: earliest safe start", "V · Methods")
d.image(s, D / "ess.png", 0.7, 1.65, 5.2, 5.2)
d.bullets(s, ["Each AP leaves at the earliest time that keeps coverage at its start value",
              "Candidate times: 0 and arrivals of placed APs",
              "Tries three AP orders; never slower than one at a time"], 6.2, 1.9, 6.5, 4.2, size=18)
d.notes(s, "ESS asks each AP: if you leave now, does coverage stay at its starting value for the rest of the "
           "move? If yes it leaves; if not, it waits for another AP to arrive and asks again. If no AP fits, "
           "the one with the smallest dip is forced.")

# ------------------------------------------------------------------ 18 setup
s = d.slide("Simulation setup", "VI · Simulation")
rows = [["", "Stage A: TeraMove-H", "Stage B: SafeMove"],
        ["Simulator", "refined model, people as bodies", "TeraMove simulator, unchanged"],
        ["Crowd", "120 people, 6 clusters", "9 clusters (3 to 12)"],
        ["Demand", "1 Gb/s per user (0.1 to 2)", "50 users, 5 Gb/s floor"],
        ["Experiments", "6 experiments, 30 seeds", "240 moves: Tiers, Temporal, Density"],
        ["Run time", "about 1.4 h on 22 cores", "about 25 min"]]
d.table(s, rows, 0.7, 1.8, 11.9, 3.3, col_w=[2.4, 4.75, 4.75], size=17)
d.stat(s, 0.7, 5.3, 3.8, 1.5, "67", "automated tests pass")
d.stat(s, 4.75, 5.3, 3.8, 1.5, "≈ 6,000", "lines of new Python")
d.stat(s, 8.8, 5.3, 3.8, 1.5, "2 papers", "TeraMove-H and SafeMove", dark=True)
d.notes(s, "Both stages share the floor, the 14 MILP sites and the 300 gigahertz channel. Every result is a mean "
           "over independent seeds with 95 percent confidence intervals and paired Wilcoxon tests.")

# ------------------------------------------------------------------ 19 results A main
s = d.slide("Electronic steps first, then movement", "VII · Results")
d.image(s, C / "slide_h_main.png", 0.7, 1.75, 8.3, 3.9)
d.stat(s, 9.3, 1.8, 3.3, 1.45, "84.4%", "users served, TeraMove-H", dark=True)
d.stat(s, 9.3, 3.4, 3.3, 1.45, "44.8%", "static network")
d.stat(s, 9.3, 5.0, 3.3, 1.45, "−62.1%", "THz transmit power")
d.text(s, 0.7, 5.85, 8.3, 0.9, "Wi-Fi adds 7.2 pp. Power control switches off 4 of 14 THz APs and loses no user.", 19, DGREY)
d.credit(s, "Demand 1 Gb/s per user, 120 people, 30 seeds")
d.notes(s, "At one gigabit per user, TeraMove-H serves 84.4 percent of users, against 44.8 for the static "
           "network. The Wi-Fi layer adds 7.2 points. Power control cuts THz power by 62 percent without "
           "losing a single served user.")

# ------------------------------------------------------------------ 20 results A assoc
s = d.slide("PACE finds the optimal association", "VII · Results")
d.image(s, C / "h_assoc.png", 0.7, 1.75, 7.8, 4.9)
d.stat(s, 8.9, 1.8, 3.7, 1.5, "99.4%", "PACE optimal (greedy 84.1%)", dark=True)
d.stat(s, 8.9, 3.45, 3.7, 1.5, "82.3%", "proved optimal by its bound")
d.stat(s, 8.9, 5.1, 3.7, 1.5, "0.62 ms", "median time (exact: 34 ms)")
d.credit(s, "1800 instances against the exact integer program (HiGHS)")
d.notes(s, "On 1800 instances, PACE matches the exact optimum in 99.4 percent, the greedy in 84.1. PACE never "
           "serves fewer users than the greedy and proves its own optimality in 82 percent, in under a millisecond.")

# ------------------------------------------------------------------ 21 results A regime
s = d.slide("When must APs move?", "VII · Results")
d.image(s, C / "h_regime.png", 0.7, 1.75, 7.6, 4.9)
d.stat(s, 8.7, 1.8, 3.9, 1.5, "80%", "solved without moving at 0.1 Gb/s", dark=True)
d.stat(s, 8.7, 3.45, 3.9, 1.5, "0%", "solved without moving at 2 Gb/s")
d.stat(s, 8.7, 5.1, 3.9, 1.5, "98.7%", "of escalations proved necessary")
d.notes(s, "At low demand Wi-Fi absorbs blocked users, and 80 percent of crowd changes need no movement. At two "
           "gigabits no snapshot is solved electronically, so APs must move. When TeraMove-H escalates, PACE's "
           "bound proves in 98.7 percent of cases that no association could have reached the target.")

# ------------------------------------------------------------------ 22 results B coverage
s = d.slide("All at once: coverage first drops", "VII · Results")
d.image(s, C / "move_coverage.png", 0.7, 1.75, 7.6, 4.9)
d.stat(s, 8.7, 1.8, 3.9, 1.5, "96% → 1%", "moves with a coverage dip", dark=True)
d.stat(s, 8.7, 3.45, 3.9, 1.5, "25.3 → 40.8%", "lowest coverage in a move")
d.stat(s, 8.7, 5.1, 3.9, 1.5, "× 1.04", "move duration")
d.credit(s, "Tier-4 moves of 30 crowds (chart); 240 moves (numbers)")
d.notes(s, "When all APs leave at once, each AP stops serving its old users before it reaches the new ones, so "
           "coverage first falls from 44 to 27 percent. SafeMove keeps it at its starting value in 99 percent "
           "of all 240 moves, and the move takes only 4 percent longer.")

# ------------------------------------------------------------------ 23 results B schedules
s = d.slide("Safe and fast, not safe or fast", "VII · Results")
d.image(s, C / "slide_schedules.png", 0.7, 1.9, 7.6, 4.7)
d.stat(s, 8.6, 1.8, 4.0, 1.5, "−18.5%", "outage vs all at once", dark=True)
d.stat(s, 8.6, 3.45, 4.0, 1.5, "−15.1%", "data lost in the move")
d.stat(s, 8.6, 5.1, 4.0, 1.5, "474 s", "one AP at a time (SafeMove 84 s)")
d.notes(s, "Moving one AP at a time or in waves keeps coverage but makes users wait several minutes for the new "
           "layout. SafeMove has the lowest outage and data loss among the safe schedules, at almost the speed "
           "of moving all APs at once.")

# ------------------------------------------------------------------ 24 results B power
s = d.slide("Same power saving, a third of the slowdown", "VII · Results")
d.image(s, C / "power_front.png", 0.7, 1.75, 7.4, 4.9)
d.stat(s, 8.5, 1.8, 4.1, 1.5, "25.1% / 3.1%", "RA-JPS: power saved / rate lost", dark=True)
d.stat(s, 8.5, 3.45, 4.1, 1.5, "25.6% / 8.8%", "uniform 3 dB margin")
d.text(s, 8.5, 5.2, 4.1, 1.5, "Sleep alone is free. In a move, a 3 dB margin loses 18.3% more data than TeraMove.", 17, DGREY)
d.notes(s, "A uniform margin keeps everyone covered but slows strong users down. RA-JPS saves the same quarter of "
           "network power for a third of the throughput loss. During the move the power rule matters as much as "
           "the schedule, so SafeMove keeps every user's full rate while APs travel.")

# ------------------------------------------------------------------ 25 results B energy
s = d.slide("Energy, handovers and crowd size", "VII · Results")
d.image(s, C / "slide_energy.png", 0.7, 1.9, 7.9, 4.8)
d.stat(s, 9.0, 1.8, 3.6, 1.45, "−22.1%", "energy per delivered bit", dark=True)
d.stat(s, 9.0, 3.4, 3.6, 1.45, "3.6 Gb", "handover cost vs 12.2 Tb outage")
d.stat(s, 9.0, 5.0, 3.6, 1.45, "66% → 12%", "power saved, small to dense crowd")
d.credit(s, "Assumed AP power: 2% PA efficiency, 2 W static (swept 1–20%, 0.5–5 W)")
d.notes(s, "Over a ten-minute crowd stay SafeMove uses 22 percent less energy per delivered bit. Handovers are "
           "cheap in bits. Savings are largest for small crowds, where many APs can sleep; dense crowds need more "
           "APs or bandwidth.")

# ------------------------------------------------------------------ 26 limitations
s = d.slide("Limitations and future work", "VIII · Conclusion")
d.text(s, 0.7, 1.8, 5.8, 0.5, "Limitations", 22, MGREY)
d.bullets(s, ["Crowd frozen during a move", "Assumed 300 GHz power values",
              "Line of sight only, full buffers", "Two separate simulators"], 0.7, 2.25, 5.8, 4.3, size=19)
d.text(s, 6.9, 1.8, 5.8, 0.5, "Future work", 22, MGREY)
d.bullets(s, ["Re-plan ESS at each crowd update", "SafeMove with Wi-Fi fallback in one system",
              "Search robust to sensing error", "Rail prototype with LiDAR"], 6.9, 2.25, 5.8, 4.3, size=19)
d.notes(s, "The main limits are a frozen crowd during the move, assumed hardware power values, a line-of-sight "
           "channel and two separate simulators. Next steps are re-planning during moves, one combined system, "
           "robust search and a hardware prototype.")

# ------------------------------------------------------------------ 27 conclusion
s = d.slide("Conclusion", "VIII · Conclusion")
d.stat(s, 0.7, 1.85, 3.8, 1.7, "99.4%", "optimal association (PACE)")
d.stat(s, 4.75, 1.85, 3.8, 1.7, "99%", "moves without a coverage dip", dark=True)
d.stat(s, 8.8, 1.85, 3.8, 1.7, "−22.1%", "energy per bit")
d.bullets(s, ["Q1: electronic steps solve most low-demand changes",
              "Q2: ESS keeps users served during moves, 1.04× time",
              "Q3: per-user targets save 25% power for 3% rate"], 0.7, 3.85, 11.9, 3.0, size=20)
d.notes(s, "To conclude: try cheap knobs first, schedule the moves, and measure throughput, not only coverage. "
           "PACE solves association almost always optimally, ESS keeps users served during moves, and RA-JPS "
           "saves a quarter of the power for a small loss of rate.")

# ------------------------------------------------------------------ 28 references
s = d.slide("References", "References")
refs = ["Bilgin, Ramezani, Akan, “Human blockage model for indoor THz communication,” IEEE ICC Workshops, 2019.",
        "Petrov et al., “Interference and SINR in mmWave and THz systems with blocking,” IEEE TWC, 2017.",
        "Kumar, Bhomia, Ranjan, Gupta, Baswade, “TeraMove: context-aware reconfiguration of indoor THz APs,” 2026.",
        "Kennedy, Eberhart, “Particle swarm optimization,” IEEE ICNN, 1995.",
        "Yates, “A framework for uplink power control in cellular radio systems,” IEEE JSAC, 1995.",
        "Yagiura, Ibaraki, Glover, “An ejection chain approach for the GAP,” INFORMS J. Computing, 2004.",
        "Ye et al., “User association for load balancing in HetNets,” IEEE TWC, 2013.",
        "Wu, Safari, Haas, “Access point selection for hybrid Li-Fi and Wi-Fi networks,” IEEE TCOM, 2017.",
        "Wang et al., “Sensor relocation in mobile sensor networks,” IEEE INFOCOM, 2005.",
        "Feng, Mao, Jiang, “Base station ON-OFF switching in 5G,” IEEE Wireless Commun., 2017.",
        "Kuhn, “The Hungarian method for the assignment problem,” Naval Res. Logist. Q., 1955.",
        "Images: Wikimedia Commons (Larry D. Moore, CC BY 4.0; Daniel L. Lu, CC BY 4.0)."]
d.text(s, 0.7, 1.8, 11.9, 5.0, refs, 14, DGREY, line=1.15)
d.notes(s, "The full list of references is in the report and in the two papers.")

# ------------------------------------------------------------------ 29 thank you
s = d.closing("Thank you", "Questions and discussion",
              ["Arpit Kumar (12340350)  ·  Saurav Gupta (12341940)",
               "Supervisor: Dr. Anand M. Baswade  ·  Department of CSE, IIT Bhilai"])
d.notes(s, "Thank you. We are happy to take questions.")

d.save(ROOT / "Presentation.pptx",
       title="SafeMove: User Association, Power Control and Move Scheduling for Movable Indoor THz Access Points",
       author="Arpit Kumar, Saurav Gupta")
print("slides:", len(d.prs.slides))
