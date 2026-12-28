"""Independent-study effect construction, estimation and influence diagnostics."""
import math
import numpy as np
from scipy import optimize, stats
from statsmodels.stats.meta_analysis import combine_effects, effectsize_smd

from design import require, nonempty, number


GROUPS = "n_a mean_a sd_a n_b mean_b sd_b"
COUNTS = "n_a events_a n_b events_b"
METHODS = {
    "pearson": ("r", "r n"),
    "independent": ("md", GROUPS),
    "hedges": ("g", GROUPS),
    "paired": ("md", "n mean_a mean_b sd_diff"),
    "paired_r": ("md", "n mean_a mean_b sd_a sd_b r"),
    "paired_assumed": ("md", "n mean_a mean_b sd_a sd_b"),
    "odds": ("log_or", COUNTS),
    "risk": ("log_rr", COUNTS),
    "reported": ("*", "estimate se"),
    "reported_var": ("*", "estimate variance")
}
Z = float(stats.norm.isf(.025))


def transform(value, metric):
    if metric == "r":
        result = math.tanh(value)
    elif metric in ("log_or", "log_rr"):
        result = math.exp(value)
        require(result > 0, "Ratio below numerical resolution")
    else:
        result = value
    require(math.isfinite(result), "Non-finite effect or interval")
    return float(result)


def calculate(effect, finding, metric, assumed=None):
    """Return an estimate on its working scale and a full account of each conversion."""
    key, method = effect["id"], effect["method"]
    require(method in METHODS, f"{key} unsupported method {method}")
    family, needs = METHODS[method]
    require(family in (metric, "*"), f"{key} {method} is incompatible with {metric}")
    names = effect.get("fields", {})
    # An analyzed count can be informative even where the supplied SE determines precision.
    extra_n = method in ("reported", "reported_var") and ("n" in finding["statistics"]
              or isinstance(names, dict) and "n" in names)
    if extra_n:
        needs += " n"
    require(isinstance(names, dict) and set(names) <= set(needs.split()) and all(nonempty(i) for i in names.values()),
            f"{key} invalid field mapping for {method}")
    refs = {k: names.get(k, k) for k in needs.split()}
    stats_in = finding["statistics"]
    require(set(refs.values()) <= set(stats_in),
            f"{key} missing source fields {sorted(set(refs.values())-set(stats_in))}")
    origin = {v: stats_in[v] for v in refs.values()}
    nums = {k: number(origin[v], f"{key} {v}") for k, v in refs.items()
            if not (extra_n and k == "n" and (origin[v] is None or
                    str(origin[v]).strip().lower() in ("unknown", "not reported", "n/a", "nr")))}
    for k, v in nums.items():
        if k in ("n", "n_a", "n_b"):
            require(v.is_integer() and v >= 2, f"{key} invalid analyzed sample size {k}")
        if k.startswith("sd_") or k in ("se", "variance"):
            require(v > 0, f"{key} {k} needs positive dispersion")
    if "r" in nums:
        require(-1 < nums["r"] < 1, f"{key} correlation outside the supported open interval (-1, 1)")
    require((assumed is not None) == (method == "paired_assumed"), f"{key} inconsistent pairing assumption")
    if assumed is not None:
        nums["r"] = number(assumed, f"{key} assumed pairing correlation")
        require(-1 < nums["r"] < 1, f"{key} invalid pairing assumption")
    sign = effect["sign"]
    factor = number(effect.get("factor", 1), key + " multiplier")
    require(factor > 0 and (factor == 1 or metric in ("md", "generic")), f"{key} invalid unit conversion")
    n = int(nums["n"]) if "n" in nums else None
    if "n_a" in nums:
        a, b = nums["n_a"], nums["n_b"]
        n = int(a + b)
    if method == "pearson":
        require(n > 3, f"{key} Fisher z requires n > 3")
        y, v = math.atanh(nums["r"]), 1 / (n - 3)
        formula = "atanh(r) | 1/(n−3)"
    elif method == "independent":
        y = nums["mean_a"] - nums["mean_b"]
        v = nums["sd_a"]**2 / a + nums["sd_b"]**2 / b
        formula = "A−B | SD(A)²/n(A) + SD(B)²/n(B)"
    elif method == "hedges":
        y, v = effectsize_smd(nums["mean_a"], nums["sd_a"], a, nums["mean_b"], nums["sd_b"], b)
        formula = "Hedges g, approximate J and variance via statsmodels.effectsize_smd"
    elif method.startswith("paired"):
        y = nums["mean_a"] - nums["mean_b"]
        if method == "paired":
            v = nums["sd_diff"]**2 / n
            formula = "A−B | SD(A−B)²/n"
        else:
            sa, sb = nums["sd_a"], nums["sd_b"]
            v = ((sa - sb)**2 + 2 * sa * sb * (1 - nums["r"])) / n
            formula = "A−B | (SD(A)² + SD(B)² − 2r·SD(A)·SD(B))/n"
    elif method in ("odds", "risk"):
        ea, eb = nums["events_a"], nums["events_b"]
        require(ea.is_integer() and eb.is_integer() and 0 < ea < a and 0 < eb < b,
                f"{key} check arm counts. Sparse or zero cells need a justified method.")
        if method == "odds":
            y = math.log(ea / (a-ea)) - math.log(eb / (b-eb))
            v = 1/ea + 1/(a-ea) + 1/eb + 1/(b-eb)
            formula = "log OR(A/B) | sum of reciprocal cell counts"
        else:
            y = math.log(ea/a) - math.log(eb/b)
            v = (1/ea - 1/a) + (1/eb - 1/b)
            formula = "log RR(A/B) | sum of 1/events − 1/n across arms"
    else:
        y = nums["estimate"]
        v = nums["se"]**2 if method == "reported" else nums["variance"]
        formula = "Reported working-scale estimate | " + ("SE²" if method == "reported" else "reported variance")
    yi, vi = float(y * sign * factor), float(v * factor**2)
    require(math.isfinite(yi) and math.isfinite(vi) and vi > 0, f"{key} invalid effect or variance")
    fmt = lambda val: transform(val, metric)
    return dict(id=key, finding=finding["id"], report=finding["report"], study=finding["study"],
                sample=finding["sample"], locator=finding["locator"], citation=finding.get("citation", ""),
                label=effect.get("label",finding["study"]),
                shared=effect.get("shared", []), method=method, formula=formula, sign=sign, factor=factor,
                reason=effect["why"], raw=origin, fields=refs, assumed_r=assumed, n=n, yi=yi, vi=vi,
                estimate=fmt(yi), low=fmt(yi - Z*math.sqrt(vi)), high=fmt(yi + Z*math.sqrt(vi)))


