from __future__ import annotations

from statistics import NormalDist

import numpy as np


def safe_log1p(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    arr = np.where(arr < 0, np.nan, arr)
    return np.log1p(arr)


def empirical_normal_score(values: np.ndarray) -> np.ndarray:
    """Map data to approximate standard normal scores by empirical CDF."""
    arr = np.asarray(values, dtype=float)
    flat = arr.ravel()
    mask = np.isfinite(flat)
    result = np.full_like(flat, np.nan, dtype=float)
    valid = flat[mask]
    if valid.size == 0:
        return result.reshape(arr.shape)
    order = np.argsort(valid)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, valid.size + 1)
    probs = (ranks - 0.375) / (valid.size + 0.25)
    nd = NormalDist()
    result[mask] = [nd.inv_cdf(float(p)) for p in probs]
    return result.reshape(arr.shape)


def gamma_moments(values: np.ndarray) -> tuple[float, float]:
    """Estimate Gamma shape and scale by moments for positive values."""
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr) & (arr > 0)]
    if arr.size < 2:
        return 1.0, 1.0
    mean = float(np.mean(arr))
    variance = float(np.var(arr, ddof=1))
    if mean <= 0 or variance <= 0:
        return 1.0, max(mean, 1e-6)
    shape = mean * mean / variance
    scale = variance / mean
    return max(shape, 1e-6), max(scale, 1e-6)


def gamma_wilson_hilferty_score(values: np.ndarray) -> np.ndarray:
    """Approximate Gamma-standardized scores for skewed precipitation-like data.

    Zero values are handled separately with an empirical zero probability and
    positive values use the Wilson-Hilferty cube-root normal approximation.
    """
    arr = np.asarray(values, dtype=float)
    result = np.full_like(arr, np.nan, dtype=float)
    valid = np.isfinite(arr) & (arr >= 0)
    if not np.any(valid):
        return result

    positive = arr[valid & (arr > 0)]
    zero_probability = float(np.mean(arr[valid] == 0))
    shape, scale = gamma_moments(positive)

    pos_mask = valid & (arr > 0)
    y = arr[pos_mask] / scale
    z = ((y / shape) ** (1 / 3) - (1 - 1 / (9 * shape))) / np.sqrt(1 / (9 * shape))
    if zero_probability > 0:
        z = (1 - zero_probability) * z
        zero_score = NormalDist().inv_cdf(min(max(zero_probability / 2, 1e-4), 0.9999))
        result[valid & (arr == 0)] = zero_score
    result[pos_mask] = z
    return result


def distribution_diagnostics(values: np.ndarray) -> dict:
    arr = np.asarray(values, dtype=float)
    valid = arr[np.isfinite(arr)]
    if valid.size == 0:
        return {"count": 0}
    mean = float(np.mean(valid))
    std = float(np.std(valid, ddof=1)) if valid.size > 1 else 0.0
    centered = valid - mean
    skew = float(np.mean(centered**3) / (std**3)) if std > 0 else 0.0
    kurtosis = float(np.mean(centered**4) / (std**4)) if std > 0 else 0.0
    return {
        "count": int(valid.size),
        "mean": mean,
        "std": std,
        "min": float(np.min(valid)),
        "max": float(np.max(valid)),
        "zero_share": float(np.mean(valid == 0)),
        "skewness": skew,
        "kurtosis": kurtosis,
        "gamma_shape_scale": gamma_moments(valid),
    }

