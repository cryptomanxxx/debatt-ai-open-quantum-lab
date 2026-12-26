"""Reproduce two Aer behaviours that would have corrupted this experiment. Writes aer_pitfalls.json.

The shot-branching rows differ between runs even with a fixed seed.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from qiskit_aer import AerSimulator

import circuits
import model

P, ETA, ROUNDS = 0.05, 0.01, 3


def compare(job):
    """Compare one simulator setting with the exact model, on the circuit with reused ancillas."""
    method, branching, shots, seed = job
    simulator = AerSimulator(method=method, noise_model=circuits.noise_model(P, ETA, range(5)),
                             seed_simulator=seed, max_parallel_threads=1,
                             shot_branching_enable=branching,
                             shot_branching_sampling_enable=branching)
    circuit = circuits.memory_circuit(ROUNDS, reuse_ancillas=True)
    counts = simulator.run(circuit, shots=shots).result().get_counts()
    table = np.zeros((4**ROUNDS, 8))
    for key, count in counts.items():
        readout, *late_to_early = (int(part, 2) for part in key.split())
        history = sum(s << (2 * k) for k, s in enumerate(late_to_early))
        table[history, readout] += count
    failures = int((table * model.lookup_decisions(ROUNDS)).sum())
    expected = shots * model.history_probabilities(P, ETA, ROUNDS)
    cells = expected >= 5
    chi_squared = ((table - expected)[cells] ** 2 / expected[cells]).sum()
    exact = model.lookup_failure(P, ETA, ROUNDS)
    z = (failures - shots * exact) / np.sqrt(shots * exact * (1 - exact))
    return {"method": method, "shot_branching": branching, "shots": shots, "seed": seed,
            "sampled": failures / shots, "exact": exact, "z": z,
            "chi_squared": chi_squared, "cells": int(cells.sum())}


def shot_values(seed, shots=2000):
    simulator = AerSimulator(method="stabilizer", noise_model=circuits.noise_model(P, 1, (0,)),
                             seed_simulator=seed, max_parallel_threads=1)
    return simulator.run(circuits.bare_circuit(1), shots=shots, memory=True).result().get_memory()


if __name__ == "__main__":
    jobs = [("density_matrix", True, 200_000, 1), ("density_matrix", True, 200_000, 1),
            ("density_matrix", False, 40_000, 1), ("stabilizer", False, 40_000, 1)]
    with ProcessPoolExecutor(4) as pool:
        branching = list(pool.map(compare, jobs))
    first, second = shot_values(1), shot_values(2)
    seeds = {"compared": len(first) - 1,
             "shot k+1 of seed 1 equals shot k of seed 2": sum(a == b for a, b in zip(first[1:], second))}
    text = json.dumps({"shot_branching": branching, "adjacent_seeds": seeds}, indent=1)
    Path(__file__).with_name("aer_pitfalls.json").write_text(text + "\n")
    print(text)
