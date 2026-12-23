"""C23 from the executed notebook: LaTeX macros (research/paper/data/v2_c23.tex) and c23_printed.json. Run inside proto/c23/.

What the notebook prints is read from its stored output (as JSON; nothing is executed) and checked: the counts behind the printed shares, their sums, the
rates and the Clopper-Pearson bound. Flights 01 and 04 are C16's committed evaluation. c23_results.json, from the run's full_outputs.zip, was received later;
it is compared with what is printed. The after-the-fact numbers come from c23_after.json (c23_after.py) and, photo by photo, c23_photos.json (c23_photos.py)."""
import json, re
import numpy as np
from scipy import stats

nb = json.load(open("../../../notebooks/runs/uav_c23_run2_evaluation_2xT4.ipynb")); text = "\n".join("".join(o.get("text", [])) for c in nb["cells"] for o in c.get("outputs", []))
NEW = ("02", "05", "06", "07", "08", "09", "10", "11"); photos = {f: int(n) for f, n in re.findall(r"^(\d\d) (\d+) photos$", text, re.M)}; same = lambda T: len(range(2, T, 5)); cross = lambda T: T - int(0.8 * T)
REGION = {"01": "Changjiang-20", "02": "Changjiang-23", "03": "Taizhou-1", "04": "Taizhou-6", "05": "Yunnan", "06": "Zhuxi", "07": "Donghuayuan", "08": "Huzhou-3", "09": "Huzhou-6", "10": "Huailai", "11": "Shandan"}; F = {}


def count(share, n):
    """the one count k with k/n printed as `share`"""
    k = [k for k in range(n + 1) if f"{100 * k / n:.1f}" == share]; assert len(k) == 1, (share, n, k); return k[0]


for f, reg in REGION.items():
    row = re.search(rf"^ *{f} +{reg} +(.*)$", text, re.M).group(1); p = re.findall(r"([\d.]+)%", row); r = F[f] = dict(status=re.split(r"\s{2,}|(?<=failed) |(?<=evaluated) |(?<=flight\)) |(?<=committed\)) ", row)[0], photos=photos.get(f), initial_guess=next((g for g in ("default", "C22 self-calibration", "built in", "paper") if g in row), None))
    if p:
        mas, fa = row.split()[-2:]; r.update(same100=p[0], cross100=p[1], same25=p[2], median_at_success=mas, false_accepts=int(fa))
    if f in photos:
        r.update(n_same=same(photos[f]), n_cross=cross(photos[f]))
        if p:
            r.update(k_same100=count(p[0], r["n_same"]), k_cross100=count(p[1], r["n_cross"]), k_same25=count(p[2], r["n_same"]))
