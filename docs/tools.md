# Tools and data

What to work on: see the [research backlog](research-backlog.md).

## Setup

Use Python 3.13, as CI does, in a virtual environment outside the repository:

```bash
uv venv --python 3.13 ~/.venvs/quantum
uv pip install --python ~/.venvs/quantum/bin/python -r requirements.txt
~/.venvs/quantum/bin/python -m pytest -q
```

`tests/test_toolchain.py` checks the simulators against results known from theory. If it fails, fix the toolchain before running an experiment.

## What to use

| Need | Tool | Evidence label |
| --- | --- | --- |
| Exact amplitudes, small circuits | `qiskit.quantum_info.Statevector` | `simulated`, ideal |
| Sampled results | `AerSimulator(seed_simulator=...)` | `simulated`, ideal |
| Effect of noise | `AerSimulator(noise_model=..., seed_simulator=...)` | `simulated`, noisy; state the model and its parameters |
| Many qubits, few non-Clifford gates | `AerSimulator(method="stabilizer")` or `"extended_stabilizer"` | `simulated`; state the method |
| Many qubits, low entanglement | `AerSimulator(method="matrix_product_state")` | `simulated`; state the truncation settings |
| Classical baseline | NumPy or SciPy | state the algorithm |
| Figures | Matplotlib | label simulated data in the figure itself |

A statevector takes 16 bytes × 2^n in double precision: about 0.5 GB for 25 qubits and 17 GB for 30. Check the machine's free memory first.

Always set and record seeds, for the transpiler (`seed_transpiler`) as well as the simulator.

### Known pitfalls

Seen with Aer 0.18.4 and reproduced by [aer_pitfalls.py](../experiments/2026-12-26-repetition-code-crossover/aer_pitfalls.py):

- Do not use `shot_branching_enable=True` for noisy circuits with repeated mid-circuit measurement and reset. It gave wrong distributions that also changed between runs with the same seed.
- Consecutive seeds are not independent when Aer simulates shot by shot: seed 2 repeats the shots of seed 1, shifted by one. Draw separated seeds, for example with `numpy.random.SeedSequence(seed).generate_state(n)`.
- Shot-by-shot noisy simulation is slow. If ancillas can be measured at the end instead of being reused, `method="density_matrix"` samples small circuits far faster.

## Literature

On 2026-12-30 arxiv.org was blocked by the network settings of the agent's cloud session. Web search worked, but gives only titles and summaries, which do not count as opened sources.

## Real hardware

Not set up. It needs an account with a provider, and the owner's approval if it costs money. Until then no result here can be labelled `measured`. A noise model copied from a real device is still `simulated`.

## Adding a package

Pin it in `requirements.txt` in the same pull request as the experiment that needs it.
