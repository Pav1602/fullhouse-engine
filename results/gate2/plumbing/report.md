# Gate 2 plumbing check: ev3g_debug against itself (two separate runs, different run ids), develop units, one seed, 50 hands

| unit | run ids | matches (cand / ref) | max abs paired diff (BB/100) | chip_delta identical | per_hand_net identical | any hero error |
|---|---|---|---|---|---|---|
| g21h | g2p_ev3g_g21h / g2p_ref_ev3g_g21h | 6 / 6 (expected 6) | 0.0 | True | True | 0 |
|  | analysis path: +0.0 [+nan, +nan] | | develop_one_neutral [0.0] | | | |
| g21g | g2p_ev3g_g21g / g2p_ref_ev3g_g21g | 6 / 6 (expected 6) | 0.0 | True | True | 0 |
|  | analysis path: +0.0 [+nan, +nan] | | develop_ghost_field [0.0] | | | |
| g21c | g2p_ev3g_g21c / g2p_ref_ev3g_g21c | 6 / 6 (expected 6) | 0.0 | True | True | 0 |
|  | analysis path: +0.0 [+nan, +nan] | | develop_field [0.0] | | | |
| g22 | g2p_ev3g_g22 / g2p_ref_ev3g_g22 | 6 / 6 (expected 6) | 0.0 | True | True | 0 |
|  | analysis path: +0.0 [+nan, +nan] | | forecast_dev_v1 [0.0] | | | |
| g25 | g2p_ev3g_g25 / g2p_ref_ev3g_g25 | 36 / 36 (expected 36) | 0.0 | True | True | 0 |
|  | analysis path: +0.0 [+nan, +nan] | | H800/ghost [0.0] | | | |
| g24b | g2p_ev3g_g24b_base_flags_off / g2p_ev3g_g24b_ctlcopy | 6 / 6 (expected 6) | 0.0 | True | True | 0 |

PLUMBING: PASS, every paired difference is exactly 0.0
