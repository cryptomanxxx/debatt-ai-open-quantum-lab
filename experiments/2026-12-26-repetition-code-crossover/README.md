# When does a three-qubit repetition code beat an unprotected qubit?

Backlog question: [QC-001](../../docs/research-backlog.md).

## Question

With noise on every gate, reset, idle step and measurement, below which physical error rate does a three-qubit bit-flip repetition code store a bit better than one unencoded qubit exposed to the same noise for the same time?

## Hypothesis

Written before the experiment code existed and before anything was run.

1. **Primary.** With idle noise as strong as gate noise, three rounds of syndrome measurement and the best possible decoder, the code wins below a crossing error rate and loses above it, and the crossing is below 10%, compared with 50% when correction is perfect.
2. When an idle step is less noisy than a gate, the crossing moves down roughly in proportion to the ratio, because the unencoded qubit only idles.
3. A decoder that trusts each syndrome at once fails after some *single* faults. Counting them by hand (a flip of the middle data qubit seen by only one of its two checks) gives a logical error of (2/3)p per round to first order, against 4ηp for the idling qubit. With perfect preparation and readout of the data it should therefore lose even as p goes to 0 whenever η < 1/6.

## Method

**Noise.** Bit flips only, with one parameter p and an idle ratio η:

- reset: the qubit is flipped with probability p
- CNOT: with probability p, one of XI, IX, XX (equally likely) follows the gate
- measurement: the recorded bit is flipped with probability p
- idle, per qubit and time step: flipped with probability ηp

**Encoded qubit.** Three data qubits and two ancillas. Reset the data; then R rounds of four time steps (reset ancillas; CNOTs d0→a0 and d1→a1; CNOTs d1→a0 and d2→a1; measure ancillas), in which every data qubit without a gate idles; then measure the data. Corrections are tracked in software, so they add neither noise nor time.

**Decoders**, on the same recorded data:

- *lookup*: corrects after each round as if that syndrome were right, then takes a majority vote
- *optimal*: maximum likelihood given all syndromes and the readout, knowing p and η. No decoder can do better in this model.

**Baselines.** The unencoded qubit: reset, 4R idle steps, measurement. As a second, stronger reference: three qubits that only idle for the same time and are majority-voted at the end, without syndrome measurement.

**Calculation.** Bit flips acting on basis states form a classical Markov chain, so the failure probabilities are computed exactly (up to floating point) by summing over all syndrome histories. The same circuits are independently sampled in Qiskit Aer with a noise model.

**Sweep.** p from 1e-5 to 0.45; η in {1, 0.1, 0.01}; R in {1, 2, 3, 4, 6, 8}; with data preparation and readout noisy (primary) or perfect (isolates storage). All crossings in the range are located by root finding.

**Perfect correction.** First reproduce 3p² − 2p³ with noise-free syndrome measurement in Aer.

**Primary configuration.** η = 1, R = 3, optimal decoder, noisy preparation and readout.

**Success criterion.**

- Aer agrees with the formula and with the exact calculation within 4.5 standard errors at every sampled point. Otherwise the cause must be found before any crossing is reported.
- The crossing in the primary configuration is given with a 95% bootstrap interval from Aer samples, along with the exact value, or shown to lie outside the sweep.
- Hypothesis 1 is supported if the whole interval is below 0.10 and there is only one crossing. Hypotheses 2 and 3 are judged on the exact values.

**Deviations from the plan**, made after the first run failed the first success criterion:

- *Sampling method.* The first run used Aer's shot branching to save time, and the three-round circuits disagreed strongly with the exact calculation. The fault was in the sampling, not the model: the same circuit without shot branching agrees (see "Aer pitfalls" below). That run was discarded. The circuits now use fresh ancillas measured at the end, which is equivalent under this noise model, and the literal circuit with reused ancillas is sampled shot by shot at four points.
- *Rounding.* Differences below 1e-12 are treated as rounding error and are not searched for crossings. The first run had reported a few false ones above p = 0.39. With η = 1 this shortens the resolved range for four rounds or more, as noted below.
- *Added analyses.* The primary configuration turned out to have no crossing, so sampled intervals were added for η = 0.1 and 0.01. The η threshold for the lookup decoder was also computed numerically. Both are exploratory.

**Reproduce** (about 30 seconds on 4 cores; seed 20261226, 200,000 shots per point, 50,000 for the literal circuit; Python 3.13.18, Qiskit 2.6.3, Aer 0.18.4, NumPy 2.5.5, SciPy 1.18.1). From this folder:

```bash
OMP_NUM_THREADS=1 python run.py            # writes results.json
OMP_NUM_THREADS=1 python aer_pitfalls.py   # writes aer_pitfalls.json
```

`python figure.py` draws the [cover image](../../research/article-images/qc-001-results.png) for an article with Matplotlib 3.11.2, from the exact model. It was added on 2026-12-29 and changes no result.

## Results

Everything here is `simulated`: exact values come from the noisy Markov model, samples from Aer with the bit-flip noise model above. Nothing was measured on hardware.

**Checks passed.** All 228 comparisons between samples and theory, including 3p² − 2p³, lie within 2.9 standard errors.

### Hypothesis 1 is refuted: with equal idle and gate noise there is no crossing

`simulated`, noisy: in the primary configuration (η = 1, three rounds, optimal decoder) the code beats the unencoded qubit at every p in the sweep, from 1e-5 to 0.45. The crossing expected below 10% does not exist in that range.

