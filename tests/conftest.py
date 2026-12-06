# -*- coding: utf-8 -*-
"""让 tests/ 下的夹具无需外部 PYTHONPATH 即可导入 backend 模块。"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
