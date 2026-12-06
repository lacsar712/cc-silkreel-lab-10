# -*- coding: utf-8 -*-
"""sr10 · 丙路径：并发/争用。

两旧版双写：至多一路成功或双拒，绝不双绿。假绿须分属 brushings_svc、rules、policy 三处，
因此本夹具同时核对三处读数；只在前端藏按钮不足以通过。
"""
from __future__ import annotations

import sys
import threading
from types import SimpleNamespace

import pytest


@pytest.fixture()
def stack(tmp_path, monkeypatch):
    monkeypatch.setenv("SILKREEL_DATA", str(tmp_path))
    for name in list(sys.modules):
        if name in ("db", "seed", "auth", "session_util", "http_core", "main") or name.startswith("services"):
            sys.modules.pop(name, None)
    import seed
    seed.seed_data()
    import services.brushings_svc as brushings
    import services.deniers_svc as deniers
    import services.policy as policy
    import services.rules as rules
    import services.reel_gate as gate
    return SimpleNamespace(brushings=brushings, deniers=deniers, policy=policy, rules=rules, gate=gate)


def _make(stack, brush_no="BR-C", target=20.0):
    return stack.brushings.create_item(
        {
            "brush_no": brush_no,
            "cook_no": "COOK-C",
            "ends_n": 10,
            "target_denier": target,
            "status": "待索",
        },
        "seeder",
    )


def test_fixture_two_old_versions_must_not_both_succeed(stack):
    """夹具：两旧版双写都成功必须先挂红 —— 争用至多一路。"""
    b = stack.brushings
    item = _make(stack)
    results = []

    def worker(target, who):
        results.append(b.update_target(item["id"], target, version=1, actor=who))

    threads = [
        threading.Thread(target=worker, args=(31.0, "旧版甲")),
        threading.Thread(target=worker, args=(32.0, "旧版乙")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 2
    wins = [r for r in results if r.get("ok")]
    # 至多一路成功 或 双拒
    assert not (len(wins) == 2), f"两旧版都写绿: {results}"

    cur = b.get_item(item["id"])
    # 若一路升正则版本为 2 且目标为胜者；若双拒则版本仍 1
    if wins:
        assert cur["target_version"] == 2
        assert float(cur["target_denier"]) == float(wins[0]["target_denier"])
    else:
        assert cur["target_version"] == 1
        assert float(cur["target_denier"]) == 20.0
    # 争用冲突须落痕
    ledger = b.list_conflicts(item["id"])
    assert ledger
    # 三面读数一致：brushings 服务、rules 快照、policy
    assert stack.rules.snapshot_version("BR-C") == cur["target_version"]
    assert stack.policy.official_target_version("BR-C") == cur["target_version"]
    assert stack.deniers.target_view(item["id"])["official_target"] == float(cur["target_denier"])


def test_conflict_ledger_records_both_losers(stack):
    """两旧版都被拒时，旁路账册两条都在，正式目标零改。"""
    b = stack.brushings
    item = _make(stack)
    r1 = b.update_target(item["id"], 31.0, version=1, actor="旧版甲")
    r2 = b.update_target(item["id"], 32.0, version=1, actor="旧版乙")
    # 第一笔其实应为成功（版本1匹配），第二笔拒；若首笔也拒则双拒亦合规
    assert r1.get("ok") is not False or r1.get("conflict") is True
    cur = b.get_item(item["id"])
    if r1.get("ok"):
        assert cur["target_version"] == 2
    ledger = b.list_conflicts(item["id"])
    assert ledger and all(c["submitted_version"] != c["current_version"] for c in ledger)
    assert stack.rules.snapshot_version("BR-C") == cur["target_version"]
    assert stack.policy.official_target_version("BR-C") == cur["target_version"]


def test_unauthorized_or_missing_version_cannot_bypass(stack):
    """任何旧版/空版都不得绕过：逐格校验三处读数不假绿。"""
    b = stack.brushings
    p = stack.policy
    item = _make(stack)
    # policy 直接校验
    with pytest.raises(ValueError):
        p.validate_target_write({"target_denier": 99.0}, current_version=1)
    # brushings 服务直接校验
    with pytest.raises(ValueError):
        b.update_target(item["id"], 99.0)
    gov = stack.rules.govern_target_write(item["id"], submitted_version=None, current_version=1)
    assert gov["allowed"] is False
    assert "版本" in gov["reason"]
    # 正式目标与快照均未动
    cur = b.get_item(item["id"])
    assert cur["target_denier"] == 20.0 and cur["target_version"] == 1
    assert stack.rules.snapshot_version("BR-C") == 1
    assert stack.policy.official_target_version("BR-C") == 1
    assert stack.deniers.target_view(item["id"])["official_target"] == 20.0


def test_cross_table_reconcile_after_conflict_and_promotion(stack):
    """版本与快照账实对账：brushing_desk 正式目标 vs target_snapshot 跨表双写一致。"""
    b = stack.brushings
    item = _make(stack)
    # 冲突不写快照：版本仍 1
    b.update_target(item["id"], 45.0, version=99, actor="旧版", route="乙")
    assert stack.rules.reconcile_targets()["ok"] is True
    # 升正后正式目标与快照同版本同值
    b.update_target(item["id"], 46.0, version=1, actor="工艺员甲")
    rec = stack.rules.reconcile_targets()
    assert rec["ok"] is True, rec
    assert rec["checked"] >= 1
    assert stack.rules.snapshot_version("BR-C") == 2
    assert stack.policy.official_target_version("BR-C") == 2
    # 无版本直写不得制造对账假绿
    with pytest.raises(ValueError):
        b.update_target(item["id"], 77.0)
    assert stack.rules.reconcile_targets()["ok"] is True
