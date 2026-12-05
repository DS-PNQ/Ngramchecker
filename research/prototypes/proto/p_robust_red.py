exec(open("p_c13.py").read().split('R = {}')[0])
r = pf_rows(sim0, ca0, {"robust (1% floor, 10% cap)": dict(outlier_floor=0.01, max_inject=0.10),
                        "C8 look-elsewhere, alpha 0.01": dict(proposals=C.gated_proposals(sim0, grid, BETA, 0.01, ca0)[0])})
json.dump(r, open("p_robust_red.json", "w"), indent=1)
