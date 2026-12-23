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


class PhanTichTocDo:
    """Tinh toc do va ty le ban ghi un tac theo cap duong, loai duong va tung doan duong."""

    def __init__(self, df: pd.DataFrame, cau_hinh: CauHinh) -> None:
        """Tao doi tuong phan tich tu bang da lam sach.

        Tham so:
            df: bang da lam sach (khong bi sua).
            cau_hinh: cau hinh chua muc 'phan_tich' va 'diem_nghen'.

        Tra ve:
            None.

        Ngoai le:
            DuLieuRongError: khi df khong co dong nao.
            ThieuCotError: khi df thieu cot toc do, cap duong, loai duong, ten duong, doan duong
                hoac thoi gian.
        """
        self._cau_hinh = cau_hinh
        self._tham_so = cau_hinh["phan_tich"]
        self._diem_nghen = cau_hinh["diem_nghen"]
        self._cot_tg = cau_hinh["ban_ghi_trung"]["cot_thoi_gian"]
        if df.empty:
            raise DuLieuRongError("Bang dua vao phan tich khong co dong nao")
        kiem_tra_cot(df, [self._tham_so[k] for k in (
            "cot_toc_do", "cot_cap_duong", "cot_loai_duong", "cot_ten_duong", "cot_doan_duong")]
            + [self._cot_tg], "du lieu dau vao phan tich")
        thoi_gian = pd.to_datetime(df[self._cot_tg])
        toc_do = df[self._tham_so["cot_toc_do"]].astype(float)
        self._df = df.assign(gio=thoi_gian.dt.hour.to_numpy(),
                             ngay=thoi_gian.dt.strftime("%Y-%m-%d").to_numpy(),
                             la_un_tac=(toc_do < self.nguong_un_tac).to_numpy())

    def __len__(self) -> int:
        """So dong du lieu dang phan tich.

        Tra ve:
            So nguyen.
        """
        return len(self._df)

    def __repr__(self) -> str:
        """Chuoi mo ta doi tuong phan tich, dung trong nhat ky.

        Tra ve:
            So dong va nguong un tac.
        """
        return f"PhanTichTocDo(so_dong={len(self)}, nguong_un_tac={self.nguong_un_tac})"

    @property
    def nguong_un_tac(self) -> float:
        """Nguong toc do (km/h): velocity NHO HON nguong nay thi ban ghi la un tac."""
        return float(self._tham_so["nguong_un_tac"])

    @property
    def du_lieu(self) -> pd.DataFrame:
        """Bang da them cot dan xuat gio, ngay, la_un_tac."""
        return self._df

    # ------------------------------------------------------------- tong hop chung

def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu toc do theo cac cot duoc chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom (co the la cot dan xuat 'gio', 'ngay').

        Tra ve:
            Bang moi, moi dong mot nhom: so_ban_ghi, so_doan, so_ngay, toc_do_tb,
            toc_do_trung_vi, toc_do_q1, toc_do_q3, do_lech_chuan, so_ban_ghi_un_tac,
            ty_le_un_tac_pt (% ban ghi). So lieu lam tron 2 chu so.

        Ngoai le:
            ThieuCotError: khi mot ten cot trong `theo` khong co trong du lieu.
        """
        return self._tong_hop_tho(list(theo)).round(2)

    def _tong_hop_tho(self, theo: list[str]) -> pd.DataFrame:
        """Nhu tong_hop nhung KHONG lam tron, dung cho xep hang va tinh ty le."""
        kiem_tra_cot(self._df, theo, "du lieu phan tich")
        cot_v = self._tham_so["cot_toc_do"]
        nhom = self._df.groupby(theo, observed=True, sort=True)
        ket_qua = nhom[cot_v].agg(
            so_ban_ghi="size", toc_do_tb="mean", toc_do_trung_vi="median",
            toc_do_q1=lambda s: float(np.percentile(s, 25)),
            toc_do_q3=lambda s: float(np.percentile(s, 75)), do_lech_chuan="std")
        ket_qua.insert(1, "so_doan", nhom[self._tham_so["cot_doan_duong"]].nunique())
        ket_qua.insert(2, "so_ngay", nhom["ngay"].nunique())
        ket_qua["so_ban_ghi_un_tac"] = nhom["la_un_tac"].sum().astype(int)
        ket_qua["ty_le_un_tac_pt"] = ket_qua["so_ban_ghi_un_tac"] / ket_qua["so_ban_ghi"] * 100
        return ket_qua.reset_index()
