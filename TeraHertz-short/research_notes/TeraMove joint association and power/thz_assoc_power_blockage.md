# THz/mmWave user association and power control under human blockage (indoor), for TeraMove extension

Scope note: TeraMove = indoor 32x20x3 m, 300 GHz, 14 MILP-placed APs, LiDAR crowd density map, expected 20 dB/body blockage, 4-tier PSO cascade (beam az/width, height, x/y move, Hungarian matching), max-RSS association, fixed 20 dBm, one shared 10 GHz channel. New paper adds joint association + power control / energy saving. Metadata (authors, venue, year, DOI) below was checked against Crossref or arXiv unless flagged "unverified".

## Q1 (priority). Has anyone combined indoor THz + crowd blockage + AP reconfiguration/movement + joint association + power control? Closest works and exact differences

### Takeaway
I found no paper that combines all five. Each close work has at most three of them. The nearest are: Saeidi/Tabassum/Alizadeh (TWC 2024), which does joint THz association + sub-band + power, but optimizes sum rate with static random blockers, no AP movement and no energy objective. Prabhakar et al. (arXiv, May 2026) does indoor THz/VLC with human blockage and minimizes power through AP on/off, but its APs are fixed and its users static. Liu & Blough (2020) do mmWave WLAN association with moving humans and mobile APs, but without power control and not at THz. The novelty claim stands if it is phrased as the full combination: sensed crowd-density map, AP geometric reconfiguration, joint association, and power/sleep control at THz.

### Cited Findings
Closest works, with what each lacks relative to TeraMove-H:

