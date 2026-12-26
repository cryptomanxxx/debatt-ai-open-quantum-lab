"""The same experiment as Qiskit circuits, sampled with a noise model in Aer.

By default each round uses fresh ancillas that are measured at the end, so Aer evolves the
density matrix once and samples it. This is equivalent to resetting and reusing two ancillas,
because noise on an ancilla acts only between its reset and its measurement. The literal
circuit, simulated shot by shot, is available with reuse_ancillas=True.

Do not enable Aer's shot_branching_enable here: see README.md and docs/tools.md.
"""

import numpy as np
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, pauli_error


def memory_circuit(rounds, noisy_ends=True, reuse_ancillas=False):
    data = QuantumRegister(3, "d")
    ancillas = QuantumRegister(2 if reuse_ancillas else 2 * rounds, "a")
    syndromes = [ClassicalRegister(2, f"s{k}") for k in range(rounds)]
    readout = ClassicalRegister(3, "r")
    qc = QuantumCircuit(data, ancillas, *syndromes, readout)
    if noisy_ends:
        qc.reset(data)
    for k, syndrome in enumerate(syndromes):
        ancilla = ancillas[:] if reuse_ancillas else ancillas[2 * k:2 * k + 2]
        qc.barrier()
        qc.reset(ancilla)
        qc.id(data)
        qc.barrier()
        qc.cx(data[0], ancilla[0])
        qc.cx(data[1], ancilla[1])
        qc.id(data[2])
        qc.barrier()
        qc.cx(data[1], ancilla[0])
        qc.cx(data[2], ancilla[1])
        qc.id(data[0])
        qc.barrier()
        if reuse_ancillas:
            qc.measure(ancilla, syndrome)
        qc.id(data)
    qc.barrier()
    if not reuse_ancillas:
        for k, syndrome in enumerate(syndromes):
            qc.measure(ancillas[2 * k:2 * k + 2], syndrome)
    qc.measure(data, readout)
    return qc


def bare_circuit(rounds, noisy_ends=True):
    qc = QuantumCircuit(1, 1)
    if noisy_ends:
        qc.reset(0)
    for _ in range(4 * rounds):
        qc.id(0)
    qc.measure(0, 0)
    return qc


def noise_model(p, eta, noisy_readout_qubits):
    noise = NoiseModel()
    noise.add_all_qubit_quantum_error(pauli_error([("X", p), ("I", 1 - p)]), ["reset"])
    noise.add_all_qubit_quantum_error(pauli_error([("X", eta * p), ("I", 1 - eta * p)]), ["id"])
    pairs = [("IX", p / 3), ("XI", p / 3), ("XX", p / 3), ("II", 1 - p)]
    noise.add_all_qubit_quantum_error(pauli_error(pairs), ["cx"])
    for qubit in noisy_readout_qubits:
        noise.add_readout_error(ReadoutError([[1 - p, p], [p, 1 - p]]), [qubit])
    return noise


def sample(circuit, noise, shots, seed, method="density_matrix"):
    simulator = AerSimulator(method=method, noise_model=noise, seed_simulator=seed,
                             max_parallel_threads=1)
    return simulator.run(circuit, shots=shots).result().get_counts()


def sample_code(p, eta, rounds, shots, seed, noisy_ends=True, reuse_ancillas=False):
    """Counts[h, r] in the numbering of model.history_probabilities."""
    circuit = memory_circuit(rounds, noisy_ends, reuse_ancillas)
    noise = noise_model(p, eta, range(0 if noisy_ends else 3, circuit.num_qubits))
    method = "stabilizer" if reuse_ancillas else "density_matrix"
    table = np.zeros((4**rounds, 8), dtype=int)
    for key, count in sample(circuit, noise, shots, seed, method).items():
        readout, *late_to_early = (int(part, 2) for part in key.split())
        history = 0
        for syndrome in reversed(late_to_early):
            history = 4 * history + syndrome
        table[history, readout] += count
    return table


def sample_bare(p, eta, rounds, shots, seed, noisy_ends=True):
    noise = noise_model(p, eta, (0,) if noisy_ends else ())
    return sample(bare_circuit(rounds, noisy_ends), noise, shots, seed).get("1", 0)


def sample_perfect_correction(p, shots, seed):
    """One idle error of strength p per data qubit, then one noise-free correction."""
    qc = QuantumCircuit(QuantumRegister(3, "d"), QuantumRegister(2, "a"),
                        ClassicalRegister(2, "s0"), ClassicalRegister(3, "r"))
    qc.id([0, 1, 2])
    for control, target in ((0, 3), (1, 4), (1, 3), (2, 4)):
        qc.cx(control, target)
    qc.measure([3, 4], [0, 1])
    qc.measure([0, 1, 2], [2, 3, 4])
    noise = NoiseModel()
    noise.add_all_qubit_quantum_error(pauli_error([("X", p), ("I", 1 - p)]), ["id"])
    table = np.zeros((4, 8), dtype=int)
    for key, count in sample(qc, noise, shots, seed).items():
        readout, syndrome = (int(part, 2) for part in key.split())
        table[syndrome, readout] += count
    return table
