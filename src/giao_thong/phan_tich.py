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
# --------------------------------------------------------------- diem nghen

    def thong_ke_doan(self) -> pd.DataFrame:
        """Thong ke tung doan duong va xep hang diem nghen.

        Ngay hoac khung gio khong co lan do KHONG duoc coi la khong un tac: moi ty le chi tinh
        tren nhung ngay / o (ngay x gio) co quan sat. Mot ngay duoc tinh la 'co un tac' neu co it
        nhat mot lan do < nguong, nen doan duoc do day dac hon de co ngay un tac hon.

        Tham so:
            (khong co)

        Tra ve:
            Bang moi dong mot doan (sap theo hang roi ma doan): ma doan, ten, cap, loai, so lan
            do, so ngay, so khung gio, so o ngay-gio, so lan/ngay/o co un tac va cac ty le (%),
            ty le ban ghi co toc do 'dang nghi' (0, 1 km/h), trung vi toc do, du_mau, ly_do,
            hang (1..n cho doan du mau co it nhat mot ngay un tac, None cho doan con lai).
        """
        t = self._tham_so
        cot_doan = t["cot_doan_duong"]
        df = self._df.sort_values([cot_doan, self._cot_tg], kind="stable")
        nhom = df.groupby(cot_doan, sort=True)
        bang = pd.DataFrame({
            "ten_duong": nhom[t["cot_ten_duong"]].first(),
            "cap_duong": nhom[t["cot_cap_duong"]].first(),
            "loai_duong": nhom[t["cot_loai_duong"]].first(),
            "so_lan_do": nhom.size(),
            "so_ngay": nhom["ngay"].nunique(),
            "so_khung_gio": nhom["gio"].nunique(),
            "so_o_ngay_gio": df.drop_duplicates([cot_doan, "ngay", "gio"]).groupby(
                cot_doan).size(),
            "so_lan_un_tac": nhom["la_un_tac"].sum().astype(int),
            "toc_do_trung_vi": nhom[t["cot_toc_do"]].median(),
        })
        un_tac = df[df["la_un_tac"]]
        bang["so_ngay_co_un_tac"] = un_tac.groupby(cot_doan)["ngay"].nunique().reindex(
            bang.index, fill_value=0)
        bang["so_o_co_un_tac"] = un_tac.drop_duplicates([cot_doan, "ngay", "gio"]).groupby(
            cot_doan).size().reindex(bang.index, fill_value=0)
        bang["ty_le_ban_ghi_un_tac_pt"] = bang["so_lan_un_tac"] / bang["so_lan_do"] * 100
        la_dang_nghi = df[t["cot_toc_do"]].isin(t["toc_do_dang_nghi"])
        bang["ty_le_toc_do_dang_nghi_pt"] = (
            la_dang_nghi.groupby(df[cot_doan]).mean().reindex(bang.index) * 100)
        bang["ty_le_ngay_un_tac_pt"] = bang["so_ngay_co_un_tac"] / bang["so_ngay"] * 100
        bang["ty_le_o_un_tac_pt"] = bang["so_o_co_un_tac"] / bang["so_o_ngay_gio"] * 100
        nguong = self._diem_nghen
        dieu_kien = (("so_lan_do", "so_lan_do_toi_thieu"), ("so_ngay", "so_ngay_toi_thieu"),
                     ("so_khung_gio", "so_khung_gio_toi_thieu"))
        cac_phan = [np.where(bang[ten] < nguong[khoa],
                             ten + " " + bang[ten].astype(str) + f" < {nguong[khoa]}", "")
                    for ten, khoa in dieu_kien]
        bang["ly_do"] = ["; ".join(p for p in bo if p) for bo in zip(*cac_phan)]
        bang["du_mau"] = bang["ly_do"] == ""
        bang = bang.rename_axis(cot_doan).reset_index()
        thu_tu = [c for c, _ in nguong["thu_tu_xep_hang"]] + [cot_doan]
        tang_dan = [h == "tang" for _, h in nguong["thu_tu_xep_hang"]] + [True]
        ung_vien = bang[bang["du_mau"] & (bang["so_ngay_co_un_tac"] > 0)]
        ung_vien = ung_vien.sort_values(thu_tu, ascending=tang_dan, kind="stable")
        bang["hang"] = pd.Series(range(1, len(ung_vien) + 1), index=ung_vien.index,
                                 dtype="Int64").reindex(bang.index)
        return bang.sort_values(["hang", cot_doan], kind="stable",
                                na_position="last").reset_index(drop=True)

    def diem_nghen(self) -> pd.DataFrame:
        """Danh sach toi da 'so_diem_nghen' doan du mau co dau hieu un tac lap lai nhieu nhat.

        Khong ha nguong de lap day: neu it doan du mau hon thi tra ve dung so thuc te.

        Tham so:
            (khong co)

        Tra ve:
            Cac dong dau tien cua thong_ke_doan() co hang <= so_diem_nghen (co the rong).
        """
        return self._loc_top(self.thong_ke_doan())

    def _loc_top(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Lay cac doan co hang tu 1 den so_diem_nghen trong bang thong_ke_doan."""
        hang = bang["hang"].astype("Float64").fillna(np.inf)
        return bang[(hang <= self._diem_nghen["so_diem_nghen"]).to_numpy()].reset_index(drop=True)

    # --------------------------------------------------------------- tra loi

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tra loi ba ve cua cau hoi bang so lieu; chi so khong xac dinh la None kem ly do.

        Tham so:
            (khong co)

        Tra ve:
            Tu dien phang (so hoac chuoi hoac None): so lieu chung; cap duong cham nhat va un tac
            cao nhat (trong so ban ghi va trong so doan); loai duong tuong tu; diem nghen (so doan
            du mau, so diem nghen, danh sach ma doan, doan hang 1); ghi_chu.
        """
        nhat_ky.info("Tra loi cau hoi tren %r", self)
        t = self._tham_so
        ghi_chu: list[str] = []
        ket_qua: dict[str, object] = {
            "so_ban_ghi": len(self._df),
            "so_doan": int(self._df[t["cot_doan_duong"]].nunique()),
            "toc_do_trung_vi_chung_kmh": _so(self._df[t["cot_toc_do"]].median()),
            "ty_le_un_tac_chung_pt": _so(self._df["la_un_tac"].mean() * 100),
        }
        for ten, cot in (("cap", t["cot_cap_duong"]), ("loai", t["cot_loai_duong"])):
            ban_ghi = self.xep_hang_nhom(cot)
            theo_doan = self.xep_hang_nhom(cot, theo_doan=True)
            ket_qua.update({
                f"{ten}_cham_nhat": ban_ghi["cham_nhat"],
                f"toc_do_trung_vi_{ten}_cham_nhat_kmh": ban_ghi["trung_vi_cham_nhat_kmh"],
                f"{ten}_un_tac_cao_nhat": ban_ghi["un_tac_cao_nhat"],
                f"ty_le_un_tac_{ten}_cao_nhat_pt": ban_ghi["ty_le_un_tac_cao_nhat_pt"],
                f"{ten}_cham_nhat_theo_doan": theo_doan["cham_nhat"],
                f"{ten}_un_tac_cao_nhat_theo_doan": theo_doan["un_tac_cao_nhat"],
                f"so_{ten}_du_mau_xep_hang": ban_ghi["so_nhom_xep_hang"],
            })
            ghi_chu += [ly_do for ly_do in (ban_ghi["ly_do"], theo_doan["ly_do"]) if ly_do]
        doan = self.thong_ke_doan()
        top = self._loc_top(doan)
        ket_qua.update({
            "so_doan_du_mau_diem_nghen": int(doan["du_mau"].sum()),
            "so_diem_nghen": len(top),
            "diem_nghen_ma_doan": ";".join(str(int(m)) for m in top[t["cot_doan_duong"]]),
            "diem_nghen_1_ma_doan": None, "diem_nghen_1_ten_duong": None,
            "diem_nghen_1_ty_le_ngay_un_tac_pt": None, "diem_nghen_1_so_ngay": None,
        })
        if top.empty:
            ghi_chu.append("khong co doan du mau nao co ngay un tac; khong xac dinh diem nghen")
        else:
            dau = top.iloc[0]
            ket_qua.update({
                "diem_nghen_1_ma_doan": int(dau[t["cot_doan_duong"]]),
                "diem_nghen_1_ten_duong": str(dau["ten_duong"]),
                "diem_nghen_1_ty_le_ngay_un_tac_pt": _so(dau["ty_le_ngay_un_tac_pt"]),
                "diem_nghen_1_so_ngay": int(dau["so_ngay"]),
            })
            if len(top) < self._diem_nghen["so_diem_nghen"]:
                ghi_chu.append(f"chi {len(top)} doan du mau co ngay un tac (it hon "
                               f"{self._diem_nghen['so_diem_nghen']})")
        ket_qua["ghi_chu"] = "; ".join(ghi_chu) if ghi_chu else "khong co"
        return ket_qua


    # ---------------------------------------------------- mo ta do phu mau

    def bang_mat_can_doi(self) -> pd.DataFrame:
        """Mo ta muc mat can doi mau theo gio va theo ngay.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: nhom (gio / ngay), gia_tri, so_ban_ghi, ty_trong_pt, so_doan_duong, so_ngay,
            trung_vi_ban_ghi_moi_doan, trung_vi_khoang_cach_giay, ty_le_un_tac_pt (% ban ghi).
        """
        cot_doan = self._tham_so["cot_doan_duong"]
        bang = self._df.sort_values([cot_doan, self._cot_tg], kind="stable")
        thoi_gian = pd.to_datetime(bang[self._cot_tg])
        khoang_cach = thoi_gian.diff().dt.total_seconds().where(
            bang[cot_doan].eq(bang[cot_doan].shift()))
        bang = bang.assign(_khoang_cach=khoang_cach)
        ket_qua = []
        for ten in ("gio", "ngay"):
            nhom = bang.groupby(ten)
            mot = pd.DataFrame({
                "so_ban_ghi": nhom.size(),
                "so_doan_duong": nhom[cot_doan].nunique(),
                "so_ngay": nhom["ngay"].nunique(),
                "trung_vi_ban_ghi_moi_doan": bang.groupby([ten, cot_doan]).size()
                .groupby(level=0).median(),
                "trung_vi_khoang_cach_giay": nhom["_khoang_cach"].median(),
                "ty_le_un_tac_pt": nhom["la_un_tac"].mean() * 100,
            })
            if ten == "gio":
                mot = mot.reindex(range(24))
                mot[["so_ban_ghi", "so_doan_duong", "so_ngay"]] = mot[
                    ["so_ban_ghi", "so_doan_duong", "so_ngay"]].fillna(0)
            mot["ty_trong_pt"] = mot["so_ban_ghi"] / len(self._df) * 100
            ket_qua.append(mot.rename_axis("gia_tri").reset_index().assign(nhom=ten))
        bang = pd.concat(ket_qua, ignore_index=True)
        bang[["so_ban_ghi", "so_doan_duong", "so_ngay"]] = bang[
            ["so_ban_ghi", "so_doan_duong", "so_ngay"]].astype(int)
        return bang[["nhom", "gia_tri", "so_ban_ghi", "ty_trong_pt", "so_doan_duong", "so_ngay",
                     "trung_vi_ban_ghi_moi_doan", "trung_vi_khoang_cach_giay",
                     "ty_le_un_tac_pt"]].round(2)

    def phan_bo_do_phu_doan(self) -> pd.DataFrame:
        """Phan bo do phu cua cac doan (co so chon nguong du mau diem nghen).

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: chi_so, p25, p50, p75, p90, p99, lon_nhat cho so lan do, so ngay, so khung
            gio, so o ngay-gio; kem cac dong so doan dat tung nguong.
        """
        doan = self.thong_ke_doan()
        dong = []
        for cot in ("so_lan_do", "so_ngay", "so_khung_gio", "so_o_ngay_gio"):
            q = doan[cot].quantile([0.25, 0.5, 0.75, 0.9, 0.99])
            dong.append({"chi_so": cot, "p25": q[0.25], "p50": q[0.5], "p75": q[0.75],
                         "p90": q[0.9], "p99": q[0.99], "lon_nhat": doan[cot].max()})
        n = self._diem_nghen
        for ten, dat in (
                ("so_doan_dat_so_lan_do", doan["so_lan_do"] >= n["so_lan_do_toi_thieu"]),
                ("so_doan_dat_so_ngay", doan["so_ngay"] >= n["so_ngay_toi_thieu"]),
                ("so_doan_dat_so_khung_gio", doan["so_khung_gio"] >= n["so_khung_gio_toi_thieu"]),
                ("so_doan_du_mau", doan["du_mau"]),
                ("so_doan_du_mau_co_ngay_un_tac", doan["hang"].notna())):
            dong.append({"chi_so": ten, "lon_nhat": int(dat.sum())})
        return pd.DataFrame(dong).round(2)

    def kiem_tra_ngay_chi_phoi(self) -> pd.DataFrame:
        """Kiem tra mo ta: ket luan co doi khi tach ngay co nhieu ban ghi nhat khong.

        Ngay chi phoi xac dinh tu du lieu; khong xoa dong nao khoi du lieu chinh.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: tap, ngay, so_ban_ghi, ty_trong_ban_ghi_pt, cap/loai cham nhat va un tac cao
            nhat, so_doan_du_mau_diem_nghen, so_diem_nghen, giao_diem_nghen_voi_toan_bo.
        """
        ngay_chi_phoi = self._df["ngay"].value_counts().sort_index().idxmax()
        la_ngay = (self._df["ngay"] == ngay_chi_phoi).to_numpy()
        top_toan_bo = set(self.diem_nghen()[self._tham_so["cot_doan_duong"]])
        dong = []
        for tap, chon in (("toan_bo", np.ones(len(self._df), dtype=bool)),
                          ("bo_ngay_chi_phoi", ~la_ngay), ("chi_ngay_chi_phoi", la_ngay)):
            con = self._df[chon]
            mot: dict[str, object] = {"tap": tap, "ngay": ngay_chi_phoi, "so_ban_ghi": len(con),
                                      "ty_trong_ban_ghi_pt": _so(len(con) / len(self._df) * 100)}
            if con.empty:
                dong.append(mot)
                continue
            phan_tich = PhanTichTocDo(con, self._cau_hinh)
            tra_loi = phan_tich.tra_loi_cau_hoi()
            top = set(phan_tich.diem_nghen()[self._tham_so["cot_doan_duong"]])
            mot.update({k: tra_loi[k] for k in (
                "cap_cham_nhat", "cap_un_tac_cao_nhat", "loai_cham_nhat", "loai_un_tac_cao_nhat",
                "so_doan_du_mau_diem_nghen", "so_diem_nghen")})
            mot["giao_diem_nghen_voi_toan_bo"] = len(top & top_toan_bo)
            dong.append(mot)
        return pd.DataFrame(dong, dtype=object)
    def khoa_ten_tuyen(self, ten: object) -> object:
        """Khoa gop ten tam thoi cho bang tuyen duong (khong sua du lieu, khong thuoc lam sach).

        Thu tu: Unicode NFC, thay tung cap ky tu, bo tien to dau tien khop o dau ten, gop khoang
        trang thua; quy tac doc tu phan_tich.tuyen_duong.gop_ten.

        Tham so:
            ten: mot o ten duong.

        Tra ve:
            Chuoi khoa, hoac None neu o thieu hay rong. Ten chi gom tien to duoc giu nguyen.
        """
        if not isinstance(ten, str):
            return None
        quy_tac = self._tham_so["tuyen_duong"]["gop_ten"]
        chuoi = " ".join(unicodedata.normalize("NFC", ten).split())
        for cu, moi in quy_tac["thay_ky_tu"]:
            chuoi = chuoi.replace(unicodedata.normalize("NFC", cu),
                                  unicodedata.normalize("NFC", moi))
        for tien_to in quy_tac["bo_tien_to"]:
            tien_to = unicodedata.normalize("NFC", tien_to)
            if chuoi.startswith(tien_to) and len(chuoi) > len(tien_to):
                chuoi = chuoi[len(tien_to):]
                break
        return " ".join(chuoi.split()) or None

    def thong_ke_tuyen_duong(self) -> pd.DataFrame:
        """Tong hop theo ten duong (gop doan cung khoa ten tam thoi) va lay Top tuyen.

        Khoa gop la khoa_ten_tuyen(street_name), tinh rieng trong phuong thuc nay; cot ten trong
        du lieu va thong_ke_lam_sach khong bi thay doi.

        Chi giu ten co so_lan_do >= phan_tich.tuyen_duong.so_ban_ghi_toi_thieu va so_doan >=
        phan_tich.tuyen_duong.so_doan_toi_thieu; xep giam theo ty le ban ghi un tac (hoa thi
        theo ten tang dan) va lay toi da phan_tich.tuyen_duong.so_tuyen dong. Ty le tinh tren ban
        ghi nen doan duoc do nhieu co trong so lon hon.

        Tham so:
            (khong co)

        Tra ve:
            Bang moi dong mot ten: ten_duong, so_lan_do, so_lan_un_tac, ty_le_ban_ghi_un_tac_pt
            (% ban ghi, lam tron 2 chu so), so_doan (so segment_id khac nhau), so_ngay (so ngay
            khac nhau co du lieu). Bang rong (du cot) neu khong ten nao dat nguong.
        """
        nguong = self._tham_so["tuyen_duong"]
        khoa = self._df[self._tham_so["cot_ten_duong"]].map(self.khoa_ten_tuyen)
        nhom = self._df.groupby(khoa.rename("ten_duong"), sort=True)
        bang = pd.DataFrame({
            "so_lan_do": nhom.size(),
            "so_lan_un_tac": nhom["la_un_tac"].sum().astype(int),
            "so_doan": nhom[self._tham_so["cot_doan_duong"]].nunique(),
            "so_ngay": nhom["ngay"].nunique(),
        })
        bang["ty_le_ban_ghi_un_tac_pt"] = bang["so_lan_un_tac"] / bang["so_lan_do"] * 100
        bang = bang[(bang["so_lan_do"] >= nguong["so_ban_ghi_toi_thieu"])
                    & (bang["so_doan"] >= nguong["so_doan_toi_thieu"])]
        bang = bang.rename_axis("ten_duong").reset_index()
        bang = bang.sort_values(["ty_le_ban_ghi_un_tac_pt", "ten_duong"],
                                ascending=[False, True], kind="stable")
        cot = ["ten_duong", "so_lan_do", "so_lan_un_tac", "ty_le_ban_ghi_un_tac_pt", "so_doan",
               "so_ngay"]
        return bang[cot].head(nguong["so_tuyen"]).round(2).reset_index(drop=True)



class BangTruocSauLamSach:
    """Lap bang so sanh khuyet tat truoc va sau lam sach (bang b4).

    Chi DOC ket qua da tinh (bang B3, thong_ke_lam_sach, so lieu bo sung, bang sach). So con lai
    tren du lieu sach (danh muc, sai kieu, ngoai mien, ban ghi trung, chuoi lap) duoc kiem bang
    cach goi lai cac buoc phat hien co san tren BAN SAO cua bang sach; khong ghi de, khong tinh lai
    buoc lam sach nao.
    """

    COT: ClassVar[list[str]] = ["loai_khuyet_tat", "don_vi", "truoc_xu_ly", "da_xu_ly",
                                "sau_xu_ly", "la_khoa_de_bai", "ghi_chu"]

    def __init__(self, bang_loi: pd.DataFrame, thong_ke: dict[str, int],
                 chi_tiet: dict[str, int], sau: pd.DataFrame, so_dong_tho: int,
                 cau_hinh: CauHinh) -> None:
        """Tao bo lap bang tu ket qua da co.

        Tham so:
            bang_loi: bang B3 (DoLuongLoi.bang_loi_theo_cot).
            thong_ke: ket qua thong_ke_lam_sach (bon khoa).
            chi_tiet: so lieu bo sung (DoLuongLoi.chi_tiet).
            sau: bang da lam sach (khong bi sua).
            so_dong_tho: so dong bang hop nhat truoc lam sach.
            cau_hinh: cau hinh du an.

        Tra ve:
            None.

        Ngoai le:
            DuLieuRongError: khi bang B3 hoac bang sach khong co dong nao.
        """
        if bang_loi.empty or sau.empty:
            raise DuLieuRongError("Bang B3 hoac bang sach rong: khong lap duoc bang truoc/sau")
        self._bang_loi = bang_loi
        self._thong_ke = thong_ke
        self._chi_tiet = chi_tiet
        self._sau = sau
        self._so_dong_tho = int(so_dong_tho)
        self._cau_hinh = cau_hinh

    def _con_lai(self) -> dict[str, int]:
        """Goi lai cac buoc phat hien co san tren ban sao bang sach, dem khuyet tat con lai.

        Tra ve:
            Tu dien: kieu_sai, ngoai_mien, danh_muc, ban_ghi_trung, chuoi_lap.
        """
        chuyen_kieu = ChuyenKieuDuLieu(self._cau_hinh)
        _, kieu_sai = chuyen_kieu.ap_dung(self._sau.copy())
        _, danh_muc = ChuanHoaDanhMuc(self._cau_hinh).ap_dung(self._sau.copy())
        _, trung = LoaiBanGhiTrung(self._cau_hinh).ap_dung(self._sau.copy())
        _, chuoi_lap = LoaiChuoiGiaTriLap(self._cau_hinh).ap_dung(self._sau.copy())
        return {"kieu_sai": int(kieu_sai), "ngoai_mien": int(chuyen_kieu.chi_tiet["ngoai_mien"]),
                "danh_muc": int(danh_muc), "ban_ghi_trung": int(trung),
                "chuoi_lap": int(chuoi_lap)}

    def _ghi_chu_ngoai_mien(self) -> str:
        """Mo ta o ngoai mien theo tung cot (mien lay tu cau hinh, so o lay tu B3)."""
        mien = self._cau_hinh["mien_gia_tri"]
        don_vi = self._cau_hinh["kieu_cot"].get("don_vi_chap_nhan", {})
        phan = []
        for _, dong in self._bang_loi[self._bang_loi["so_o_ngoai_mien"] > 0].iterrows():
            cot = dong["cot"]
            thap, cao = mien.get(cot, [None, None])
            if thap is not None and cao is not None:
                mo_ta = f"{cot} ngoai [{thap:g}, {cao:g}]"
            elif cao is not None:
                mo_ta = f"{cot} > {cao:g}"
            else:
                mo_ta = f"{cot} < {thap:g}"
            if don_vi.get(cot):
                mo_ta += f" {don_vi[cot][0]}"
            phan.append(f"{mo_ta}: {int(dong['so_o_ngoai_mien'])}")
        return "; ".join(phan)

    def bang(self) -> pd.DataFrame:
        """Lap bang b4: moi dong mot loai khuyet tat, so truoc / da xu ly / sau xu ly.

        Tra ve:
            Bang cot COT, dung bay dong theo thu tu: gia tri thieu, ngoai mien, danh muc chua
            chuan hoa, chuoi lap nghi van, sai kieu, ban ghi trung, tong so dong. O trong (NA) khi
            khong ap dung.
        """
        b3, tk, ct = self._bang_loi, self._thong_ke, self._chi_tiet
        con_lai = self._con_lai()
        giu = b3[(b3["cach_xu_ly_thieu"] == "giu_nguyen") & (b3["so_o_thieu_con_lai"] > 0)]
        ghi_chu_thieu = ("sau xu ly con " + ", ".join(
            f"{int(n)} o {c} giu nguyen" for c, n in zip(giu["cot"], giu["so_o_thieu_con_lai"]))
            + "; " if not giu.empty else "") + "da_xu_ly gom o ngoai mien doi thanh thieu"
        toc_do_lap = self._cau_hinh["nghi_van_lap"]["toc_do"]
        ngoai_mien = int(b3["so_o_ngoai_mien"].sum())
        dong = [
            ("Giá trị thiếu", "ô", int(b3["so_o_thieu_tho"].sum()), tk["gia_tri_thieu"],
             int(b3["so_o_thieu_con_lai"].sum()), True, ghi_chu_thieu),
            ("Ngoài miền", "ô", ngoai_mien, ngoai_mien, con_lai["ngoai_mien"], False,
             self._ghi_chu_ngoai_mien()),
            ("Danh mục chưa chuẩn hoá", "ô", tk["danh_muc_chuan_hoa"], tk["danh_muc_chuan_hoa"],
             con_lai["danh_muc"], True, ""),
            (f"Chuỗi lặp {toc_do_lap:g} km/h nghi vấn", "dòng", ct["dong_loai_chuoi_lap"],
             ct["dong_loai_chuoi_lap"], con_lai["chuoi_lap"], False,
             f"{ct['so_chuoi_lap_bi_loai']} chuoi; giu {ct['toc_do_lap_con_giu']} dong "
             f"velocity = {toc_do_lap:g}"),
            ("Sai kiểu", "ô", tk["kieu_sai"], tk["kieu_sai"], con_lai["kieu_sai"], True, ""),
            ("Bản ghi trùng", "dòng", tk["ban_ghi_trung"], tk["ban_ghi_trung"],
             con_lai["ban_ghi_trung"], True, ""),
            ("Tổng số dòng", "dòng", self._so_dong_tho, None, len(self._sau), False, ""),
        ]
        ket_qua = pd.DataFrame(dong, columns=self.COT)
        for cot in ("truoc_xu_ly", "da_xu_ly", "sau_xu_ly"):
            ket_qua[cot] = pd.array(ket_qua[cot], dtype="Int64")
        return ket_qua

    
class PhanTichDoNhay:
    """So sanh ket qua giua kich ban chinh (da loai chuoi lap nghi van) va kich ban giu toan bo."""

    def __init__(self, chinh: pd.DataFrame, giu_toan_bo: pd.DataFrame, cau_hinh: CauHinh) -> None:
        """Tao hai doi tuong phan tich (cung nguong du mau).

        Tham so:
            chinh: du lieu sach da loai chuoi lap (khong bi sua).
            giu_toan_bo: du lieu sach chua loai chuoi lap (khong bi sua).
            cau_hinh: cau hinh du an.

        Tra ve:
            None.
        """
        self._cot_doan = cau_hinh["phan_tich"]["cot_doan_duong"]
        self._tham_so = cau_hinh["phan_tich"]
        self.chinh = PhanTichTocDo(chinh, cau_hinh)
        self.giu_toan_bo = PhanTichTocDo(giu_toan_bo, cau_hinh)

    def bang_so_sanh_nhom(self) -> pd.DataFrame:
        """So sanh tung cap duong va loai duong giua hai kich ban.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: theo (cot nhom), nhom, so_ban_ghi va trung vi (km/h), ty le un tac (%),
            du_mau cua tung kich ban, chenh_lech_trung_vi_kmh, chenh_lech_ty_le_diem_pt
            (chinh - giu_toan_bo; None neu mot ben khong co nhom).
        """
        dong = []
        for cot in (self._tham_so["cot_cap_duong"], self._tham_so["cot_loai_duong"]):
            a = self.chinh.thong_ke_nhom(cot).set_index(cot)
            b = self.giu_toan_bo.thong_ke_nhom(cot).set_index(cot)
            for nhom in sorted(set(a.index) | set(b.index), key=str):
                mot: dict[str, object] = {"theo": cot, "nhom": _gia_tri_python(nhom)}
                for ten, bang in (("chinh", a), ("giu_toan_bo", b)):
                    co = nhom in bang.index
                    mot[f"so_ban_ghi_{ten}"] = int(bang.loc[nhom, "so_ban_ghi"]) if co else 0
                    mot[f"trung_vi_{ten}_kmh"] = (_so(bang.loc[nhom, "toc_do_trung_vi"])
                                                  if co else None)
                    mot[f"ty_le_un_tac_{ten}_pt"] = (_so(bang.loc[nhom, "ty_le_un_tac_pt"])
                                                     if co else None)
                    mot[f"du_mau_{ten}"] = bool(bang.loc[nhom, "du_mau"]) if co else False
                co_ca_hai = nhom in a.index and nhom in b.index
                mot["chenh_lech_trung_vi_kmh"] = (_so(a.loc[nhom, "toc_do_trung_vi"]
                                                      - b.loc[nhom, "toc_do_trung_vi"])
                                                  if co_ca_hai else None)
                mot["chenh_lech_ty_le_diem_pt"] = (_so(a.loc[nhom, "ty_le_un_tac_pt"]
                                                       - b.loc[nhom, "ty_le_un_tac_pt"])
                                                   if co_ca_hai else None)
                dong.append(mot)
        return pd.DataFrame(dong, dtype=object)

    def bang_so_sanh_diem_nghen(self) -> pd.DataFrame:
        """So sanh cac doan nam trong danh sach diem nghen cua it nhat mot kich ban.

        Phan biet doan khong con du mau voi doan doi thu hang.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: ma doan, ten_duong, hang/du_mau/ty le ngay un tac (%)/ty le ban ghi un tac
            (%) cua tung kich ban, trong_top_chinh, trong_top_giu_toan_bo, tinh_trang.
        """
        a = self.chinh.thong_ke_doan().set_index(self._cot_doan)
        b = self.giu_toan_bo.thong_ke_doan().set_index(self._cot_doan)
        top_a = set(self.chinh.diem_nghen()[self._cot_doan])
        top_b = set(self.giu_toan_bo.diem_nghen()[self._cot_doan])
        dong = []
        for ma in sorted(top_a | top_b):
            mot: dict[str, object] = {self._cot_doan: int(ma),
                                      "ten_duong": (a if ma in a.index else b).loc[ma, "ten_duong"]}
            for ten, bang in (("chinh", a), ("giu_toan_bo", b)):
                co = ma in bang.index
                hang = bang.loc[ma, "hang"] if co else pd.NA
                mot[f"hang_{ten}"] = None if pd.isna(hang) else int(hang)
                mot[f"du_mau_{ten}"] = bool(bang.loc[ma, "du_mau"]) if co else False
                mot[f"ty_le_ngay_un_tac_{ten}_pt"] = (_so(bang.loc[ma, "ty_le_ngay_un_tac_pt"])
                                                      if co else None)
                mot[f"ty_le_ban_ghi_un_tac_{ten}_pt"] = (
                    _so(bang.loc[ma, "ty_le_ban_ghi_un_tac_pt"]) if co else None)
            mot["trong_top_chinh"] = ma in top_a
            mot["trong_top_giu_toan_bo"] = ma in top_b
            if mot["trong_top_chinh"] and mot["trong_top_giu_toan_bo"]:
                tinh_trang = ("giu_nguyen_hang" if mot["hang_chinh"] == mot["hang_giu_toan_bo"]
                              else "doi_hang")
            elif not mot["du_mau_chinh"]:
                tinh_trang = "khong_con_du_mau_o_kich_ban_chinh"
            elif not mot["du_mau_giu_toan_bo"]:
                tinh_trang = "khong_du_mau_o_kich_ban_giu_toan_bo"
            else:
                tinh_trang = "ra_ngoai_top" if not mot["trong_top_chinh"] else "vao_top"
            mot["tinh_trang"] = tinh_trang
            dong.append(mot)
        return pd.DataFrame(dong, dtype=object)

    def tom_tat(self) -> dict[str, object]:
        """Chi so tong hop do on dinh cua danh sach diem nghen giua hai kich ban.

        Tham so:
            (khong co)

        Tra ve:
            Tu dien: so doan du mau moi kich ban, so doan du mau chung, so diem nghen moi kich ban,
            so doan giao nhau, ty le giao (% tren danh sach ngan hon; None neu mot danh sach rong).
        """
        a = self.chinh.thong_ke_doan()
        b = self.giu_toan_bo.thong_ke_doan()
        du_a = set(a.loc[a["du_mau"], self._cot_doan])
        du_b = set(b.loc[b["du_mau"], self._cot_doan])
        top_a = set(self.chinh.diem_nghen()[self._cot_doan])
        top_b = set(self.giu_toan_bo.diem_nghen()[self._cot_doan])
        ngan_hon = min(len(top_a), len(top_b))
        return {
            "so_doan_du_mau_chinh": len(du_a), "so_doan_du_mau_giu_toan_bo": len(du_b),
            "so_doan_du_mau_chung": len(du_a & du_b),
            "so_diem_nghen_chinh": len(top_a), "so_diem_nghen_giu_toan_bo": len(top_b),
            "so_diem_nghen_giao_nhau": len(top_a & top_b),
            "ty_le_giao_diem_nghen_pt": (_so(len(top_a & top_b) / ngan_hon * 100)
                                         if ngan_hon else None),
        }


class DoNhayNguongChuoi:
    """Do nhay cua ket luan theo luoi nguong chuoi lap.

    Voi moi to hop trong 'nghi_van_lap.luoi_khao_sat', loc chuoi nghi van tren CUNG tap sach
    truoc loc (khong loc chong) roi tinh lai cac ket luan cua ba ve cau hoi. Tim chuoi chi chay
    mot lan cho moi khoang cach. Hai dong tham chieu: 'khong_loc' va 'bo_moi_v1' (cuc doan).
    """

    def __init__(self, truoc_loc: pd.DataFrame, cau_hinh: CauHinh) -> None:
        """Tao bo phan tich do nhay.

        Tham so:
            truoc_loc: bang sach chua loai chuoi lap (khong bi sua).
            cau_hinh: cau hinh du an.

        Tra ve:
            None.
        """
        self._df = truoc_loc
        self._cau_hinh = cau_hinh
        self._buoc = LoaiChuoiGiaTriLap(cau_hinh)

    def _dong(self, thong_tin: dict[str, object], con_lai: pd.DataFrame) -> dict[str, object]:
        """Tinh mot dong ket qua; bang rong thi chi so la None kem ghi chu."""
        khoa = ["toc_do_trung_vi_chung_kmh", "ty_le_un_tac_chung_pt", "cap_cham_nhat",
                "cap_un_tac_cao_nhat", "loai_cham_nhat", "loai_un_tac_cao_nhat",
                "so_doan_du_mau_diem_nghen", "so_diem_nghen", "diem_nghen_ma_doan"]
        dong = {**thong_tin, "so_dong_con_lai": len(con_lai),
                "ty_le_dong_loai_pt": _so((len(self._df) - len(con_lai)) / len(self._df) * 100)}
        if con_lai.empty:
            return {**dong, **{k: None for k in khoa}, "ghi_chu": "khong con du lieu sau khi loc"}
        tra_loi = PhanTichTocDo(con_lai, self._cau_hinh).tra_loi_cau_hoi()
        return {**dong, **{k: tra_loi[k] for k in khoa}, "ghi_chu": tra_loi["ghi_chu"]}

    def bang_ket_qua(self) -> pd.DataFrame:
        """Lap bang ket qua cho moi to hop nguong va hai dong tham chieu.

        Cot giao_diem_nghen_voi_quy_tac_chinh dem so doan chung voi danh sach diem nghen cua
        quy tac chinh.

        Tham so:
            (khong co)

        Tra ve:
            Bang, moi dong mot kich ban; la_quy_tac_chon danh dau quy tac chinh.
        """
        tham_so = self._cau_hinh["nghi_van_lap"]
        cot_v = self._cau_hinh["phan_tich"]["cot_toc_do"]
        rong = {"khoang_cach_giay": None, "thoi_luong_phut": None, "so_thoi_diem": None,
                "la_quy_tac_chon": False, "so_chuoi_loai": 0, "so_dong_loai": 0,
                "so_chuoi_toc_do_khac_dat": None}
        dong = [self._dong({"kich_ban": "khong_loc", **rong}, self._df)]
        for khoang_cach in tham_so["luoi_khao_sat"]["khoang_cach_giay"]:
            ma, chuoi, _ = self._buoc.tim_chuoi(self._df, khoang_cach)
            la_khac = chuoi["toc_do"] != tham_so["toc_do"]
            for thoi_luong in tham_so["luoi_khao_sat"]["thoi_luong_phut"]:
                for so_thoi_diem in tham_so["luoi_khao_sat"]["so_thoi_diem"]:
                    nghi_van = self._buoc.la_chuoi_nghi_van(chuoi, thoi_luong, so_thoi_diem)
                    dat_khac = ((chuoi["thoi_luong"] >= pd.Timedelta(minutes=thoi_luong))
                                & (chuoi["so_thoi_diem"] >= so_thoi_diem) & la_khac)
                    bi_loai = np.isin(ma, chuoi.index[nghi_van].to_numpy())
                    dong.append(self._dong({
                        "kich_ban": "loc_chuoi", "khoang_cach_giay": khoang_cach,
                        "thoi_luong_phut": thoi_luong, "so_thoi_diem": so_thoi_diem,
                        "la_quy_tac_chon": bool(
                            khoang_cach == tham_so["khoang_cach_toi_da_giay"]
                            and thoi_luong == tham_so["thoi_luong_toi_thieu_phut"]
                            and so_thoi_diem == tham_so["so_thoi_diem_toi_thieu"]),
                        "so_chuoi_loai": int(nghi_van.sum()), "so_dong_loai": int(bi_loai.sum()),
                        "so_chuoi_toc_do_khac_dat": int(dat_khac.sum()),
                    }, self._df[~bi_loai]))
        bo_moi = self._df[self._df[cot_v] != tham_so["toc_do"]]
        dong.append(self._dong({**rong, "kich_ban": "bo_moi_v1",
                                "so_dong_loai": len(self._df) - len(bo_moi)}, bo_moi))
        bang = pd.DataFrame(dong, dtype=object)
        chinh = bang[bang["la_quy_tac_chon"].astype(bool)]
        tap_chinh = (set(str(chinh.iloc[0]["diem_nghen_ma_doan"] or "").split(";")) - {""}
                     if len(chinh) else set())
        bang["giao_diem_nghen_voi_quy_tac_chinh"] = [
            None if m is None or not tap_chinh else len((set(str(m).split(";")) - {""}) & tap_chinh)
            for m in bang["diem_nghen_ma_doan"]]
        return bang


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta (so ban ghi, so doan, so ngay,
        trung binh, trung vi, Q1, Q3, do lech chuan, ty le ban ghi un tac %).

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        DuLieuRongError: khi df khong co dong nao.
    """
    return PhanTichTocDo(df, CauHinh.mac_dinh()).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi: toc do va ty le un tac theo cap/loai duong, cac diem nghen thuong xuyen.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien phang {ten chi so: gia tri}; chi so khong xac dinh la None, ly do o 'ghi_chu'.

    Ngoai le:
        DuLieuRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu cot can cho phan tich.
    """
    return PhanTichTocDo(df, CauHinh.mac_dinh()).tra_loi_cau_hoi()