import pytest
import sys
from pathlib import Path

sys.modules.pop("config", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from strategy_engine import classify_indicator, derive_strategy, get_active_rule
def test_classify_us_bond(): assert classify_indicator("us_bond_10y", 4.5) == (">4.3%", "强压制")
def test_classify_cn_bond(): assert classify_indicator("cn_bond_10y", 1.7) == ("<1.8%", "资产荒")
def test_classify_unknown(): assert classify_indicator("unknown", 5.0) == ("未知", "无数据")


def test_a500_warm_pmi_signal_uses_all_rules():
    obs = {
        "pmi_last": 50.2,
        "pmi_prev": 50.0,
        "pmi_consec_above_50": True,
        "policy_stimulus": False,
    }
    results = derive_strategy("563360", obs)
    assert len(results) >= 5

    active = get_active_rule("563360", obs)
    assert active is not None
    assert active["trigger"] == "PMI连续2月≥50且增幅≤0.3"
    assert active["action"] == "20%-30%卫星仓"
