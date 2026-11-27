"""Classical simulated annealing for the CA-QIS QUBO model."""

from __future__ import annotations

from time import perf_counter

import numpy as np

from .qubo import QuboModel


def simulated_annealing(
    model: QuboModel,
    *,
    seed: int = 42,
    time_budget_s: float = 0.25,
    max_sweeps: int = 2_000,
    initial_temperature: float | None = None,
    final_temperature: float = 0.01,
    initial_bits: np.ndarray | None = None,
) -> tuple[np.ndarray, float, float]:
    """Return best binary state, its QUBO energy, and elapsed milliseconds.

    This is a classical Metropolis simulated-annealing heuristic. It makes no
    claim of quantum execution or quantum speedup. The wall-clock budget is a
    stopping bound, not a real-time guarantee.
    """
    if time_budget_s <= 0 or max_sweeps <= 0:
        raise ValueError("time budget and max_sweeps must be positive")
    start_temperature = (
        max(2.0, model.penalty_weight * 2.0)
        if initial_temperature is None
        else initial_temperature
    )
    if start_temperature <= 0 or final_temperature <= 0:
        raise ValueError("temperatures must be positive")

    started = perf_counter()
    count = len(model.labels)
    if count == 0:
        empty = np.zeros(0, dtype=np.int8)
        return empty, 0.0, (perf_counter() - started) * 1000.0

    rng = np.random.default_rng(seed)
    if initial_bits is None:
        current = rng.integers(0, 2, size=count, dtype=np.int8)
    else:
        current = np.asarray(initial_bits, dtype=np.int8).copy()
        if current.shape != (count,) or not np.isin(current, (0, 1)).all():
            raise ValueError("initial_bits must be a binary vector matching the QUBO")
    current_energy = model.energy(current)
    best = current.copy()
    best_energy = current_energy
    matrix = model.matrix
    local_field = matrix @ current
    indices = np.arange(count)

    for sweep in range(max_sweeps):
        fraction = sweep / max(1, max_sweeps - 1)
        temperature = start_temperature * (
            final_temperature / start_temperature
        ) ** fraction
        for index in rng.permutation(indices):
            bit = int(current[index])
            delta = (1 - 2 * bit) * (
                matrix[index, index]
                + 2.0 * (local_field[index] - matrix[index, index] * bit)
            )
            if delta <= 0 or rng.random() < np.exp(-delta / temperature):
                flip = 1 - 2 * bit
                current[index] = 1 - bit
                local_field += matrix[:, index] * flip
                current_energy += delta
                if current_energy < best_energy:
                    best_energy = current_energy
                    best = current.copy()
        if perf_counter() - started >= time_budget_s:
            break

    elapsed_ms = (perf_counter() - started) * 1000.0
    return best, float(best_energy), elapsed_ms
