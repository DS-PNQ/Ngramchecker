"""Helpers for the GNSS-denied UAV localization notebook.

Everything works in a local metric frame per map:  e = metres east of the map's
left edge, n = metres north of the map's bottom edge.  Headings are degrees
clockwise from north.  Images are RGB uint8 HxWx3.
"""
import io
import math
import os
import random
import threading
import time
import concurrent.futures as cf

import cv2
import numpy as np
import requests
from PIL import Image

# ----------------------------------------------------------------------------
# 1. Orthophoto download (swisstopo SWISSIMAGE, free OGD, attribution "© swisstopo")
# ----------------------------------------------------------------------------
WMTS_URL = ("https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage-product/default/"
            "{year}/3857/{z}/{x}/{y}.jpeg")
M_PER_PX_Z0 = 156543.03392804097          # Web-Mercator metres/pixel at zoom 0, equator


def gsd_m(lat, z):
    """Ground sampling distance (m/px) of a Web-Mercator tile pyramid level."""
    return M_PER_PX_Z0 * math.cos(math.radians(lat)) / 2 ** z


def latlon_to_globalpx(lat, lon, z):
    n = 2 ** z * 256
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def globalpx_to_latlon(x, y, z):
    n = 2 ** z * 256
    lon = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lat, lon


class GeoMap:
    """A north-up raster with a local metric frame."""

    def __init__(self, img, gsd, name="", px_to_latlon=None):
        self.img = np.ascontiguousarray(img)
        self.gsd = float(gsd)
        self.name = name
        self.h, self.w = img.shape[:2]
        self.width_m = self.w * self.gsd
        self.height_m = self.h * self.gsd
        self._px_to_latlon = px_to_latlon

    # metric <-> pixel (pixel centres at +0.5)
    def en_to_px(self, e, n):
        return np.asarray(e) / self.gsd, self.h - np.asarray(n) / self.gsd

    def px_to_en(self, u, v):
        return np.asarray(u) * self.gsd, (self.h - np.asarray(v)) * self.gsd

    def en_to_latlon(self, e, n):
        if self._px_to_latlon is None:
            raise ValueError("map has no geo-reference")
        u, v = self.en_to_px(e, n)
        return self._px_to_latlon(u, v)

    @property
    def extent(self):            # for matplotlib imshow(extent=...)
        return [0, self.width_m, 0, self.height_m]


def _fetch_tile(year, z, x, y, cache_dir, session, retries=4):
    path = os.path.join(cache_dir, str(year), str(z), f"{x}_{y}.jpg")
    if os.path.exists(path):
        with open(path, "rb") as f:
            data = f.read()
    else:
        url = WMTS_URL.format(year=year, z=z, x=x, y=y)
        data = None
        for attempt in range(retries):
            try:
                r = session.get(url, timeout=30)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                    data = r.content
                    break
            except requests.RequestException:
                pass
            threading.Event().wait(1.5 * (attempt + 1))
        if data is None:
            return np.full((256, 256, 3), 127, np.uint8)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    return np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))


