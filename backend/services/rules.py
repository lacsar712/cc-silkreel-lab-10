# -*- coding: utf-8 -*-
"""缫丝茧检台 · 行业规则册（功能题切口预留）。"""
from __future__ import annotations
from typing import Any

CHAIN = '鲜茧点收 → 煮茧锅次 → 索绪台 → 纤度检定 → 切断落绪 → 捻接台 → 小籰成绞 → 公检标签'
FORBID = '轧染/色牢度/渥堆/F0/扣留匣/切向'
PRODUCT = 'cc-silkreel-lab'

def rule_cocoons_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """鲜茧点收入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '草稿')
    return {
        "step": 1,
        "slug": 'cocoons',
        "title": '鲜茧点收',
        "table": 'cocoon_intake',
        "status": status,
        "default_status": '草稿',
        "hint": f"鲜茧点收当前态={status}；主链={CHAIN}",
    }

def rule_cocoons_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """鲜茧点收阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_cocoons_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("鲜茧点收仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("鲜茧点收失败档禁止签发类写口")
    return out

def rule_cooks_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """煮茧锅次入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '试煮')
    return {
        "step": 2,
        "slug": 'cooks',
        "title": '煮茧锅次',
        "table": 'cook_batch',
        "status": status,
        "default_status": '试煮',
        "hint": f"煮茧锅次当前态={status}；主链={CHAIN}",
    }

def rule_cooks_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """煮茧锅次阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_cooks_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("煮茧锅次仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("煮茧锅次失败档禁止签发类写口")
    return out

def rule_brushings_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """索绪台入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '待索')
    return {
        "step": 3,
        "slug": 'brushings',
        "title": '索绪台',
        "table": 'brushing_desk',
        "status": status,
        "default_status": '待索',
        "hint": f"索绪台当前态={status}；主链={CHAIN}",
    }

def rule_brushings_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """索绪台阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_brushings_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("索绪台仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("索绪台失败档禁止签发类写口")
    return out

def rule_deniers_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """纤度检定入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '未检')
    return {
        "step": 4,
        "slug": 'deniers',
        "title": '纤度检定',
        "table": 'denier_test',
        "status": status,
        "default_status": '未检',
        "hint": f"纤度检定当前态={status}；主链={CHAIN}",
    }

def rule_deniers_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """纤度检定阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_deniers_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("纤度检定仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("纤度检定失败档禁止签发类写口")
    return out

def rule_drops_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """切断落绪入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '未清')
    return {
        "step": 5,
        "slug": 'drops',
        "title": '切断落绪',
        "table": 'drop_end',
        "status": status,
        "default_status": '未清',
        "hint": f"切断落绪当前态={status}；主链={CHAIN}",
    }

def rule_drops_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """切断落绪阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_drops_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("切断落绪仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("切断落绪失败档禁止签发类写口")
    return out

def rule_splices_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """捻接台入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '待捻')
    return {
        "step": 6,
        "slug": 'splices',
        "title": '捻接台',
        "table": 'splice_desk',
        "status": status,
        "default_status": '待捻',
        "hint": f"捻接台当前态={status}；主链={CHAIN}",
    }

def rule_splices_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """捻接台阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_splices_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("捻接台仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("捻接台失败档禁止签发类写口")
    return out

def rule_reels_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """小籰成绞入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '待成')
    return {
        "step": 7,
        "slug": 'reels',
        "title": '小籰成绞',
        "table": 'small_reel',
        "status": status,
        "default_status": '待成',
        "hint": f"小籰成绞当前态={status}；主链={CHAIN}",
    }

def rule_reels_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """小籰成绞阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_reels_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("小籰成绞仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("小籰成绞失败档禁止签发类写口")
    return out

def rule_tags_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """公检标签入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '草稿')
    return {
        "step": 8,
        "slug": 'tags',
        "title": '公检标签',
        "table": 'qc_tag',
        "status": status,
        "default_status": '草稿',
        "hint": f"公检标签当前态={status}；主链={CHAIN}",
    }

def rule_tags_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """公检标签阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_tags_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("公检标签仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("公检标签失败档禁止签发类写口")
    return out

def all_rule_entries() -> list[dict[str, Any]]:
    return [
        rule_cocoons_entry(),
        rule_cooks_entry(),
        rule_brushings_entry(),
        rule_deniers_entry(),
        rule_drops_entry(),
        rule_splices_entry(),
        rule_reels_entry(),
        rule_tags_entry(),
    ]

def rules_bundle() -> dict[str, Any]:
    return {
        "product": PRODUCT,
        "chain": CHAIN,
        "forbid": FORBID,
        "entries": all_rule_entries(),
        "target_snapshot": "目标纤度快照按 brush_no 记账，须与 brushing_desk 正式目标版本一致",
    }


# ---- 目标纤度版本规则（快照版本账） ----

TARGET_SNAPSHOT_TABLE = "target_snapshot"


def snapshot_version(brush_no: str) -> int:
    """快照账口径：按 brush_no 读快照版本。无快照时回落到正式目标版本。"""
    from db import connect
    with connect() as conn:
        row = conn.execute(
            "SELECT target_version FROM target_snapshot WHERE brush_no=?",
            (str(brush_no),),
        ).fetchone()
    if row:
        return int(row["target_version"])
    from services.policy import official_target_version
    return official_target_version(brush_no)


def snapshot_target(brush_no: str) -> dict[str, Any] | None:
    from db import connect
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM target_snapshot WHERE brush_no=?",
            (str(brush_no),),
        ).fetchone()
    return dict(row) if row else None


def record_snapshot(brush_no: str, row_id: int, target_denier: float, target_version: int, updated_at: str) -> None:
    """升正时同步快照账（跨表双写，与 brushing_desk 同事务语义）。"""
    from db import connect
    with connect() as conn:
        conn.execute(
            "INSERT INTO target_snapshot(brush_no, row_id, target_denier, target_version, updated_at) "
            "VALUES (?,?,?,?,?) "
            "ON CONFLICT(brush_no) DO UPDATE SET row_id=excluded.row_id, "
            "target_denier=excluded.target_denier, target_version=excluded.target_version, "
            "updated_at=excluded.updated_at",
            (str(brush_no), int(row_id), float(target_denier), int(target_version), updated_at),
        )
        conn.commit()


def govern_target_write(item_id: int, submitted_version, current_version) -> dict[str, Any]:
    """规则层独立门闩：旧版/无版一律不允许，返回是否放行与拒因。"""
    from services.policy import target_version_matches
    if submitted_version is None or submitted_version == "":
        return {"allowed": False, "reason": "目标纤度写入必须携带版本号（version），禁止无版本直写"}
    if not target_version_matches(submitted_version, current_version):
        return {
            "allowed": False,
            "reason": f"版本冲突：提交版本 {submitted_version}，现行版本 {current_version}，正式目标拒绝改写",
        }
    return {"allowed": True, "reason": ""}


def reconcile_targets() -> dict[str, Any]:
    """版本与快照账实对账：brushing_desk 正式目标 vs target_snapshot，跨表双写一致性。"""
    from db import connect
    with connect() as conn:
        official = conn.execute(
            "SELECT brush_no, id, target_denier, target_version FROM brushing_desk "
            "WHERE brush_no IN (SELECT brush_no FROM brushing_desk GROUP BY brush_no) "
            "ORDER BY id ASC"
        ).fetchall()
        snaps = {r["brush_no"]: dict(r) for r in conn.execute("SELECT * FROM target_snapshot").fetchall()}
    # 每个 brush_no 取最新正式目标
    latest: dict[str, dict[str, Any]] = {}
    for r in official:
        latest[str(r["brush_no"])] = dict(r)
    mismatches = []
    for brush_no, off in latest.items():
        snap = snaps.get(brush_no)
        if snap is None:
            continue
        if int(snap["target_version"]) != int(off["target_version"]) or abs(float(snap["target_denier"]) - float(off["target_denier"])) > 1e-9:
            mismatches.append({
                "brush_no": brush_no,
                "official_version": int(off["target_version"]),
                "snapshot_version": int(snap["target_version"]),
                "official_target": float(off["target_denier"]),
                "snapshot_target": float(snap["target_denier"]),
            })
    return {"ok": not mismatches, "checked": len(latest), "mismatches": mismatches}

