"""Run the experiment described in README.md and write results.json."""

import json
import platform
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import qiskit
import qiskit_aer
import scipy
from scipy.optimize import brentq

import circuits
import model

SEED = 20261226
SHOTS = 200_000
LITERAL_SHOTS = 50_000
RESOLUTION = 1e-12  # smaller differences are treated as rounding error
WORKERS = 4
P_GRID = np.geomspace(1e-5, 0.45, 80)
ETAS = (1, 0.1, 0.01)
ROUNDS = (1, 2, 3, 4, 6, 8)
FAILURES = {"optimal": model.optimal_failure, "lookup": model.lookup_failure}


def crossings(code, reference):
    """Sign changes of code - reference on the sweep, refined, and who wins at the lowest p."""
    difference = lambda p: code(p) - reference(p)
    points = [(p, d) for p in P_GRID if abs(d := difference(p)) > RESOLUTION]
    roots = [brentq(difference, p, q, xtol=1e-12)
             for (p, d), (q, e) in zip(points, points[1:]) if d * e < 0]
    return {"code_wins_at_lowest_p": bool(points[0][1] < 0), "crossings": roots,
            "resolved_up_to_p": points[-1][0]}


def sweep_row(configuration):
    noisy_ends, eta, rounds, decoder = configuration
    args = (eta, rounds, noisy_ends)
    code = lambda p: FAILURES[decoder](p, *args)
    return {
        "noisy_ends": noisy_ends, "eta": eta, "rounds": rounds, "decoder": decoder,
        "versus_bare": crossings(code, lambda p: model.bare_flip(p, *args)),
        "versus_vote": crossings(code, lambda p: model.vote_failure(p, *args)),
        "failure_over_p_at_1e-5": code(1e-5) / 1e-5,
    }


def sample_perfect(job):
    p, seed = job
    return circuits.sample_perfect_correction(p, SHOTS, seed)


def sample_pair(job):
    """Sample the code and the unencoded qubit with separate seeds."""
    p, eta, rounds, noisy_ends, seed = job
    return (circuits.sample_code(p, eta, rounds, SHOTS, seed, noisy_ends),
            circuits.sample_bare(p, eta, rounds, SHOTS, seed + 1, noisy_ends))


def sample_literal(job):
    p, eta, rounds, seed = job
    return circuits.sample_code(p, eta, rounds, LITERAL_SHOTS, seed, reuse_ancillas=True)


class Check:
    """Compare sampled failures with exact probabilities and keep every z-score."""

    def __init__(self):
        self.rows = []

    def add(self, name, failures, shots, exact):
        z = (failures - shots * exact) / np.sqrt(shots * exact * (1 - exact))
        self.rows.append({"name": name, "sampled": failures / shots, "exact": exact, "z": z})


def estimated_crossing(ps, difference):
    """Root of a quadratic in p fitted to the sampled differences, nearest the middle."""
    centre = ps.mean()
    roots = np.roots(np.polyfit(ps - centre, difference, 2)) + centre
    roots = roots[np.isreal(roots)].real
    return roots[np.argmin(abs(roots - centre))] if len(roots) else np.nan


def main():
    with ProcessPoolExecutor(WORKERS) as pool:
        run(pool)