def fetch_swissimage(lat, lon, size_m, year="current", z=17, cache_dir="cache", workers=16):
    """Download a size_m x size_m north-up mosaic centred on (lat, lon) for one SWISSIMAGE epoch.

    `year` selects the newest flight up to that year ("current", "2021", "2018", ...).
    Each spot in Switzerland is re-flown roughly every 3 years, so 2018 vs current
    gives several years of real change (construction, vegetation, season, sun angle).
    """
    gsd = gsd_m(lat, z)
    cx, cy = latlon_to_globalpx(lat, lon, z)
    half = size_m / 2 / gsd
    x0, y0, x1, y1 = cx - half, cy - half, cx + half, cy + half
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    canvas = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    jobs = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    with requests.Session() as s, cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(_fetch_tile, year, z, tx, ty, cache_dir, s): (tx, ty) for tx, ty in jobs}
        for fu in cf.as_completed(futs):
            tx, ty = futs[fu]
            canvas[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = fu.result()
    ox, oy = int(round(x0)) - tx0 * 256, int(round(y0)) - ty0 * 256
    npx = int(round(2 * half))
    img = canvas[oy:oy + npx, ox:ox + npx].copy()
    gx0, gy0 = tx0 * 256 + ox, ty0 * 256 + oy

    def px_to_latlon(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        out = [globalpx_to_latlon(gx0 + a, gy0 + b, z) for a, b in zip(u.ravel(), v.ravel())]
        return np.array(out).reshape(u.shape + (2,))

    return GeoMap(img, gsd, name=f"SWISSIMAGE {year} z{z}", px_to_latlon=px_to_latlon)


def load_georeferenced_image(path, lat_top, lon_left, lat_bottom, lon_right, name=None):
    """Bring-your-own map: a north-up image with known corner coordinates
    (e.g. a UAV-VisLoc satellite tile and its corner lat/lon)."""
    img = cv2.cvtColor(cv2.imread(path, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    lat_c = 0.5 * (lat_top + lat_bottom)
    m_per_deg_lat = 111132.954 - 559.822 * math.cos(2 * math.radians(lat_c))
    m_per_deg_lon = 111412.84 * math.cos(math.radians(lat_c))
    gsd_x = (lon_right - lon_left) * m_per_deg_lon / w
    gsd_y = (lat_top - lat_bottom) * m_per_deg_lat / h
    gsd = 0.5 * (gsd_x + gsd_y)
    if abs(gsd_x - gsd_y) / gsd > 0.02:      # resample to square pixels
        img = cv2.resize(img, (int(round(w * gsd_x / gsd)), int(round(h * gsd_y / gsd))),
                         interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]

    def px_to_latlon(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        return np.stack([lat_top - v / h * (lat_top - lat_bottom),
                         lon_left + u / w * (lon_right - lon_left)], -1)

    return GeoMap(img, gsd, name=name or os.path.basename(path), px_to_latlon=px_to_latlon)


def latlon_to_en(geomap_lat_lon_corners, lat, lon):
    """Inverse of load_georeferenced_image's frame for ground-truth conversion."""
    lat_top, lon_left, lat_bottom, lon_right, w_m, h_m = geomap_lat_lon_corners
    e = (np.asarray(lon) - lon_left) / (lon_right - lon_left) * w_m
    n = (np.asarray(lat) - lat_bottom) / (lat_top - lat_bottom) * h_m
    return e, n


# ----------------------------------------------------------------------------
# 2. Crops, UAV camera rendering and query canonicalisation
# ----------------------------------------------------------------------------
def crop_north_up(gmap, e, n, size_m, out_px):
    """Axis-aligned (north-up) square crop of side size_m centred at (e, n), resized to out_px."""
    u, v = gmap.en_to_px(e, n)
    side = max(2, int(round(size_m / gmap.gsd)))
    patch = cv2.getRectSubPix(gmap.img, (side, side), (float(u), float(v)))
    interp = cv2.INTER_AREA if side > out_px else cv2.INTER_LINEAR
    return cv2.resize(patch, (out_px, out_px), interpolation=interp)


def camera_rotation(heading_deg, pitch_deg=0.0, roll_deg=0.0):
    """World(e, n, up) <- camera(x right, y down, z forward).  Nadir camera, image-up = heading."""
    p = math.radians(heading_deg)
    xc = np.array([math.cos(p), -math.sin(p), 0.0])
    yc = np.array([-math.sin(p), -math.cos(p), 0.0])
    zc = np.array([0.0, 0.0, -1.0])
    R = np.stack([xc, yc, zc], 1)
    t, r = math.radians(pitch_deg), math.radians(roll_deg)
    Rx = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
    Ry = np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0], [-math.sin(r), 0, math.cos(r)]])
    return R @ Rx @ Ry


def render_uav_view(gmap, e, n, alt, heading_deg, pitch_deg=0.0, roll_deg=0.0,
                    hfov_deg=70.0, img_px=448):
    """Pinhole view of the (flat-world) orthophoto from a camera at (e, n, alt)."""
    f = (img_px / 2) / math.tan(math.radians(hfov_deg) / 2)
    K = np.array([[f, 0, img_px / 2], [0, f, img_px / 2], [0, 0, 1.0]])
    Rcw = camera_rotation(heading_deg, pitch_deg, roll_deg).T
    C = np.array([e, n, alt])
    t = -Rcw @ C
    H_g2i = K @ np.stack([Rcw[:, 0], Rcw[:, 1], t], 1)
    G = np.array([[gmap.gsd, 0, 0], [0, -gmap.gsd, gmap.h * gmap.gsd], [0, 0, 1.0]])
    H = H_g2i @ G
    return cv2.warpPerspective(gmap.img, H, (img_px, img_px), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REFLECT)


def canonicalize_query(img, alt_est, heading_est_deg, size_m, out_px, hfov_deg=70.0,
                       pitch_est_deg=0.0, roll_est_deg=0.0):
    """Warp a UAV frame to a north-up square of side size_m centred below the camera, using the
    compass heading, barometric altitude and IMU attitude estimates (flat-ground homography)."""
    h, w = img.shape[:2]
    f = (w / 2) / math.tan(math.radians(hfov_deg) / 2)
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
    Rcw = camera_rotation(heading_est_deg, pitch_est_deg, roll_est_deg).T
    t = -Rcw @ np.array([0.0, 0.0, alt_est])
    H_g2i = K @ np.stack([Rcw[:, 0], Rcw[:, 1], t], 1)          # ground (de, dn, 1) -> image
    a = size_m / out_px
    A = np.array([[a, 0, a * 0.5 - size_m / 2], [0, -a, size_m / 2 - a * 0.5], [0, 0, 1.0]])
    return cv2.warpPerspective(img, H_g2i @ A, (out_px, out_px),
                               flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def max_canonical_size(alt_min, hfov_deg=70.0):
    """Largest north-up square that fits inside the footprint at any heading."""
    w = 2 * alt_min * math.tan(math.radians(hfov_deg) / 2)
    return w / math.sqrt(2)


def appearance_shift(img, rng, strength=1.0):
    """Camera / atmosphere differences between a UAV camera and the orthophoto."""
    x = img.astype(np.float32) / 255.0
    x = x ** rng.uniform(1 - 0.2 * strength, 1 + 0.25 * strength)                   # gamma
    x = x * (1 + rng.normal(0, 0.06 * strength, 3)).astype(np.float32)               # white balance
    haze = rng.uniform(0, 0.25 * strength)
    x = x * (1 - haze) + haze * np.array([0.82, 0.85, 0.9], np.float32)              # haze
    hh, ww = x.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww]
    r2 = ((xx - ww / 2) ** 2 + (yy - hh / 2) ** 2) / (0.5 * max(hh, ww)) ** 2
    x = x * (1 - rng.uniform(0, 0.25 * strength) * r2[..., None])                    # vignetting
    sig = rng.uniform(0, 1.2 * strength)
    if sig > 0.3:
        x = cv2.GaussianBlur(x, (0, 0), sig)                                         # defocus/motion
    x = x + rng.normal(0, rng.uniform(0, 0.015 * strength), x.shape).astype(np.float32)
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


# ----------------------------------------------------------------------------
# 3. Flight + sensor simulation
# ----------------------------------------------------------------------------
def simulate_flight(rng, gmap, n_frames, step_m=30.0, margin_m=400.0, alt_range=(300, 380)):
    """Smooth random flight that stays inside the map (heading random walk + boundary steering)."""
    e = np.empty(n_frames); n = np.empty(n_frames); psi = np.empty(n_frames)
    e[0] = rng.uniform(margin_m + 300, gmap.width_m - margin_m - 300)
    n[0] = rng.uniform(margin_m + 300, gmap.height_m - margin_m - 300)
    psi[0] = rng.uniform(0, 360)
    turn = 0.0
    cx, cy = gmap.width_m / 2, gmap.height_m / 2
    for k in range(1, n_frames):
        turn = 0.85 * turn + rng.normal(0, 4.0)
        pe, pn = e[k - 1], n[k - 1]
        d_edge = min(pe - margin_m, gmap.width_m - margin_m - pe, pn - margin_m, gmap.height_m - margin_m - pn)
        if d_edge < 350:                         # steer back towards the centre
            to_c = math.degrees(math.atan2(cx - pe, cy - pn)) % 360
            diff = (to_c - psi[k - 1] + 540) % 360 - 180
            turn += np.clip(diff, -25, 25) * (1 - max(d_edge, 0) / 350)
        psi[k] = (psi[k - 1] + np.clip(turn, -30, 30)) % 360
        e[k] = pe + step_m * math.sin(math.radians(psi[k]))
        n[k] = pn + step_m * math.cos(math.radians(psi[k]))
        e[k] = np.clip(e[k], margin_m, gmap.width_m - margin_m)
        n[k] = np.clip(n[k], margin_m, gmap.height_m - margin_m)
    a0, a1 = alt_range
    alt = (a0 + a1) / 2 + (a1 - a0) / 2 * np.sin(np.linspace(0, rng.uniform(2, 5) * np.pi, n_frames)
                                                 + rng.uniform(0, 6.28))
    return dict(e=e, n=n, heading=psi, alt=alt)


def simulate_sensors(rng, flight, scale_bias=(0.02, 0.04), scale_noise=0.02, gyro_rw_deg=0.5,
                     compass_bias_deg=3.0, compass_sd_deg=2.0, baro_sd_m=6.0,
                     tilt_sd_deg=2.5, attitude_sd_deg=0.3):
    """Visual-inertial odometry increments that drift (a 2-4 % scale bias plus a heading random
    walk), a biased compass, a noisy barometer, residual camera tilt (gimbal error) and the
    IMU's estimate of that tilt."""
    e, n = flight["e"], flight["n"]
    T = len(e)
    de, dn = np.diff(e), np.diff(n)
    s_bias = rng.choice([-1, 1]) * rng.uniform(*scale_bias)
    rot = np.cumsum(rng.normal(0, gyro_rw_deg, T - 1))           # integrated gyro drift (deg)
    s = 1 + s_bias + rng.normal(0, scale_noise, T - 1)
    c, si = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    vo_de = s * (c * de + si * dn)
    vo_dn = s * (-si * de + c * dn)
    comp = (flight["heading"] + rng.normal(0, compass_bias_deg) + rng.normal(0, compass_sd_deg, T)) % 360
    baro = flight["alt"] + rng.normal(0, baro_sd_m, T)
    pitch = rng.normal(0, tilt_sd_deg, T)
    roll = rng.normal(0, tilt_sd_deg, T)
    return dict(vo_de=vo_de, vo_dn=vo_dn, heading_est=comp, alt_est=baro, pitch=pitch, roll=roll,
                pitch_est=pitch + rng.normal(0, attitude_sd_deg, T), roll_est=roll + rng.normal(0, attitude_sd_deg, T))


def dead_reckoning(e0, n0, sensors):
    e = np.concatenate([[e0], e0 + np.cumsum(sensors["vo_de"])])
    n = np.concatenate([[n0], n0 + np.cumsum(sensors["vo_dn"])])
    return e, n


# ----------------------------------------------------------------------------
# 4. DINOv2 descriptors, sharded over every visible GPU
# ----------------------------------------------------------------------------
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class DinoDescriptor:
    """Global descriptor = L2norm([CLS ; mean of L2-normalised patch tokens])."""

    def __init__(self, model_name, device, img_px=224, pool="cls+mean", model=None):
        import timm
        import torch
        self.torch = torch
        self.device = torch.device(os.environ.get("UAV_DEVICE", device))   # UAV_DEVICE=cuda: verification notebook
        self.img_px = img_px
        self.pool = pool
        if model is None:
            model = timm.create_model(model_name, pretrained=True, num_classes=0, dynamic_img_size=True)
        self.model = model.eval().to(self.device)
        self.half = self.device.type == "cuda" and os.environ.get("UAV_FP32", "0") != "1"
        if self.half:
            self.model.half()
        self.n_prefix = getattr(self.model, "num_prefix_tokens", 1)
        self.mean = torch.tensor(IMAGENET_MEAN, device=self.device).view(1, 3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD, device=self.device).view(1, 3, 1, 1)

    def preprocess(self, batch_uint8, resize=True):
        torch = self.torch
        x = torch.from_numpy(np.ascontiguousarray(batch_uint8)).to(self.device, non_blocking=True)
        x = x.permute(0, 3, 1, 2).float().div_(255)
        if resize and x.shape[-1] != self.img_px:
            x = torch.nn.functional.interpolate(x, size=(self.img_px, self.img_px), mode="bilinear",
                                                antialias=True, align_corners=False)
        x = (x - self.mean) / self.std
        return x.half() if self.half else x

    def pool_tokens(self, tok):
        F = self.torch.nn.functional
        cls = tok[:, 0]
        patches = F.normalize(tok[:, self.n_prefix:].float(), dim=-1).mean(1)
        if self.pool == "cls":
            d = cls.float()
        elif self.pool == "mean":
            d = patches
        else:
            d = self.torch.cat([F.normalize(cls.float(), dim=-1), F.normalize(patches, dim=-1)], -1)
        return F.normalize(d, dim=-1)

    def __call__(self, batch_uint8):
        with self.torch.inference_mode():
            tok = self.model.forward_features(self.preprocess(batch_uint8))
            return self.pool_tokens(tok).float().cpu().numpy()

    def dense_tokens(self, img_uint8):
        """L2-normalised patch tokens [h, w, D] at the image's own resolution (multiple of 14)."""
        with self.torch.inference_mode():
            tok = self.model.forward_features(self.preprocess(img_uint8[None], resize=False))[0]
        h, w = img_uint8.shape[0] // 14, img_uint8.shape[1] // 14
        t = self.torch.nn.functional.normalize(tok[self.n_prefix:].float(), dim=-1)
        return t.reshape(h, w, -1)


def embed_sharded(describers, make_batch, n_items, batch_size=64, desc=""):
    """Embed items 0..n_items-1.  make_batch(index_array) -> uint8 NHWC.
    One thread per describer (one per GPU); torch releases the GIL inside CUDA kernels
    and OpenCV releases it while cropping, so both T4s stay busy."""
    shards = np.array_split(np.arange(n_items), len(describers))
    out = [None] * len(describers)

    def work(i):
        idx = shards[i]
        parts = []
        for s in range(0, len(idx), batch_size):
            parts.append(describers[i](make_batch(idx[s:s + batch_size])))
        out[i] = np.concatenate(parts) if parts else None

    threads = [threading.Thread(target=work, args=(i,)) for i in range(len(describers))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    return np.concatenate([o for o in out if o is not None]).astype(np.float32)


class RefGrid:
    """Reference descriptors on a regular grid of north-up crops (the 'map' the UAV carries)."""

    def __init__(self, gmap, crop_m, stride_m, margin_m=None):
        self.gmap = gmap
        self.crop_m = crop_m
        self.stride = stride_m
        m = crop_m / 2 if margin_m is None else margin_m
        self.e_coords = np.arange(m, gmap.width_m - m + 1e-6, stride_m)
        self.n_coords = np.arange(m, gmap.height_m - m + 1e-6, stride_m)
        self.Ne, self.Nn = len(self.e_coords), len(self.n_coords)
        E, N = np.meshgrid(self.e_coords, self.n_coords)       # [Nn, Ne]
        self.E, self.N = E, N
        self.centers = np.stack([E.ravel(), N.ravel()], 1)
        self.desc = None

    def __len__(self):
        return len(self.centers)

    def make_batch_fn(self, out_px, source_map=None):
        g = self.gmap if source_map is None else source_map

        def fn(idx):
            return np.stack([crop_north_up(g, *self.centers[i], self.crop_m, out_px) for i in idx])
        return fn

    def embed(self, describers, out_px, batch_size=64, source_map=None):
        d = embed_sharded(describers, self.make_batch_fn(out_px, source_map), len(self), batch_size)
        return d

    def to_map(self, values):
        return np.asarray(values).reshape(self.Nn, self.Ne)

    def interp(self, maps, e, n):
        """Bilinear interpolation of [Nn, Ne] maps at metric points (clamped to the grid)."""
        fe = np.clip((np.asarray(e) - self.e_coords[0]) / self.stride, 0, self.Ne - 1.000001)
        fn = np.clip((np.asarray(n) - self.n_coords[0]) / self.stride, 0, self.Nn - 1.000001)
        i0, j0 = fe.astype(int), fn.astype(int)
        a, b = fe - i0, fn - j0
        return ((1 - a) * (1 - b) * maps[j0, i0] + a * (1 - b) * maps[j0, i0 + 1]
                + (1 - a) * b * maps[j0 + 1, i0] + a * b * maps[j0 + 1, i0 + 1])


# ----------------------------------------------------------------------------
# 5. Training-free descriptor post-processing (GeoLIFT-style PCA whitening)
# ----------------------------------------------------------------------------
def fit_whitening(X, alpha=0.5, shrink=1e-3):
    """PCA whitening fitted on *unlabelled reference crops only*.  alpha=0 -> identity-like,
    alpha=1 -> full whitening.  Keeps every dimension (no truncation)."""
    mu = X.mean(0, keepdims=True)
    C = np.cov((X - mu).T)
    lam, V = np.linalg.eigh(C)
    lam = np.maximum(lam, 0) + shrink * lam.max()
    W = V @ np.diag(lam ** (-alpha / 2)) @ V.T
    return mu.astype(np.float32), W.astype(np.float32)


def apply_whitening(X, mu, W):
    Y = (X - mu) @ W
    return Y / np.linalg.norm(Y, axis=1, keepdims=True)


# ----------------------------------------------------------------------------
# 6. Particle filter (retrieval likelihood + VO motion model)
# ----------------------------------------------------------------------------
def softmax_entropy(sim_map, beta):
    z = beta * (sim_map - sim_map.max())
    p = np.exp(z); p /= p.sum()
    return float(-(p * np.log(p + 1e-12)).sum()), p


def run_particle_filter(grid, sim_maps, sensors, rng, n_particles=4000, beta=40.0,
                        init=None, init_sd=40.0, entropy_temper=True, recovery=True,
                        motion_scale_sd=0.04, motion_rot_sd=3.0, motion_xy_sd=6.0,
                        fix_fn=None, fix_sd=12.0, fix_max_spread=250.0, mode_radius=150.0,
                        outlier_floor=0.0, max_inject=0.25, proposals=None, cell_weight=None):
    """Particle filter over 2-D position.

    sim_maps        [T, Nn, Ne] cosine similarity of each frame to every reference grid cell.
    entropy_temper  SeqLoc-style: scale the likelihood by the frame's confidence
                    (1 - normalised entropy of its similarity map) relative to the running
                    median confidence, so typical frames keep full weight, unusually ambiguous
                    frames move the belief less and unusually distinctive ones a bit more.
    recovery        Augmented MCL (Thrun et al.): when particles explain the images worse
                    than they used to (w_fast < w_slow), inject particles sampled from the
                    current frame's retrieval posterior.
    outlier_floor   robust measurement model p(z|x) = (1 - eps) * L(x) + eps: a single frame can lower a
                    hypothesis by at most -log(eps), so a run of confidently wrong frames cannot wipe out
                    the right one at once (0 = off).
    max_inject      cap on the share of particles that recovery may replace per frame.
    proposals       optional list of T entries for recovery: None = no injection on that frame, or an [Nn, Ne]
                    probability map to draw injected particles from (default: the frame's retrieval posterior).
    cell_weight     optional [Nn, Ne] map in [0, 1] that scales the likelihood exponent per place, so evidence
                    from places expected to be unreliable (e.g. changed since the map was made) counts less.
    fix_fn          optional online refinement fix_fn(k, e_hat, n_hat) -> (e, n, score) | None,
                    called once the filter has converged (spread < fix_max_spread); the fix is
                    fused as a Gaussian measurement with std fix_sd.
    """
    T = sim_maps.shape[0]
    g = grid
    lo = np.array([g.e_coords[0], g.n_coords[0]])
    hi = np.array([g.e_coords[-1], g.n_coords[-1]])
    if init is None:
        P = rng.uniform(lo, hi, (n_particles, 2))
    else:
        P = np.asarray(init, float) + rng.normal(0, init_sd, (n_particles, 2))
    logw = np.zeros(n_particles)
    w_slow = w_fast = None
    H_max = math.log(g.Nn * g.Ne)
    est = np.zeros((T, 2)); spread = np.zeros(T); conf = np.zeros(T); injected = np.zeros(T)
    fixes = {}
    snapshots = {}

    def estimate(P, w):
        # weighted mean around the 100 m cell holding the most probability mass
        be = np.floor(P[:, 0] / 100); bn = np.floor(P[:, 1] / 100)
        keys = be * 100000 + bn
        uk, inv = np.unique(keys, return_inverse=True)
        best = uk[np.argmax(np.bincount(inv, weights=w))]
        c = np.array([(best // 100000 + 0.5) * 100, (best % 100000 + 0.5) * 100])
        near = np.sum((P - c) ** 2, 1) < (mode_radius + 70) ** 2
        wn = w[near]
        m = (P[near] * wn[:, None]).sum(0) / wn.sum()
        return m, math.sqrt(float((w * np.sum((P - m) ** 2, 1)).sum()))

    for k in range(T):
        if k > 0:                                    # predict with VO + per-particle noise
            d = np.array([sensors["vo_de"][k - 1], sensors["vo_dn"][k - 1]])
            s = 1 + rng.normal(0, motion_scale_sd, n_particles)
            r = np.radians(rng.normal(0, motion_rot_sd, n_particles))
            c, si = np.cos(r), np.sin(r)
            P[:, 0] += s * (c * d[0] - si * d[1])
            P[:, 1] += s * (si * d[0] + c * d[1])
            P += rng.normal(0, motion_xy_sd, P.shape)
            P = np.clip(P, lo, hi)
        S = sim_maps[k]
        H, post = softmax_entropy(S, beta)
        conf[k] = 1 - H / H_max
        c_k = float(np.clip(conf[k] / (np.median(conf[:k + 1]) + 1e-9), 0.1, 1.5)) if entropy_temper else 1.0
        sp = g.interp(S, P[:, 0], P[:, 1])
        ll = beta * c_k * (sp - S.max())
        if cell_weight is not None:
            ll = ll * g.interp(cell_weight, P[:, 0], P[:, 1])
        if outlier_floor > 0:
            ll = np.logaddexp(ll + math.log1p(-outlier_floor), math.log(outlier_floor))
        logw += ll
        logw -= logw.max()
        w = np.exp(logw); w /= w.sum()
        est[k], spread[k] = estimate(P, w)
        if fix_fn is not None and spread[k] < fix_max_spread:
            fx = fix_fn(k, est[k][0], est[k][1])
            if fx is not None:
                fixes[k] = fx
                logw += -0.5 * ((P[:, 0] - fx[0]) ** 2 + (P[:, 1] - fx[1]) ** 2) / fix_sd ** 2
                logw -= logw.max()
                w = np.exp(logw); w /= w.sum()
                est[k], spread[k] = estimate(P, w)
        if k in (0, 2, 5, 15, T // 2, T - 1):
            snapshots[k] = (P.copy(), w.copy())
        # augmented-MCL bookkeeping: how well do the particles explain this frame?
        w_avg = float(np.mean(np.exp(beta * (sp - S.max()))))
        w_slow = w_avg if w_slow is None else w_slow + 0.05 * (w_avg - w_slow)
        w_fast = w_avg if w_fast is None else w_fast + 0.4 * (w_avg - w_fast)
        # systematic resampling when the effective sample size collapses
        if 1.0 / np.sum(w ** 2) < n_particles / 2:
            u = (rng.random() + np.arange(n_particles)) / n_particles
            idx = np.minimum(np.searchsorted(np.cumsum(w), u), n_particles - 1)
            P = P[idx]
            logw = np.zeros(n_particles)
        prop = post if proposals is None else proposals[k]
        if recovery and prop is not None:
            rho = max(0.005, float(np.clip(1 - w_fast / max(w_slow, 1e-12), 0.0, max_inject)))
            m = int(rho * n_particles)
            if m > 0:
                pr = np.asarray(prop, float).ravel(); pr = pr / pr.sum()
                cells = rng.choice(pr.size, size=m, p=pr)
                repl = rng.choice(n_particles, size=m, replace=False)
                P[repl] = g.centers[cells] + rng.uniform(-g.stride / 2, g.stride / 2, (m, 2))
                logw[repl] = np.log(np.mean(np.exp(logw - logw.max())) + 1e-300) + logw.max()
                injected[k] = m
    return dict(est=est, spread=spread, conf=conf, injected=injected, snapshots=snapshots, fixes=fixes)


# ----------------------------------------------------------------------------
# 7. Local refinement against the reference orthophoto (SIFT baseline, DINOv2 dense)
# ----------------------------------------------------------------------------
_SIFT = None


def _rootsift(gray):
    global _SIFT
    if _SIFT is None:
        _SIFT = cv2.SIFT_create(nfeatures=3000, contrastThreshold=0.02)
    kp, des = _SIFT.detectAndCompute(gray, None)
    if des is None or len(kp) < 8:
        return kp, None
    des = des / (des.sum(1, keepdims=True) + 1e-7)
    return kp, np.sqrt(des).astype(np.float32)


def _prep_gray(rgb):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g)


def refine_position_sift(query_img, alt_est, heading_est, ref_map, e_hat, n_hat, search_m=150.0,
                    crop_m=280.0, hfov_deg=70.0, min_inliers=20, return_debug=False, pitch_est=0.0, roll_est=0.0):
    """Register the canonicalised query against a reference window around (e_hat, n_hat).
    Returns (e, n, n_inliers) or None.  Expects rotation ~0 and scale ~1 after
    canonicalisation, so implausible solutions are rejected."""
    out_q = int(round(crop_m / ref_map.gsd))
    q = canonicalize_query(query_img, alt_est, heading_est, crop_m, out_q, hfov_deg, pitch_est, roll_est)
    win_m = crop_m + 2 * search_m
    out_r = int(round(win_m / ref_map.gsd))
    r = crop_north_up(ref_map, e_hat, n_hat, win_m, out_r)
    kq, dq = _rootsift(_prep_gray(q))
    kr, dr = _rootsift(_prep_gray(r))
    if dq is None or dr is None:
        return None
    matches = cv2.BFMatcher(cv2.NORM_L2).knnMatch(dq, dr, k=2)
    good = [m for m, n2 in (p for p in matches if len(p) == 2) if m.distance < 0.85 * n2.distance]
    if len(good) < min_inliers:
        return None
    pq = np.float32([kq[m.queryIdx].pt for m in good])
    pr = np.float32([kr[m.trainIdx].pt for m in good])
    M, inl = cv2.estimateAffinePartial2D(pq, pr, method=cv2.RANSAC, ransacReprojThreshold=4.0,
                                         maxIters=4000, confidence=0.999)
    if M is None:
        return None
    n_in = int(inl.sum())
    scale = math.hypot(M[0, 0], M[1, 0])
    rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    if n_in < min_inliers or not (0.85 < scale < 1.18) or abs(rot) > 15:
        return None
    cxq = np.array([out_q / 2, out_q / 2, 1.0])
    ur, vr = M @ cxq
    e = e_hat + (ur - out_r / 2) * ref_map.gsd
    n = n_hat - (vr - out_r / 2) * ref_map.gsd
    if return_debug:
        return e, n, n_in, dict(q=q, r=r, pq=pq[inl.ravel() == 1], pr=pr[inl.ravel() == 1])
    return e, n, n_in


def refine_position_dense(describer, query_img, alt_est, heading_est, ref_map, e_hat, n_hat,
                          search_m=150.0, crop_m=280.0, mpp=1.0, hfov_deg=70.0, min_inliers=12,
                          return_debug=False, pitch_est=0.0, roll_est=0.0):
    """Match DINOv2 patch tokens of the canonicalised query against a reference window
    (mutual nearest neighbours), then RANSAC a similarity transform.  Robust to multi-year
    appearance change where SIFT fails.  Precision ~ a fraction of a 14-px patch."""
    oq = int(round(crop_m / mpp / 14)) * 14
    orr = int(round((crop_m + 2 * search_m) / mpp / 14)) * 14
    q = canonicalize_query(query_img, alt_est, heading_est, oq * mpp, oq, hfov_deg, pitch_est, roll_est)
    r = crop_north_up(ref_map, e_hat, n_hat, orr * mpp, orr)
    res = dense_similarity(describer, q, r, min_inliers)
    if res is None:
        return None
    M, n_in, pq, pr, inl = res
    scale = math.hypot(M[0, 0], M[1, 0])
    rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    if n_in < min_inliers or not (0.85 < scale < 1.18) or abs(rot) > 15:
        return None
    u, v = M @ np.array([oq / 2, oq / 2, 1.0])
    e = e_hat + (u - orr / 2) * mpp
    n = n_hat - (v - orr / 2) * mpp
    if return_debug:
        keep = inl.ravel() == 1
        return e, n, n_in, dict(q=q, r=r, pq=pq[keep], pr=pr[keep], rot=rot, scale=scale)
    return e, n, n_in


def dense_similarity(describer, q, r, min_inliers=12):
    """Mutual-nearest-neighbour DINOv2 patch matches from image q to image r, then a RANSAC
    similarity transform.  Returns (M [2x3] mapping q pixels -> r pixels, n_inliers, pq, pr, mask)."""
    tq, tr = describer.dense_tokens(q), describer.dense_tokens(r)
    hq, wq, d = tq.shape
    hr, wr, _ = tr.shape
    S = tq.reshape(-1, d) @ tr.reshape(-1, d).T
    a = S.argmax(1)
    b = S.argmax(0)
    qi = describer.torch.nonzero(b[a] == describer.torch.arange(len(a), device=a.device)).ravel()
    ri = a[qi]
    qi, ri = qi.cpu().numpy(), ri.cpu().numpy()
    if len(qi) < min_inliers:
        return None
    pq = np.stack([(qi % wq) * 14 + 7, (qi // wq) * 14 + 7], 1).astype(np.float32)
    pr = np.stack([(ri % wr) * 14 + 7, (ri // wr) * 14 + 7], 1).astype(np.float32)
    M, inl = cv2.estimateAffinePartial2D(pq, pr, method=cv2.RANSAC, ransacReprojThreshold=10.0,
                                         maxIters=5000, confidence=0.999)
    if M is None:
        return None
    return M, int(inl.sum()), pq, pr, inl


# ----------------------------------------------------------------------------
# 8. Map-only localizability (how unique is each place, judged from the reference alone)
# ----------------------------------------------------------------------------
def localizability_map(grid, desc, exclusion_m=500.0, chunk=1024, device="cpu"):
    """1 - max cosine similarity between a cell and any cell farther than exclusion_m.
    High = distinctive place, low = a look-alike exists elsewhere in the map."""
    import torch
    D = torch.from_numpy(desc).to(device)
    C = torch.from_numpy(grid.centers).float().to(device)
    out = np.zeros(len(desc), np.float32)
    for s in range(0, len(desc), chunk):
        sim = D[s:s + chunk] @ D.T
        d2 = torch.cdist(C[s:s + chunk], C)
        sim[d2 < exclusion_m] = -1
        out[s:s + chunk] = (1 - sim.max(1).values).cpu().numpy()
    return grid.to_map(out)


# ----------------------------------------------------------------------------
# 9. UAV-VisLoc: real drone flights over Google Earth satellite maps (11 flights, China)
#    Xu et al. 2024, arXiv:2405.11936, https://github.com/IntelliSensing/UAV-VisLoc
# ----------------------------------------------------------------------------
VISLOC_GDRIVE = {"example": "16tY7tPZiNIoyAhknvyXnp0jAfccIcHtL",   # UAV_VisLoc_example.zip, 2.0 GB, flight 03 only
                 "full": "1xYODANyilEMM3CfWh85APwkTHQeLTcCT"}      # UAV_VisLoc_dataset.zip, 16.4 GB, flights 01-11
# region and satellite-map date per flight (paper, Table II; drone dates are in each flight's CSV)
VISLOC_INFO = {"01": dict(region="Changjiang-20", satellite="2023-11"), "02": dict(region="Changjiang-23", satellite="2022-09"),
               "03": dict(region="Taizhou-1", satellite="2021-04"), "04": dict(region="Taizhou-6", satellite="2023-03"),
               "05": dict(region="Yunnan", satellite="2022-03"), "06": dict(region="Zhuxi", satellite="2022-09"),
               "07": dict(region="Donghuayuan", satellite="2023-06"), "08": dict(region="Huzhou-3", satellite="2023-07"),
               "09": dict(region="Huzhou-6", satellite="2024-01"), "10": dict(region="Huailai", satellite="2023-06"),
               "11": dict(region="Shandan", satellite="2021-03")}


class HttpRangeFile(io.RawIOBase):
    """Seekable, read-only view of a remote file served with HTTP Range support.
    Lets zipfile read the archive's index without downloading the archive."""

    def __init__(self, url, session=None, block=8 << 20, size=None):
        self.url, self.s, self.block = url, session or requests.Session(), block
        if size is None:
            r = self.s.get(url, headers={"Range": "bytes=0-0"}, timeout=60, stream=True)
            r.raise_for_status()
            if r.status_code != 206 or "Content-Range" not in r.headers:
                body = r.raw.read(4000).decode("utf8", "ignore") if "html" in r.headers.get("Content-Type", "") else ""
                if "Quota exceeded" in body or "quota" in body.lower():
                    raise IOError("Google Drive: 'Quota exceeded' for this file. Google limits how often a shared file can be "
                                  "downloaded; the limit resets within about a day. Retry later, use your own copy of the "
                                  "file (its own quota), or attach the data as a Kaggle dataset.")
                raise IOError(f"server does not support HTTP range requests (HTTP {r.status_code}, "
                              f"{r.headers.get('Content-Type')})")
            size = int(r.headers["Content-Range"].split("/")[-1])
            r.close()
        self.size = size
        self.pos, self.buf_start, self.buf = 0, -1, b""

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def get_range(self, start, end, stream=False, attempts=8):
        """One HTTP range request, retried with backoff. Non-streamed bodies are checked for length, so a
        connection cut mid-body is retried rather than returned short."""
        last = None
        for attempt in range(attempts):
            try:
                r = self.s.get(self.url, headers={"Range": f"bytes={start}-{end}"}, timeout=(30, 300), stream=stream)
                if r.status_code == 206 and (stream or len(r.content) == end - start + 1):
                    return r
                last = f"HTTP {r.status_code}" + ("" if r.status_code != 206 else f", {len(r.content)} of {end - start + 1} bytes")
                r.close()
            except requests.RequestException as e:
                last = f"{type(e).__name__}: {e}"
            threading.Event().wait(min(60.0, 2.0 ** attempt) + random.random())
        raise IOError(f"range request {start}-{end} failed after {attempts} attempts (last: {last}). If this is HTTP 403/429, "
                      "Google Drive is refusing downloads of this file for now (quota): retry later, or attach the data as a dataset.")

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b""
        if not (self.buf_start <= self.pos and self.pos + n <= self.buf_start + len(self.buf)):
            end = min(self.size, self.pos + max(n, self.block)) - 1
            self.buf_start, self.buf = self.pos, self.get_range(self.pos, end).content
        o = self.pos - self.buf_start
        out = self.buf[o:o + n]
        self.pos += len(out)
        return out

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def gdrive_direct_url(file_id, session):
    """Google Drive serves large files behind a 'virus scan' page; return the confirmed URL."""
    import re
    r = session.get("https://drive.usercontent.google.com/download",
                    params=dict(id=file_id, export="download"), timeout=60)
    m = re.search(r'name="uuid" value="([^"]+)"', r.text)
    return (f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
            + (f"&uuid={m.group(1)}" if m else ""))


def _extract_member_remote(rf, info, dest_dir, session):
    """Stream one zip member (stored or deflated) with a single range request, check its CRC."""
    import struct
    import zlib
    out = os.path.join(dest_dir, info.filename)
    if os.path.exists(out) and os.path.getsize(out) == info.file_size:
        return info.file_size
    os.makedirs(os.path.dirname(out), exist_ok=True)
    slack = 30 + len(info.filename.encode()) + 1024        # local header + name + (unknown) extra field
    if info.compress_size < 64 << 20:                       # small member: one request
        buf = rf.get_range(info.header_offset, info.header_offset + slack + info.compress_size - 1).content
        n, m = struct.unpack("<HH", buf[26:30])
        chunks = [buf[30 + n + m:30 + n + m + info.compress_size]]
    else:                                                   # large member: header, then 64 MB pieces, each retried
        h = rf.get_range(info.header_offset, info.header_offset + 29).content
        n, m = struct.unpack("<HH", h[26:30])
        start = info.header_offset + 30 + n + m
        end = start + info.compress_size - 1
        piece = 64 << 20
        chunks = (rf.get_range(p, min(end, p + piece - 1)).content for p in range(start, end + 1, piece))
    dec = zlib.decompressobj(-15) if info.compress_type == 8 else None
    crc, size = 0, 0
    with open(out + ".part", "wb") as f:
        for chunk in chunks:
            if dec is not None:
                chunk = dec.decompress(chunk)
            crc = zlib.crc32(chunk, crc); size += len(chunk); f.write(chunk)
        if dec is not None:
            tail = dec.flush(); crc = zlib.crc32(tail, crc); size += len(tail); f.write(tail)
    if crc != info.CRC or size != info.file_size:
        os.remove(out + ".part")
        raise IOError(f"CRC/size mismatch for {info.filename}")
    os.replace(out + ".part", out)
    return size


def visloc_fetch(dest_dir, flight="03", source="example", workers=4):
    """Download ONE UAV-VisLoc flight (its satellite map, CSV and drone images) plus the coordinate
    table from the authors' Google Drive zip.  Only that flight's bytes are transferred: the zip
    index is read with HTTP range requests and each member is streamed and CRC-checked."""
    import zipfile
    s = requests.Session()
    rf = HttpRangeFile(gdrive_direct_url(VISLOC_GDRIVE[source], s), s)
    z = zipfile.ZipFile(rf)
    want = [i for i in z.infolist() if not i.is_dir() and
            (i.filename.startswith(f"{flight}/") or "coordinates_range" in i.filename or i.filename.startswith("README"))]
    if not any(i.filename.startswith(f"{flight}/") for i in want):
        have = sorted({i.filename.split("/")[0] for i in z.infolist() if "/" in i.filename})
        raise ValueError(f"flight {flight} is not in the '{source}' archive (it has {have})")
    total = sum(i.file_size for i in want)
    print(f"UAV-VisLoc '{source}' archive: fetching flight {flight}, {len(want)} files, {total/1e9:.2f} GB "
          f"(of {rf.size/1e9:.1f} GB)", flush=True)
    t0 = time.time()
    local = threading.local()

    def one(i):
        if not hasattr(local, "rf"):
            local.rf = HttpRangeFile(rf.url, requests.Session(), size=rf.size)
        return _extract_member_remote(local.rf, i, dest_dir, None)
    with cf.ThreadPoolExecutor(workers) as ex:      # largest first so the satellite map starts at once
        list(ex.map(one, sorted(want, key=lambda i: -i.compress_size)))
    print(f"  done in {time.time() - t0:.0f}s -> {dest_dir}", flush=True)
    return dest_dir


def find_visloc_root(search_dirs, flight="03"):
    """A directory that holds '<flight>/<flight>.csv' (and, ideally, the coordinate-range table)."""
    import glob
    for d in search_dirs:
        if not d or not os.path.isdir(d):
            continue
        for csv in glob.glob(os.path.join(d, "**", flight, f"{flight}.csv"), recursive=True):
            return os.path.dirname(os.path.dirname(csv))
    return None


def _read_geotiff_bounds(path):
    """(lat_top, lon_left, lat_bottom, lon_right, H, W) from GeoTIFF tags, or None."""
    try:
        import tifffile
    except ImportError:
        return None
    with tifffile.TiffFile(path) as t:
        p = t.pages[0]
        tags = {tag.code: tag.value for tag in p.tags.values()}
    if 33550 not in tags or 33922 not in tags:
        return None
    sx, sy = tags[33550][:2]
    i, j, _, lon0, lat0, _ = tags[33922][:6]
    H, W = p.shape[:2]
    lon_left, lat_top = lon0 - i * sx, lat0 + j * sy
    return lat_top, lon_left, lat_top - H * sy, lon_left + W * sx, H, W


def _read_rgb_large(path):
    try:
        import tifffile
        img = tifffile.imread(path)
    except ImportError:
        Image.MAX_IMAGE_PIXELS = None
        img = np.asarray(Image.open(path).convert("RGB"))
    if img.ndim == 2:
        img = np.repeat(img[..., None], 3, 2)
    return img[..., :3]


def _shrink(img, f):
    """Integer box-filter downsampling in row strips (keeps peak memory low for 1+ Gpx maps)."""
    if f <= 1:
        return np.ascontiguousarray(img)
    H, W = (img.shape[0] // f) * f, (img.shape[1] // f) * f
    out = np.empty((H // f, W // f, 3), np.uint8)
    step = 256
    for r in range(0, H // f, step):
        strip = np.ascontiguousarray(img[r * f:min(H, (r + step) * f), :W])
        out[r:r + strip.shape[0] // f] = cv2.resize(strip, (W // f, strip.shape[0] // f), interpolation=cv2.INTER_AREA)
    return out


def _m_per_deg(lat_c):
    return (111132.954 - 559.822 * math.cos(2 * math.radians(lat_c)),
            111412.84 * math.cos(math.radians(lat_c)))


def load_visloc_map(root, flight="03", gsd=0.8, cache_dir=None):
    """Mosaic the flight's satellite GeoTIFF(s) into one north-up map with square pixels of `gsd` metres.
    The maps are WGS84 lat/lon rasters (equal degrees per pixel, so a pixel is ~15 % narrower than tall
    at 30 deg N); corners come from the GeoTIFF tags, else from satellite_coordinates_range.csv.
    Flight 09 ships as four tiles and is stitched here."""
    import glob
    import pandas as pd
    if cache_dir:
        cp = os.path.join(cache_dir, f"visloc_{flight}_map_{gsd:.2f}.npz")
        if os.path.exists(cp):
            z = np.load(cp)
            b = tuple(float(v) for v in z["bounds"])
            return _visloc_geomap(z["img"], gsd, b, flight), b
    tifs = sorted(glob.glob(os.path.join(root, flight, "*.tif")))
    if not tifs:
        raise FileNotFoundError(f"no .tif in {os.path.join(root, flight)}")
    bounds = [_read_geotiff_bounds(p) for p in tifs]
    if any(b is None for b in bounds):
        if len(tifs) > 1:
            raise ValueError("multi-tile map without GeoTIFF tags: cannot place the tiles")
        rng_csv = glob.glob(os.path.join(root, "*coordinates_range*.csv"))
        if not rng_csv:
            raise FileNotFoundError("no GeoTIFF tags and no satellite_coordinates_range.csv")
        t = pd.read_csv(rng_csv[0])
        row = t[t["mapname"].astype(str).str.contains(f"{flight}")].iloc[0]
        img0 = _read_rgb_large(tifs[0])
        bounds = [(row["LT_lat_map"], row["LT_lon_map"], row["RB_lat_map"], row["RB_lon_map"]) + img0.shape[:2]]
    lat_top = max(b[0] for b in bounds); lon_left = min(b[1] for b in bounds)
    lat_bot = min(b[2] for b in bounds); lon_right = max(b[3] for b in bounds)
    mlat, mlon = _m_per_deg(0.5 * (lat_top + lat_bot))
    Wm, Hm = (lon_right - lon_left) * mlon, (lat_top - lat_bot) * mlat
    canvas = np.zeros((int(round(Hm / gsd)), int(round(Wm / gsd)), 3), np.uint8)
    for p, b in zip(tifs, bounds):
        img = _read_rgb_large(p)
        gx, gy = (b[3] - b[1]) * mlon / img.shape[1], (b[0] - b[2]) * mlat / img.shape[0]
        img = _shrink(img, max(1, int(gsd / max(gx, gy))))
        x0 = int(round((b[1] - lon_left) * mlon / gsd)); y0 = int(round((lat_top - b[0]) * mlat / gsd))
        x1 = int(round((b[3] - lon_left) * mlon / gsd)); y1 = int(round((lat_top - b[2]) * mlat / gsd))
        x1, y1 = min(x1, canvas.shape[1]), min(y1, canvas.shape[0])
        canvas[y0:y1, x0:x1] = cv2.resize(img, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        del img
    b = (lat_top, lon_left, lat_bot, lon_right)
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        tmp = f"{cp[:-4]}.{os.getpid()}.tmp.npz"; np.savez(tmp, img=canvas, bounds=np.array(b)); os.replace(tmp, cp)     # whole or absent: another process may look for it now
    return _visloc_geomap(canvas, gsd, b, flight), b


def _visloc_geomap(img, gsd, b, flight):
    lat_top, lon_left, lat_bot, lon_right = b
    h, w = img.shape[:2]

    def px_to_latlon(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        return np.stack([lat_top - v / h * (lat_top - lat_bot), lon_left + u / w * (lon_right - lon_left)], -1)
    return GeoMap(img, gsd, name=f"UAV-VisLoc {flight} satellite", px_to_latlon=px_to_latlon)


def visloc_latlon_to_en(gmap, bounds, lat, lon):
    lat_top, lon_left, lat_bot, lon_right = bounds
    e = (np.asarray(lon, float) - lon_left) / (lon_right - lon_left) * gmap.width_m
    n = (np.asarray(lat, float) - lat_bot) / (lat_top - lat_bot) * gmap.height_m
    return np.stack([e, n], 1)


def load_visloc_frames(root, flight="03", step=1, max_frames=None, reduce=4, workers=8):
    """Read the flight CSV and its drone images (JPEG-decoded at 1/reduce size, which is fast)."""
    import pandas as pd
    df = pd.read_csv(os.path.join(root, flight, f"{flight}.csv"))
    df.columns = [c.strip() for c in df.columns]
    df = df.iloc[::step]
    if max_frames:
        df = df.head(max_frames)
    df = df.reset_index(drop=True)
    flag = {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2, 4: cv2.IMREAD_REDUCED_COLOR_4,
            8: cv2.IMREAD_REDUCED_COLOR_8}[reduce]

    def rd(fn):
        im = cv2.imread(os.path.join(root, flight, "drone", fn.strip()), flag)
        if im is None:
            raise FileNotFoundError(fn)
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    with cf.ThreadPoolExecutor(workers) as ex:
        imgs = list(ex.map(rd, df["filename"]))
    return df, imgs


def course_from_track(gt):
    """Direction of travel (deg clockwise from north) from consecutive positions."""
    d = np.diff(gt, axis=0)
    c = np.degrees(np.arctan2(d[:, 0], d[:, 1])) % 360
    return np.concatenate([c, c[-1:]])


def calibrate_camera(describer, imgs, alts, yaw, gmap, gt, idx, hfovs=(45.0, 60.0, 75.0), crop_px=238,
                     ref_px=350, min_inliers=12, iters=2, max_rot_ok=6.0):
    """One-off camera calibration from a few frames with known position (in practice: an earlier
    flight, or the minutes before GNSS is lost).  Estimates
      sign    whether the logged yaw turns clockwise (+1) or counter-clockwise (-1),
      offset  the camera mount: heading of 'image up' = sign * yaw + offset,
      hfov    the horizontal field of view (the images carry no EXIF),
      lever   where the photo centre lies relative to the logged position, in metres forward / right of
              'image up' (a time lag between photo and GPS, or a tilted camera, shows up as a forward offset),
    by registering the north-up warped frame to the map at its true position with dense DINOv2 patch
    matching (`dense_similarity`).  The residual rotation of that registration is the heading error and
    its residual scale is tan(true_fov / 2) / tan(assumed_fov / 2).  Both signs are fitted; on a survey
    flown in two opposite directions only the right sign brings *both* directions to ~0 deg residual."""
    yaw = np.asarray(yaw, float)
    alts = np.asarray(alts, float)

    def run(sign, offset, hfov):
        out = []
        for k in idx:
            q = canonicalize_query(imgs[k], alts[k], sign * yaw[k] + offset, crop_px, crop_px, hfov)
            r = crop_north_up(gmap, gt[k][0], gt[k][1], ref_px, ref_px)     # 1 m per pixel
            res = dense_similarity(describer, q, r, 6)
            if res is None:
                out.append((0, np.nan, np.nan, np.nan, np.nan))
            else:
                M, ni = res[0], res[1]
                u, v = M @ np.array([crop_px / 2, crop_px / 2, 1.0])
                h = math.radians(sign * yaw[k] + offset)
                de, dn = u - ref_px / 2, -(v - ref_px / 2)          # metres east / north of the logged position
                out.append((ni, math.degrees(math.atan2(M[1, 0], M[0, 0])), math.hypot(M[0, 0], M[1, 0]),
                            de * math.sin(h) + dn * math.cos(h), de * math.cos(h) - dn * math.sin(h)))
        return np.array(out, float)

    fits = {}
    for sign in (1, -1):
        trials = {(m, h): run(sign, float(m), h) for m in (0, 90, 180, 270) for h in hfovs}
        mount, hfov = max(trials, key=lambda key: np.nansum(trials[key][:, 0]))
        offset, hfov = float(mount), float(hfov)
        t = trials[(mount, hfov)]
        for _ in range(iters):
            ok = t[:, 0] >= min_inliers
            if ok.sum() < 3:
                break
            offset = (offset + float(np.median(t[ok, 1]))) % 360
            hfov = math.degrees(2 * math.atan(float(np.median(t[ok, 2])) * math.tan(math.radians(hfov) / 2)))
            t = run(sign, offset, hfov)
        ok = t[:, 0] >= min_inliers
        good = ok & (np.abs(t[:, 1]) < max_rot_ok)
        fits[sign] = dict(sign=sign, offset=offset, hfov=hfov, mount=mount, frames_registered=int(ok.sum()),
                          frames_aligned=int(good.sum()), mean_inliers=float(np.nanmean(t[:, 0])),
                          residual_rot_deg=float(np.median(np.abs(t[ok, 1]))) if ok.any() else float("nan"),
                          residual_scale=float(np.median(t[ok, 2])) if ok.any() else float("nan"),
                          lever_fwd_m=float(np.median(t[good, 3])) if good.any() else 0.0,
                          lever_right_m=float(np.median(t[good, 4])) if good.any() else 0.0,
                          per_frame=t)
    best = max(fits.values(), key=lambda f: (f["frames_aligned"], f["mean_inliers"]))
    out = {k: v for k, v in best.items() if k != "per_frame"}
    out.update(n_frames=len(idx), per_frame=best["per_frame"],
               other_sign={k: fits[-best["sign"]][k] for k in ("offset", "hfov", "frames_aligned", "mean_inliers")})
    return out


def lever_offset(heading_deg, fwd_m, right_m):
    """[T, 2] east/north vector from the logged position to the photo centre (see calibrate_camera)."""
    h = np.radians(np.asarray(heading_deg, float))
    return np.stack([fwd_m * np.sin(h) + right_m * np.cos(h), fwd_m * np.cos(h) - right_m * np.sin(h)], 1)
