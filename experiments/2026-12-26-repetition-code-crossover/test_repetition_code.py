import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

HERE = Path(__file__).parent


def load(name):
    spec = importlib.util.spec_from_file_location(f"repetition_code_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


model, circuits = load("model"), load("circuits")


def assert_close(failures, shots, exact):
    assert abs(failures - shots * exact) < 5 * np.sqrt(shots * exact * (1 - exact))


def test_perfect_correction_formula():
    p, shots = 0.1, 100_000
    table = circuits.sample_perfect_correction(p, shots, seed=1)
    assert_close((table * model.lookup_decisions(1)).sum(), shots, 3 * p**2 - 2 * p**3)


def test_no_noise_means_no_failure():
    assert model.optimal_failure(0, 1, 3) == model.lookup_failure(0, 1, 3) == 0


def test_probabilities_are_normalised():
    assert model.history_probabilities(0.07, 0.3, 4).sum() == pytest.approx(1)


@pytest.mark.parametrize("rounds", [1, 2, 4])
def test_lookup_failure_two_ways(rounds):
    args = (0.05, 0.3, rounds)
    listed = model.history_probabilities(*args)[model.lookup_decisions(rounds)].sum()
    assert listed == pytest.approx(model.lookup_failure(*args), rel=1e-12)


@pytest.mark.parametrize("rounds", [1, 3])
def test_first_order_failure(rounds):
    # By hand: two of the three faults on one CNOT each per round defeat the lookup decoder,
    # giving 2p/3 per round. The optimal decoder survives every single fault.
    p = 1e-7
    assert model.lookup_failure(p, 0.5, rounds) / p == pytest.approx(2 * rounds / 3, rel=1e-4)
    assert model.optimal_failure(p, 0.5, rounds) / p < 1e-4


def test_optimal_is_never_worse_than_lookup_or_vote_on_the_same_data():
    for p in (0.001, 0.05, 0.3):
        table = model.history_probabilities(p, 0.1, 3)
        optimal = model.optimal_failure(p, 0.1, 3)
        assert optimal <= model.lookup_failure(p, 0.1, 3) + 1e-15
        assert optimal <= table[:, model.MAJORITY].sum() + 1e-15
        assert optimal == pytest.approx((table * model.optimal_loss(p, 0.1, 3)).sum())


@pytest.mark.parametrize("noisy_ends", [True, False])
@pytest.mark.parametrize("reuse_ancillas, shots", [(False, 100_000), (True, 5_000)])
def test_circuit_matches_exact_model(noisy_ends, reuse_ancillas, shots):
    args = (0.05, 0.3, 2)
    table = circuits.sample_code(*args, shots, 7, noisy_ends, reuse_ancillas)
    lookup = (table * model.lookup_decisions(2)).sum()
    optimal = (table * model.optimal_loss(*args, noisy_ends)).sum()
    assert_close(lookup, shots, model.lookup_failure(*args, noisy_ends))
    assert_close(optimal, shots, model.optimal_failure(*args, noisy_ends))


def test_unencoded_qubit_matches_exact_model():
    flips = circuits.sample_bare(0.05, 0.3, 3, 100_000, seed=11)
    assert_close(flips, 100_000, model.bare_flip(0.05, 0.3, 3))


def test_checks_leave_an_encoded_superposition_unchanged():
    encode = QuantumCircuit(5)
    encode.ry(0.7, 0)
    encode.cx(0, 1)
    encode.cx(0, 2)
    checked = encode.copy()
    for control, target in ((0, 3), (1, 4), (1, 3), (2, 4)):
        checked.cx(control, target)
    assert np.allclose(Statevector(encode).data, Statevector(checked).data)


def test_committed_crossings_are_zeros_of_the_difference():
    for row in json.loads((HERE / "results.json").read_text())["sweep"]:
        args = (row["eta"], row["rounds"], row["noisy_ends"])
        code = {"optimal": model.optimal_failure, "lookup": model.lookup_failure}[row["decoder"]]
        for name, reference in (("versus_bare", model.bare_flip), ("versus_vote", model.vote_failure)):
            for p in row[name]["crossings"]:
                assert code(p, *args) == pytest.approx(reference(p, *args), abs=1e-10)


def test_figure_agrees_with_the_committed_results(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE))
    figure = load("figure")
    results = json.loads((HERE / "results.json").read_text())
    for row in results["primary"]:
        for name, key in (("bare", "exact_bare"), ("vote", "exact_vote"), ("code", "exact_optimal")):
            assert figure.failure(name, row["p"], 1) == pytest.approx(row[key], rel=1e-9)
    exact = next(r["exact"] for r in results["exploratory_intervals"] if r["eta"] == 0.1)
    assert figure.crossing(0.1) == pytest.approx(exact, abs=1e-9)
    texts = [text.get_text() for text in figure.draw().axes[1].texts]
    assert any("9,2 %" in text for text in texts)
