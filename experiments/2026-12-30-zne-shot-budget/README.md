# Does zero-noise extrapolation pay off when shots are limited?

Backlog question: [QC-002](../../docs/research-backlog.md).

## Question

Given a fixed total number of shots, at which budget does zero-noise extrapolation (ZNE) estimate an expectation value with a smaller root-mean-square error (RMSE) than simply spending all shots on the unmitigated circuit?

## Hypothesis

Written before the experiment code existed and before anything was run. For an unbiased sampler the two-point linear estimate has mean 1.5 E(1) − 0.5 E(3) and, with shots split equally, a variance of about 5σ²/N, where E(c) is the expectation value at noise scale c and σ² the single-shot variance. The plain estimate has variance σ²/N and bias b = E(1) − E(0).

1. **Primary.** For 10 qubits, a two-qubit error rate of 0.001 and the mean magnetisation, linear ZNE has a larger RMSE than the plain estimate at 10² shots and a smaller one at 10⁷, with one crossing between.
2. **Rule of thumb.** If ZNE removed all bias and left σ² unchanged, the crossing would be at N* = 4σ²/b². Where the expected number of two-qubit errors, λ = (two-qubit gates) × (error rate), is at most 0.1, N*b²/σ² lies between 3 and 5.5 in every configuration.
3. **Order.** Quadratic ZNE needs a larger budget than linear ZNE to beat the plain estimate in every configuration where both do.
4. **Strong noise.** At the highest error rate, 0.03, and 10 qubits, linear ZNE leaves more than half of the plain bias in the magnetisation.

## Method

**Circuit.** First-order Trotter evolution of an open transverse-field Ising chain from |0…0⟩, with J = h = 1, step 0.2 and 4 steps. n in {4, 6, 8, 10}. Each ZZ rotation is CX, RZ, CX; each X rotation is one RX. The target is the ideal value for this circuit, not exact time evolution, so Trotter error plays no part.

**Noise.** Depolarising, ρ → (1 − p)ρ + p·I/2^k, after every gate: p on CX, p/10 on RZ and RX. p in {0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03}. Preparation and readout are perfect.

**Observables.** Mean magnetisation (1/n)ΣZᵢ (primary) and mean neighbour correlation (1/(n−1))ΣZᵢZᵢ₊₁. Both are read from the same measured bit strings.

**Noise scaling.** Global folding U → U(U†U)^k gives scales 1, 3 and 5.

**Estimators**, all with the same total number of shots N:

- *plain* (baseline): all N shots at scale 1
- *linear*: scales 1 and 3, N/2 shots each, coefficients 3/2 and −1/2
- *quadratic*: scales 1, 3 and 5, N/3 shots each, coefficients 15/8, −5/4 and 3/8
- *exponential*: scales 1 and 3, N/2 each, fit A·r^c with zero asymptote, so the estimate is E₁·√(E₁/E₃). When the ratio is not a finite number between 1 and 10, the linear estimate is used instead.

**Calculation.** Aer's density-matrix method gives the exact outcome distribution at each scale. Bias, variance, RMSE and the crossing budget of the plain, linear and quadratic estimators follow exactly. Then 4000 repetitions are sampled at each of 16 budgets, spaced geometrically from about 10² to 10⁷ and divisible by 6. The exponential estimator is judged on samples only.

**Success criterion.**

- The sampled mean squared errors of the three linear estimators agree with the exact values within 5 standard errors everywhere. Otherwise the cause must be found first.
- For every configuration the crossing budget against the plain estimate is given, or shown not to exist. For the exponential estimator it is given as the interval between the last budget where the plain estimate is better by more than 3 standard errors and the first where ZNE is.
- Hypotheses 1 to 4 are judged on the exact values as stated.

**Reproduce** (about a minute on 4 cores; seed 20261230; Python 3.13.18, Qiskit 2.6.3, Aer 0.18.4, NumPy 2.5.5). From this folder:

```bash
python run.py   # writes results.json
```

The plan was followed without deviations.

## Results

Everything here is `simulated`, noisy: exact values come from Aer's density-matrix method with the depolarising model above, samples from those exact distributions. Nothing was measured on hardware.

**Checks passed.** All 2,304 sampled mean squared errors lie within 3.4 standard errors of the exact values. Twelve folded circuits sampled in Aer itself (200,000 shots each) agree with the exact mean within 1.6 standard errors, and an independent NumPy density matrix reproduces Aer's distribution for three qubits.

### All four hypotheses are supported

`simulated`, exact values:

1. **Primary.** For 10 qubits and p = 0.001 the crossing for linear ZNE is at 10,900 shots. Below it the plain estimate is better.
2. **Rule of thumb.** For λ ≤ 0.1 (26 configurations) N*b²/σ² lies between 4.00 and 4.06. Across all 48 it reaches 6.8, at the strongest noise.
3. **Order.** Quadratic ZNE needs 2.7 to 3.7 times the budget of linear ZNE to beat the plain estimate, in all 48 configurations.
4. **Strong noise.** For 10 qubits and p = 0.03, linear ZNE leaves 59% of the plain bias (0.096 of 0.162).

Hypotheses 2 and 3 follow largely from the variance formulas once ZNE removes most of the bias. The simulation tests that condition and shows where it starts to fail. It is not a surprising discovery.

### Crossing budgets

Total shots above which ZNE beats the plain estimate, linear / quadratic (`simulated`, exact values, three significant digits).

Mean magnetisation:

