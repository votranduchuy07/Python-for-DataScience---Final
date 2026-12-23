"""Lop va ham phan tich: toc do, ty le ban ghi un tac theo cap duong, loai duong va diem nghen.

Chi dung thong ke mo ta. Moi ty le la ty le BAN GHI (lan do), khong phai ty le phuong tien hay
thoi gian un tac.
"""

from __future__ import annotations

import logging
import math
import unicodedata
from typing import ClassVar

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lam_sach import ChuanHoaDanhMuc, ChuyenKieuDuLieu, LoaiBanGhiTrung, LoaiChuoiGiaTriLap
from .lop_co_so import DuLieuRongError, kiem_tra_cot

nhat_ky = logging.getLogger(__name__)


def _so(gia_tri: object, chu_so: int = 2) -> float | None:
    """Doi mot gia tri so thanh float da lam tron; NaN, vo cung hoac None thanh None."""
    if gia_tri is None:
        return None
    so = float(gia_tri)
    return round(so, chu_so) if math.isfinite(so) else None


def _gia_tri_python(gia_tri: object) -> object:
    """Doi kieu numpy (int64, float64) sang kieu Python de ghi JSON; NaN thanh None."""
    if gia_tri is None:
        return None
    if isinstance(gia_tri, (np.integer, int)) and not isinstance(gia_tri, bool):
        return int(gia_tri)
    if isinstance(gia_tri, (np.floating, float)):
        return _so(gia_tri)
    return gia_tri

