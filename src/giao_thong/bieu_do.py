"""Lop va ham ve bieu do: bieu do ket qua phan tich va bieu do khuyet tat du lieu."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from typing import ClassVar
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator

from .cau_hinh import CauHinh
from .lam_sach import DoLuongLoi
from .phan_tich import PhanTichTocDo

nhat_ky = logging.getLogger(__name__)


def so_vn(so: int) -> str:
    """Dinh dang so nguyen theo kieu Viet Nam (dau cham ngan cach hang nghin), vd 82.158.

    Tham so:
        so: so nguyen.

    Tra ve:
        Chuoi da dinh dang.
    """
    return f"{so:,}".replace(",", ".")


class BieuDo(ABC):
    """Mot bieu do luu ra mot tep PNG; lop con chi can cai dat cach ve len hinh."""

    kich_thuoc: tuple[float, float] = (9.0, 5.0)
    luoi: str = "both"
    KIEU_CHU: ClassVar[dict[str, object]] = {
        "font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 12.5,
        "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
        "legend.fontsize": 10, "figure.titlesize": 15, "text.color": "#000000",
        "axes.labelcolor": "#000000", "xtick.color": "#000000", "ytick.color": "#000000",
    }

    def __init__(self, ten_tep: str, cau_hinh: CauHinh) -> None:
        """Tao bieu do.

        Tham so:
            ten_tep: ten tep PNG, khong kem thu muc.
            cau_hinh: cau hinh chua muc 'bieu_do'.

        Tra ve:
            None.
        """
        self._ten_tep = ten_tep
        self._cau_hinh = cau_hinh
        self._kieu = cau_hinh["bieu_do"]

    @property
    def ten_tep(self) -> str:
        """Ten tep PNG cua bieu do."""
        return self._ten_tep

    @abstractmethod
    def ve(self, hinh: Figure) -> None:
        """Ve noi dung bieu do len hinh.

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
        """

    def _trang_tri(self, truc: Axes) -> None:
        """Bo vien tren/phai, chu den, luoi nhe (alpha 0,22) theo thuoc tinh luoi."""
        for canh in ("top", "right"):
            truc.spines[canh].set_visible(False)
        for canh in ("left", "bottom"):
            truc.spines[canh].set_color("#000000")
            truc.spines[canh].set_linewidth(0.8)
        truc.tick_params(colors="#000000")
        truc.title.set_color("#000000")
        truc.grid(axis=self.luoi, color="#808080", alpha=0.22, linewidth=0.8)
        truc.set_axisbelow(True)

    def _ghi_gia_tri(self, truc: Axes, cac_khoi: Iterable[Rectangle], nhan: list[str],
                     ngang: bool = False) -> None:
        """Ghi nhan gia tri o cuoi thanh ngang hoac tren dau cot dung.

        Tham so:
            truc: truc chua cac cot.
            cac_khoi: cac hinh chu nhat cua cot / thanh.
            nhan: chuoi ghi cho tung cot (da dinh dang so kieu Viet Nam).
            ngang: True neu la thanh ngang.

        Tra ve:
            None.
        """
        for khoi, chu in zip(cac_khoi, nhan):
            if ngang:
                truc.annotate(chu, (khoi.get_width(), khoi.get_y() + khoi.get_height() / 2),
                              xytext=(4, 0), textcoords="offset points", va="center",
                              fontsize=10)
            else:
                truc.annotate(chu, (khoi.get_x() + khoi.get_width() / 2, khoi.get_height()),
                              xytext=(0, 3), textcoords="offset points", ha="center",
                              fontsize=10)

    def _thong_bao(self, truc: Axes, noi_dung: str) -> None:
        """Ghi thong bao giua khung hinh khi khong co du lieu hop le de ve."""
        truc.text(0.5, 0.5, noi_dung, transform=truc.transAxes, ha="center", va="center",
                  fontsize=10, color=self._kieu["mau_chu"], wrap=True)

    def luu(self, thu_muc: Path) -> Path:
        """Ve va luu bieu do thanh tep PNG.

        Tham so:
            thu_muc: thu muc dich (phai ton tai).

        Tra ve:
            Duong dan tep PNG vua ghi.
        """
        duong_dan = Path(thu_muc) / self.ten_tep
        with mpl.rc_context(self.KIEU_CHU):
            hinh = Figure(figsize=self.kich_thuoc, layout="constrained")
            self.ve(hinh)
            for truc in hinh.axes:
                self._trang_tri(truc)
            hinh.savefig(duong_dan, dpi=self._kieu["dpi"], facecolor="white")
        return duong_dan

    def __repr__(self) -> str:
        """Chuoi mo ta bieu do, dung trong nhat ky.

        Tra ve:
            Ten lop va ten tep PNG.
        """
        return f"{type(self).__name__}('{self.ten_tep}')"