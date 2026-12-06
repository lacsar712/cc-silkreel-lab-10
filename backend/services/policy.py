# -*- coding: utf-8 -*-
from __future__ import annotations

ALLOWED = {
    'cocoon_intake': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'cook_batch': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'brushing_desk': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待索', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'denier_test': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'drop_end': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'splice_desk': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'small_reel': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
    'qc_tag': ['失败', '已完成', '已封', '已签发', '待上架', '待入', '待压', '待开', '待成', '待捻', '待校', '待测', '待记', '待走', '未判', '未检', '未测', '未清', '未满', '未稳', '未记', '未评', '未齐', '正式', '草稿', '试凝', '试拆', '试焙', '试煮', '试配', '进行中', '降温中'],
}


def validate_status(table: str, status: str) -> None:
    allowed = ALLOWED.get(table)
    if allowed is None:
        return
    if status not in allowed:
        raise ValueError(f"状态不允许: {status}")


def transition_note(table: str, old: str, new: str) -> str:
    return f"{table} {old} -> {new}"


def policy_bundle() -> dict:
    return {
        "product": 'cc-silkreel-lab',
        "title": '缫丝茧检台',
        "chain": '鲜茧点收 → 煮茧锅次 → 索绪台 → 纤度检定 → 切断落绪 → 捻接台 → 小籰成绞 → 公检标签',
        "forbid": '轧染/色牢度/渥堆/F0/扣留匣/切向',
        "tables": list(ALLOWED.keys()),
        "target_lock": "索绪台目标纤度改值须携带版本号；旧版冲突零改并落旁路账册",
    }


TARGET_TABLE = 'brushing_desk'


def _as_version(value) -> int:
    if value is None or value == "":
        raise ValueError("目标纤度写入必须携带版本号（version），禁止无版本直写")
    if isinstance(value, bool):
        raise ValueError("目标纤度版本号不合法")
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ValueError("目标纤度版本号不合法")
    if v < 1:
        raise ValueError("目标纤度版本号不合法")
    return v


def validate_target_write(payload: dict | None, current_version) -> int:
    """策略层独立门闩：无版本/非法版本一律拒；返回已规范化的提交版本。"""
    payload = payload or {}
    if payload.get("target_denier") in (None, ""):
        raise ValueError("目标纤度不能为空")
    submitted = _as_version(payload.get("version"))
    try:
        current = int(current_version)
    except (TypeError, ValueError):
        raise ValueError("现行版本号不可用")
    if submitted != current:
        raise ValueError(
            f"版本冲突：提交版本 {submitted}，现行版本 {current}，正式目标拒绝改写"
        )
    return submitted


def target_version_matches(submitted, current) -> bool:
    try:
        return _as_version(submitted) == int(current)
    except (ValueError, TypeError):
        return False


def official_target_version(brush_no: str) -> int:
    """对账口径：按 brush_no 读正式目标版本（只读，不含影子）。"""
    from db import connect
    with connect() as conn:
        row = conn.execute(
            "SELECT target_version FROM brushing_desk WHERE brush_no=? "
            "ORDER BY id DESC LIMIT 1",
            (str(brush_no),),
        ).fetchone()
    return int(row["target_version"]) if row else 0


def official_target_denier(brush_no: str) -> float:
    from db import connect
    with connect() as conn:
        row = conn.execute(
            "SELECT target_denier FROM brushing_desk WHERE brush_no=? "
            "ORDER BY id DESC LIMIT 1",
            (str(brush_no),),
        ).fetchone()
    return float(row["target_denier"]) if row else 0.0