- **Saeidi, Tabassum, Alizadeh, "Molecular Absorption-Aware User Assignment, Spectrum, and Power Allocation in Dense THz Networks With Multi-Connectivity," IEEE TWC, vol. 23, pp. 16404-16420, 2024, DOI 10.1109/TWC.2024.3440888.** [Crossref/arXiv](https://arxiv.org/html/2408.03451)
  - Model: downlink, multi-BS, sub-bands within THz transmission windows (e.g., 0.448-0.531 THz), Nakagami-m, molecular absorption and beam squint.
  - Objective and constraints: maximize sum rate over association, sub-band, power and bandwidth.
  - Algorithm: association/sub-band step is an LP via total unimodularity (dual simplex); power allocation is centralized FP + bisection or distributed ADMM.
  - Blockage: per-link probability 1-e^(-eta d), a static random model.
  - Results: LP takes 0.127 s vs 2.447 s for branch and bound (B=15, S=20, N=30). Sum rate first rises with blocker density (less interference), then falls.
  - **Not done:** no energy efficiency, no AP sleep, no crowd mobility or density map, no AP reconfiguration, not indoor-specific. [arXiv html](https://arxiv.org/html/2408.03451)
- **Prabhakar, Neetu R.R., Bohara, "Energy-Efficient THz Sensing with Hybrid THz/VLC Communication Under Human Blockage Effects," arXiv:2605.23368, 22 May 2026 (no venue).** [arXiv](https://arxiv.org/html/2605.23368)
  - Model: 5x5x3 m room, 370 GHz, one THz sensing AP, one THz comm AP, 4 VLC APs. Human blockers follow a Matern hard-core process (lambda_B 2-8).
  - Problem: minimize total power, using a THz sensing/comm power split plus binary VLC AP activation, solved as a MILP with CVX/MOSEK.
  - Results: EE 4.7 vs 3.9 bps/J/Hz at N=4. The paper's own SE numbers are internally inconsistent.
  - **Not done:** fixed ceiling APs, no beam steering, no AP movement, static users, stochastic blockers rather than a density map.
- **Aboagye & Tabassum, "THz Network Placement and Mobility-Aware Resource Allocation for Indoor Hybrid THz/VLC Wireless Networks," IEEE TCOM, vol. 73, pp. 2554-2569, 2025, DOI 10.1109/TCOMM.2024.3476090.** [Crossref](https://api.crossref.org/works?query.bibliographic=THz+Network+Placement+and+Mobility-Aware+Resource+Allocation+Indoor+Hybrid+THz/VLC)
  - Described by the 2026 paper as indoor THz AP placement for uniform-rate coverage plus handover-aware EE resource allocation that considers blockage. [arXiv 2605.23368](https://arxiv.org/html/2605.23368)
  - I did not read its abstract or full text. It looks like one-shot planning-time placement, not crowd-reactive reconfiguration, but this needs checking. **This is the paper most likely to weaken a novelty claim, so check it first.**
- **Liu & Blough, "Blockage Robustness in Access Point Association for mmWave Wireless LANs with Mobility," IEEE LCN 2020, DOI 10.1109/LCN48667.2020.9314770.** [NSF PAR](https://par.nsf.gov/biblio/10322917)
  - Approach: multi-AP association in one room with fixed and moving human obstacles. It statically assigns primary and backup APs to maximize blockage robustness and balance load.
  - Results: near-dynamic-probing blockage tolerance, with better throughput and fairness.
  - **Not done:** no power control, mmWave rather than THz, no AP reconfiguration.
- **Liu, Jian, Sivakumar, Blough, "On the Potential Benefits of Mobile Access Points in mmWave Wireless LANs," IEEE LANMAN 2020, DOI 10.1109/LANMAN49260.2020.9153261.** [NSF PAR](https://par.nsf.gov/biblio/10322921)
  - Approach: APs on linear tracks indoors.
  - Result: "even 2 or 3 mobile APs can significantly outperform a much larger number of static APs."
  - **Not done:** a simulation study only, with no association or power optimization. **This is prior art for "AP movement against blockage," so TeraMove cannot claim AP mobility itself as new.**
- **Xu, Chen, Chen, Yang, Chaccour, Saad, Hong, "Joint Location, Bandwidth and Power Optimization for THz-Enabled UAV Communications," IEEE Commun. Lett., vol. 25, pp. 1984-1988, 2021, DOI 10.1109/LCOMM.2021.3064067.** [Crossref](https://api.crossref.org/works?query.bibliographic=Joint+location+bandwidth+power+THz-enabled+UAV)
  - Approach: THz AP position + power jointly, solved by alternating optimization for delay minimization (per [Saeidi et al. ref 10](https://arxiv.org/html/2408.03451)).
  - **Not done:** outdoor UAV, no human blockage, no multi-AP association.
- **Barghikar, Tabataba, Naderi Soorki, "Resource Allocation for mmWave-NOMA Communication through Multiple Access Points Considering Human Blockages," arXiv:2005.13182, 2020 (journal version unverified).** [arXiv](https://arxiv.org/abs/2005.13182)
  - Model: crowded venue, several mmWave APs, detailed in-venue human blockage model.
  - Problem: a sum-rate MINLP over user scheduling (MWCS heuristic), antenna allocation (simulated annealing) and power (DC programming).
  - Result: 23% better than OMA.
  - **Not done:** NOMA, mmWave, fixed APs, sum rate rather than energy.
- **Boulogeorgos et al., "Artificial Intelligence Empowered Multiple Access for URLLC THz Wireless Networks," arXiv:2208.08039, 2022.** [arXiv](https://arxiv.org/abs/2208.08039)
  - Approach: joint THz user association + resource allocation + blockage avoidance by a metaheuristic-ML framework.
  - Result: about 3 orders of magnitude lower association latency.
  - **Not done:** a magazine-style article with no power minimization and no AP movement.
- **Saeidi & Tabassum, "Resource Allocation in Cooperative Mid-band/THz Networks in the Presence of Mobility," arXiv:2509.23065, Sep 2025.** [arXiv](https://arxiv.org/abs/2509.23065)
  - Approach: joint association + hybrid beamforming under power budgets and QoS (FP + MM), plus handover-aware sum-rate and multi-objective sum-rate vs handover count.
  - **Not done:** sum rate rather than energy, no human crowd model, no AP movement.
- **Shafie, Yang, Han, "Multi-Connectivity for Indoor Terahertz Communication with Self and Dynamic Blockage," IEEE ICC 2020, DOI 10.1109/ICC40277.2020.9148716.** [arXiv](https://arxiv.org/pdf/2004.07469)
  - Approach: indoor 3D THz model with molecular absorption, self-blockage and moving-human blockage. It analyzes closest-LoS multi-connectivity (C-MC) vs reactive MC.
  - Results: C-MC gives a significant capacity gain, R-MC a marginal one. The paper also derives the optimal AP density.
  - **Not done:** analysis only, with no power or association optimization.
- **Singh & Sicker, "Ultra-dense Low Data Rate (UDLD) Communication in the THz," arXiv:2009.10674, 2020.** Indoor THz D2D with multi-agent RL under mobility. Not AP-centric, no power minimization. [arXiv](https://arxiv.org/abs/2009.10674)

### Inferences
- The defensible novelty is the combination plus the coupling. The crowd-density-map expected blockage enters the association/power problem directly, and the association/power layer is nested with or ordered against AP geometric reconfiguration (beam, height, x/y). No surveyed work couples geometric AP reconfiguration with association and power. Works that move APs (Liu LANMAN 2020; Xu CL 2021) either do not optimize association/power or are not indoor/blockage-aware. Works that optimize association/power (Saeidi TWC 2024; Barghikar 2020; Prabhakar 2026) keep APs fixed.
- The energy angle is also thin at THz. The only indoor THz + human blockage + power-minimization paper (Prabhakar 2026) switches VLC APs, not THz APs. Its THz side has one comm AP.
- Claims to avoid:
  - "first to move APs against blockage" (Liu et al. LANMAN 2020 prior art).
  - "first joint THz association + power" (Saeidi TWC 2024).
  - "first blockage-aware association" (Liu & Blough LCN 2020; Sopin TVT 2022).
  - "first sensing-aided association" (Charan TVT 2021; Fondo-Ferreiro 2024).

### Gaps
- I did not read the full text of Aboagye & Tabassum TCOM 2025. Confirm whether its "placement" is static planning or adaptive, and whether it models human blockage and power.
- No exhaustive IEEE Xplore search for "movable antenna" or "reconfigurable AP" THz power papers (2024-2026). The movable-antenna literature could hold a close work.

## Q2. THz user association papers: problem, model, algorithm, results

### Takeaway
THz association work splits into three groups: RF/THz coexistence load balancing, absorption-aware joint association/sub-band/power, and reliability-driven association (VR, IRS). Almost all of it is outdoor or stochastic. All of it optimizes rate, load or reliability, and none optimizes energy with geometric AP control.

### Cited Findings
- **Boulogeorgos, Goudos, Alexiou, "Users Association in Ultra Dense THz Networks," IEEE SPAWC 2018, DOI 10.1109/SPAWC.2018.8445950.** Maximizes total throughput with a grey wolf optimizer, accounting for antenna directivity and minimum-rate constraints. [Crossref](https://api.crossref.org/works?query.bibliographic=Users+association+in+ultra+dense+THz+networks); [Hassan et al. related work](https://arxiv.org/html/2008.06160)
- **Hassan, Hossan, Tabassum, "User Association in Coexisting RF and TeraHertz Networks in 6G," IEEE CCECE 2020, DOI 10.1109/CCECE47787.2020.9255737.**
  - Model: 300 GHz with k_a = 0.0016 m^-1, LoS only, no blockage.
  - Algorithms: LSTD (minimizes load standard deviation) and RBL (redistributes load from overloaded BSs). Both beat max-SINR, which overloads macro BSs. [arXiv](https://arxiv.org/html/2008.06160)
- **Sayehvand & Tabassum, "Interference and Coverage Analysis in Coexisting RF and Dense TeraHertz Wireless Networks," IEEE WCL, vol. 9, pp. 1738-1742, 2020, DOI 10.1109/LWC.2020.3003221.** [Crossref](https://api.crossref.org/works?query.bibliographic=Interference+and+coverage+analysis+coexisting+RF+dense+terahertz)
- **Hossan & Tabassum, "Mobility-Aware Performance in Hybrid RF and Terahertz Wireless Networks," IEEE TCOM, vol. 70, pp. 1376-1390, 2022, DOI 10.1109/TCOMM.2021.3137834.** [Crossref](https://api.crossref.org/works?query.bibliographic=Mobility-aware+performance+hybrid+RF+terahertz)
- **Sopin, Moltchanov, Daraseliya, Koucheryavy, Gaidamaka, "User Association and Multi-Connectivity Strategies in Joint Terahertz and Millimeter Wave 6G Systems," IEEE TVT, vol. 71, pp. 12765-12781, 2022, DOI 10.1109/TVT.2022.3195607.**
  - Model: blockage + UE micromobility.
  - Results: for blocker density lambda_B <= 0.1 /m^2, accept sessions that would be in outage when blocked. Above 0.1 /m^2, accept only sessions that stay up when blocked. THz/mmWave multi-connectivity cuts session loss probability by 0.1-0.4. [arXiv](https://arxiv.org/abs/2206.03108)
- **Saeidi, Tabassum, Alizadeh, TWC 2024** (details in Q1). [arXiv](https://arxiv.org/html/2408.03451)
- **Han, Gao, Yang, Jornet, "Molecular Absorption Effect: A Double-Edged Sword of Terahertz Communications," IEEE Wireless Commun., vol. 30, pp. 140-146, 2023, DOI 10.1109/MWC.016.2100704.** Absorption also suppresses interference. Over some BS densities this benefit can outweigh the signal loss. [Crossref](https://api.crossref.org/works?query.bibliographic=Molecular+absorption+effect+double-edged+sword); [ComSoc Best Readings](https://www.comsoc.org/publications/best-readings/terahertz-communications)
- **Chaccour, Naderi Soorki, Saad, Bennis, Popovski, Debbah, "Seven Defining Features of Terahertz (THz) Wireless Systems: A Fellowship of Communication and Sensing," IEEE COMST, vol. 24, no. 2, pp. 967-993, 2022, DOI 10.1109/COMST.2022.3143454.** Its features include quasi-opticality, THz-tailored architectures, synergy with lower bands, joint sensing and communication, and real-time network optimization. [ar5iv](https://ar5iv.labs.arxiv.org/html/2102.07668)
- **Chaccour et al., "Risk-Based Optimization of Virtual Reality over Terahertz Reconfigurable Intelligent Surfaces," IEEE ICC 2020, DOI 10.1109/ICC40277.2020.9149411.** RIS-to-VR-user association with an EVaR risk measure, Lyapunov queue control and RNN-based RL. [ar5iv](https://ar5iv.labs.arxiv.org/html/2002.09052)
- **Chaccour et al., "Can Terahertz Provide High-Rate Reliable Low-Latency Communications for Wireless VR?," IEEE IoT J., vol. 9, pp. 9712-9729, 2022, DOI 10.1109/JIOT.2022.3142674.** [Crossref](https://api.crossref.org/works?query.bibliographic=Can+terahertz+provide+high-rate+reliable+low-latency+communications+wireless+VR)
- **Boulogeorgos, Alexiou, Merkle et al., "Terahertz Technologies to Deliver Optical Network Quality of Experience in Wireless Systems Beyond 5G," IEEE ComMag, vol. 56, no. 6, pp. 144-151, 2018, DOI 10.1109/MCOM.2018.1700890.** An architecture paper on THz links with more than 50 GHz bandwidth integrated into optical networks (TERRANOVA). It is not an association algorithm. [arXiv](https://arxiv.org/pdf/1803.09060); [Peeref](https://www.peeref.com/works/5327499)
- **Moldovan, Karunakaran, Akyildiz, Gerstacker, "Coverage and Achievable Rate Analysis for Indoor Terahertz Wireless Networks," IEEE ICC 2017, DOI 10.1109/ICC.2017.7996402.** Uses a single-frequency network plus frequency-division scheduling. Coverage rises from 25% with 1 AP to 95% with 20 APs at 1 W output, and the paper gives AP density guidelines. [PDF](https://ianakyildiz.com/bwn/papers/2017/IndoorTHz.pdf)
- **IRS-aided THz association, metadata unverified:**
  - arXiv:2401.15028, matching theory. [arXiv](https://arxiv.org/html/2401.15028)
  - arXiv:2402.00995, a joint device-IRS association + water-filling power MINLP for industrial IoT. [arXiv](https://arxiv.org/html/2402.00995)

### Inferences
- At 300 GHz indoors, absorption is negligible: 0.0016 m^-1 is about 0.007 dB/m, roughly 0.2 dB over 30 m ([Hassan et al.](https://arxiv.org/html/2008.06160)). So DAMC/absorption-aware sub-band and power ideas give little leverage for TeraMove's single 10 GHz channel at 300 GHz. Blockage and co-channel interference dominate. This argues for blockage/interference-aware joint association and power rather than absorption-aware allocation.

### Gaps
- I could not find a verifiable "Lyu, Han, hybrid THz/mmWave matching-theory association" paper and found no reliable source for it. The closest matching-theory THz association works are the IRS-aided arXiv works above.
- I did not find any Moldovan THz association paper beyond ICC 2017.

## Q3. Blockage-aware association, multi-connectivity, proactive/sensing-aided handover; indoor human-body blockage models

### Takeaway
The standard tools are multi-connectivity (Petrov JSAC 2017; Shafie ICC 2020), static primary/backup assignment (Liu & Blough 2020), and sensing-aided predictive handover (Charan TVT 2021; Fondo-Ferreiro 2024; Kim ComMag 2026 at 300 GHz). None of them co-optimizes transmit power or AP sleep. The 20 dB per-body figure TeraMove uses is consistent with the literature.

### Cited Findings
- **Petrov et al., "Dynamic Multi-Connectivity Performance in Ultra-Dense Urban mmWave Deployments," IEEE JSAC, vol. 35, pp. 2038-2055, 2017, DOI 10.1109/JSAC.2017.2720482.** Urban, with dynamic human blockage. The group models human LoS occlusion as about 20 dB on average. A companion study finds the largest relative gains for multi-connectivity degree up to 4. [Crossref](https://api.crossref.org/works?query.bibliographic=Dynamic+multi-connectivity+performance+ultra-dense+urban+mmWave); [TUNI PDF](https://trepo.tuni.fi/bitstream/10024/126789/1/On_the_Degree_of_Multi_Connectivity_in_5G_2018.pdf)
- **Petrov, Komarov, Moltchanov, Jornet, Koucheryavy, "Interference and SINR in Millimeter Wave and Terahertz Communication Systems With Blocking and Directional Antennas," IEEE TWC, vol. 16, pp. 1791-1808, 2017, DOI 10.1109/TWC.2017.2654351.** [Crossref](https://api.crossref.org/works?query.bibliographic=Interference+and+SINR+millimeter+wave+terahertz+blocking+directional)
- **Shafie, Yang, Durrani, Zhou, Han, Juntti, "Coverage Analysis for 3D Terahertz Communication Systems," IEEE JSAC, vol. 39, no. 6, pp. 1817-1832, 2021, DOI 10.1109/JSAC.2021.3071840.** Indoor 3D model with self-blockage, moving humans and walls. Ignoring device heights substantially underestimates coverage. [Oulu repo](https://oulurepo.oulu.fi/handle/10024/29958)
- **Tang et al., arXiv:2410.04681 (2024) and arXiv:2601.21303 (2026).** Indoor 3D THz, PPP APs, nearest-LoS association, human blockers as cylinders, FTR fading. The optimal AP density depends on UE location and room size. Pointing error degrades coverage, and bigger arrays alone do not fix it. [arXiv](https://arxiv.org/abs/2410.04681); [arXiv](https://arxiv.org/abs/2601.21303)
- **Charan, Alrabeiah, Alkhateeb, "Vision-Aided 6G Wireless Communications: Blockage Prediction and Proactive Handoff," IEEE TVT, vol. 70, pp. 10193-10208, 2021, DOI 10.1109/TVT.2021.3104219.** CNN+GRU on camera frames and beams. Blockage prediction is about 90% accurate and proactive handoff about 87%. On real data (DeepSense 6G) accuracy is about 90% at 0.1 s and about 80% at 1 s horizons. [arXiv](https://ar5iv.labs.arxiv.org/html/2102.09527); [arXiv 2203.01907](https://arxiv.org/abs/2203.01907)
- **Fondo-Ferreiro et al., "Learning-based visibility prediction for terahertz communications in 6G networks," Computer Communications, vol. 228, 107956, 2024, DOI 10.1016/j.comcom.2024.107956.** An NN predicts user-AP visibility and a threshold triggers AP reselection. RSS-based handover is inadequate against THz hard blockage. [arXiv](https://arxiv.org/abs/2501.06637)
- **Kim, Takada et al., "THz Channels for Short-Range Mobile Networks: Multipath Channel Behavior and Human Body Shadowing Effects," IEEE ComMag, vol. 64, no. 1, Jan 2026, DOI 10.1109/MCOM.001.2400694.** 300 GHz measurements, with motion capture used to predict body shadowing for proactive path scheduling. [arXiv](https://arxiv.org/abs/2412.13967)
- **Human blockage models:**
  - MacCartney, Deng, Sun, Rappaport, "Millimeter-Wave Human Blockage at 73 GHz with a Simple Double Knife-Edge Diffraction Model and Extension for Directional Antennas," IEEE VTC-Fall 2016, DOI 10.1109/VTCFall.2016.7881087.
  - MacCartney, Rappaport, Rangan, "Rapid Fading Due to Human Blockage in Pedestrian Crowds at 5G Millimeter-Wave Frequencies," IEEE GLOBECOM 2017, DOI 10.1109/GLOCOM.2017.8254900. [Crossref](https://api.crossref.org/works?query.bibliographic=Rapid+fading+human+blockage+pedestrian+crowds)
  - A 60 GHz measurement study reports typical body attenuation of about 20 dB. [ar5iv 1811.06139](https://ar5iv.labs.arxiv.org/html/1811.06139)
  - Earlier measurements found double knife-edge suitable at both 60 and 300 GHz. [CORE](https://core.ac.uk/download/193651529.pdf)
- **Kumar, Kaleva, Tolli, "Blockage-Aware Reliable mmWave Access via Coordinated Multi-Point Connectivity," IEEE TWC, vol. 20, pp. 4238-4252, 2021, DOI 10.1109/TWC.2021.3057227.** [Crossref](https://api.crossref.org/works?query.bibliographic=Blockage-aware+reliable+mmWave+access+coordinated+multi-point)

### Inferences
- TeraMove's LiDAR density map is a sensing-aided blockage prior in the line of Charan 2021, Fondo-Ferreiro 2024 and Kim 2026. Those works use it only for handover or beam/path decisions, not for association-plus-power energy optimization or AP repositioning.

### Gaps
- I did not verify the specific Jacob/Kurner 300 GHz human-blockage papers by title. The CORE paper attributes the "double knife-edge works at 300 GHz" result to an earlier reference that I did not resolve.

## Q4. THz power allocation/control: absorption-aware, energy-efficient, sleep, EMF limits

### Takeaway
THz power allocation work is rate-centric:
- distance-aware and multi-carrier allocation (Han & Akyildiz)
- sub-band and power allocation (Shafie; Saeidi)
- EE NOMA (Zhang TCOM 2021)

THz AP sleep is only suggested in surveys. ICNIRP 2020 applies up to and including 300 GHz and does not bind ceiling APs at 20 dBm unless gain is very high or Tier 3 brings an AP close to heads.

### Cited Findings
- **Han & Akyildiz:**
  - "Distance-Aware Bandwidth-Adaptive Resource Allocation for Wireless Systems in the Terahertz Band," IEEE TTHz, vol. 6, no. 4, pp. 541-553, 2016, DOI 10.1109/TTHZ.2016.2569460.
  - "Distance-aware multi-carrier (DAMC) modulation in Terahertz Band communication," IEEE ICC 2014, pp. 5461-5467, DOI 10.1109/ICC.2014.6884190.
  - DAMC gives high-absorption sub-bands to near users. Its optimality for sum rate is open, and it only applies within one transmission window. [Crossref](https://api.crossref.org/works?query.bibliographic=Distance-aware+bandwidth-adaptive+resource+allocation+terahertz); [arXiv 2208.03618](https://arxiv.org/pdf/2208.03618)
- **Shafie, Yang, Han, Jornet, "Novel spectrum allocation among multiple transmission windows for terahertz communication systems," IEEE TVT, vol. 71, no. 12, pp. 13415-13421, 2022.** [Saeidi refs](https://arxiv.org/html/2408.03451)
- **Shafie et al., "Spectrum allocation with adaptive sub-band bandwidth for terahertz communication systems," IEEE TCOM, vol. 70, no. 2, pp. 1407-1422.** The citing paper says "Feb. 2021", but vol. 70 corresponds to 2022, so the date is inconsistent. [Saeidi refs](https://arxiv.org/html/2408.03451)
- **Zhang, Duan, Long, Leung, "Energy Efficient Resource Allocation in Terahertz Downlink NOMA Systems," IEEE TCOM, vol. 69, pp. 1375-1384, 2021, DOI 10.1109/TCOMM.2020.3037597.** EE maximization with matching theory + ADMM (per Saeidi's summary). [Crossref](https://api.crossref.org/works?query.bibliographic=Energy+efficient+resource+allocation+terahertz+downlink+NOMA)
- **Zhang, Zhang, Long, "Energy efficient resource allocation in cache based terahertz vehicular networks: A mean-field game approach," IEEE TVT, vol. 70, no. 6, pp. 5275-5285, 2021.** [Saeidi refs](https://arxiv.org/html/2408.03451)
- **Polese, Jornet, Melodia, Zorzi, "Toward End-to-End, Full-Stack 6G Terahertz Networks" (venue unverified).** THz BSs should quickly turn off main radio functions when no users are connected. This needs neighbor coordination, and standby connectivity with directional links is hard. [arXiv 2005.07989](https://arxiv.org/pdf/2005.07989)
- **ICNIRP 2020 (Health Physics 118(5), 2020), general public, verified from the PDF tables:** [ICNIRP PDF](https://www.icnirp.org/cms/upload/publications/ICNIRPrfgdl2020.pdf)
  - Whole-body incident power density reference level, 2-300 GHz: 10 W/m^2, averaged over 30 min.
  - Local incident reference level, 6-300 GHz: 55/f_G^0.177 W/m^2, which is 20 W/m^2 at 300 GHz, over 4 cm^2 and 6 min. Above 30 GHz the 1 cm^2 average is capped at 2x that value.
  - Local absorbed-power-density basic restriction: 20 W/m^2 (occupational 100 W/m^2).
  - The guidelines cover 100 kHz to 300 GHz, so 300 GHz is the upper boundary.

### Inferences
- **EMF check (my calculation):** S = EIRP/(4 pi d^2), so d_min = sqrt(EIRP/(4 pi S_lim)).
  - At 20 dBm with 30 dBi gain (EIRP = 100 W): d_min is about 0.63 m for the 20 W/m^2 local limit and about 0.89 m for the 10 W/m^2 whole-body limit.
  - At 40 dBi gain (EIRP = 1 kW): about 2.0 m and 2.8 m.
  - So a ceiling AP at about 3 m serving users at about 1-1.5 m is compliant unless gain is very high or Tier 3 lowers APs. An EMF constraint is cheap to add as a per-AP EIRP cap that depends on height. Few THz association papers include one, which is a small differentiator.

### Gaps
- No THz-specific paper found that jointly does association + AP sleep + power control. The idea is mentioned only in surveys.
- Exact Han & Akyildiz power-allocation formulation not extracted.

## Q5. Power consumption at sub-THz/300 GHz: how much can sleep vs power control save?

### Takeaway
Under the classic linear BS power model, radiated power at 20 dBm is a small fraction of input power. In that model sleep saves about 40% per AP while backing off to 10 dBm saves about 5%. At 300 GHz, however, PA efficiency is below 5%. If transmit power is reduced by switching off PA or array elements, power control can therefore matter more than at sub-6 GHz. The paper should model both P_static and a PA-efficiency term.

### Cited Findings
- **EARTH model, Auer et al., "How much energy is needed to run a wireless network?," IEEE Wireless Commun., vol. 18, pp. 40-49, 2011, DOI 10.1109/MWC.2011.6056691.** [Crossref](https://api.crossref.org/works?query.bibliographic=How+much+energy+is+needed+to+run+a+wireless+network+Auer)
  - Form: P_in = N_TRX (P0 + Delta_p P_out), and N_TRX P_sleep at zero load.
  - Parameters as reproduced in a secondary source: pico P0 = 6.8 W, Delta_p = 4.0, Pmax = 0.13 W, P_sleep = 4.3 W. Femto P0 = 4.8 W, Delta_p = 8.0, Pmax = 0.05 W, P_sleep = 2.9 W. [arXiv 1901.10021](https://arxiv.org/pdf/1901.10021)
- **300 GHz CMOS power numbers:**
  - 40 nm CMOS 300 GHz-band 80 Gb/s transceiver (IEEE JSSC 2019): TX saturates at -1.6 dBm and draws about 890 mW DC in TX mode. [IEEE Xplore](https://ieeexplore.ieee.org/document/8869897)
  - 40 nm CMOS 300 GHz TX front end: about 0.5 mW out at 205.8 mW DC, with PA PAE of 2.3% at 150 GHz. [IJECE](https://ijece.iaescore.com/index.php/IJECE/article/view/7768)
  - Balanced-doubler front end: 72.9 mW DC for about -12 dBm, PAE 4.3%. [VNU eprint](https://eprints.uet.vnu.edu.vn/eprints/cgi/export/eprint/2926/BibTeX/SisLab-eprint-2926.bib)
- **Skrimponis et al., "Towards Energy Efficient Mobile Wireless Receivers Above 100 GHz," IEEE Access, vol. 9, pp. 20704-20716, 2021, DOI 10.1109/ACCESS.2020.3044849.** A fully digital 140 GHz receiver. Optimized components cut power by 70-80%, to under 2 W of RF power. [DOAJ](https://doaj.org/article/32c4eebb8a0a4b8b93c335e4420f90e6)
- A 140 GHz deployment study finds the transmitter often dominates sub-THz power. [themoonlight review](https://www.themoonlight.io/review/impact-of-deployment-on-energy-efficiency-of-sub-thz-transmission)

### Inferences
- **Worked numbers (my calculation, EARTH pico class, per transceiver):**
  - 20 dBm (0.1 W): 6.8 + 4.0 x 0.1 = 7.2 W.
  - 10 dBm: 6.84 W, a 5% saving.
  - Sleep: 4.3 W, a 40% saving.
  - So under EARTH-like models, association that empties APs and sleeps them dominates per-AP power control. With 14 APs, each slept AP saves about 3 W against about 0.36 W for a 10 dB backoff.
- **300 GHz caveat (my inference):** with about 0.1-4% DC-to-RF efficiency, 20 dBm radiated requires several W of PA DC through many combined elements. If power control switches off sub-arrays, DC scales roughly with output, so power control is no longer negligible. The paper should state its power model explicitly: P_AP = P_static + P_out/eta_PA, with P_sleep < P_static and eta_PA of a few %. It should also report results for both regimes.

### Gaps
- I found no published, validated AP-level power model (static + PA + sleep) for a 300 GHz indoor AP. Parameters will have to be assumed and justified from circuit papers.
- The Kanhere/Rappaport energy-per-bit comparison of 28 GHz and 140 GHz was seen only in a search snippet, so I did not verify it.

## Q6. Joint association + beamforming/power in mmWave (60 GHz WLAN onward)

### Takeaway
mmWave joint association has mature dual-decomposition, auction and Markov-approximation tools for load balancing and sum rate, with power allocation included in the following:
- Athanasiou TON 2015
- Xu/Ghadikolaei/Fischione TWC 2019
- Liu/Chen/Yu/Li TCOM 2019

None of them handles AP repositioning or energy-minimizing sleep under crowd blockage.

### Cited Findings
- **Athanasiou, Weeraddana, Fischione, Tassiulas, "Optimizing Client Association for Load Balancing and Fairness in Millimeter-Wave Wireless Networks," IEEE/ACM ToN, vol. 23, no. 3, pp. 836-850, 2015, DOI 10.1109/TNET.2014.2307918.** The arXiv title is "Optimizing Client Association in 60 GHz Wireless Access Networks". A distributed algorithm based on Lagrangian duality and subgradients, asymptotically optimal as clients grow. The CAMAD 2014 companion (DOI 10.1109/CAMAD.2014.7033246) maps the problem to min-cost flow and solves it with auctions. [arXiv](https://arxiv.org/pdf/1301.2723); [Crossref](https://api.crossref.org/works?query.bibliographic=Optimizing+client+association+60+GHz+Athanasiou)
- **Xu, Ghadikolaei, Fischione, "Adaptive Distributed Association in Time-Variant Millimeter Wave Networks," IEEE TWC, vol. 18, pp. 459-472, 2019, DOI 10.1109/TWC.2018.2881705.** Auction-based. [Crossref](https://api.crossref.org/works?query.bibliographic=Adaptive+distributed+association+time-variant+millimeter+wave)
- **Liu, Chen, Yu, Li, "Joint User Association and Resource Allocation for Multi-Band Millimeter-Wave Heterogeneous Networks," IEEE TCOM, vol. 67, pp. 8502-8516, 2019, DOI 10.1109/TCOMM.2019.2943158.** Joint association + power via Lagrangian dual decomposition + Newton-Raphson for single-band access, and Markov approximation for multi-band. [Hassan et al. refs](https://arxiv.org/html/2008.06160)
- **Liu, Yu, Li, "User Association for Ultra-Dense mmWave Networks With Multi-Connectivity: A Multi-Label Classification Approach," IEEE WCL, vol. 8, pp. 1579-1582, 2019, DOI 10.1109/LWC.2019.2928547.** [Crossref](https://api.crossref.org/works?query.bibliographic=Dynamic+multi-connectivity+performance+ultra-dense+urban+mmWave)
- **Firyaguna, Kibilda, Galiotto, Marchetti, "Performance Analysis of Indoor mmWave Networks With Ceiling-Mounted Access Points," IEEE TMC, vol. 20, pp. 1940-1950, 2021, DOI 10.1109/TMC.2020.2972282.** Low AP density leads to NLoS losses and high density to interference, which is the basic motive for AP on/off. [ar5iv](https://ar5iv.labs.arxiv.org/html/1705.09616)

### Inferences
- The TeraMove-H association/power layer can reuse Liu TCOM 2019-style dual decomposition, or treat association as an assignment/LP that Saeidi shows is totally unimodular. The Hungarian matching TeraMove already uses also fits this. The new part is the expected-blockage SINR from the density map and the sleep/static-power term.

### Gaps
- I did not find a mmWave paper doing joint association + beamwidth + power + AP sleep under human crowd blockage.