def verified_variance(y, v, tau2, q0):
    """Check the PM boundary or solve the estimating equation by independent bracketing."""
    df = len(y) - 1
    if q0 <= df:
        return 0.0, "PM boundary" if tau2 == 0 else "PM boundary after score check"
    def score(t):
        w = 1 / (v + t)
        return float(np.dot(w, (y - np.average(y, weights=w))**2) - df)
    upper = max(float(np.ptp(y))**2 * len(y), float(max(v)))
    ref = optimize.brentq(score, 0, upper, xtol=np.finfo(float).tiny, maxiter=300)
    require(ref > 0 and abs(score(ref)) <= 1e-8 * df,
            "Paule–Mandel equation did not converge. Recheck scale and fit before reporting.")
    # A tiny negative residual at the end of the iterative fit can reset its solution to zero.
    # Only accept a boundary supported by Q(0). Otherwise retain the verified positive root.
    same = tau2 > 0 and math.isclose(tau2, ref, rel_tol=1e-7, abs_tol=float(min(v))*1e-9)
    return ref, "PM verified" if same else "PM root recovered by bracketing"


def fit(rows, model, metric, prediction=False):
    """Pool independent effects. Return full precision on working and reporting scales."""
    n = len(rows)
    require(n >= 2, "Fewer than two independent effects")
    raw = np.array([r["yi"] for r in rows], dtype=float)
    v = np.array([r["vi"] for r in rows], dtype=float)
    # Avoid subtracting two large near-equal sums when the measured quantity has a large offset.
    offset = float(raw[0])
    y = raw - offset
    df = n - 1
    pm = model["method"] == "pm"
    q = float(np.dot(1/v, (y - np.average(y, weights=1/v))**2))
    with np.errstate(divide="ignore", invalid="ignore"):
        res = combine_effects(y, v, method_re="pm", atol=1e-11, maxiter=200)
    t2, solver = verified_variance(y, v, float(res.tau2), q) if pm else (0.0, "Common effect")
    w = 1 / (v + t2)
    mean = float(np.average(y, weights=w))
    if solver in ("PM verified", "PM boundary", "Common effect"):
        package_mean = float(res.mean_effect_re if pm else res.mean_effect_fe)
        require(math.isclose(mean, package_mean, rel_tol=1e-7, abs_tol=max(float(np.ptp(y)),1e-5)*1e-9),
                "Weighted mean does not reproduce")
    mu = mean + offset
    scale = float(np.dot(w, (y-mean)**2) / df)
    modified = model["interval"] == "modified_hk"
    multiplier = max(1.0, scale) if modified else 1.0
    se = math.sqrt(multiplier / float(w.sum()))
    dist = stats.t(df) if modified else stats.norm
    crit = float(dist.isf(.025))
    low, high = mu - crit*se, mu + crit*se
    show = lambda t: transform(t, metric)
    result = dict(k=n, studies=len({e["study"] for e in rows}), samples=len({e["sample"] for e in rows}),
                  reports=len({e["report"] for e in rows}), mu=mu, se=se, work_low=low, work_high=high,
                  estimate=show(mu), low=show(low), high=show(high), p=float(2 * dist.sf(abs(mu / se))),
                  df=df, q=q, q_p=float(stats.chi2.sf(q, df)), i2=100*max(0.0, 1-df/q) if q else 0.0,
                  tau2=t2 if pm else None, scale=scale if modified else None, multiplier=multiplier, solver=solver)
    if prediction:
        radius = float(stats.t.isf(.025, df)) * math.sqrt(t2 + se**2)
        result.update(pred_low=show(mu-radius), pred_high=show(mu+radius))
    return result, [float(x) for x in w/w.sum()]


def analyze(c, model, findings):
    selected = [e for e in c["effects"] if e["id"] not in model.get("omit", {})]
    rows = [calculate(e, findings[e["finding"]], c["metric"], model.get("assume_r", {}).get(e["id"]))
            for e in selected]
    stats_out, weights = fit(rows, model, c["metric"], "prediction" in model)
    for row, weight in zip(rows, weights):
        row["weight"] = weight
    influence = []
    for study in dict.fromkeys(r["study"] for r in rows):
        kept = [r for r in rows if r["study"] != study]
        if len(kept) >= 2:
            subset, _ = fit(kept, model, c["metric"])
            influence.append(dict(removed=study, kept=[r["id"] for r in kept], **subset))
    return dict(**model, comparison=c["id"], metric=c["metric"], unit=c["unit"], positive=c["positive"],
                result=stats_out, rows=rows, influence=influence)
