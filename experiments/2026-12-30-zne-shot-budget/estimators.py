"""Observables, extrapolation estimators and their exact and sampled errors."""

import numpy as np

SCALES = (1, 3, 5)
COEFFICIENTS = {  # weight of the mean at scales 1, 3 and 5
    "plain": (1.0,),
    "linear": (3 / 2, -1 / 2),
    "quadratic": (15 / 8, -5 / 4, 3 / 8),
}
OBSERVABLES = ("magnetisation", "correlation")
MAX_RATIO = 10


def observable_values(n, name):
    """Value of the observable for every bit string."""
    z = 1 - 2 * ((np.arange(2**n)[:, None] >> np.arange(n)) & 1)
    return z.mean(axis=1) if name == "magnetisation" else (z[:, :-1] * z[:, 1:]).mean(axis=1)


def compress(probabilities, values):
    """Merge bit strings with the same value: (distinct values, their probabilities)."""
    distinct, index = np.unique(np.round(values, 12), return_inverse=True)
    merged = np.bincount(index, weights=np.clip(probabilities, 0, None))
    return distinct, merged / merged.sum()


def moments(table):
    values, probabilities = table
    mean = values @ probabilities
    return mean, ((values - mean) ** 2) @ probabilities


def bias_and_unit_variance(tables, ideal, name):
    """Bias, and variance multiplied by the total number of shots, for equally split shots."""
    weights = COEFFICIENTS[name]
    means, variances = zip(*(moments(t) for t in tables[:len(weights)]))
    bias = float(np.dot(weights, means) - ideal)
    return bias, float(len(weights) * np.dot(np.square(weights), variances))


def crossing_budget(baseline, challenger):
    """Budget above which the challenger has the smaller mean squared error, or None if there is none.

    Both arguments are (bias, unit variance), and the challenger must have the larger variance.
    """
    (bias, variance), (other_bias, other_variance) = baseline, challenger
    if other_variance <= variance:
        raise ValueError("the challenger must have the larger variance")
    gain = bias**2 - other_bias**2
    return (other_variance - variance) / gain if gain > 0 else None


def sample_means(table, shots, repetitions, rng):
    values, probabilities = table
    return rng.multinomial(shots, probabilities, size=repetitions) @ values / shots


def exponential_estimate(first, third):
    """Zero-noise value of A r^c through scales 1 and 3; linear when the ratio is unusable."""
    first, third = np.asarray(first, float), np.asarray(third, float)
    ratio = np.divide(first, third, out=np.zeros_like(first), where=third != 0)
    usable = (ratio >= 1) & (ratio <= MAX_RATIO)
    return np.where(usable, first * np.sqrt(np.where(usable, ratio, 1)), 1.5 * first - 0.5 * third), usable


def sampled_estimates(tables, budget, repetitions, rng):
    """Independent samples of every estimator, each with the whole budget, and the exponential fallback rate."""
    estimates = {}
    for name, weights in COEFFICIENTS.items():
        shots, rest = divmod(budget, len(weights))
        if rest:
            raise ValueError("budget is not divisible by the number of scales")
        estimates[name] = sum(w * sample_means(t, shots, repetitions, rng) for w, t in zip(weights, tables))
    pair = [sample_means(t, budget // 2, repetitions, rng) for t in tables[:2]]
    estimates["exponential"], usable = exponential_estimate(*pair)
    return estimates, float(1 - usable.mean())
