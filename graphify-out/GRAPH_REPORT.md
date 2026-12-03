# Graph Report - APSO_SIM_Thz  (2026-12-03)

## Corpus Check
- Large corpus: 342 files · ~2,987,051 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 895 nodes · 2853 edges · 39 communities (24 shown, 15 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 100 edges (avg confidence: 0.82)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- TeraMove-H Association
- Experiment Harness
- Baselines & Eval Runner
- Antenna & Channel Models
- Interactive Placement UI
- Paper Asset Generation
- Throughput & Power Metrics
- CHSR Environment & Reassign
- Comparison Plot Scripts
- React Dashboard
- Power Gain Matrix & Tests
- Stats & Paper Figures
- APSO Optimizer & Fitness
- Extension Results Questions
- Extension Config & Energy
- Greedy Seed & Physics
- Extension Results Tables
- Smart Transit Moves
- Joint Power-Sleep (JPS)
- SINR & Coverage Core
- FastAPI Simulation API
- Extension Paper Figures
- Visualization & CLI
- Results Digest I/O
- IEEEtran (root)
- IEEEtran (paper)
- IEEEtran (ext paper)
- IEEEtran (THz-short)
- IEEEtran (overleaf)
- Throughput Headline Numbers
- IEEEtran (teramove_paper)
- Ext Paper Build Script
- Short Paper Build Script

## God Nodes (most connected - your core abstractions)
1. `calculate_sinr()` - 61 edges
2. `apso_optimize()` - 42 edges
3. `gen_walls()` - 36 edges
4. `hungarian_reassign()` - 36 edges
5. `compute_total_movement()` - 34 edges
6. `generate_human_density()` - 29 edges
7. `commission()` - 25 edges
8. `gain_matrix()` - 23 edges
9. `density()` - 22 edges
10. `fmt()` - 21 edges

## Surprising Connections (you probably didn't know these)
- `simulate()` --indirect_call--> `walls()`  [INFERRED]
  api.py → teramove_eval/make_assets.py
- `fit()` --indirect_call--> `walls()`  [INFERRED]
  chsr_sim/baselines.py → teramove_eval/make_assets.py
- `on_click()` --indirect_call--> `walls()`  [INFERRED]
  chsr_sim/interactive.py → teramove_eval/make_assets.py
- `animate()` --indirect_call--> `walls()`  [INFERRED]
  generate_video.py → teramove_eval/make_assets.py
- `get_environment()` --indirect_call--> `walls()`  [INFERRED]
  api.py → teramove_eval/make_assets.py

## Import Cycles
- None detected.

## Communities (39 total, 15 thin omitted)

### Community 0 - "TeraMove-H Association"
Cohesion: 0.05
Nodes (68): assoc_check(), pf_reassign(), admit(), airtime(), _augment(), _augment1(), _count(), _dual_value() (+60 more)

### Community 1 - "Experiment Harness"
Cohesion: 0.06
Nodes (46): commission(), fit(), empty_crowd(), pmap(), polish(), rng_for(), strip(), _assoc_task() (+38 more)

### Community 2 - "Baselines & Eval Runner"
Cohesion: 0.08
Nodes (43): ga_optimize(), nearest_neighbour_assign(), standard_pso_optimize(), greedy_seed(), cascade(), commissioned(), _conv_task(), coverage() (+35 more)

### Community 3 - "Antenna & Channel Models"
Cohesion: 0.07
Nodes (31): ap_main_gain_dbi(), ap_main_gain_lin(), db2lin(), lin2db(), ue_main_lobe_halfangle_deg(), fspl_db(), _link_geometry(), self_block_mask() (+23 more)

### Community 4 - "Interactive Placement UI"
Cohesion: 0.09
Nodes (22): _draw_walls(), interactive_place_humans(), on_click(), _redraw(), draw_aps(), draw_walls_filled(), draw_walls_outline(), generate_fig1_static_heatmap() (+14 more)

### Community 5 - "Paper Asset Generation"
Cohesion: 0.14
Nodes (32): get_environment(), ci(), density_cmp(), f1(), fig_static(), macro(), pfmt(), pval() (+24 more)

### Community 6 - "Throughput & Power Metrics"
Cohesion: 0.09
Nodes (19): network_power(), cap_margin_db(), cap_sinr(), jain(), keep_target(), link_rate(), metrics(), MoveRates (+11 more)

### Community 7 - "CHSR Environment & Reassign"
Cohesion: 0.17
Nodes (16): get_step_coverage(), gen_walls(), generate_human_density(), compute_total_movement(), hungarian_reassign(), evaluate_config(), evaluate_run_apso(), evaluate_config() (+8 more)

### Community 8 - "Comparison Plot Scripts"
Cohesion: 0.09
Nodes (21): _avg_trace(), _bars2(), ci(), fig_avg_trace(), fig_crowd_levels(), fig_crowd_map(), fig_dip_cdf(), fig_energy() (+13 more)

### Community 9 - "React Dashboard"
Cohesion: 0.09
Nodes (25): dependencies, react@^18.2.0, react-dom@^18.2.0, recharts@^3.10.1, devDependencies, @types/react@^18.2.15, @types/react-dom@^18.2.7, vite@^4.4.5 (+17 more)

### Community 10 - "Power Gain Matrix & Tests"
Cohesion: 0.15
Nodes (17): gain_matrix(), with_powers(), yates(), per_ap_sum(), test_at_most_one_ap_reaches_threshold(), test_gain_matrix_matches_simulator(), test_jps_never_lowers_coverage(), test_rate_aware_jps() (+9 more)

### Community 11 - "Stats & Paper Figures"
Cohesion: 0.22
Nodes (20): mean_ci(), wilcoxon_p(), assoc(), by(), convergence(), draw_walls(), fig_layout(), fmt() (+12 more)

### Community 12 - "APSO Optimizer & Fitness"
Cohesion: 0.11
Nodes (15): fit(), apso_optimize(), compute_fitness(), decode_routers(), _keep_by_sampling(), _sinr(), test_cache_follows_density_content_not_identity(), test_compass_azimuth() (+7 more)

### Community 13 - "Extension Results Questions"
Cohesion: 0.12
Nodes (15): pct(), _reading_levels(), _reading_sentinel(), _reading_sweep(), rel(), table_thr_assoc(), table_thr_jps(), table_thr_levels() (+7 more)

### Community 14 - "Extension Config & Energy"
Cohesion: 0.12
Nodes (8): event_energy(), ap_row(), coverage(), density_key(), _ess(), _frac(), layout_at(), moving()

### Community 15 - "Greedy Seed & Physics"
Cohesion: 0.14
Nodes (13): _candidates(), greedy_layout(), walls_to_array(), _apply_router_gain_jit(), _compute_single_router_static_data(), _compute_sinr_map_jit(), dbm_to_mw(), _link_keep_jit() (+5 more)

### Community 16 - "Extension Results Tables"
Cohesion: 0.21
Nodes (18): energies(), fmt(), summary(), table_density(), table_energy(), table_energy_sweep(), sav(), table_handover() (+10 more)

### Community 17 - "Smart Transit Moves"
Cohesion: 0.16
Nodes (6): test_smart_transit(), _grid(), Move, simulate(), _wave_min(), waves()

### Community 18 - "Joint Power-Sleep (JPS)"
Cohesion: 0.17
Nodes (11): jps(), serve(), event(), instant_handovers(), jps_summary(), sentinel_summary(), test_earliest_safe(), durations() (+3 more)

### Community 19 - "SINR & Coverage Core"
Cohesion: 0.23
Nodes (6): snap_phi(), calculate_sinr(), create_animation(), animate(), run_simulation_sequence(), greedy_set_cover_optimize()

### Community 20 - "FastAPI Simulation API"
Cohesion: 0.18
Nodes (8): Point, RouterState, run_manual(), run_random(), RunRequest, simulate(), SimulationRequest, generate_density_from_points()

### Community 21 - "Extension Paper Figures"
Cohesion: 0.16
Nodes (8): thr_energy(), bars2(), fig_bars(), fig_front(), fig_move(), mean_trace(), save(), th()

### Community 22 - "Visualization & CLI"
Cohesion: 0.35
Nodes (8): generate_density_from_interactive_points(), plot_ap_placement(), plot_density_map(), plot_environment(), plot_room_scenario(), plot_sinr_map(), main(), main()

### Community 24 - "Results Digest I/O"
Cohesion: 0.29
Nodes (5): load(), save(), digest(), results_digest(), test_coverage_results_unchanged()

## Knowledge Gaps
- **12 isolated node(s):** `insert`, `update`, `insert`, `update`, `insert` (+7 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 297 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `calculate_sinr()` connect `SINR & Coverage Core` to `Baselines & Eval Runner`, `Interactive Placement UI`, `Paper Asset Generation`, `CHSR Environment & Reassign`, `Power Gain Matrix & Tests`, `APSO Optimizer & Fitness`, `Greedy Seed & Physics`, `FastAPI Simulation API`, `Visualization & CLI`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **What connects `insert`, `update`, `insert` to the rest of the system?**
  _12 weakly-connected nodes found - possible missing edges._
- **Should `TeraMove-H Association` be split into smaller, more focused modules?**
  _Cohesion score 0.05115830115830116 - nodes in this community are weakly interconnected._
- **Why does `commission()` connect `Experiment Harness` to `Results Digest I/O`, `TeraMove-H Association`, `Stats & Paper Figures`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Should `Experiment Harness` be split into smaller, more focused modules?**
  _Cohesion score 0.058177278401997504 - nodes in this community are weakly interconnected._
- **Why does `simulate()` connect `Smart Transit Moves` to `TeraMove-H Association`, `Joint Power-Sleep (JPS)`, `Power Gain Matrix & Tests`, `Extension Config & Energy`?**
  _High betweenness centrality (0.013) - this node is a cross-community bridge._
- **Should `Baselines & Eval Runner` be split into smaller, more focused modules?**
  _Cohesion score 0.08234126984126984 - nodes in this community are weakly interconnected._