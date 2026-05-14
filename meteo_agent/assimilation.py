from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .transforms import distribution_diagnostics, gamma_wilson_hilferty_score


@dataclass
class AssimilationResult:
    lat_grid: np.ndarray
    lon_grid: np.ndarray
    background: np.ndarray
    obs_grid: np.ndarray
    analysis: np.ndarray
    station_table: pd.DataFrame
    metrics: dict


def make_demo_fields(seed: int = 7) -> tuple[np.ndarray, np.ndarray, np.ndarray, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    lats = np.linspace(30.0, 42.0, 31)
    lons = np.linspace(105.0, 122.0, 41)
    lon_grid, lat_grid = np.meshgrid(lons, lats)

    background = (
        8
        + 18 * np.exp(-((lat_grid - 35.5) ** 2 / 28 + (lon_grid - 114.5) ** 2 / 42))
        + 3 * np.sin((lon_grid - 105) / 17 * np.pi)
        + rng.normal(0, 0.8, size=lat_grid.shape)
    )
    background = np.clip(background, 0, None)

    n_stations = 45
    station_lats = rng.uniform(lats.min(), lats.max(), n_stations)
    station_lons = rng.uniform(lons.min(), lons.max(), n_stations)
    true_signal = (
        9
        + 20 * np.exp(-((station_lats - 35.0) ** 2 / 22 + (station_lons - 113.5) ** 2 / 35))
        + 5 * np.sin((station_lons - 105) / 17 * np.pi)
    )
    observed = np.clip(true_signal + rng.gamma(shape=1.8, scale=1.8, size=n_stations) - 2.0, 0, None)
    station_table = pd.DataFrame({"lat": station_lats, "lon": station_lons, "obs": observed})
    return lat_grid, lon_grid, background, station_table


def idw_to_grid(
    stations: pd.DataFrame,
    lat_grid: np.ndarray,
    lon_grid: np.ndarray,
    value_col: str = "obs",
    power: float = 2.0,
    max_distance: float | None = None,
) -> np.ndarray:
    values = np.full(lat_grid.shape, np.nan, dtype=float)
    station_lats = stations["lat"].to_numpy(float)
    station_lons = stations["lon"].to_numpy(float)
    station_values = stations[value_col].to_numpy(float)

    for index in np.ndindex(lat_grid.shape):
        distances = np.sqrt((station_lats - lat_grid[index]) ** 2 + (station_lons - lon_grid[index]) ** 2)
        if max_distance is not None:
            keep = distances <= max_distance
        else:
            keep = np.ones_like(distances, dtype=bool)
        if not np.any(keep):
            continue
        distances = distances[keep]
        vals = station_values[keep]
        exact = distances < 1e-10
        if np.any(exact):
            values[index] = float(vals[exact][0])
        else:
            weights = 1.0 / np.maximum(distances, 1e-8) ** power
            values[index] = float(np.sum(weights * vals) / np.sum(weights))
    return values


def nudging_analysis(background: np.ndarray, obs_grid: np.ndarray, alpha: float = 0.65) -> np.ndarray:
    alpha = float(np.clip(alpha, 0.0, 1.0))
    return np.where(np.isfinite(obs_grid), (1 - alpha) * background + alpha * obs_grid, background)


def nearest_grid_values(field: np.ndarray, lat_grid: np.ndarray, lon_grid: np.ndarray, stations: pd.DataFrame) -> np.ndarray:
    values = []
    for _, row in stations.iterrows():
        distance = (lat_grid - row["lat"]) ** 2 + (lon_grid - row["lon"]) ** 2
        index = np.unravel_index(np.argmin(distance), distance.shape)
        values.append(field[index])
    return np.asarray(values, dtype=float)


def evaluate_against_stations(field: np.ndarray, lat_grid: np.ndarray, lon_grid: np.ndarray, stations: pd.DataFrame) -> dict:
    pred = nearest_grid_values(field, lat_grid, lon_grid, stations)
    obs = stations["obs"].to_numpy(float)
    errors = pred - obs
    return {
        "bias": float(np.mean(errors)),
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors**2))),
        "corr": float(np.corrcoef(pred, obs)[0, 1]) if len(obs) > 1 else float("nan"),
    }


def run_station_grid_assimilation(alpha: float = 0.65) -> AssimilationResult:
    lat_grid, lon_grid, background, stations = make_demo_fields()
    obs_grid = idw_to_grid(stations, lat_grid, lon_grid, value_col="obs", power=2.0)
    analysis = nudging_analysis(background, obs_grid, alpha=alpha)
    metrics = {
        "background_vs_station": evaluate_against_stations(background, lat_grid, lon_grid, stations),
        "analysis_vs_station": evaluate_against_stations(analysis, lat_grid, lon_grid, stations),
        "background_distribution": distribution_diagnostics(background),
        "analysis_distribution": distribution_diagnostics(analysis),
        "gamma_score_distribution": distribution_diagnostics(gamma_wilson_hilferty_score(analysis)),
    }
    return AssimilationResult(lat_grid, lon_grid, background, obs_grid, analysis, stations, metrics)


def save_assimilation_plot(result: AssimilationResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), constrained_layout=True)
    panels = [
        ("Background", result.background),
        ("IDW observation grid", result.obs_grid),
        ("Nudging analysis", result.analysis),
    ]
    vmin = float(np.nanmin([np.nanmin(p[1]) for p in panels]))
    vmax = float(np.nanmax([np.nanmax(p[1]) for p in panels]))
    for ax, (title, field) in zip(axes, panels):
        mesh = ax.pcolormesh(result.lon_grid, result.lat_grid, field, shading="auto", vmin=vmin, vmax=vmax, cmap="YlGnBu")
        ax.scatter(result.station_table["lon"], result.station_table["lat"], s=12, c="black", alpha=0.7)
        ax.set_title(title)
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
    fig.colorbar(mesh, ax=axes, shrink=0.85, label="Precipitation-like value")
    fig.savefig(path, dpi=160)
    plt.close(fig)
