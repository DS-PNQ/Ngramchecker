"""Fine registration of UAV-VisLoc photos against the satellite map with learned keypoint matchers
(SuperPoint+LightGlue or EfficientLoFTR, via transformers), attitude-aware ground warping."""
import sys, os, math, time
sys.path.insert(0, "../nbdev")
import numpy as np, cv2, torch
import uavloc_utils as U

torch.set_num_threads(int(os.environ.get("THREADS", "4")))
ROOT = "../visloc"
ROOTS = {"03": "../visloc", **{f"{i:02d}": "../visloc_full" for i in (1, 2, 4, 5, 6, 7, 8, 9, 10, 11)}}   # C23: every flight


def load_photo(flight, fn, reduce=2):
    flag = {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2, 4: cv2.IMREAD_REDUCED_COLOR_4}[reduce]
    im = cv2.imread(os.path.join(ROOTS.get(flight, ROOT), flight, "drone", fn.strip()), flag)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def warp_ground(img, alt, heading, hfov, side_m, gsd, pitch=0.0, roll=0.0):
    """North-up orthorectified view (flat ground) of side side_m at gsd m/px, centred on the camera nadir.
    Pixels outside the photo are black."""
    h, w = img.shape[:2]
    f = (w / 2) / math.tan(math.radians(hfov) / 2)
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
    Rcw = U.camera_rotation(heading, pitch, roll).T
    t = -Rcw @ np.array([0.0, 0.0, alt])
    H_g2i = K @ np.stack([Rcw[:, 0], Rcw[:, 1], t], 1)
    out = int(round(side_m / gsd))
    A = np.array([[gsd, 0, gsd * 0.5 - side_m / 2], [0, -gsd, side_m / 2 - gsd * 0.5], [0, 0, 1.0]])
    return cv2.warpPerspective(img, H_g2i @ A, (out, out), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)


class Matcher:
    def __init__(self, name="lightglue", px=832):
        from transformers import AutoImageProcessor, AutoModelForKeypointMatching
        mid = {"lightglue": "ETH-CVG/lightglue_superpoint", "eloftr": "zju-community/efficientloftr"}[name]
        self.proc = AutoImageProcessor.from_pretrained(mid)
        self.device = torch.device(os.environ.get("UAV_DEVICE", "cpu"))   # UAV_DEVICE=cuda: verification notebook
        self.model = AutoModelForKeypointMatching.from_pretrained(mid).eval().to(self.device)
        self.px = px
        self.name = name

    @torch.no_grad()
    def __call__(self, a, b, thr=0.2):
        """a, b: uint8 RGB images of the same size (px x px). Returns pts_a, pts_b, scores."""
        from PIL import Image
        ia, ib = Image.fromarray(a), Image.fromarray(b)
        inp = self.proc([[ia, ib]], return_tensors="pt", size={"height": self.px, "width": self.px})
        out = self.model(**{k: v.to(self.device) for k, v in inp.items()})
        res = self.proc.post_process_keypoint_matching(out, [[(a.shape[0], a.shape[1]), (b.shape[0], b.shape[1])]],
                                                       threshold=thr)[0]
        return res["keypoints0"].cpu().numpy().astype(np.float32), res["keypoints1"].cpu().numpy().astype(np.float32), \
            res["matching_scores"].cpu().numpy()


def register(matcher, photo, alt, heading, hfov, gmap, e_hat, n_hat, search_m=150.0, foot_m=480.0,
             pitch=0.0, roll=0.0, min_inliers=25, ransac_px=4.0, return_debug=False):
    """Register the photo to the map window centred at (e_hat, n_hat). Both images are rendered at the
    same gsd on a canvas of side foot_m + 2 search_m (the query in the middle, black around it).
    Returns (e, n, n_inliers, rot_deg, scale) of the camera nadir, or None."""
    side = foot_m + 2 * search_m
    px = matcher.px
    gsd = side / px
    q = warp_ground(photo, alt, heading, hfov, foot_m, gsd, pitch, roll)
    canvas = np.zeros((px, px, 3), np.uint8)
    o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = U.crop_north_up(gmap, e_hat, n_hat, side, px)
    pa, pb, sc = matcher(canvas, r)
    if len(pa) < min_inliers:
        return None
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=ransac_px,
                                         maxIters=10000, confidence=0.9999)
    if M is None:
        return None
    n_in = int(inl.sum())
    scale = math.hypot(M[0, 0], M[1, 0]); rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    if n_in < min_inliers or not (0.85 < scale < 1.18) or abs(rot) > 15:
        return None
    c = (px - 1) / 2.0
    u, v = M @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    e = e_hat + (u - c) * gsd
    n = n_hat - (v - c) * gsd
    if return_debug:
        keep = inl.ravel() == 1
        return e, n, n_in, rot, scale, dict(q=canvas, r=r, pa=pa[keep], pb=pb[keep])
    return e, n, n_in, rot, scale
