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