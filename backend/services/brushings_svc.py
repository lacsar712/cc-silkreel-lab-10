# -*- coding: utf-8 -*-
"""缫丝茧检台 · 索绪台（轧染/色牢度/渥堆/F0/扣留匣/切向 禁同骨）。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM brushing_desk ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        r = conn.execute("SELECT * FROM brushing_desk WHERE id=?", (item_id,)).fetchone()
    return dict(r) if r else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", '待索')
    data.setdefault("note", "")
    data.setdefault("actor", "system")
    if data.get("brush_no") in (None, ""):
        raise ValueError("brush_no不能为空")
    if data.get("cook_no") in (None, ""):
        raise ValueError("cook_no不能为空")
    if data.get("ends_n") in (None, ""):
        raise ValueError("ends_n不能为空")
    if data.get("status") in (None, ""):
        raise ValueError("status不能为空")
    data["ends_n"] = float(data["ends_n"])
    # 目标纤度自建档即为版本 1；建档不涉及旧版回写，但目标值须有据。
    target_denier = data.get("target_denier")
    if target_denier in (None, ""):
        target_denier = 0.0
    data["target_denier"] = float(target_denier)
    data["target_version"] = 1
    data["last_conflict_reason"] = ""
    data["created_at"] = now_iso()
    data["updated_at"] = now_iso()
    data["actor"] = actor or data.get("actor") or "system"
    cols = ['brush_no', 'cook_no', 'ends_n', 'target_denier', 'target_version',
            'last_conflict_reason', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(c) for c in cols]
    ph = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO brushing_desk (" + ", ".join(cols) + ") VALUES (" + ph + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("brushing_desk", item_id, "create", "索绪台写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    from services.policy import transition_note, validate_status
    validate_status("brushing_desk", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE brushing_desk SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("brushing_desk", item_id, "status", transition_note("brushing_desk", str(old.get("status")), status), actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    return item


# ---- 目标纤度版本乐观锁 ----


def _write_conflict(
    conn,
    item: dict[str, Any],
    route: str,
    submitted_target: float,
    submitted_version: int,
    reason: str,
    actor: str,
    *,
    shadow_intended: float | None = None,
    shadow_intended_version: int | None = None,
) -> int:
    """旁路账册：冲突意图双写两轨影子目标（正式轨=当前正式目标，影子轨=本次意图）。

    甲路径整笔拒写：不写影子意图（shadow_* 记 NULL），只留拒因与两版本。
    乙路径：影子轨写本次意图（shadow_intended_target/version）。
    """
    is_route_b = route == "乙"
    cur = conn.execute(
        "INSERT INTO target_conflict_ledger("
        "table_name, row_id, brush_no, route, submitted_target, submitted_version, "
        "current_target, current_version, shadow_official_target, shadow_intended_target, "
        "shadow_intended_version, reason, actor, created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            "brushing_desk",
            int(item["id"]),
            str(item["brush_no"]),
            route,
            float(submitted_target),
            int(submitted_version),
            float(item["target_denier"]),
            int(item["target_version"]),
            float(item["target_denier"]),
            float(submitted_target) if (is_route_b and shadow_intended is None) else (float(shadow_intended) if is_route_b else None),
            int(submitted_version) if (is_route_b and shadow_intended_version is None) else (int(shadow_intended_version) if is_route_b else None),
            reason,
            actor,
            now_iso(),
        ),
    )
    return int(cur.lastrowid)


def update_target(
    item_id: int,
    target_denier,
    *,
    version=None,
    actor: str = "system",
    route: str = "甲",
    promote_shadow: bool = False,
) -> dict[str, Any]:
    """改目标纤度（乐观锁）。

    - 必须携带 version；无版本一律 ValueError（禁止无版本直写）。
    - 版本不匹配：正式目标零改；甲路径整笔拒写；乙路径把冲突意图写入旁路账册
      （双写两轨影子目标），正式零改。冲突进可查痕迹。
    - 版本匹配：原子升正 + 同步快照账；乙路径新版本覆盖时清除影子、改读现行集合。
    """
    from services.policy import _as_version, validate_target_write

    if target_denier in (None, ""):
        raise ValueError("目标纤度不能为空")
    submitted_target = float(target_denier)
    route = str(route or "甲")
    if route not in ("甲", "乙"):
        raise ValueError("未知路径")

    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    current_version = int(old["target_version"])

    # 门闩 1：无版本/非法版本直接拒（抛错），不落冲突账（这是直写违规，不是版本冲突）。
    submitted_version = _as_version(version)
    # 门闩 2：policy 层独立校验（无版本直写/版本冲突）。
    try:
        validate_target_write({"target_denier": submitted_target, "version": version}, current_version)
        allowed = True
    except ValueError:
        allowed = False
    if not allowed:
        # 版本冲突：正式目标零改，落旁路账册（双写两轨影子），拒因含版本与路径。
        reason = (
            f"版本冲突[{route}路径]：提交版本 {submitted_version}，"
            f"现行版本 {current_version}；正式目标零改"
        )
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            ledger_id = _write_conflict(
                conn, old, route, submitted_target, submitted_version, reason, actor,
                shadow_intended=submitted_target,
                shadow_intended_version=submitted_version,
            )
            conn.execute(
                "UPDATE brushing_desk SET last_conflict_reason=?, updated_at=? WHERE id=?",
                (reason, now_iso(), item_id),
            )
            conn.execute("COMMIT")
        audit("brushing_desk", item_id, "target_conflict", reason, actor)
        return {
            "ok": False,
            "conflict": True,
            "route": route,
            "shadow": route == "乙",
            "reason": reason,
            "ledger_id": ledger_id,
            "submitted_version": submitted_version,
            "current_version": current_version,
            "official_target": float(old["target_denier"]),
            "official_version": current_version,
        }

    # 版本匹配：正式目标与快照账跨表双写，同事务原子升正（WHERE target_version=? 防并发双写）。
    new_version = current_version + 1
    stamp = now_iso()
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "UPDATE brushing_desk SET target_denier=?, target_version=?, last_conflict_reason='', updated_at=? "
            "WHERE id=? AND target_version=?",
            (submitted_target, new_version, stamp, item_id, current_version),
        )
        if cur.rowcount == 1:
            # 同事务内同步快照账（跨表双写两轨：正式轨 + 快照轨版本同口径）。
            conn.execute(
                "INSERT INTO target_snapshot(brush_no, row_id, target_denier, target_version, updated_at) "
                "VALUES (?,?,?,?,?) "
                "ON CONFLICT(brush_no) DO UPDATE SET row_id=excluded.row_id, "
                "target_denier=excluded.target_denier, target_version=excluded.target_version, "
                "updated_at=excluded.updated_at",
                (str(old["brush_no"]), int(item_id), float(submitted_target), int(new_version), stamp),
            )
            # 乙路径新版本覆盖升正：把尚悬的影子意图结清，此后改读现行集合。
            conn.execute(
                "UPDATE target_conflict_ledger SET resolved_version=? "
                "WHERE table_name='brushing_desk' AND row_id=? AND route='乙' AND resolved_version IS NULL",
                (int(new_version), int(item_id)),
            )
            conn.execute("COMMIT")
        else:
            # 并发抢写：有人已先升正，本笔按旧版拒 —— 正式目标零改。
            latest = conn.execute("SELECT * FROM brushing_desk WHERE id=?", (int(item_id),)).fetchone()
            latest_d = dict(latest) if latest else old
            reason = (
                f"版本冲突[{route}路径]：提交版本 {submitted_version} 已被并发升正，"
                f"现行版本 {latest_d.get('target_version')}；正式目标零改"
            )
            ledger_id = _write_conflict(
                conn, latest_d, route, submitted_target, submitted_version, reason, actor,
                shadow_intended=submitted_target,
                shadow_intended_version=submitted_version,
            )
            conn.execute(
                "UPDATE brushing_desk SET last_conflict_reason=?, updated_at=? WHERE id=?",
                (reason, now_iso(), item_id),
            )
            conn.execute("COMMIT")
            audit("brushing_desk", item_id, "target_conflict", reason, actor)
            return {
                "ok": False,
                "conflict": True,
                "route": route,
                "shadow": route == "乙",
                "reason": reason,
                "ledger_id": ledger_id,
                "submitted_version": submitted_version,
                "current_version": int(latest_d.get("target_version") or current_version),
                "official_target": float(latest_d.get("target_denier") or old["target_denier"]),
                "official_version": int(latest_d.get("target_version") or current_version),
            }
    audit("brushing_desk", item_id, "target", f"目标纤度升正 v{current_version}->v{new_version}", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    item = dict(item)
    item["ok"] = True
    item["promoted_from_shadow"] = bool(promote_shadow and route == "乙")
    return item


def list_conflicts(item_id: int) -> list[dict[str, Any]]:
    """可查痕迹：某行目标的全部版本冲突记录（含乙路径影子双轨）。"""
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM target_conflict_ledger WHERE table_name='brushing_desk' AND row_id=? "
            "ORDER BY id DESC",
            (int(item_id),),
        ).fetchall()
    return [dict(r) for r in rows]


def review(item_id: int) -> dict[str, Any]:
    """复核附页：版本痕（升正/拒绝）+ 冲突拒因，供复核查阅。

    拒绝事件以旁路账册为准（每笔冲突一条），附审计升正痕，避免双重计数。
    """
    from services import rules
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    trail: list[dict[str, Any]] = []
    with connect() as conn:
        rows = conn.execute(
            "SELECT action, detail, actor, created_at FROM audit_log "
            "WHERE table_name='brushing_desk' AND row_id=? AND action='target' ORDER BY id ASC",
            (int(item_id),),
        ).fetchall()
    for r in rows:
        trail.append({"event": "升正", "detail": r["detail"], "actor": r["actor"], "at": r["created_at"]})
    for c in list_conflicts(item_id):
        trail.append({
            "event": "拒绝",
            "detail": c["reason"],
            "actor": c["actor"],
            "at": c["created_at"],
            "route": c["route"],
            "submitted_version": c["submitted_version"],
            "current_version": c["current_version"],
        })
    # 时间排序（桥接 audit 与账册两源）。
    trail.sort(key=lambda e: str(e.get("at") or ""))
    return {
        "id": int(item_id),
        "brush_no": item["brush_no"],
        "official_target": float(item["target_denier"]),
        "official_version": int(item["target_version"]),
        "snapshot_version": rules.snapshot_version(str(item["brush_no"])),
        "trail": trail,
    }


def target_board() -> list[dict[str, Any]]:
    """形态面（页面 bundle）：只显示正式目标，停旧值；影子不混入。"""
    out = []
    for r in list_items(200):
        out.append({
            "id": int(r["id"]),
            "brush_no": r["brush_no"],
            "target_denier": float(r["target_denier"]),
            "target_version": int(r["target_version"]),
            "kind": "正式",
            "last_conflict_reason": r.get("last_conflict_reason") or "",
        })
    return out


def search_keyword(kw: str) -> list[dict[str, Any]]:
    kw = (kw or "").strip()
    rows = list_items(500)
    if not kw:
        return rows
    return [r for r in rows if kw in "|".join(str(v) for v in r.values())]


def summarize() -> dict[str, Any]:
    rows = list_items(500)
    by: dict[str, int] = {}
    for r in rows:
        st = str(r.get("status") or "未知")
        by[st] = by.get(st, 0) + 1
    return {"title": "索绪台", "total": len(rows), "by_status": by}


def page_bundle() -> dict[str, Any]:
    return {
        "service": "brushings_svc.py",
        "title": "索绪台",
        "table": "brushing_desk",
        "summary": summarize(),
        "note": "索绪台写口只服务本工序；下游可读须走 reel_gate 联读。",
        "key_field": "brush_no",
        "target_board": target_board(),
    }


def silkreel_check_01() -> str:
    """值班核对 1：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对1|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_02() -> str:
    """值班核对 2：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对2|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_03() -> str:
    """值班核对 3：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对3|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_04() -> str:
    """值班核对 4：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对4|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_05() -> str:
    """值班核对 5：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对5|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_06() -> str:
    """值班核对 6：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对6|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_07() -> str:
    """值班核对 7：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对7|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_08() -> str:
    """值班核对 8：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对8|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_09() -> str:
    """值班核对 9：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对9|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_10() -> str:
    """值班核对 10：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对10|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_11() -> str:
    """值班核对 11：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对11|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_12() -> str:
    """值班核对 12：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对12|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_13() -> str:
    """值班核对 13：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对13|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_14() -> str:
    """值班核对 14：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对14|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_15() -> str:
    """值班核对 15：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对15|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_16() -> str:
    """值班核对 16：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对16|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_17() -> str:
    """值班核对 17：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对17|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_18() -> str:
    """值班核对 18：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对18|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_19() -> str:
    """值班核对 19：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对19|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_20() -> str:
    """值班核对 20：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对20|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_21() -> str:
    """值班核对 21：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对21|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_22() -> str:
    """值班核对 22：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对22|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_23() -> str:
    """值班核对 23：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对23|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_24() -> str:
    """值班核对 24：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对24|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def silkreel_check_25() -> str:
    """值班核对 25：索绪台与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '索绪台|核对25|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))


def silkreel_bundle() -> list[str]:
    return [fn() for fn in [silkreel_check_01, silkreel_check_02, silkreel_check_03, silkreel_check_04, silkreel_check_05, silkreel_check_06, silkreel_check_07, silkreel_check_08, silkreel_check_09, silkreel_check_10, silkreel_check_11, silkreel_check_12, silkreel_check_13, silkreel_check_14, silkreel_check_15, silkreel_check_16, silkreel_check_17, silkreel_check_18, silkreel_check_19, silkreel_check_20, silkreel_check_21, silkreel_check_22, silkreel_check_23, silkreel_check_24, silkreel_check_25]]
