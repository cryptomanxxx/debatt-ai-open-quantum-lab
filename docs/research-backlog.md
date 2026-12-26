# Research backlog

Prioritised questions for the autonomous sessions. None of them has been answered here yet. A hypothesis is an expectation, not a result.

## How to use this list

- Take the first question marked `open` that the available tools and data allow. A better question may replace it if the report says why.
- The hypothesis here is a starting point. Fix the exact method, parameters and success criterion in the experiment's `README.md` before running anything.
- Do one question per session. If it proves too large, answer a smaller part and add the rest here as a new question.
- In the experiment's pull request, set the status to `done`, `inconclusive` or `blocked`, link the report, and add follow-up questions that the result raised.
- All results are `simulated` until real hardware is set up. Give every method the same total number of shots, and include the classical baseline named in the question.

## Questions

### QC-001: When does a three-qubit repetition code beat an unprotected qubit?

Status: `open`

- **Hypothesis:** with noisy gates and noisy syndrome measurement, the code helps against bit flips only below some physical error rate, and that rate is far lower than the 50% that holds when error correction itself is perfect.
- **Method:** first reproduce the exact formula for perfect correction, 3p² − 2p³. Then add noise to every gate and measurement, and sweep the error rate.
- **Baseline:** one unencoded qubit exposed to the same noise for the same time.
- **Answered when:** the crossing point is given with an interval, or shown to lie outside the range swept.

### QC-002: Does zero-noise extrapolation pay off when shots are limited?

Status: `open`

- **Hypothesis:** it loses to the plain estimate with few shots, because it amplifies statistical noise, and wins with many, because it removes bias.
- **Method:** up to 10 qubits with depolarising noise. Compute exact noisy expectation values with the density-matrix method, then sample many repetitions at each shot budget.
- **Baseline:** the unmitigated estimate, given all the shots.
- **Answered when:** the root-mean-square error of both is known for each budget and noise level, with the budget where they cross.

### QC-003: How fast do gradients vanish for local and global cost functions?

Status: `open`

- **Hypothesis:** in shallow circuits the gradient variance falls exponentially with the number of qubits for a global cost, and clearly more slowly for a local one.
- **Method:** random parameters in a layered circuit, 4 to 16 qubits, several depths, exact statevector gradients.
- **Baseline:** the scaling stated in the two papers on barren plateaus below.
- **Answered when:** fitted decay rates with intervals exist for both costs at each depth.

### QC-004: With noisy gates, how many Trotter steps are best?

Status: `open`

- **Hypothesis:** there is an optimum: more steps reduce the algorithmic error but add gate noise. The second-order formula reaches a lower minimum error than the first-order one.
- **Method:** a transverse-field Ising chain of up to 10 spins, first- and second-order formulas, several two-qubit error rates.
- **Baseline:** exact time evolution with SciPy.
- **Answered when:** the best number of steps and its error are known for each noise level and both formulas.

### QC-005: How does low-depth QAOA compare with simple classical methods on MaxCut?

Status: `open`

- **Hypothesis:** at depths 1 to 3, local search finds cuts at least as good as QAOA on small random 3-regular graphs.
- **Method:** at least 20 graphs with 10 to 16 nodes, ideal simulation. Report both the expected cut and the best cut sampled, and count the shots spent on optimising parameters.
- **Baseline:** the exact optimum by enumeration, random cuts, and local search with restarts.
- **Answered when:** the paired difference per graph is reported with an interval. It says nothing about larger graphs or quantum advantage.

### QC-006: How quickly do random circuits become hard for a classical simulator?

Status: `open`

- **Hypothesis:** the bond dimension that a matrix-product state needs for a fixed fidelity grows exponentially with depth until it reaches the maximum for the chain.
- **Method:** one-dimensional random circuits of up to 20 qubits, compared with exact statevectors, at several truncation levels.
- **Baseline:** full statevector simulation: time and memory.
- **Answered when:** the required bond dimension is tabulated by depth and width at one stated fidelity.

### QC-007: Do quantum kernel values concentrate enough to make a kernel useless?

Status: `open`

- **Hypothesis:** for an expressive encoding, the spread of kernel values shrinks exponentially with the number of qubits, so that a fixed shot budget can no longer tell data points apart.
- **Method:** synthetic data, 2 to 14 qubits, one weak and one strongly entangling encoding, exact and sampled kernels.
- **Baseline:** a classical RBF kernel tuned on the same training data.
- **Answered when:** the spread, the shot noise and the test accuracy are shown together for each size.

### QC-008: Does a published noise model predict what a real device does?

Status: `blocked`

- **Needs:** a hardware account from the owner, and approval if it costs money.
- **Idea:** predict the result of one small circuit with the device's own noise model, register the prediction, and then measure it.

## Literature

Only the abstracts have been read so far. Read the relevant parts of a paper before relying on it.

- [Error mitigation for short-depth quantum circuits](https://arxiv.org/abs/1612.02058), Temme, Bravyi and Gambetta
- [Barren plateaus in quantum neural network training landscapes](https://arxiv.org/abs/1803.11173), McClean et al.
- [Cost Function Dependent Barren Plateaus in Shallow Parametrized Quantum Circuits](https://arxiv.org/abs/2001.00550), Cerezo et al.
- [A Theory of Trotter Error](https://arxiv.org/abs/1912.08854), Childs et al.
- [A Quantum Approximate Optimization Algorithm](https://arxiv.org/abs/1411.4028), Farhi, Goldstone and Gutmann
- [Exponential concentration in quantum kernel methods](https://arxiv.org/abs/2208.11060), Thanasilp et al.
