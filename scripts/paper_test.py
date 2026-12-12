#!/usr/bin/env python3
"""Self-tests for paper.py exit ladder (decide_exit). Pure stdlib, no repo data.
Run: python scripts/paper_test.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper import decide_exit, vetoed, BLACKLIST, detect_signals, run_bot, BOTS

CFG = {"tp": 0.25, "sl": -0.07, "max_days": 5,
       "be_arm": 0.05, "be_floor": 0.005, "trail_arm": 0.10, "trail_gap": 0.05}
E = 1.0  # entry_eff

p = f = 0
def t(name, cond, info=""):
    global p, f
    if cond: p += 1
    else: f += 1; print("FAIL:", name, info)

# veto: a fired active factor or a blacklisted address blocks entry
F = [{"id": "f", "expr": {"op": "div", "a": "tvl", "b": "mcap"}, "direction": "low_is_bad", "threshold": 0.05}]
t("veto fires on thin liquidity", vetoed("X", {"tvl": 1.0, "mcap": 100.0}, {}, {}, F))
t("no veto on healthy token", not vetoed("X", {"tvl": 50.0, "mcap": 100.0}, {}, {}, F))
t("blacklist blocks", vetoed(next(iter(BLACKLIST)), {"tvl": 50.0, "mcap": 100.0}, {}, {}, []))
# hold when flat and young
t("hold flat young", decide_exit(CFG, E, 1.01, 1.01, 1, 0.0, 0.0, False) is None)
# rug always wins
t("rug exit", decide_exit(CFG, E, 1.0, 1.0, 1, -30.0, 0.0, False) == "rug_exit")
# break-even: armed at +6% peak, back to entry -> breakeven
t("breakeven protects winner", decide_exit(CFG, E, 1.0, 1.06, 2, 0.0, 0.0, False) == "breakeven")
# trailing: peak +12%, retrace to +7% (>=gap) -> trail
t("trail captures faded winner", decide_exit(CFG, E, 1.07, 1.12, 2, 0.0, 0.0, False) == "trail")
# sl active before BE arms (peak never reached be_arm)
t("sl before BE arm", decide_exit(CFG, E, 0.92, 1.02, 2, 0.0, -1.0, False) == "sl")
# once armed, BE supersedes sl even on a hard drop
t("BE supersedes sl when armed", decide_exit(CFG, E, 0.90, 1.06, 2, 0.0, 0.0, False) == "breakeven")
# tp cap on a straight run with no retrace
t("tp cap", decide_exit(CFG, E, 1.25, 1.25, 1, 0.0, 5.0, False) == "tp")
# edge_fade only on a non-winner
t("edge_fade loser", decide_exit(CFG, E, 0.99, 1.0, 1, 0.0, 0.0, True) == "edge_fade")
t("edge_fade not winner", decide_exit(CFG, E, 1.20, 1.20, 1, 0.0, 0.0, True) != "edge_fade")
# smart time-stop
t("time exit in profit", decide_exit(CFG, E, 1.03, 1.04, 5, 0.0, 0.0, False) == "time")
t("time hold red trending", decide_exit(CFG, E, 0.96, 1.0, 5, 5.0, 1.0, False) is None)
t("time exit red dead", decide_exit(CFG, E, 0.96, 1.0, 5, -1.0, -1.0, False) == "time")
t("hard time cap at 2x", decide_exit(CFG, E, 0.96, 1.0, 10, 5.0, 5.0, False) == "time")

# widened dip_reversal: -10% day on a liquid token with >5k holders
DIP = {"sym": "X", "price": 0.9, "tvl": 60000, "vol24": 1000, "holders": 6000, "buys": 0, "sells": 0}
t("dip_reversal widened", "dip_reversal" in [s for s, _ in detect_signals("X", DIP, [{"price": 1.0, "holders": 6000, "tvl": 60000}], {}, {}, "2026-12-12")])
# probe bot trades at fixed size even when scores.json says noise (size 0)
bot = {"cash": 1000.0, "positions": [], "trades": [], "equity": []}
run_bot("rev", BOTS["rev"], bot, {"X": DIP}, {"X": [("dip_reversal", 1.5)]}, {}, "2026-12-12",
        score_mults={"dip_reversal": (0.3, 0.0)})
t("probe ignores score sizing", len(bot["positions"]) == 1, bot["positions"])
print("\nPAPER: %d passed, %d failed" % (p, f))
sys.exit(1 if f else 0)