h1 = re.search(r"^H1 .*?: (\d+) false accepts of (\d+) accepted = ([\d.]+)%, one-sided 95% upper bound ([\d.]+)% -> (.*)$", text, re.M); h2 = re.search(r"^H2 .*?: (\d+)/(\d+) = ([\d.]+)% -> (.*?)   \(cross-area, reported: (\d+)/(\d+) = ([\d.]+)%\)", text, re.M)
fa, acc = int(h1[1]), int(h1[2]); up = lambda k, n: float(stats.beta.ppf(0.95, k + 1, n - k)); ev = [f for f in NEW if "k_same100" in F[f]]; tot = lambda k: sum(F[f][k] for f in ev)
assert [f for f in NEW if "failed" in F[f]["status"]] == ["05", "07", "08", "10"] and ev == ["02", "06", "09", "11"]
assert (f"{100 * fa / acc:.2f}", f"{100 * up(fa, acc):.2f}", h1[5]) == (h1[3], h1[4], "DOES NOT HOLD") and tot("false_accepts") == fa
assert (tot("k_same100"), sum(F[f]["n_same"] for f in NEW), tot("k_cross100"), sum(F[f]["n_cross"] for f in NEW)) == tuple(int(h2[i]) for i in (1, 2, 5, 6)) and h2[4] == "DOES NOT HOLD"
assert (f"{100 * int(h2[1]) / int(h2[2]):.1f}", f"{100 * int(h2[5]) / int(h2[6]):.1f}") == (h2[3], h2[7])
# what the printed numbers allow for flight 06 without rows 98 to 183: x of its false accepts, y accepted and z photos within 100 m belong to the stretch (the published positions there are about 360 m off)
S = [k for k in range(2, photos["06"], 5) if 98 <= k <= 183]; m = len(S); assert not any(k >= int(0.8 * photos["06"]) for k in range(98, 184)); six = F["06"]["false_accepts"]
rates = [((fa - x) / (acc - y), up(fa - x, acc - y)) for x in range(min(six, m) + 1) for y in range(x, m + 1)]; n2 = int(h2[2]) - m; k2 = int(h2[1])
stretch = dict(rows=S, same_area=m, cross_area=0, h1_rate=[min(r[0] for r in rates), max(r[0] for r in rates)], h1_upper95=[min(r[1] for r in rates), max(r[1] for r in rates)], h2_share=[(k2 - m) / n2, k2 / n2], h2_all_right=(k2 + m) / int(h2[2]))
dev = {f: int(n) for f, n in re.findall(r"^flight (\d\d): developed \((\d+) development positives\)$", text, re.M)}; best2 = (k2 + m + F["11"]["n_same"] - F["11"]["k_same100"]) / int(h2[2])       # H2 if flight 11's far same-area photos and the stretch had all counted as right
beyond = {s: F["11"][f"n_{s}"] - F["11"][f"k_{s}100"] for s in ("same", "cross")}; rest = acc - F["11"]["false_accepts"]
out = dict(flights=F, development_positives=dev, H1=dict(false_accepts=fa, accepted=acc, rate=fa / acc, upper95=up(fa, acc), holds=False), H2=dict(within100=k2, n=int(h2[2]), share=k2 / int(h2[2]), holds=False), cross=dict(within100=int(h2[5]), n=int(h2[6])), evaluated=dict(same=[k2, tot("n_same")], cross=[int(h2[5]), tot("n_cross")]),
           flight06_stretch=stretch, flight11=dict(beyond100=beyond, false_accepts=F["11"]["false_accepts"]), without_flight11=dict(false_accepts=fa - F["11"]["false_accepts"], accepted=[acc - F["11"]["n_same"] - F["11"]["n_cross"], rest]), h2_at_most=best2)
json.dump(out, open("c23_printed.json", "w"), indent=1)
RES = json.load(open("c23_results.json"))                                        # the run's own scores against what it printed
for f, r in F.items():
    if "k_same100" in r:
        a, b = RES["flights"][f]["same"], RES["flights"][f]["cross"]; assert (a["n"], b["n"], a["n_within100"], b["n_within100"], round(a["r25"] * a["n"]), a["false_accepts"] + b["false_accepts"], f"{a['median_at_success']:.1f}") == (r["n_same"], r["n_cross"], r["k_same100"], r["k_cross100"], r["k_same25"], r["false_accepts"], r["median_at_success"]), f
assert (RES["H1"]["accepted"], RES["H1"]["false_accepts"], RES["H1"]["holds"], RES["H2"]["holds"]) == (acc, fa, False, False)

lines = ["% generated by collect_c23.py"]; T = {"01": "One", "02": "Two", "03": "Three", "04": "Four", "05": "Five", "06": "Six", "07": "Seven", "08": "Eight", "09": "Nine", "10": "Ten", "11": "Eleven"}; pc = lambda x, d=1: f"{100 * x:.{d}f}"; r0 = lambda x: f"{x:.0f}"


def m_(name, val):
    lines.append(f"\\newcommand{{\\vE{name}}}{{{val}}}")


for f, r in F.items():
    if "same100" in r and f not in ("01", "04"):
        for k, v in dict(Same="same100", Cross="cross100", Quarter="same25", Mas="median_at_success", Fa="false_accepts", NSame="n_same", NCross="n_cross").items():
            m_(T[f] + k, r[v])
    elif f in photos:
        m_(T[f] + "NSame", r["n_same"]); m_(T[f] + "NCross", r["n_cross"])
for k, v in dict(Acc=acc, Fa=fa, Rate=pc(fa / acc), Up=pc(up(fa, acc)), Right=k2, N=h2[2], Rh=pc(k2 / int(h2[2])), CrossRight=h2[5], CrossN=h2[6], CrossRh=pc(int(h2[5]) / int(h2[6])), EvN=tot("n_same"), EvRh=pc(k2 / tot("n_same")), EvCrossRh=pc(int(h2[5]) / tot("n_cross")), FailN=int(h2[2]) - tot("n_same"),
                 HOne="fails", HTwo="fails", StretchN=m, StretchLo=pc(stretch["h1_rate"][0]), StretchHi=pc(stretch["h1_rate"][1]), StretchTwoLo=pc(stretch["h2_share"][0]), StretchTwoHi=pc(stretch["h2_share"][1]), ElevenBeyond=sum(beyond.values()), ElevenN=F["11"]["n_same"] + F["11"]["n_cross"], OtherFa=fa - F["11"]["false_accepts"], DevEleven=dev["11"], AtMost=pc(best2)).items():
    m_(k, v)
