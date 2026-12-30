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

## Results

`simulated`: not run yet.

## Limitations

To be written with the results.

## Next step

To be written with the results.
