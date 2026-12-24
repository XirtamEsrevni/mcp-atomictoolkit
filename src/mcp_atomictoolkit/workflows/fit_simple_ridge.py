"""Simple ridge regression on energy vs volume (or scalar descriptor).

Fits a lightweight linear model to labeled structures and registers a
predictive calculator-style wrapper. Intended for quick experiments on
small datasets produced by the toolkit.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from ase.io import read

from mcp_atomictoolkit.calculator_registry import register_calculator
from mcp_atomictoolkit.workflows.fit_provenance import (
    build_fit_provenance,
    save_fit_with_provenance,
)


class RidgeEnergyModel:
    """Minimal energy model: E = w0 + w1 * volume (+ optional w2 * n_atoms)."""

    def __init__(self, weights: np.ndarray, feature_names: List[str]):
        self.weights = np.asarray(weights, dtype=float)
        self.feature_names = feature_names

    def predict(self, atoms) -> float:
        feats = self._features(atoms)
        return float(np.dot(self.weights, feats))

    def _features(self, atoms) -> np.ndarray:
        vol = float(atoms.get_volume())
        n = float(len(atoms))
        # bias, volume, n_atoms
        return np.array([1.0, vol, n], dtype=float)


def fit_simple_ridge(
    input_paths: Sequence[str],
    reference_energies: Sequence[float],
    name: str = "fitted_ridge",
    ridge_lambda: float = 1e-3,
    output_filepath: str = "ridge_fit.json",
) -> Dict[str, Any]:
    """Fit a ridge model on volume (+ atom count) to reference energies.

    Returns parameters, RMSE, and a provenance-bearing JSON artifact.
    Also registers a callable energy predictor under `name`.
    """
    if len(input_paths) != len(reference_energies):
        return {"status": "error", "message": "input_paths and reference_energies must match in length"}

    X_rows = []
    y = []
    for path, e in zip(input_paths, reference_energies):
        atoms = read(path)
        vol = float(atoms.get_volume())
        n = float(len(atoms))
        X_rows.append([1.0, vol, n])
        y.append(float(e))

    X = np.asarray(X_rows, dtype=float)
    y = np.asarray(y, dtype=float)
    # Ridge: (X^T X + λ I) w = X^T y  (do not regularize bias)
    xtx = X.T @ X
    reg = ridge_lambda * np.eye(X.shape[1])
    reg[0, 0] = 0.0
    try:
        w = np.linalg.solve(xtx + reg, X.T @ y)
    except np.linalg.LinAlgError:
        w = np.linalg.lstsq(X, y, rcond=None)[0]

    preds = X @ w
    rmse = float(np.sqrt(np.mean((preds - y) ** 2)))

    model = RidgeEnergyModel(w, ["bias", "volume", "n_atoms"])

    def _factory():
        return model

    register_calculator(name, _factory)

    parameters = {
        "weights": w.tolist(),
        "feature_names": ["bias", "volume", "n_atoms"],
        "ridge_lambda": ridge_lambda,
        "rmse": rmse,
        "n_train": len(y),
    }
    provenance = build_fit_provenance(
        method="ridge_energy_vs_volume",
        input_filepath=input_paths[0] if input_paths else "",
        parameters=parameters,
        notes=f"trained on {len(y)} structures; RMSE={rmse:.6f}",
    )
    out_path = save_fit_with_provenance(parameters, provenance, output_filepath)

    return {
        "status": "ok",
        "name": name,
        "rmse": rmse,
        "weights": w.tolist(),
        "output_filepath": out_path,
        "provenance": provenance,
        "registered": True,
    }
