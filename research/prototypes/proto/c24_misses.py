"""After the fact, descriptive: which photos of flight 03 does C24 miss, and was the right place (within 160 m) among its ten candidates?
Run where C24's outputs are:  python c24_misses.py"""
src = open(__file__.replace("c24_misses", "c24_score")).read(); exec(compile(src[:src.index("def boot(")], "c24_score.py", "exec"))      # its imports, table() and place_errors()
a, pe = table("visloc_03"); m = a[:, 1] >= 100; near = (pe < 160).any(1); last = int(0.8 * (int(a[:, 0].max()) + 1)); print(len(a), "different test photos,", int(m.sum()), "missed")
for r, p in zip(a[m], pe[m]):
    print(f"photo {int(r[0])}: {'same-area ' if (int(r[0]) - 2) % 5 == 0 else ''}{'cross-area ' if r[0] >= last else ''}error {r[1]:.0f} m, {int(r[7])} inliers, nearest candidate {p.min():.0f} m off")
print("right place among the ten:", int(near.sum()), "photos, of these within 100 m:", int((near & ~m).sum()))
