"""Structural similarity (SSIM) comparison of two images."""
from __future__ import annotations

import numpy as np
from PIL import Image

from src.core.image_utils import ImageError
from src.schemas.operations import CompareResult


def _gaussian_window(size: int = 7, sigma: float = 1.5) -> np.ndarray:
    """Build a normalised 2-D Gaussian kernel."""
    ax = np.arange(-size // 2 + 1, size // 2 + 1)
    xx, yy = np.meshgrid(ax, ax)
    kernel = np.exp(-(xx**2 + yy**2) / (2.0 * sigma**2))
    return kernel / kernel.sum()


def _filter2(img: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Valid-mode 2-D convolution using FFT-free sliding windows."""
    from numpy.lib.stride_tricks import sliding_window_view

    windows = sliding_window_view(img, kernel.shape)
    return np.einsum("ijkl,kl->ij", windows, kernel)


def compute_ssim(a: Image.Image, b: Image.Image) -> CompareResult:
    """Compute a single-scale SSIM score between two images.

    Both images are converted to greyscale and, if their dimensions differ,
    ``b`` is resized to match ``a``. A pure-NumPy implementation keeps the
    dependency surface small and deterministic for tests.
    """
    if a.size != b.size:
        b = b.resize(a.size, Image.LANCZOS)

    ga = np.asarray(a.convert("L"), dtype=np.float64)
    gb = np.asarray(b.convert("L"), dtype=np.float64)
    if ga.shape[0] < 7 or ga.shape[1] < 7:
        raise ImageError("Images too small for SSIM (need >= 7px per side)")

    k1, k2, L = 0.01, 0.03, 255.0
    c1, c2 = (k1 * L) ** 2, (k2 * L) ** 2
    win = _gaussian_window()

    mu_a = _filter2(ga, win)
    mu_b = _filter2(gb, win)
    mu_a2, mu_b2, mu_ab = mu_a**2, mu_b**2, mu_a * mu_b

    sigma_a2 = _filter2(ga * ga, win) - mu_a2
    sigma_b2 = _filter2(gb * gb, win) - mu_b2
    sigma_ab = _filter2(ga * gb, win) - mu_ab

    ssim_map = ((2 * mu_ab + c1) * (2 * sigma_ab + c2)) / (
        (mu_a2 + mu_b2 + c1) * (sigma_a2 + sigma_b2 + c2)
    )
    score = float(np.clip(ssim_map.mean(), -1.0, 1.0))

    return CompareResult(
        ssim=round(score, 6),
        identical=score >= 0.9999,
        width=a.width,
        height=a.height,
    )
