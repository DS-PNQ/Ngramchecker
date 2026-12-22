"""SuperPoint's non-maximum suppression, same output, faster on a CPU: the (2r+1)^2 maximum filter is split into its two axes
and each axis into log2 steps. A maximum has no rounding, so every value is identical (python fastnms.py checks it)."""
import torch


def max_filter(x, r):
    """max_pool2d(x, 2r+1, stride 1, padding r) over the last two axes"""
    k = 2 * r + 1
    for ax in (-1, -2):
        n = x.shape[ax]; m = torch.nn.functional.pad(x, (r, r) if ax == -1 else (0, 0, r, r), value=float("-inf")); w = 1
        while 2 * w <= k:
            m = torch.maximum(m.narrow(ax, 0, m.shape[ax] - w), m.narrow(ax, w, m.shape[ax] - w)); w *= 2
        x = torch.maximum(m.narrow(ax, 0, n), m.narrow(ax, k - w, n)) if w < k else m
    return x


def simple_nms(scores, nms_radius):
    """transformers' simple_nms with the filter above"""
    if nms_radius < 0:
        raise ValueError("Expected positive values for nms_radius")
    zeros = torch.zeros_like(scores); max_mask = scores == max_filter(scores, nms_radius)
    for _ in range(2):
        supp_mask = max_filter(max_mask.float(), nms_radius) > 0; supp_scores = torch.where(supp_mask, zeros, scores)
        new_max_mask = supp_scores == max_filter(supp_scores, nms_radius); max_mask = max_mask | (new_max_mask & (~supp_mask))
    return torch.where(max_mask, scores, zeros)


def install():
    import transformers.models.superpoint.modeling_superpoint as sp
    assert hasattr(sp, "simple_nms"); sp.simple_nms_original = getattr(sp, "simple_nms_original", sp.simple_nms); sp.simple_nms = simple_nms


if __name__ == "__main__":
    import inspect, transformers.models.superpoint.modeling_superpoint as sp
    print(inspect.getsource(sp.simple_nms)); g = torch.Generator().manual_seed(0)
    for r in (1, 2, 3, 4, 5, 7):
        for shape in ((1, 40, 57), (2, 832, 832), (3, 9, 200)):
            for x in (torch.rand(shape, generator=g), (torch.rand(shape, generator=g) * 6).round() / 6):       # the second one is full of ties
                assert torch.equal(torch.nn.functional.max_pool2d(x, 2 * r + 1, 1, r), max_filter(x, r)); assert torch.equal(sp.simple_nms(x, r), simple_nms(x, r))
    print("identical")
