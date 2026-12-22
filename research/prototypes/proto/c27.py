"""C27, a flight agrees on its own scale (research/prereg_c27.md): the second pass over the photos of C25 and C26.

C25 searches six footprint widths for every photo by itself. The photos of one flight are taken by one camera from about the
same height, so the few photos that C25 registers well also give the width of the others.

  consensus  every photo votes with the better registered of its two copies, the photo or its mirror image, without knowing
             which of the two it is. The width of the flight is the median width of the group, within a factor AGREE of one of
             its members, that has the most inliers in total; at least VOTES photos must be in it, else there is no second pass.
  pass 2     photos whose better copy has fewer than c25.STOP inliers are searched and registered again, both copies, by C25's
             code at this one width; stage 1 of the registration has C15's gate on scale (0.85-1.18), as in C24.
  answer     each copy keeps the better registered of its two answers; without any registration, the answer of pass 2.

Swapping a photo with its mirror image changes neither the consensus nor who is processed again, it only swaps the two final
counts. That is the condition under which the competition of the two copies (c25.compete) controls the share of false accepts."""
import math
import numpy as np
import c16, c25

AGREE, VOTES = 1.1, 2
GATE1 = dict(rot=c25.GATE1["rot"], lnscale=c25.GATE["lnscale"])          # stage 1 of pass 2: C17's wide gate on rotation, C15's on scale


def votes(records):
    """[(inliers, width)] of the better registered copy of every photo that has one; a tie gives no vote"""
    v = []
    for r in records:
        a, b = r["photo"]["answer"], r["mirror"]["answer"]
        if a["count"] != b["count"] and max(a["count"], b["count"]) >= c16.MIN_MATCH:
            w = a if a["count"] > b["count"] else b; v.append((w["count"], w["width"]))
    return v


def consensus(records):
    """(width or None, photos in the group, photos that vote)"""
    v = sorted(votes(records), key=lambda x: x[1]); best = (0, None)
    for _, w in v:
        g = [x for x in v if abs(math.log(x[1] / w)) <= math.log(AGREE) + 1e-12]; s = sum(x[0] for x in g)
        if s > best[0]:
            best = (s, g)
    g = best[1]
    return (float(np.median([x[1] for x in g])), len(g), len(v)) if g and len(g) >= VOTES else (None, len(g or []), len(v))


def again(r):
    """is the photo processed again? The same question for a photo and for its mirror image"""
    return max(r["photo"]["answer"]["count"], r["mirror"]["answer"]["count"]) < c25.STOP


def final(r1, r2):
    """the final answers of the two copies; r2: the photo's record of pass 2 or None"""
    if r2 is None:
        return {c: dict(r1[c]["answer"], in_pass=1) for c in ("photo", "mirror")}
    return {c: dict(r2[c]["answer"], in_pass=2) if r2[c]["answer"]["count"] >= r1[c]["answer"]["count"] else dict(r1[c]["answer"], in_pass=1) for c in ("photo", "mirror")}