A = json.load(open("c23_after.json")); e, p = A["11"], A["11"]["predicted"]
for f in ("05", "06", "11"):
    a = A[f]; t = "Aft" + T[f]
    for k, v in dict(Log=r0(a["logged_height"]), H=r0(a["height"]["from_tilt"]), Se=r0(a["height"]["se"]), HWidth=r0(a["height"]["from_width"]), Fov=f"{a['height']['effective_fov']:.0f}", Reg=a["zero_shot"]["n"], Zero=r0(a["zero_shot"]["median"]), ZeroMax=r0(a["zero_shot"]["largest"]), Med=r0(a["as_c16"]["median"]), Max=r0(a["as_c16"]["largest"]), Ok=a["as_c16"]["within100"]).items():
        m_(t + k, v)
for k, v in dict(Times=f"{e['logged_height'] / e['height']['from_tilt']:.1f}", Tilt=f"{e['tilt_median_deg']:.1f}", RA=f"{e['height']['r_ahead']:.2f}", RR=f"{e['height']['r_right']:.2f}", Res=r0(e["height"]["residual_median"]), PredMed=r0(p["same"]["median_at_success"]["mean"]), PredQuarter=pc(p["same"]["within25"]["mean"] / p["same"]["n"], 0), PredSame=pc(p["same"]["within100"]["mean"] / p["same"]["n"], 0), PredCross=pc(p["cross"]["within100"]["mean"] / p["cross"]["n"], 0), PredOut=r0(p["beyond100_both"]["mean"]),
                 PredOutLo=r0(p["beyond100_both"]["range95"][0]), PredOutHi=r0(p["beyond100_both"]["range95"][1])).items():
    m_("AftEleven" + k, v)
Q = json.load(open("c23_photos.json")); t, z, w = Q["total"], Q["flights"], Q["without_stretch"]; e, x = z["11"]["self_labels"], z["06"]["stretch"]; six = [g for g in Q["false_accepts"] if g["flight"] == "06" and g["cause"] == "height"]
assert t["unexplained"] == 0 and t["height"] + t["labels"] == t["false"] == fa and len(six) == 2 and (x["same_area"], x["within100"]) == (m, 0)
for k, v in dict(Height=t["height"], Labels=t["labels"], Distinct=Q["distinct_photos"], SizeMed=r0(Q["size_against_prediction"]["height"]["median"]), SizeMax=r0(Q["size_against_prediction"]["height"]["largest"]), VecN=Q["vector_residual"]["height"]["n"], VecMax=r0(Q["vector_residual"]["height"]["largest"]),
                 LabelsMax=r0(Q["size_against_prediction"]["labels"]["largest"]), StretchAcc=x["accepted"], StretchFa=x["false_accepts"], FixN=e["error"]["n"], FixMed=r0(e["error"]["median"]), FixMax=r0(e["error"]["largest"]), FixFar=e["beyond50"], AfterMed=r0(e["after_prediction"]["median"]), AfterMax=r0(e["after_prediction"]["largest"]),
                 FixRA=f"{e['r'][0]:.2f}", FixRR=f"{e['r'][1]:.2f}", OutFa=w["H1"]["false_accepts"], OutAcc=w["H1"]["accepted"], OutRate=pc(w["H1"]["rate"]), OutUp=pc(w["H1"]["upper95"]), OutN=w["H2"]["n"], OutRh=pc(w["H2"]["share"]), PlaceN=Q["by_place"]["same_area_right"], PlaceRh=pc(Q["by_place"]["share"]),
                 SixErrA=r0(min(g["error"] for g in six)), SixErrB=r0(max(g["error"] for g in six)), SixPredA=r0(min(g["predicted"] for g in six)), SixPredB=r0(max(g["predicted"] for g in six)), OwnAtt=r0(x["self_labels_own_attitude"]["median"]), SixAtt=r0(x["self_labels_attitude_six_on"]["median"]), SixAttN=x["self_labels_own_attitude"]["n"]).items():
    m_("Ph" + k, v)
open("../../../paper/data/v2_c23.tex", "w").write("\n".join(lines) + "\n"); print("\n".join(lines)); print(json.dumps(out, indent=1))
