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

# ------------------------------------------------- so sanh cap / loai duong

    def thong_ke_nhom(self, cot: str) -> pd.DataFrame:
        """Thong ke theo cap duong hoac loai duong, ca trong so ban ghi lan trong so doan.

        Cot trong so ban ghi: toc_do_trung_vi, ty_le_un_tac_pt (moi lan do ngang nhau).
        Cot trong so doan: trung_vi_cua_trung_vi_doan, tb_ty_le_un_tac_doan_pt (moi doan ngang
        nhau). Nhom it mau van duoc mo ta; cot du_mau, duoc_xep_hang va ly_do cho biet nhom nao
        tham gia xep hang.

        Tham so:
            cot: ten cot nhom (cap duong hoac loai duong).

        Tra ve:
            Bang chua lam tron (dung cho xep hang), moi dong mot nhom.

        Ngoai le:
            ThieuCotError: khi cot khong co trong du lieu.
        """
        nguong = self._tham_so["nhom_du_mau"]
        cot_doan = self._tham_so["cot_doan_duong"]
        bang = self._tong_hop_tho([cot])
        theo_doan = self._df.groupby([cot, cot_doan], observed=True).agg(
            trung_vi=(self._tham_so["cot_toc_do"], "median"), ty_le=("la_un_tac", "mean"))
        bang["trung_vi_cua_trung_vi_doan"] = bang[cot].map(
            theo_doan.groupby(level=0)["trung_vi"].median())
        bang["tb_ty_le_un_tac_doan_pt"] = bang[cot].map(
            theo_doan.groupby(level=0)["ty_le"].mean() * 100)
        ly_do = []
        for _, dong in bang.iterrows():
            thieu = [f"{ten} {dong[ten]} < {nguong[khoa]}" for ten, khoa in (
                ("so_ban_ghi", "so_ban_ghi_toi_thieu"), ("so_doan", "so_doan_toi_thieu"),
                ("so_ngay", "so_ngay_toi_thieu")) if dong[ten] < nguong[khoa]]
            ly_do.append("; ".join(thieu))
        bang["du_mau"] = [not ld for ld in ly_do]
        khong_xep = set(nguong["nhom_khong_xep_hang"])
        bang["duoc_xep_hang"] = bang["du_mau"] & ~bang[cot].astype(str).isin(khong_xep)
        bang["ly_do"] = [ld if ld else ("nhom mo ta, khong xep hang" if str(k) in khong_xep
                                        else "") for ld, k in zip(ly_do, bang[cot])]
        return bang

    def xep_hang_nhom(self, cot: str, theo_doan: bool = False) -> dict[str, object]:
        """Tim nhom cham nhat (trung vi nho nhat) va un tac cao nhat (ty le lon nhat).

        Chi xet nhom duoc_xep_hang. Hoa: trung vi bang nhau thi lay ma nhom nho hon; ty le bang
        nhau thi lay nhom co trung vi nho hon, roi ma nhom nho hon. Moi ty le un tac bang 0 thi
        khong ket luan nhom un tac nhat (None).

        Tham so:
            cot: ten cot nhom.
            theo_doan: True thi dung trong so doan (trung vi cua trung vi doan, trung binh ty le
                doan); False thi dung trong so ban ghi.

        Tra ve:
            Tu dien: cham_nhat, trung_vi_cham_nhat_kmh, un_tac_cao_nhat, ty_le_un_tac_cao_nhat_pt,
            so_nhom_xep_hang, ly_do (chuoi rong neu xac dinh duoc).
        """
        bang = self.thong_ke_nhom(cot)
        ung_vien = bang[bang["duoc_xep_hang"]]
        cot_tv = "trung_vi_cua_trung_vi_doan" if theo_doan else "toc_do_trung_vi"
        cot_tl = "tb_ty_le_un_tac_doan_pt" if theo_doan else "ty_le_un_tac_pt"
        ket_qua: dict[str, object] = {"cham_nhat": None, "trung_vi_cham_nhat_kmh": None,
                                      "un_tac_cao_nhat": None, "ty_le_un_tac_cao_nhat_pt": None,
                                      "so_nhom_xep_hang": len(ung_vien), "ly_do": ""}
        if ung_vien.empty:
            ket_qua["ly_do"] = f"khong co nhom {cot} nao du mau de xep hang"
            return ket_qua
        cham = ung_vien.sort_values([cot_tv, cot], kind="stable").iloc[0]
        ket_qua["cham_nhat"] = _gia_tri_python(cham[cot])
        ket_qua["trung_vi_cham_nhat_kmh"] = _so(cham[cot_tv])
        if ung_vien[cot_tl].max() == 0:
            ket_qua["ly_do"] = f"moi nhom {cot} du mau deu co ty le un tac 0%"
            return ket_qua
        un_tac = ung_vien.sort_values([cot_tl, cot_tv, cot], ascending=[False, True, True],
                                      kind="stable").iloc[0]
        ket_qua["un_tac_cao_nhat"] = _gia_tri_python(un_tac[cot])
        ket_qua["ty_le_un_tac_cao_nhat_pt"] = _so(un_tac[cot_tl])
        return ket_qua
