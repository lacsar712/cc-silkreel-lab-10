# -*- coding: utf-8 -*-
"""联读门闩 · 缫丝茧检台。"""
from __future__ import annotations
from typing import Any
from db import connect


def snapshot(ref: str = "") -> dict[str, Any]:
    from services.rules import rules_bundle, snapshot_version
    with connect() as conn:
        packs = {
        "cocoons": conn.execute("SELECT * FROM cocoon_intake ORDER BY id DESC LIMIT 8").fetchall(),
        "cooks": conn.execute("SELECT * FROM cook_batch ORDER BY id DESC LIMIT 8").fetchall(),
        "brushings": conn.execute("SELECT * FROM brushing_desk ORDER BY id DESC LIMIT 8").fetchall(),
        "deniers": conn.execute("SELECT * FROM denier_test ORDER BY id DESC LIMIT 8").fetchall(),
        "drops": conn.execute("SELECT * FROM drop_end ORDER BY id DESC LIMIT 8").fetchall(),
        "splices": conn.execute("SELECT * FROM splice_desk ORDER BY id DESC LIMIT 8").fetchall(),
        "reels": conn.execute("SELECT * FROM small_reel ORDER BY id DESC LIMIT 8").fetchall(),
        "tags": conn.execute("SELECT * FROM qc_tag ORDER BY id DESC LIMIT 8").fetchall(),
        }
    out = {k: [dict(r) for r in rows] for k, rows in packs.items()}
    # 联读现行页只露正式目标：影子目标留在旁路账册，不混入 pages（防纤度页把影子当现行绿）。
    for row in out.get("brushings", []):
        row.pop("shadow_intended_target", None)
        row.pop("shadow_intended_version", None)
    checks = []
    for k, rows in out.items():
        ok = bool(rows)
        checks.append({
            "title": k,
            "ok": ok,
            "detail": ("已有记录" if ok else "尚无记录") + (f" · 引用={ref}" if ref else ""),
        })
    # 目标纤度版本读数：正式目标版本与快照版本须一致（对账在 /api/target/reconcile）。
    target_versions = []
    for row in out.get("brushings", []):
        brush_no = str(row.get("brush_no") or "")
        tv = int(row.get("target_version") or 1)
        sv = snapshot_version(brush_no) if brush_no else 0
        target_versions.append({
            "id": row.get("id"),
            "brush_no": brush_no,
            "official_version": tv,
            "snapshot_version": sv,
            "consistent": (sv == tv or sv == 0),
        })
    return {
        "ref": ref,
        "pages": out,
        "rules": rules_bundle(),
        "target_versions": target_versions,
        "readiness": {
            "summary_zh": "联读齐套概览（基线占位，功能题再钉门闩）",
            "checks": checks,
        },
    }


def triage() -> dict[str, Any]:
    items = []
    snap = snapshot()
    for c in snap["readiness"]["checks"]:
        if not c["ok"]:
            items.append({"kind": "缺册", "ref": c["title"], "text": c["detail"]})
    from services.rules import all_rule_entries
    for e in all_rule_entries():
        if e.get("status") in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配", "失败"}:
            items.append({"kind": "规则提示", "ref": e["slug"], "text": e["hint"]})
    return {"count": len(items), "items": items}


def board() -> dict[str, Any]:
    t = triage()
    from services.rules import rules_bundle
    return {"title": '缫丝茧检台', "triage": t, "chain": '鲜茧点收 → 煮茧锅次 → 索绪台 → 纤度检定 → 切断落绪 → 捻接台 → 小籰成绞 → 公检标签', "rules": rules_bundle()}