def run(pool):
    # Shot-by-shot simulation gives shot k the seed "seed + k", so nearby seeds share shots.
    seeds = (int(s) for s in np.random.SeedSequence(SEED).generate_state(1000) >> 1)
    check = Check()
    sweep = list(pool.map(sweep_row, product((True, False), ETAS, ROUNDS, FAILURES)))

    lookup = model.lookup_decisions(1)
    jobs = [(p, next(seeds)) for p in (0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5)]
    for (p, _), table in zip(jobs, pool.map(sample_perfect, jobs)):
        check.add(f"perfect p={p}", int((table * lookup).sum()), SHOTS, 3 * p**2 - 2 * p**3)

    def compare(name, args, noisy_ends, table, shots=SHOTS):
        rounds = args[2]
        check.add("lookup " + name, int((table * model.lookup_decisions(rounds)).sum()), shots,
                  model.lookup_failure(*args, noisy_ends))
        # Ties count as half a failure, which makes the binomial error slightly too large.
        failures = float((table * model.optimal_loss(*args, noisy_ends)).sum())
        check.add("optimal " + name, failures, shots, model.optimal_failure(*args, noisy_ends))
        return failures / shots

    def sample_settings(settings):
        """Sample code and unencoded qubit; return both failure rates for each setting."""
        jobs = [(*setting, next(seeds)) for setting in settings]
        rates = []
        for (*args, noisy_ends, _), (table, flips) in zip(jobs, pool.map(sample_pair, jobs)):
            name = "p={} eta={} R={} noisy_ends={}".format(*args, noisy_ends)
            code = compare(name, args, noisy_ends, table)
            check.add("bare " + name, flips, SHOTS, model.bare_flip(*args, noisy_ends))
            rates.append((code, flips / SHOTS))
        return np.array(rates).T

    sample_settings([(p, eta, rounds, noisy_ends) for noisy_ends, eta, rounds, p
                     in product((True, False), ETAS, (1, 3), (0.01, 0.05, 0.2))])

    # The literal circuit with reused ancillas, simulated shot by shot.
    jobs = [(p, 1, 3, next(seeds)) for p in (0.01, 0.03, 0.05, 0.1)]
    for (*args, _), table in zip(jobs, pool.map(sample_literal, jobs)):
        compare(f"reused ancillas p={args[0]} eta=1 R=3", args, True, table, LITERAL_SHOTS)

    # Primary configuration: difference between code and unencoded qubit across the sweep.
    primary = []
    ps = (0.001, 0.003, 0.01, 0.03, 0.05, 0.1, 0.2, 0.3, 0.45)
    for p, code, bare in zip(ps, *sample_settings([(p, 1, 3, True) for p in ps])):
        error = np.sqrt((code * (1 - code) + bare * (1 - bare)) / SHOTS)
        primary.append({
            "p": p, "sampled_code_minus_bare": code - bare, "standard_error": error,
            "exact_bare": model.bare_flip(p, 1, 3), "exact_vote": model.vote_failure(p, 1, 3),
            "exact_optimal": model.optimal_failure(p, 1, 3),
            "exact_lookup": model.lookup_failure(p, 1, 3),
        })

    # Not in the plan: a sampled interval where the primary analysis does have a crossing.
    exploratory = []
    for eta in (0.1, 0.01):
        row = next(r for r in sweep if r["noisy_ends"] and r["eta"] == eta and r["rounds"] == 3
                   and r["decoder"] == "optimal")
        root, = row["versus_bare"]["crossings"]
        ps = np.round(np.linspace(0.7, 1.3, 13) * root, 4)
        code, bare = sample_settings([(p, eta, 3, True) for p in ps.tolist()])
        rng = np.random.default_rng(next(seeds))
        draws = [estimated_crossing(ps, (rng.binomial(SHOTS, code) - rng.binomial(SHOTS, bare)) / SHOTS)
                 for _ in range(5000)]
        exact = np.array([model.optimal_failure(p, eta, 3) - model.bare_flip(p, eta, 3) for p in ps])
        exploratory.append({
            "eta": eta, "rounds": 3, "noisy_ends": True, "decoder": "optimal", "p": ps.tolist(),
            "estimate": estimated_crossing(ps, code - bare),
            "interval_95": np.nanpercentile(draws, [2.5, 97.5]).tolist(),
            "failed_bootstrap_fits": int(np.isnan(draws).sum()),
            "exact": root, "estimator_on_exact_values": estimated_crossing(ps, exact),
        })

    # Idle ratio above which the lookup decoder wins as p goes to 0, with perfect ends.
    threshold = [{"rounds": rounds, "eta": brentq(
        lambda eta: model.lookup_failure(1e-7, eta, rounds, False)
        - model.bare_flip(1e-7, eta, rounds, False), 0.01, 1)} for rounds in ROUNDS]

    results = {
        "versions": {"python": platform.python_version(), "qiskit": qiskit.__version__,
                     "qiskit_aer": qiskit_aer.__version__, "numpy": np.__version__,
                     "scipy": scipy.__version__},
        "seed": SEED, "shots": SHOTS, "literal_shots": LITERAL_SHOTS,
        "check": {"comparisons": len(check.rows), "largest_abs_z": max(abs(r["z"]) for r in check.rows),
                  "rows": check.rows},
        "primary": primary, "exploratory_intervals": exploratory,
        "lookup_eta_threshold_at_p_1e-7": threshold, "sweep": sweep,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
