#!/usr/bin/env python3
"""TON Quant — factor gate + revalidation (deterministic, no LLM).

A deterministic walk-forward OOS gate (score.py Wilson/sign-test on forward EXCESS
returns) checks whether a DSL factor predicts underperformance robustly, with an
anti-overfit deflated bar. revalidate() demotes active factors that decay.
The old LLM proposer was removed: its verdicts carried no signal (see data/desk/calibration.json).

Run from repo root:  python3 scripts/desk_researcher.py --revalidate
Self-test: scripts/desk_researcher_test.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import wilson_lo, sign_test_p                       # noqa: E402
from desk_calibration import load_snaps, forward_excess        # noqa: E402
from desk_features import series_feats, load_aux  # noqa: E402
from desk_factors import (factor_signal, fires, AUX_FIELDS,  # noqa: E402
                          load_active, demote, trials_count)

BASE_P = 0.05
MIN_FIRED = 5          # need this many fired tokens in each split


def _stats(ex):
    n = len(ex)
    losers = sum(1 for e in ex if e < 0)
    return {"n": n, "losers": losers, "wilson_lo": wilson_lo(losers, n),
            "sign_p": sign_test_p(losers, n - losers),
            "avg": round(sum(ex) / n, 4) if n else 0.0}


def _collect(spec, snaps, dates, aux):
    ex = []
    for d in dates:
        for addr, t in (snaps[d].get("tokens", {}) or {}).items():
            # as-of-date time-series + Track-B aux (holders/flows) for the factor
            feat = {**t, **series_feats(snaps, d, addr), **aux.get(d, {}).get(addr, {})}
            if fires(spec, factor_signal(spec, feat)):
                e = forward_excess(snaps, d, addr, spec.get("horizon", 7))
                if e is not None:
                    ex.append(e)
    return ex


def _expr_fields(expr):
    if isinstance(expr, str):
        return {expr}
    if isinstance(expr, dict):
        return set().union(*(_expr_fields(expr[k]) for k in ("a", "b") if k in expr))
    return set()


def _gate_dates(spec, snaps, aux):
    """Keep only covered dates with a realized horizon; never split pre-feature data."""
    dates = sorted(snaps)
    horizon = int(spec.get("horizon", 7))
    mature = set(dates[:-horizon]) if horizon > 0 else set(dates)
    fields = _expr_fields(spec.get("expr")) & set(AUX_FIELDS)
    if not fields:
        return [d for d in dates if d in mature]
    return [d for d in dates if d in mature and any(
        fields <= set(feat) for feat in (aux.get(d, {}) or {}).values())]


def gate(spec, snaps, trials):
    """Walk-forward OOS gate. Returns dict(in_sample, oos, bar, passed) or None."""
    raw_dates = sorted(snaps)
    if len(raw_dates) < 6:
        return None
    aux = load_aux()
    dates = _gate_dates(spec, snaps, aux)
    if len(dates) < 6:
        return None
    cut = int(len(dates) * 0.6)
    si = _stats(_collect(spec, snaps, dates[:cut], aux))
    so = _stats(_collect(spec, snaps, dates[cut:], aux))
    bar = BASE_P / (trials ** 0.5 if trials > 0 else 1)
    def sig(s):                                  # majority underperform, significant, neg avg
        return (s["n"] >= MIN_FIRED and s["wilson_lo"] is not None and s["wilson_lo"] > 50.0
                and s["sign_p"] is not None and s["sign_p"] < bar and s["avg"] < 0)
    return {"in_sample": si, "oos": so, "bar": round(bar, 4),
            "passed": bool(sig(si) and sig(so))}


def revalidate():
    snaps = load_snaps()
    n = 0
    for a in load_active():
        g = gate(a, snaps, trials_count())
        if not g or not g["passed"]:
            demote(a["id"], reason="revalidate: decayed")
            n += 1
    return f"revalidate: demoted {n}"


def main(argv):
    print(revalidate(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
