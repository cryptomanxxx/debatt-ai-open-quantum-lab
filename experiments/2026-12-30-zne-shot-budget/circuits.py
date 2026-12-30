"""Folded Trotter circuits, their noise model and exact outcome distributions from Aer."""

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

STEPS, STEP_SIZE = 4, 0.2  # J = h = 1
ONE_QUBIT_RATIO = 0.1
BASIS = ["cx", "rz", "rx"]


def trotter_circuit(n):
    circuit = QuantumCircuit(n)
    for _ in range(STEPS):
        for start in (0, 1):
            for q in range(start, n - 1, 2):
                circuit.cx(q, q + 1)
                circuit.rz(-2 * STEP_SIZE, q + 1)
                circuit.cx(q, q + 1)
        circuit.rx(-2 * STEP_SIZE, range(n))
    return circuit


def fold(circuit, scale):
    """U -> U (U^dagger U)^k with scale = 2k + 1."""
    if scale < 1 or scale % 2 == 0:
        raise ValueError("scale must be a positive odd integer")
    folded = circuit.copy()
    for _ in range((scale - 1) // 2):
        folded = folded.compose(circuit.inverse()).compose(circuit)
    return folded


def noise_model(p):
    model = NoiseModel(basis_gates=BASIS)
    model.add_all_qubit_quantum_error(depolarizing_error(p, 2), ["cx"])
    model.add_all_qubit_quantum_error(depolarizing_error(p * ONE_QUBIT_RATIO, 1), ["rz", "rx"])
    return model


def simulator(p, **options):
    # Without a noise model p = 0 is the ideal circuit. The basis is fixed so that no gate is rewritten.
    if p:
        options["noise_model"] = noise_model(p)
    return AerSimulator(method="density_matrix", basis_gates=BASIS, **options)


def distribution(n, p, scale):
    """Exact probability of each bit string; qubit q is bit q of the index."""
    circuit = fold(trotter_circuit(n), scale)
    circuit.save_probabilities()
    probabilities = simulator(p).run(circuit, shots=1).result().data()["probabilities"]
    return np.asarray(probabilities)


def sample_counts(n, p, scale, shots, seed):
    circuit = fold(trotter_circuit(n), scale)
    circuit.measure_all()
    return simulator(p, seed_simulator=seed).run(circuit, shots=shots).result().get_counts()
