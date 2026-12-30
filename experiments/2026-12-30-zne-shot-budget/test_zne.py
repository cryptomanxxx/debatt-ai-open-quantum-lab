import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from qiskit.quantum_info import Statevector

HERE = Path(__file__).parent


def load(name):
    spec = importlib.util.spec_from_file_location(f"zne_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


circuits, est = load("circuits"), load("estimators")


def reference_distribution(circuit, p):
    """Independent NumPy density matrix with a full depolarising channel after each gate."""
    n = circuit.num_qubits
    rho = np.zeros((2**n, 2**n), complex)
    rho[0, 0] = 1
    index = np.arange(2**n)
    for instruction in circuit.data:
        qubits = [circuit.find_bit(q).index for q in instruction.qubits]
        k = len(qubits)
        rate = p if k == 2 else p * circuits.ONE_QUBIT_RATIO
        local = sum(((index >> q) & 1) << i for i, q in enumerate(qubits))
        rest = index & ~sum(1 << q for q in qubits)
        same_rest = rest[:, None] == rest[None, :]
        gate = instruction.operation.to_matrix()[local[:, None], local[None, :]] * same_rest
        rho = gate @ rho @ gate.conj().T
        # Partial trace over the gate's qubits, times the identity on them.
        mixed = np.zeros_like(rho)
        for r in np.unique(rest):
            for s in np.unique(rest):
                rows, columns = index[rest == r], index[rest == s]
                rows, columns = rows[np.argsort(local[rows])], columns[np.argsort(local[columns])]
                mixed[rows, columns] = rho[rows, columns].sum() / 2**k
        rho = (1 - rate) * rho + rate * mixed
    return rho.diagonal().real


@pytest.mark.parametrize("scale", [1, 3])
def test_aer_matches_an_independent_density_matrix(scale):
    circuit = circuits.fold(circuits.trotter_circuit(3), scale)
    np.testing.assert_allclose(circuits.distribution(3, 0.03, scale), reference_distribution(circuit, 0.03), atol=1e-10)


def test_folding_keeps_the_state_and_multiplies_the_gates():
    circuit = circuits.trotter_circuit(4)
    folded = circuits.fold(circuit, 5)
    assert folded.count_ops()["cx"] == 5 * circuit.count_ops()["cx"] == 120
    assert Statevector(folded).equiv(Statevector(circuit))
    np.testing.assert_allclose(circuits.distribution(4, 0, 1), Statevector(circuit).probabilities(), atol=1e-12)


def test_observables_on_known_strings():
    assert est.observable_values(3, "magnetisation")[[0, 7, 1]] == pytest.approx([1, -1, 1 / 3])
    assert est.observable_values(3, "correlation")[[0, 7, 1, 2]] == pytest.approx([1, 1, 0, -1])


@pytest.mark.parametrize("name", ["linear", "quadratic"])
def test_coefficients_cancel_the_right_powers(name):
    weights = est.COEFFICIENTS[name]
    powers = [np.dot(weights, np.power(est.SCALES[:len(weights)], k, dtype=float)) for k in range(len(weights))]
    assert powers == pytest.approx([1] + [0] * (len(weights) - 1))


def test_crossing_budget():
    assert est.crossing_budget((0.1, 1), (0, 5)) == pytest.approx(400)
    assert est.crossing_budget((0.1, 1), (-0.2, 5)) is None


def test_exponential_estimate():
    values, usable = est.exponential_estimate([0.8 * 0.9, 0.5, 0.5], [0.8 * 0.9**3, 0.0, -0.1])
    assert values == pytest.approx([0.8, 0.75, 0.8])
    assert usable.tolist() == [True, False, False]


def test_sampled_errors_match_the_exact_formula():
    tables = [(np.array([-1.0, 1.0]), np.array([q, 1 - q])) for q in (0.1, 0.2, 0.25)]
    estimates, _ = est.sampled_estimates(tables, 600, 20_000, np.random.default_rng(3))
    for name in est.COEFFICIENTS:
        bias, unit = est.bias_and_unit_variance(tables, 1.0, name)
        squared = (estimates[name] - 1) ** 2
        assert abs(squared.mean() - bias**2 - unit / 600) < 5 * squared.std() / np.sqrt(len(squared))


def test_committed_results_can_be_reproduced():
    results = json.loads((HERE / "results.json").read_text())
    assert results["largest_sampled_mse_z"] < 5
    row = next(r for r in results["configurations"]
               if (r["qubits"], r["p"], r["observable"]) == (6, 1e-3, "magnetisation"))
    values = est.observable_values(6, "magnetisation")
    tables = [est.compress(circuits.distribution(6, 1e-3, c), values) for c in est.SCALES]
    exact = {k: est.bias_and_unit_variance(tables, row["ideal"], k) for k in est.COEFFICIENTS}
    for name in ("linear", "quadratic"):
        assert est.crossing_budget(exact["plain"], exact[name]) == pytest.approx(row["crossing"][name], rel=1e-6)
