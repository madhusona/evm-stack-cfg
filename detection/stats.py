"""
Paired fold-level statistics for repeated k-fold cross-validation.

Folds of repeated cross-validation share most of their training data, so a
plain paired test over folds is over-confident. The Nadeau-Bengio corrected
resampled t-test inflates the variance by n_test/n_train = 1/(k-1).
"""
import numpy as np
from scipy import stats as st


def wilcoxon_p(d: np.ndarray) -> float:
    """Wilcoxon signed-rank test (treats folds as independent: reference only)."""
    d = d[~np.isnan(d)]
    if len(d) == 0 or np.allclose(d, 0):
        return 1.0
    try:
        return float(st.wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)
    except ValueError:
        return 1.0


def nadeau_bengio_se(d: np.ndarray, k_folds: int) -> float:
    """Corrected standard error of the mean fold difference."""
    d = d[~np.isnan(d)]
    if len(d) < 2:
        return np.nan
    return float(np.sqrt((1.0 / len(d) + 1.0 / (k_folds - 1)) * d.var(ddof=1)))


def nadeau_bengio_p(d: np.ndarray, k_folds: int) -> float:
    """Corrected resampled t-test (Nadeau & Bengio 2003; Bouckaert & Frank 2004)."""
    d = d[~np.isnan(d)]
    J = len(d)
    if J < 2:
        return 1.0
    var = d.var(ddof=1)
    if var == 0:
        return 1.0 if d.mean() == 0 else 0.0
    t = d.mean() / np.sqrt((1.0 / J + 1.0 / (k_folds - 1)) * var)
    return float(2 * st.t.sf(abs(t), df=J - 1))


def nadeau_bengio_ci(d: np.ndarray, k_folds: int, level: float = 0.95):
    d = d[~np.isnan(d)]
    t = st.t.ppf(0.5 + level / 2, len(d) - 1)
    se = nadeau_bengio_se(d, k_folds)
    return float(d.mean() - t * se), float(d.mean() + t * se)


def tost_p(d: np.ndarray, k_folds: int, margin: float) -> float:
    """Two one-sided tests for equivalence within (-margin, +margin), with the
    corrected standard error. A small p supports 'practically the same'."""
    d = d[~np.isnan(d)]
    J = len(d)
    if J < 2:
        return 1.0
    se = nadeau_bengio_se(d, k_folds)
    m = d.mean()
    if se == 0:
        return 0.0 if abs(m) < margin else 1.0
    p_low = st.t.sf((m + margin) / se, df=J - 1)
    p_high = st.t.cdf((m - margin) / se, df=J - 1)
    return float(max(p_low, p_high))


def min_detectable_effect(d: np.ndarray, k_folds: int, alpha: float = 0.05, power: float = 0.8) -> float:
    """Smallest true difference detected with the given power (two-sided alpha)."""
    d = d[~np.isnan(d)]
    J = len(d)
    if J < 2:
        return np.nan
    return float((st.t.ppf(1 - alpha / 2, J - 1) + st.t.ppf(power, J - 1)) * nadeau_bengio_se(d, k_folds))


def holm(p) -> np.ndarray:
    """Holm step-down adjusted p-values."""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, (len(p) - i) * p[j])
        adj[j] = min(1.0, run)
    return adj
