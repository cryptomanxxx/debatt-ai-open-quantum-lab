"""Exact failure probabilities of the repetition code under bit-flip circuit noise.

Bit k of a data pattern is the value of data qubit k. Syndrome bit 0 is the check on
data qubits 0 and 1, syndrome bit 1 the check on 1 and 2.
"""

import numpy as np

MAJORITY = np.array([bin(d).count("1") >= 2 for d in range(8)])
CORRECTION = np.array([0b000, 0b001, 0b100, 0b010])  # data flip blamed for each syndrome
D0, D1, D2, A0, A1 = range(5)


def flip(state, mask, probability):
    """Flip the bits in mask with the given probability. state: probabilities of 32 patterns."""
    return (1 - probability) * state + probability * state[np.arange(32) ^ mask]


def cnot(state, control, target, p):
    patterns = np.arange(32)
    state = state[patterns ^ (((patterns >> control) & 1) << target)]
    c, t = 1 << control, 1 << target
    return (1 - p) * state + p / 3 * sum(state[patterns ^ m] for m in (c, t, c | t))


def round_matrices(p, eta):
    """M[s, after, before]: probability of recording syndrome s and moving the data."""
    idle = eta * p
    matrices = np.zeros((4, 8, 8))
    for before in range(8):
        state = np.zeros(32)
        state[before] = 1
        # Step 1: reset the ancillas while the data idles.
        for qubit, q in ((A0, p), (A1, p), (D0, idle), (D1, idle), (D2, idle)):
            state = flip(state, 1 << qubit, q)
        # Steps 2 and 3: two CNOTs each, one data qubit idles.
        state = flip(cnot(cnot(state, D0, A0, p), D1, A1, p), 1 << D2, idle)
        state = flip(cnot(cnot(state, D1, A0, p), D2, A1, p), 1 << D0, idle)
        # Step 4: measure the ancillas while the data idles.
        for qubit, q in ((A0, p), (A1, p), (D0, idle), (D1, idle), (D2, idle)):
            state = flip(state, 1 << qubit, q)
        matrices[:, :, before] = state.reshape(4, 8)
    return matrices


def readout_noise(q):
    """Matrix for independent flips with probability q of the three data qubits."""
    one = np.array([[1 - q, q], [q, 1 - q]])
    return np.kron(np.kron(one, one), one)


def history_probabilities(p, eta, rounds, noisy_ends=True):
    """P[h, r]: probability of syndrome history h and readout r when logical 0 is stored.

    h is a base-4 number whose most significant digit is the first round.
    """
    ends = readout_noise(p if noisy_ends else 0)
    matrices = round_matrices(p, eta)
    state = ends[:, 0][None, :]
    for _ in range(rounds):
        state = np.einsum("sab,hb->hsa", matrices, state).reshape(-1, 8)
    return state @ ends


def optimal_failure(p, eta, rounds, noisy_ends=True):
    # Storing logical 1 gives the same syndromes and the complementary readout.
    zero = history_probabilities(p, eta, rounds, noisy_ends)
    return 0.5 * np.minimum(zero, zero[:, ::-1]).sum()


def lookup_failure(p, eta, rounds, noisy_ends=True):
    # Follow the residual error: the data pattern combined with the tracked correction.
    ends = readout_noise(p if noisy_ends else 0)
    matrices = round_matrices(p, eta)
    step = sum(matrices[s][np.arange(8) ^ CORRECTION[s]] for s in range(4))
    return (ends @ np.linalg.matrix_power(step, rounds) @ ends[:, 0])[MAJORITY].sum()


def bare_flip(p, eta, rounds, noisy_ends=True):
    """Net flip probability of one qubit that idles for 4 steps per round."""
    contrast = (1 - 2 * eta * p) ** (4 * rounds) * ((1 - 2 * p) ** 2 if noisy_ends else 1)
    return (1 - contrast) / 2


def vote_failure(p, eta, rounds, noisy_ends=True):
    q = bare_flip(p, eta, rounds, noisy_ends)
    return 3 * q**2 - 2 * q**3


def lookup_decisions(rounds):
    """Decoded bit for every (history, readout), written directly from the decoding rule."""
    decisions = np.zeros((4**rounds, 8), dtype=bool)
    for h in range(4**rounds):
        frame = 0
        for k in reversed(range(rounds)):
            seen = (h >> (2 * k)) & 3
            expected = ((frame ^ (frame >> 1)) & 1) | ((((frame >> 1) ^ (frame >> 2)) & 1) << 1)
            frame ^= CORRECTION[seen ^ expected]
        decisions[h] = MAJORITY[np.arange(8) ^ frame]
    return decisions


def optimal_loss(p, eta, rounds, noisy_ends=True):
    """Chance that the optimal decoder is wrong when 0 was stored (1/2 on ties)."""
    zero = history_probabilities(p, eta, rounds, noisy_ends)
    one = zero[:, ::-1]
    return np.where(np.isclose(zero, one, rtol=1e-9, atol=0), 0.5, (one > zero).astype(float))
