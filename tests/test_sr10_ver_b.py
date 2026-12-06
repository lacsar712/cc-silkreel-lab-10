# -*- coding: utf-8 -*-
"""sr10 · 乙路径：冲突意图进旁路账册，双写两轨影子目标，正式零改。

影子目标须显式标为「影子」，不得在 deniers 页被当成现行绿；只有全新版本覆盖升正后才可读现行集合。
"""
from __future__ import annotations

import sys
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


def _make(stack, brush_no="BR-B", target=20.0):
    return stack.brushings.create_item(
        {
            "brush_no": brush_no,
            "cook_no": "COOK-B",
            "ends_n": 10,
            "target_denier": target,
            "status": "待索",
        },
        "seeder",
    )


def test_fixture_shadow_target_must_not_be_green_on_deniers_page(stack):
    """夹具：乙侧影子目标被 deniers 页当成现行绿必须先挂红。"""
    b = stack.brushings
    d = stack.deniers
    item = _make(stack)

    res = b.update_target(item["id"], 45.0, version=99, actor="老版工艺员", route="乙")

    assert res.get("ok") is False
    assert res.get("shadow") is True
    # 正式零改
    cur = b.get_item(item["id"])
    assert cur["target_denier"] == 20.0
    assert cur["target_version"] == 1
    # 冲突意图进旁路账册，双写两轨影子
    ledger = b.list_conflicts(item["id"])
    assert ledger
    rec = ledger[0]
    assert rec["route"] == "乙"
    assert rec["shadow_official_target"] == 20.0
    assert rec["shadow_intended_target"] == 45.0
    assert rec["shadow_intended_version"] == 99
    # deniers 页读取现行集合：正式目标仍是 20，影子不得冒充现行
    view = d.target_view(item["id"])
    assert view["official_target"] == 20.0
    assert view["official_version"] == 1
    shadows = view.get("shadows") or []
    assert shadows and all(s["kind"] == "影子" for s in shadows)
    # 现行集合里不得出现 45
    current = view["current_targets"]
    assert all(t["target_denier"] == 20.0 and t["kind"] == "正式" for t in current)
    # 页面 bundle 的现行绿只能是正式
    page = d.page_bundle()["target_board"]
    shown = next(t for t in page if t["id"] == item["id"])
    assert shown["target_denier"] == 20.0
    assert shown["kind"] == "正式"


def test_shadow_never_counts_as_current_in_gate_snapshot(stack):
    """联读快照也不得把影子目标混入现行集合。"""
    b = stack.brushings
    item = _make(stack)
    b.update_target(item["id"], 45.0, version=99, actor="老版工艺员", route="乙")
    snap = stack.gate.snapshot("BR-B")
    pack = snap["pages"]["brushings"]
    row = next(r for r in pack if r["id"] == item["id"])
    assert row["target_denier"] == 20.0
    # 影子目标只在旁路账册里，不进入联读现行页
    assert "shadow_intended_target" not in row


def test_new_version_overwrite_promotes_and_reads_current(stack):
    """乙路径：需新版本覆盖升正后方可改读现行集合。"""
    b = stack.brushings
    d = stack.deniers
    item = _make(stack)

    b.update_target(item["id"], 45.0, version=99, actor="老版工艺员", route="乙")
    view_before = d.target_view(item["id"])
    assert view_before["official_target"] == 20.0

    # 用新版本覆盖升正
    promoted = b.update_target(item["id"], 46.0, version=1, actor="工艺员甲", promote_shadow=True)
    assert promoted["ok"] is True
    assert promoted["target_version"] == 2
    assert float(promoted["target_denier"]) == 46.0

    view_after = d.target_view(item["id"])
    assert view_after["official_target"] == 46.0
    assert view_after["official_version"] == 2
    current = view_after["current_targets"]
    assert any(t["target_denier"] == 46.0 and t["kind"] == "正式" for t in current)
    # 影子不再悬置：已由新版本覆盖升正，改读现行集合。
    assert all(s["status"] == "已覆盖升正" for s in view_after["shadows"])
    assert stack.rules.snapshot_version("BR-B") == 2


def test_shadow_route_requires_version(stack):
    """乙路径同样禁止无版本直写。"""
    b = stack.brushings
    item = _make(stack)
    with pytest.raises(ValueError) as ei:
        b.update_target(item["id"], 33.0, route="乙")
    assert "版本" in str(ei.value)