| p | 4 qubits | 6 | 8 | 10 |
| --- | --- | --- | --- | --- |
| 0.0001 | 5,810,000 / 21,300,000 | 2,410,000 / 8,840,000 | 1,490,000 / 5,450,000 | 1,070,000 / 3,920,000 |
| 0.0003 | 648,000 / 2,370,000 | 269,000 / 985,000 | 166,000 / 608,000 | 119,000 / 437,000 |
| 0.001 | 59,000 / 216,000 | 24,500 / 89,700 | 15,100 / 55,400 | 10,900 / 39,800 |
| 0.003 | 6,790 / 24,600 | 2,840 / 10,300 | 1,760 / 6,360 | 1,260 / 4,580 |
| 0.01 | 713 / 2,440 | 304 / 1,030 | 189 / 639 | 137 / 461 |
| 0.03 | 139 / 392 | 62.9 / 173 | 39.9 / 109 | 29.1 / 78.8 |

Mean neighbour correlation:

| p | 4 qubits | 6 | 8 | 10 |
| --- | --- | --- | --- | --- |
| 0.0001 | 2,150,000 / 7,880,000 | 892,000 / 3,270,000 | 561,000 / 2,060,000 | 408,000 / 1,500,000 |
| 0.0003 | 240,000 / 883,000 | 100,000 / 367,000 | 62,800 / 231,000 | 45,700 / 168,000 |
| 0.001 | 22,200 / 81,800 | 9,260 / 34,100 | 5,820 / 21,400 | 4,240 / 15,600 |
| 0.003 | 2,660 / 9,800 | 1,120 / 4,110 | 704 / 2,590 | 513 / 1,880 |
| 0.01 | 314 / 1,100 | 135 / 466 | 85.8 / 294 | 62.7 / 214 |
| 0.03 | 78.5 / 221 | 36.4 / 99 | 23.6 / 63.4 | 17.4 / 46.6 |

ZNE has a crossing in every configuration. The budget falls roughly as 1/p² while the noise is weak, because the bias grows in proportion to p. Values below 102 or above 10⁷ lie outside the sampled budgets and rest on the exact formula alone. Every other crossing lies inside its sampled interval.

### Size of the errors

Sampled RMSE of the magnetisation for 10 qubits (`simulated`, 4000 repetitions; ideal value 0.366):

| p | shots | plain | linear | quadratic | exponential |
| --- | --- | --- | --- | --- | --- |
| 0.001 | 102 | 0.0381 | 0.0827 | 0.146 | 0.0887 |
| 0.001 | 1,002 | 0.0135 | 0.0263 | 0.0467 | 0.0271 |
| 0.001 | 10,002 | 0.00805 | 0.00817 | 0.0145 | 0.00861 |
| 0.001 | 100,002 | 0.00721 | 0.0026 | 0.0045 | 0.00266 |
| 0.001 | 10,000,002 | 0.00711 | 0.000345 | 0.000467 | 0.000268 |
| 0.01 | 102 | 0.0746 | 0.0835 | 0.143 | 0.111 |
| 0.01 | 1,002 | 0.0662 | 0.0315 | 0.0456 | 0.0332 |
| 0.01 | 10,002 | 0.0651 | 0.0197 | 0.0153 | 0.0106 |
| 0.01 | 100,002 | 0.065 | 0.0179 | 0.00733 | 0.00423 |
| 0.01 | 10,000,002 | 0.065 | 0.0177 | 0.00574 | 0.00257 |
| 0.03 | 102 | 0.166 | 0.123 | 0.147 | 0.143 |
| 0.03 | 1,002 | 0.162 | 0.0982 | 0.0755 | 0.0597 |
| 0.03 | 10,002 | 0.162 | 0.0958 | 0.0636 | 0.0268 |
| 0.03 | 100,002 | 0.162 | 0.0957 | 0.0623 | 0.022 |
| 0.03 | 10,000,002 | 0.162 | 0.0956 | 0.0621 | 0.0215 |

Two things stand out:

- With 102 shots and p = 0.001, extrapolation makes the error two to four times larger.
- With many shots each method stops improving at its own remaining bias. At p = 0.03 even the best of them stays wrong by about 0.02.

**Exponential estimator.** Judged on samples, it starts to win at the same sampled budget as linear ZNE or a later one, never an earlier one. With many shots it has the smallest bias of the three when noise is strong (0.022 against 0.096 and 0.062 for 10 qubits and p = 0.03). This favours it by construction: depolarising noise pushes both observables towards zero, which is the asymptote it assumes. The intervals for every configuration are in `results.json` under `sampled_brackets`. An interval without a lower or upper end means that no sampled budget separated the two at three standard errors on that side.

## Limitations

- One circuit family, one evolution time and two observables. Another circuit can have a bias that cancels or changes sign, and then ZNE may never win.
- Only depolarising noise, equal on all qubits and constant in time. Coherent errors, crosstalk, relaxation, drift and readout errors are missing. This noise model is favourable to ZNE.
- Here folding multiplies the noise by exactly 1, 3 or 5 to first order in p, because depolarising noise commutes with the gate it follows. Hardware noise need not do that.
- The comparison is per shot, as the backlog asks, not per unit of time. Folded circuits are longer: linear ZNE runs twice and quadratic three times as many gates per shot on average. At equal gate count the plain estimate would get more shots, and the crossings would move up.
- Shots were split equally between scales. A split adapted to the coefficients would lower the crossings somewhat.
- The crossing depends on the bias, which is unknown in a real experiment, so the rule of thumb cannot be applied directly.
- Novelty is unchecked. arXiv could not be reached from this environment, and no paper was opened. A web search listed preprints with titles on the finite-shot error of ZNE (for example arXiv 2605.08251), so the question has probably been studied before.

## Next step

Test whether the shots themselves can tell when to extrapolate: an estimator that chooses between plain and linear ZNE from the measured difference between scales, compared with both at equal gate count (QC-010 in the backlog).