| p | unencoded | three idle qubits, vote | code, optimal | code, lookup | sampled: optimal − unencoded |
| --- | --- | --- | --- | --- | --- |
| 0.001 | 0.0138 | 0.000568 | 0.000302 | 0.00228 | −0.0132 ± 0.0003 |
| 0.01 | 0.123 | 0.0418 | 0.0250 | 0.0425 | −0.0969 ± 0.0008 |
| 0.03 | 0.290 | 0.203 | 0.149 | 0.186 | −0.1424 ± 0.0013 |
| 0.05 | 0.386 | 0.331 | 0.276 | 0.316 | −0.1088 ± 0.0015 |
| 0.1 | 0.478 | 0.467 | 0.447 | 0.466 | −0.0327 ± 0.0016 |
| 0.2 | 0.500 | 0.499 | 0.499 | 0.500 | +0.0006 ± 0.0016 |

Columns 2 to 5 are exact, the last is sampled ± one standard error. From p = 0.2 upwards the samples cannot tell the two apart, and the claim rests on the exact values. The advantage is also useless there, since both are close to a coin toss: the exact difference is −0.0011 at p = 0.2 and −1.4e-5 at p = 0.3.

The likely reason is that the unencoded qubit suffers from idling as much as the code does from its gates, so waiting is expensive for both.

### When idling is quieter than gates, a crossing appears

Error rate p below which the code with the **optimal decoder** beats the unencoded qubit (`simulated`, exact values):

| η | data preparation and readout | 1 round | 2 | 3 | 4 | 6 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | noisy or perfect | none | none | none | none | none | none |
| 0.1 | noisy | 0.221 | 0.124 | 0.092 | 0.077 | 0.062 | 0.055 |
| 0.1 | perfect | 0.128 | 0.071 | 0.055 | 0.048 | 0.042 | 0.040 |
| 0.01 | noisy | 0.194 | 0.102 | 0.070 | 0.054 | 0.039 | 0.031 |
| 0.01 | perfect | 0.0172 | 0.0096 | 0.0075 | 0.0068 | 0.0061 | 0.0058 |

"None" means that the code wins throughout the resolved range: up to p = 0.45 for one to three rounds, and to at least 0.39, 0.34 and 0.30 for four, six and eight.

Exploratory sampled 95% bootstrap intervals for three rounds with noisy ends: 0.0915 to 0.0937 for η = 0.1 (exact 0.0923) and 0.0691 to 0.0707 for η = 0.01 (exact 0.0696).

**Hypothesis 2 is refuted as stated.** With noisy preparation and readout, making idling ten times quieter (η from 0.1 to 0.01) lowers the three-round crossing only from 0.092 to 0.070. The code then wins mainly by protecting against preparation and readout errors. With those perfect, the crossing falls from 0.055 to 0.0075, which is roughly proportional.

### The decoder decides whether the code works at all

**Hypothesis 3 is supported.** The lookup decoder's failure rate divided by p tends to 2/3 per round (0.667, 1.33 and 2.00 for one, two and three rounds at p = 1e-5), as counted by hand. With perfect ends it loses to the unencoded qubit at every p in the sweep for η = 0.1 and 0.01. The η above which it starts to win as p goes to 0 is 0.1667 for every number of rounds tested.

With noisy ends the lookup decoder wins below these rates (`simulated`, exact values):

| η | 1 round | 2 | 3 | 4 | 6 | 8 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | 0.082 | 0.030 | 0.015 | 0.0087 | 0.0024 | never |
| 0.01 | 0.067 | 0.016 | 0.0016 | never | never | never |

At η = 1 it beats the unencoded qubit throughout the resolved range, except for eight rounds in a narrow window near p = 0.2, where both are close to 1/2.

### Measuring syndromes is not always worth it

`simulated`: for η = 0.1 and 0.01, three qubits that merely idle and are majority-voted at the end beat the code at every p and every number of rounds tested, even with the optimal decoder. For η = 1 the optimally decoded code beats this reference throughout the resolved range. So beating one unencoded qubit does not show that the syndrome measurements help.

### Aer pitfalls

Reproduced by `aer_pitfalls.py` with Aer 0.18.4:

- With `shot_branching_enable=True`, the noisy circuit with repeated mid-circuit measurement and reset gave wrong distributions, and different ones in two runs with the same seed: lookup failure rates of 0.137 and 0.667 where the exact value is 0.187. Without branching, the density-matrix and stabilizer methods both gave the right distribution. The branching rows change each time the script runs. The cause inside Aer was not investigated.
- In shot-by-shot simulation, shot k + 1 with seed 1 equalled shot k with seed 2 in all 1999 shots compared. Runs with consecutive seeds are therefore not independent. This experiment draws well-separated seeds instead.

## Limitations

- Only bit flips are modelled. A real qubit also dephases, which this code does not correct and makes worse, so nothing here says that the code protects a general quantum state.
- Logical 0 and 1 are stored directly. Encoding an unknown state needs extra noisy gates that were not included.
- The optimal decoder knows p and η exactly, and corrections in software are free and instantaneous.
- One noise parameter sets reset, gate and measurement errors, and each time step has the same length. Real devices differ, and their measurements are often slow, which would add idling.
- At most eight rounds were tested. Syndrome measurement may overtake voting at the end for longer storage.
- Only three values of η were swept, so the η at which the crossing disappears is not located.
- Novelty was not checked. The literature was not searched, and none of this is claimed to be new.

## Next step

Find how long a qubit must be stored before syndrome measurement beats idling and voting at the end when η is well below 1 (QC-009 in the backlog).
