# Pass 1 on flight 03 (CPU, reduced scale): PF with look-elsewhere recovery + dense refinement every 3rd photo.
# Caches the accepted fixes and the filter track so the new tests can reuse them.
import pickle
exec(open("p_c9.py").read().split("labels = C.fixes_to_labels")[0])
pickle.dump(dict(fixes=fx, est=o["est"]), open("cache/pass1_03.pkl", "wb"))
print("cached", len(fx), "fixes")
