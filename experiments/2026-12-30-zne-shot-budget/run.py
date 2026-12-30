"""Run the experiment described in README.md and write results.json."""

import json
import platform
from pathlib import Path

import numpy as np
import qiskit
import qiskit_aer

import circuits
import estimators as est

SEED = 20261230
REPETITIONS = 4000
AER_SHOTS = 200_000
QUBITS = (4, 6, 8, 10)
ERROR_RATES = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2)
BUDGETS = [6 * round(b / 6) for b in np.geomspace(100, 1e7, 16)]
ZNE = ("linear", "quadratic", "exponential")


def sample_row(tables, ideal, exact, budget, rng):
    estimates, fallback = est.sampled_estimates(tables, budget, REPETITIONS, rng)
    row = {"budget": budget, "exponential_fallback_rate": fallback}
    for name, values in estimates.items():
        squared = (values - ideal) ** 2
        row[name] = {"mse": float(squared.mean()), "se": float(squared.std(ddof=1) / np.sqrt(REPETITIONS))}
        if name in exact:
            bias, unit = exact[name]
            row[name]["exact_mse"] = bias**2 + unit / budget
            row[name]["z"] = (row[name]["mse"] - row[name]["exact_mse"]) / row[name]["se"]
    return row


def sampled_bracket(samples, name):
    """Last budget where plain wins and first later one where ZNE wins, both by more than 3 standard errors."""
    z = [(r["plain"]["mse"] - r[name]["mse"]) / np.hypot(r["plain"]["se"], r[name]["se"]) for r in samples]
    plain_wins = [r["budget"] for r, s in zip(samples, z) if s < -3]
    last = max(plain_wins, default=None)
    zne_wins = [r["budget"] for r, s in zip(samples, z) if s > 3]
    return {"plain_wins_last": last, "zne_wins_first": min((b for b in zne_wins if b > (last or 0)), default=None),
            "zne_wins_before_plain": [b for b in zne_wins if last and b < last]}


def configuration(n, p, name, probabilities, ideal_probabilities, rng):
    values = est.observable_values(n, name)
    ideal = est.moments(est.compress(ideal_probabilities, values))[0]
    tables = [est.compress(q, values) for q in probabilities]
    exact = {k: est.bias_and_unit_variance(tables, ideal, k) for k in est.COEFFICIENTS}
    means = [est.moments(t)[0] for t in tables]
    samples = [sample_row(tables, ideal, exact, b, rng) for b in BUDGETS]
    two_qubit = circuits.trotter_circuit(n).count_ops()["cx"]
    linear = est.crossing_budget(exact["plain"], exact["linear"])
    bias, variance = exact["plain"]
    return {
        "qubits": n, "p": p, "observable": name, "two_qubit_gates": two_qubit, "lambda": two_qubit * p,
        "ideal": float(ideal), "means": [float(m) for m in means],
        "exact": {k: {"bias": b, "unit_variance": v} for k, (b, v) in exact.items()},
        "exponential_asymptotic_bias": float(est.exponential_estimate(*means[:2])[0] - ideal),
        "crossing": {"linear": linear, "quadratic": est.crossing_budget(exact["plain"], exact["quadratic"]),
                     "quadratic_beats_linear": est.crossing_budget(exact["linear"], exact["quadratic"])},
        "rule_constant": linear * bias**2 / variance if linear else None,
        "sampled_brackets": {k: sampled_bracket(samples, k) for k in ZNE},
        "samples": samples,
    }


def judge(rows):
    """The quantities on which the four hypotheses are judged, from exact values."""
    primary = next(r for r in rows if (r["qubits"], r["p"], r["observable"]) == (10, 1e-3, "magnetisation"))
    strong = next(r for r in rows if (r["qubits"], r["p"], r["observable"]) == (10, 3e-2, "magnetisation"))
    weak = [r["rule_constant"] for r in rows if r["lambda"] <= 0.1]
    ratios = [r["crossing"]["quadratic"] / r["crossing"]["linear"] for r in rows
              if r["crossing"]["linear"] and r["crossing"]["quadratic"]]
    constants = [r["rule_constant"] for r in rows if r["rule_constant"]]
    return {
        "1_primary_crossing": primary["crossing"]["linear"],
        "2_rule_constant_weak_noise": {"configurations": len(weak), "min": min(weak), "max": max(weak)},
        "2_rule_constant_all": {"configurations": len(constants), "min": min(constants), "max": max(constants)},
        "3_quadratic_over_linear_crossing": {"configurations": len(ratios), "min": min(ratios), "max": max(ratios)},
        "4_remaining_bias_fraction": strong["exact"]["linear"]["bias"] / strong["exact"]["plain"]["bias"],
    }


def aer_check(seeds):
    """Sample folded circuits in Aer and compare the magnetisation with the exact distribution."""
    rows = []
    jobs = [(n, p, c) for n in (4, 8) for p in (1e-3, 1e-2) for c in est.SCALES]
    for (n, p, scale), seed in zip(jobs, seeds):
        counts = circuits.sample_counts(n, p, scale, AER_SHOTS, int(seed))
        values = est.observable_values(n, "magnetisation")
        sampled = sum(values[int(bits, 2)] * k for bits, k in counts.items()) / AER_SHOTS
        mean, variance = est.moments(est.compress(circuits.distribution(n, p, scale), values))
        rows.append({"qubits": n, "p": p, "scale": scale, "seed": int(seed), "sampled": float(sampled),
                     "exact": float(mean), "z": float((sampled - mean) / np.sqrt(variance / AER_SHOTS))})
    return rows


def main():
    sequence = np.random.SeedSequence(SEED)
    aer_seeds = sequence.generate_state(12) >> 1  # Aer wants signed 32-bit seeds
    rng = np.random.default_rng(sequence.spawn(1)[0])
    rows = []
    for n in QUBITS:
        ideal = circuits.distribution(n, 0, 1)
        for p in ERROR_RATES:
            probabilities = [circuits.distribution(n, p, c) for c in est.SCALES]
            rows += [configuration(n, p, name, probabilities, ideal, rng) for name in est.OBSERVABLES]
        print(f"{n} qubits done", flush=True)
    checks = aer_check(aer_seeds)
    worst = max(abs(r[k]["z"]) for row in rows for r in row["samples"] for k in est.COEFFICIENTS)
    results = {
        "evidence": "simulated", "seed": SEED, "repetitions": REPETITIONS, "aer_shots": AER_SHOTS,
        "versions": {"python": platform.python_version(), "qiskit": qiskit.__version__,
                     "qiskit_aer": qiskit_aer.__version__, "numpy": np.__version__},
        "largest_sampled_mse_z": worst, "aer_checks": checks, "hypotheses": judge(rows),
        "configurations": rows,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(results, separators=(",", ":")) + "\n")
    print(json.dumps(results["hypotheses"], indent=1))
    print("largest |z|: mse", worst, "aer", max(abs(c["z"]) for c in checks))


if __name__ == "__main__":
    main()
