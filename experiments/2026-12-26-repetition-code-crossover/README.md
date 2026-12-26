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

## Results

Not run yet.

## Limitations

To be written with the results.

## Next step

To be written with the results.
