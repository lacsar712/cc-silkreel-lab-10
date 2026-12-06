# -*- coding: utf-8 -*-
"""sr10 · 甲路径：旧版目标纤度写回必须整笔拒写。

红测夹具：旧版偷改目标 —— 在实现乐观锁之前，以下断言全部会挂红。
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


def _make(stack, brush_no="BR-A", target=20.0):
    return stack.brushings.create_item(
        {
            "brush_no": brush_no,
            "cook_no": "COOK-A",
            "ends_n": 10,
            "target_denier": target,
            "status": "待索",
        },
        "seeder",
    )


def test_fixture_old_version_must_not_rewrite_official_target(stack):
    """夹具：旧版偷改目标必须先挂红 —— 冲突时正式目标零改。"""
    b = stack.brushings
    item = _make(stack)
    assert item["target_denier"] == 20.0
    assert item["target_version"] == 1

    res = b.update_target(item["id"], 45.0, version=99, actor="老版工艺员", route="甲")

    assert res.get("ok") is False
    assert res.get("conflict") is True
    # 正式目标零改
    cur = b.get_item(item["id"])
    assert cur["target_denier"] == 20.0
    assert cur["target_version"] == 1
    # 拒因含版本
    reason = str(res.get("reason") or res.get("error") or "")
    assert "99" in reason and "1" in reason
    assert "版本" in reason
    # 冲突进可查痕迹
    conflicts = b.list_conflicts(item["id"])
    assert conflicts
    assert conflicts[0]["submitted_version"] == 99
    assert conflicts[0]["current_version"] == 1
    # 甲路径整笔拒写：不留影子意图轨，只留拒因
    assert conflicts[0]["route"] == "甲"
    assert conflicts[0]["shadow_intended_target"] is None
    assert conflicts[0]["shadow_intended_version"] is None


def test_conflict_leaves_list_detail_and_shape_untouched(stack):
    """列表、详情、形态三面不得刷成已改；快照版本不变。"""
    b = stack.brushings
    item = _make(stack)

    b.update_target(item["id"], 45.0, version=99, actor="老版工艺员")

    # 列表停旧值
    row = next(r for r in b.list_items() if r["id"] == item["id"])
    assert row["target_denier"] == 20.0
    assert row["target_version"] == 1
    # 详情写冲突拒因，但目标仍旧
    detail = b.get_item(item["id"])
    assert detail["target_denier"] == 20.0
    assert detail["target_version"] == 1
    assert "99" in str(detail.get("last_conflict_reason") or "")
    # 形态（页面 bundle）也停在旧值
    board = b.page_bundle()["target_board"]
    shown = next(t for t in board if t["id"] == item["id"])
    assert shown["target_denier"] == 20.0
    assert shown["target_version"] == 1
    # 快照版本不变
    assert stack.rules.snapshot_version("BR-A") == 1
    # 复核附页留版本痕
    review = b.review(item["id"])
    events = [e["event"] for e in review["trail"]]
    assert "拒绝" in events


def test_successful_write_then_stale_write_is_rejected(stack):
    """成功后用旧版再次写回仍须拒写，且不得回滚已升正的正式目标。"""
    b = stack.brushings
    item = _make(stack)
    ok = b.update_target(item["id"], 30.0, version=1, actor="工艺员甲")
    assert ok["ok"] is True
    assert ok["target_version"] == 2

    stale = b.update_target(item["id"], 50.0, version=1, actor="工艺员乙")
    assert stale["ok"] is False and stale["conflict"] is True

    cur = b.get_item(item["id"])
    assert cur["target_denier"] == 30.0
    assert cur["target_version"] == 2
    assert stack.rules.snapshot_version("BR-A") == 2
    # 整笔拒写：冲突不得升正
    ok_events = [e for e in b.review(item["id"])["trail"] if e["event"] == "升正"]
    assert len(ok_events) == 1


def test_versionless_direct_write_is_forbidden(stack):
    """禁止无版本直写。"""
    b = stack.brushings
    item = _make(stack)
    with pytest.raises(ValueError) as ei:
        b.update_target(item["id"], 33.0)
    assert "版本" in str(ei.value)
    assert b.get_item(item["id"])["target_denier"] == 20.0

    with pytest.raises(ValueError) as ei2:
        stack.policy.validate_target_write({"target_denier": 33.0}, current_version=1)
    assert "版本" in str(ei2.value)
