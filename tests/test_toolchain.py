"""Check the simulators against results known from theory."""

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

SHOTS = 20_000
SEED = 1234


def bell():
    circuit = QuantumCircuit(2)
    circuit.h(0)
    circuit.cx(0, 1)
    return circuit


def odd_parity_rate(simulator):
    circuit = bell()
    circuit.measure_all()
    counts = simulator.run(circuit, shots=SHOTS).result().get_counts()
    return (counts.get("01", 0) + counts.get("10", 0)) / SHOTS


def test_exact_bell_state():
    assert np.allclose(Statevector(bell()).probabilities(), [0.5, 0, 0, 0.5])


def test_ideal_simulator_never_breaks_bell_correlation():
    assert odd_parity_rate(AerSimulator(seed_simulator=SEED)) == 0


def test_noisy_simulator_matches_theory():
    # Two-qubit depolarizing noise of strength p replaces the state with the maximally
    # mixed one with probability p, and half of its outcomes have odd parity.
    p = 0.1
    noise = NoiseModel()
    noise.add_all_qubit_quantum_error(depolarizing_error(p, 2), ["cx"])
    rate = odd_parity_rate(AerSimulator(noise_model=noise, seed_simulator=SEED))
    five_sigma = 5 * (p / 2 * (1 - p / 2) / SHOTS) ** 0.5
    assert rate == pytest.approx(p / 2, abs=five_sigma)
