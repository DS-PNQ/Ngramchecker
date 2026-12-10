"""C20, pitch/roll error sensitivity: shared pieces. See research/prereg_c20.md.

Jamming that disturbs the magnetometer corrupts yaw, not pitch and roll: an attitude filter takes those from the
gyroscope and the gravity direction. Without GNSS aiding they are still less accurate than the logged values. C20
replaces the logged pitch and roll of every TEST photo by logged + e, e ~ N(0, SIGMA) per axis and photo, drawn once
for the whole flight with seed 20 (independent of the split). Training photos keep their logged attitude.
Everything else is C16's frozen pipeline (c16_params.json)."""
import numpy as np

SIGMA = 2.0
SEED = 20


def tilt_errors(T, sigma=SIGMA, seed=SEED):
    """(T, 2) errors in degrees: column 0 pitch, column 1 roll."""
    return np.random.default_rng(seed).normal(0.0, sigma, (T, 2))


def perturb(pitch, roll, idx, sigma=SIGMA, seed=SEED):
    """Copies of pitch and roll with the errors added at the photo indices idx only."""
    e = tilt_errors(len(pitch), sigma, seed)
    p, r = np.array(pitch, float, copy=True), np.array(roll, float, copy=True)
    idx = np.asarray(idx, int)
    p[idx] += e[idx, 0]; r[idx] += e[idx, 1]
    return p, r


def test_union(T):
    """Test photos of both splits (same-area: every 5th from 2; cross-area: the last 20%)."""
    return np.union1d(np.arange(2, T, 5), np.arange(int(0.8 * T), T))
