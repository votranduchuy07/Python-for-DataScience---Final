"""Lop va ham lam sach: chuyen kieu, chuan hoa danh muc, xu ly thieu, loai trung, loai chuoi lap."""

from __future__ import annotations

import logging
import math
import re
import unicodedata
from abc import ABC, abstractmethod
from collections.abc import Iterator
from decimal import Decimal
from typing import ClassVar

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    CotToanGiaTriThieuError,
    DuLieuRongError,
    GiaTriDienKhongHopLeError,
    KhongKhopError,
    kiem_tra_cot,
)

nhat_ky = logging.getLogger(__name__)

MAU_SO_DAY_DU = re.compile(r"^([+-]?\d+(?:\.\d+)?)(?:\s*(\S.*))?$")
GIOI_HAN_INT64 = 2**63 - 1
MAU_KHOANG_TRANG = re.compile(r"\s+")


def _lam_trong_thanh_thieu(cot: pd.Series) -> pd.Series:
    """Bien chuoi rong hoac chi co khoang trang thanh gia tri thieu."""
    chuoi = cot.astype(object)
    la_trong = chuoi.map(lambda v: isinstance(v, str) and v.strip() == "")
    return chuoi.where(~la_trong, None)


class BuocLamSach(ABC):
    """Mot buoc lam sach doc lap: nhan bang, tra ve bang moi va so o/dong da xu ly."""

    khoa_thong_ke: ClassVar[str] = ""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao buoc lam sach.

        Tham so:
            cau_hinh: cau hinh chua tham so cua buoc.

        Tra ve:
            None.
        """
        self._cau_hinh = cau_hinh
        self.dong_bi_loai = 0
        self.chi_tiet: dict[str, int] = {}

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Ap dung buoc lam sach len mot ban sao cua df.

        Tham so:
            df: bang dau vao (khong bi sua).

        Tra ve:
            Cap (bang moi, so o hoac so dong da xu ly).
        """

    def __repr__(self) -> str:
        """Chuoi mo ta buoc, dung trong nhat ky.

        Tra ve:
            Ten lop va khoa thong ke cua buoc.
        """
        return f"{type(self).__name__}(khoa_thong_ke='{self.khoa_thong_ke}')"


class ChuyenKieuDuLieu(BuocLamSach):
    """Chuyen cot so va cot thoi gian ve dung kieu; o sai kieu/ngoai mien thanh gia tri thieu.

    Sai kieu: o co gia tri nhung khong phai so dang chuan (vd '20 km/h' phai doi don vi; 'abc',
    '20 mph', 'inf', 3.5 o cot so nguyen thi khong doc duoc va thanh thieu). Ngoai mien: o doc
    duoc thanh so nhung nam ngoai 'mien_gia_tri'.
    Hai loai duoc dem rieng; chi so o sai kieu duoc tinh vao khoa 'kieu_sai'.
    """

    khoa_thong_ke = "kieu_sai"

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao buoc chuyen kieu.

        Tham so:
            cau_hinh: cau hinh chua muc 'kieu_cot', 'mien_gia_tri', 'mui_gio'.

        Tra ve:
            None.
        """
        super().__init__(cau_hinh)
        self.so_sai_kieu_theo_cot: dict[str, int] = {}
        self.so_ngoai_mien_theo_cot: dict[str, int] = {}

    @staticmethod
    def doc_so(gia_tri: str, don_vi_hop_le: tuple[str, ...],
               la_so_nguyen: bool) -> tuple[object, str]:
        """Doc mot chuoi so theo dinh dang chat che.

        Chi chap nhan chuoi khop DAY DU dang so (dau cham thap phan, vd '60', '-3', '12.5'),
        co the kem MOT don vi nam trong `don_vi_hop_le` (vd '20 km/h'). Moi chuoi khac ('20 mph',
        'abc1xyz', '10-20', '12,5', 'inf', '1e3') la sai kieu. So nguyen phai nguyen chinh xac va
        nam trong pham vi int64; so thuc phai huu han.

        Tham so:
            gia_tri: chuoi can doc (da bo o rong).
            don_vi_hop_le: cac don vi da xac minh cho cot nay (so sanh khong phan biet hoa/thuong).
            la_so_nguyen: True neu cot la so nguyen.

        Tra ve:
            Cap (gia tri int/float hoac None, trang thai 'hop_le' | 'doi_don_vi' | 'sai_kieu').
        """
        khop = MAU_SO_DAY_DU.match(str(gia_tri).strip())
        if khop is None:
            return None, "sai_kieu"
        so, don_vi = khop.group(1), khop.group(2)
        if don_vi is not None and don_vi.strip().lower() not in {d.lower() for d in don_vi_hop_le}:
            return None, "sai_kieu"
        trang_thai = "hop_le" if don_vi is None else "doi_don_vi"
        thap_phan = Decimal(so)
        if la_so_nguyen:
            if thap_phan != thap_phan.to_integral_value():
                return None, "sai_kieu"
            so_nguyen = int(thap_phan)
            if not -GIOI_HAN_INT64 <= so_nguyen <= GIOI_HAN_INT64:
                return None, "sai_kieu"
            return so_nguyen, trang_thai
        so_thuc = float(thap_phan)
        if not math.isfinite(so_thuc):
            return None, "sai_kieu"
        return so_thuc, trang_thai

    @staticmethod
    def _tao_mang(gia_tri: list, la_so_nguyen: bool) -> pd.api.extensions.ExtensionArray:
        """Tao mang Int64/Float64 co mat na; so nguyen khong di qua float (dung > 2**53)."""
        thieu = np.array([v is None for v in gia_tri], dtype=bool)
        if la_so_nguyen:
            so = np.array([0 if v is None else v for v in gia_tri], dtype=np.int64)
            return pd.arrays.IntegerArray(so, thieu)
        so = np.array([0.0 if v is None else v for v in gia_tri], dtype=np.float64)
        return pd.arrays.FloatingArray(so, thieu)

    def _chuyen_cot_so(self, ten_cot: str, cot: pd.Series, la_so_nguyen: bool,
                       mien: list | None) -> tuple[pd.Series, int, int]:
        """Doc mot cot so; tra ve (cot moi, so o sai kieu, so o ngoai mien)."""
        goc = _lam_trong_thanh_thieu(cot)
        don_vi = tuple(self._cau_hinh["kieu_cot"].get("don_vi_chap_nhan", {}).get(ten_cot, []))
        ket_qua_doc = {v: self.doc_so(v, don_vi, la_so_nguyen) for v in goc.dropna().unique()}
        # Danh sach Python thuan (khong Series.map): pandas khong ep so nguyen lon sang float.
        doc = [(None, None) if pd.isna(v) else ket_qua_doc[v] for v in goc.tolist()]
        gia_tri_doc = [g for g, _ in doc]
        sai_kieu = pd.Series([t in ("sai_kieu", "doi_don_vi") for _, t in doc], index=cot.index)
        gia_tri = pd.Series(self._tao_mang(gia_tri_doc, la_so_nguyen), index=cot.index)
        ngoai_mien = pd.Series(False, index=cot.index)
        if mien is not None:
            thap = -np.inf if mien[0] is None else mien[0]
            cao = np.inf if mien[1] is None else mien[1]
            ngoai_mien = (gia_tri.notna() & ((gia_tri < thap) | (gia_tri > cao))).fillna(False)
            gia_tri = gia_tri.mask(ngoai_mien)
        if not la_so_nguyen:
            gia_tri = gia_tri.astype(float)
        return gia_tri, int(sai_kieu.sum()), int(ngoai_mien.astype(bool).sum())

    def _chuyen_cot_thoi_gian(self, cot: pd.Series) -> tuple[pd.Series, int]:
        """Doc cot thoi gian ve mui gio du an; tra ve (cot, so o sai kieu)."""
        goc = _lam_trong_thanh_thieu(cot)
        thoi_gian = pd.to_datetime(goc, utc=True, format="ISO8601", errors="coerce")
        sai = goc.notna() & thoi_gian.isna()
        if sai.any():
            bu = pd.to_datetime(goc.where(sai), utc=True, format="mixed", errors="coerce")
            thoi_gian = thoi_gian.fillna(bu)
        return thoi_gian.dt.tz_convert(self._cau_hinh["mui_gio"]), int(sai.sum())

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuyen kieu cac cot khai bao trong muc 'kieu_cot' cua cau hinh.

        Tham so:
            df: bang dau vao, cot dang chuoi.

        Tra ve:
            Cap (bang moi, so o sai kieu). So o ngoai mien nam trong chi_tiet['ngoai_mien'].
        """
        ket_qua = df.copy()
        kieu = self._cau_hinh["kieu_cot"]
        mien = self._cau_hinh["mien_gia_tri"]
        self.so_sai_kieu_theo_cot, self.so_ngoai_mien_theo_cot = {}, {}
        for ten_cot in kieu["so_nguyen"] + kieu["so_thuc"]:
            if ten_cot in ket_qua.columns:
                ket_qua[ten_cot], sai_kieu, ngoai_mien = self._chuyen_cot_so(
                    ten_cot, ket_qua[ten_cot], ten_cot in kieu["so_nguyen"], mien.get(ten_cot))
                self.so_sai_kieu_theo_cot[ten_cot] = sai_kieu
                self.so_ngoai_mien_theo_cot[ten_cot] = ngoai_mien
                nhat_ky.info("  chuyen kieu cot %s: %d o sai kieu, %d o ngoai mien",
                             ten_cot, sai_kieu, ngoai_mien)
        for ten_cot in kieu["thoi_gian"]:
            if ten_cot in ket_qua.columns:
                ket_qua[ten_cot], sai_kieu = self._chuyen_cot_thoi_gian(ket_qua[ten_cot])
                self.so_sai_kieu_theo_cot[ten_cot] = sai_kieu
                nhat_ky.info("  chuyen kieu cot %s: %d o sai dinh dang thoi gian",
                             ten_cot, sai_kieu)
        self.chi_tiet = {"ngoai_mien": sum(self.so_ngoai_mien_theo_cot.values())}
        return ket_qua, sum(self.so_sai_kieu_theo_cot.values())

class XuLyGiaTriThieu(BuocLamSach):
    """Xu ly o thieu theo tung cot: bo dong, dien hang so, dien trung vi nhom, hoac giu nguyen.

    So tra ve chi gom o thieu DA xu ly (bo dong hoac dien). O thieu duoc chu dong giu lai
    (cach 'giu_nguyen') duoc dem rieng trong chi_tiet['thieu_giu_lai'].
    """

    khoa_thong_ke = "gia_tri_thieu"

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao buoc xu ly gia tri thieu.

        Tham so:
            cau_hinh: cau hinh chua muc 'xu_ly_thieu'.

        Tra ve:
            None.
        """
        super().__init__(cau_hinh)
        self.so_xu_ly_theo_cot: dict[str, int] = {}
        self.so_giu_lai_theo_cot: dict[str, int] = {}

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Xu ly gia tri thieu theo muc 'xu_ly_thieu' cua cau hinh.

        Tham so:
            df: bang dau vao da chuyen kieu.

        Tra ve:
            Cap (bang moi, so o thieu da xu ly bang cach bo dong hoac dien gia tri).

        Ngoai le:
            GiaTriDienKhongHopLeError: khi gia tri sau khi dien nam ngoai mien hop le.
            (Cot can dien trung vi ma toan thieu thi giu nguyen o thieu va ghi canh bao.)
        """
        quy_tac = {c: q for c, q in self._cau_hinh["xu_ly_thieu"].items() if c in df.columns}
        self.so_xu_ly_theo_cot, self.so_giu_lai_theo_cot = {}, {}

        cot_bo_dong = [c for c, q in quy_tac.items() if q["cach"] == "loai_dong"]
        for ten_cot in cot_bo_dong:
            self.so_xu_ly_theo_cot[ten_cot] = int(df[ten_cot].isna().sum())
        # Ban sao ro rang sau khi loc de phep gan cot ben duoi khong tac dong len df goc
        # (tranh SettingWithCopyWarning tren pandas 2.x).
        ket_qua = (df.dropna(subset=cot_bo_dong) if cot_bo_dong else df).copy()
        self.dong_bi_loai = len(df) - len(ket_qua)
        kieu = self._cau_hinh["kieu_cot"]
        cot_so = set(kieu["so_nguyen"]) | set(kieu["so_thuc"])

        for ten_cot, q in quy_tac.items():
            so_thieu = int(ket_qua[ten_cot].isna().sum())
            if q["cach"] == "dien_gia_tri":
                cot = ket_qua[ten_cot] if ten_cot in cot_so else ket_qua[ten_cot].astype(object)
                ket_qua[ten_cot] = cot.fillna(q["gia_tri"])
                self.so_xu_ly_theo_cot[ten_cot] = so_thieu
            elif q["cach"] == "dien_trung_vi_theo":
                ket_qua[ten_cot] = self._dien_trung_vi(ket_qua, ten_cot, q["nhom"])
                con_thieu = int(ket_qua[ten_cot].isna().sum())
                self.so_xu_ly_theo_cot[ten_cot] = so_thieu - con_thieu
                if con_thieu:
                    self.so_giu_lai_theo_cot[ten_cot] = con_thieu
                    nhat_ky.warning("  cot %s toan gia tri thieu: khong tinh duoc trung vi, giu "
                                    "nguyen %d o thieu", ten_cot, con_thieu)
            elif q["cach"] == "giu_nguyen":
                self.so_giu_lai_theo_cot[ten_cot] = so_thieu
            if q["cach"] in ("dien_gia_tri", "dien_trung_vi_theo"):
                self._kiem_tra_mien_sau_dien(ket_qua[ten_cot], ten_cot)

        tong = sum(self.so_xu_ly_theo_cot.values())
        self.chi_tiet = {"thieu_giu_lai": sum(self.so_giu_lai_theo_cot.values())}
        nhat_ky.info("  xu ly thieu: %d o da xu ly %s; giu lai %s; bo %d dong thieu cot %s",
                     tong, self.so_xu_ly_theo_cot, self.so_giu_lai_theo_cot,
                     self.dong_bi_loai, cot_bo_dong)
        return ket_qua, tong

    def _kiem_tra_mien_sau_dien(self, cot: pd.Series, ten_cot: str) -> None:
        """Bao loi neu gia tri sau khi dien nam ngoai mien hop le cua cot."""
        mien = self._cau_hinh["mien_gia_tri"].get(ten_cot)
        if mien is None:
            return
        so = pd.to_numeric(cot, errors="coerce")
        sai = so.notna() & (((so < mien[0]) if mien[0] is not None else False)
                            | ((so > mien[1]) if mien[1] is not None else False))
        if bool(sai.any()):
            raise GiaTriDienKhongHopLeError(
                f"Sau khi dien, cot '{ten_cot}' co {int(sai.sum())} o nam ngoai mien {mien}")

    @staticmethod
    def _dien_trung_vi(df: pd.DataFrame, ten_cot: str, cot_nhom: str) -> pd.Series:
        """Dien trung vi theo nhom, thieu nhom dung trung vi chung; toan thieu thi giu nguyen."""
        cot = df[ten_cot].astype(float)
        if not cot.isna().any() or cot.isna().all():
            return cot
        trung_vi_chung = cot.median()
        if cot_nhom in df.columns:
            cot = cot.fillna(cot.groupby(df[cot_nhom].astype(str)).transform("median"))
        return cot.fillna(trung_vi_chung)

class ChuanHoaDanhMuc(BuocLamSach):
    """Dua cac bien the viet khac nhau cua cung mot danh muc ve mot dang chuan."""

    khoa_thong_ke = "danh_muc_chuan_hoa"

    @staticmethod
    def chuan_hoa_chuoi(gia_tri: object) -> object:
        """Chuan hoa Unicode NFC, gop khoang trang lien tiep, bo khoang trang hai dau.

        Tham so:
            gia_tri: mot o bat ky.

        Tra ve:
            Chuoi da chuan hoa, hoac None neu o rong hay thieu.
        """
        if not isinstance(gia_tri, str):
            return None
        chuoi = MAU_KHOANG_TRANG.sub(" ", unicodedata.normalize("NFC", gia_tri)).strip()
        return chuoi or None

    def _gop_bien_the_ten(self, cot: pd.Series) -> pd.Series:
        """Gop bien the ten duong (NFC, khoang trang, hoa/thuong) ve dang pho bien nhat."""
        sach = cot.astype(object).map(self.chuan_hoa_chuoi)
        khoa = sach.map(lambda v: v.casefold() if isinstance(v, str) else None)
        dem = pd.DataFrame({"khoa": khoa, "dang": sach}).dropna().value_counts().reset_index()
        dem = dem.sort_values(["khoa", "count", "dang"], ascending=[True, False, True])
        dang_chuan = dem.drop_duplicates("khoa").set_index("khoa")["dang"]
        return khoa.map(dang_chuan).astype(object).where(sach.notna(), None)

    def _gop_loai(self, cot: pd.Series) -> pd.Series:
        """Chuan hoa loai duong; gia tri ngoai danh sach hop le thanh nhan khac."""
        tham_so = self._cau_hinh["chuan_hoa_danh_muc"]
        sach = cot.astype(object).map(self.chuan_hoa_chuoi).map(
            lambda v: v.lower() if isinstance(v, str) else None)
        hop_le = sach.isin(tham_so["loai_hop_le"]) | sach.isna()
        return sach.where(hop_le, tham_so["gia_tri_khac"])

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuan hoa cot ten va cot loai khai bao trong muc 'chuan_hoa_danh_muc'.

        Tham so:
            df: bang dau vao.

        Tra ve:
            Cap (bang moi, so o co gia tri bi doi sang dang chuan).
        """
        ket_qua = df.copy()
        tham_so = self._cau_hinh["chuan_hoa_danh_muc"]
        tong = 0
        cac_cot = [(c, self._gop_bien_the_ten) for c in tham_so["cot_ten"]]
        cac_cot.append((tham_so["cot_loai"], self._gop_loai))
        for ten_cot, ham in cac_cot:
            if ten_cot not in ket_qua.columns:
                continue
            goc = ket_qua[ten_cot].astype(object)
            moi = ham(goc)
            doi = goc.notna() & moi.notna() & (goc != moi)
            ket_qua[ten_cot] = moi
            tong += int(doi.sum())
            nhat_ky.info("  chuan hoa cot %s: %d o, %d -> %d gia tri khac nhau", ten_cot,
                         int(doi.sum()), goc.nunique(), moi.nunique())
        return ket_qua, tong

class LoaiBanGhiTrung(BuocLamSach):
    """Loai ban ghi trung su kien do: trung CHINH XAC moi cot trong 'khoa_su_kien'.

    Thoi gian so sanh chinh xac, khong lam tron. Hai lan do khac thoi diem nhung cung toc do
    KHONG bi coi la trung. Dong cung 'khoa_xung_dot' (cung doan, cung thoi diem) nhung khac toc
    do la xung dot: duoc giu lai ca hai va chi dem de ghi nhan.
    """

    khoa_thong_ke = "ban_ghi_trung"

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao buoc loai trung.

        Tham so:
            cau_hinh: cau hinh chua muc 'ban_ghi_trung'.

        Tra ve:
            None.
        """
        super().__init__(cau_hinh)
        self.danh_dau = pd.DataFrame(columns=["thoi_gian", "trung", "xung_dot"])

    def danh_dau_trung(self, df: pd.DataFrame) -> pd.Series:
        """Danh dau dong trung su kien (True); dong dau tien cua moi nhom la False.

        Tham so:
            df: bang da chuyen kieu, da sap theo thoi gian.

        Tra ve:
            Cot logic cung chi so voi df.
        """
        return df.duplicated(subset=self._cau_hinh["ban_ghi_trung"]["khoa_su_kien"],
                             keep="first")

    def danh_dau_xung_dot(self, df: pd.DataFrame) -> pd.Series:
        """Danh dau moi dong thuoc nhom cung 'khoa_xung_dot' nhung khac gia tri do.

        Tham so:
            df: bang da bo dong trung su kien.

        Tra ve:
            Cot logic cung chi so voi df.
        """
        return df.duplicated(subset=self._cau_hinh["ban_ghi_trung"]["khoa_xung_dot"],
                             keep=False)

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Sap bang theo thoi gian (va ma ban ghi) roi bo cac dong trung su kien.

        Tham so:
            df: bang dau vao da chuyen kieu.

        Tra ve:
            Cap (bang moi, so dong trung da bo).
        """
        tham_so = self._cau_hinh["ban_ghi_trung"]
        cot_tg = tham_so["cot_thoi_gian"]
        kiem_tra_cot(df, tham_so["khoa_su_kien"], "buoc loai ban ghi trung")
        cot_sap = [cot_tg] + ([tham_so["cot_ma_ban_ghi"]]
                              if tham_so["cot_ma_ban_ghi"] in df.columns else [])
        da_sap = df.sort_values(cot_sap, kind="stable")
        trung = self.danh_dau_trung(da_sap)
        ket_qua = da_sap[~trung]
        xung_dot = self.danh_dau_xung_dot(ket_qua).reindex(da_sap.index, fill_value=False)
        self.danh_dau = pd.DataFrame({"thoi_gian": da_sap[cot_tg], "trung": trung,
                                      "xung_dot": xung_dot})
        self.dong_bi_loai = int(trung.sum())
        self.chi_tiet = {"dong_xung_dot": int(xung_dot.sum())}
        nhat_ky.info("  loai trung: bo %d dong trung chinh xac theo %s; %d dong xung dot "
                     "(cung %s, khac gia tri) duoc giu lai", self.dong_bi_loai,
                     tham_so["khoa_su_kien"], self.chi_tiet["dong_xung_dot"],
                     tham_so["khoa_xung_dot"])
        return ket_qua, self.dong_bi_loai

class LoaiChuoiGiaTriLap(BuocLamSach):
    """Loai cac dong thuoc chuoi lap keo dai cua mot gia tri toc do (nghi van gia tri bi ket).

    Chuoi = cac lan do lien tiep tren cung doan duong, cung toc do, moi lan cach lan truoc khong
    qua 'khoang_cach_toi_da_giay'. Chuoi ket thuc khi doi doan, doi toc do, khoang cach vuot
    nguong, thoi gian khong hop le hoac gap thoi diem xung dot (cung doan, cung thoi diem, khac
    toc do; dong xung dot khong thuoc chuoi nao). Chi chuoi co toc do = 'toc_do', thoi luong
    >= 'thoi_luong_toi_thieu_phut' va so thoi diem >= 'so_thoi_diem_toi_thieu' bi loai. Day la
    du lieu nghi van bi loai theo gia dinh phan tich, khong phai loi do da xac nhan.
    """

    khoa_thong_ke = "nghi_van_lap"
    MA_LY_DO: ClassVar[str] = "LAP_KEO_DAI"
    COT_CHUOI: ClassVar[list[str]] = [
        "ma_chuoi", "doan_duong", "toc_do", "bat_dau", "ket_thuc", "thoi_luong_phut",
        "so_lan_do", "so_thoi_diem", "ma_ly_do"]

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao buoc loai chuoi lap.

        Tham so:
            cau_hinh: cau hinh chua muc 'nghi_van_lap'.

        Tra ve:
            None.
        """
        super().__init__(cau_hinh)
        self.bang_vao = pd.DataFrame()
        self.bang_chuoi = pd.DataFrame(columns=self.COT_CHUOI)
        self.danh_dau = pd.DataFrame(columns=["thoi_gian", "doan_duong", "la_muc_tieu",
                                              "bi_loai"])

    def _cot(self) -> tuple[str, str, str]:
        """Ten cot doan duong, thoi gian, toc do lay tu cau hinh."""
        return (self._cau_hinh["phan_tich"]["cot_doan_duong"],
                self._cau_hinh["ban_ghi_trung"]["cot_thoi_gian"],
                self._cau_hinh["phan_tich"]["cot_toc_do"])

    def tim_chuoi(self, df: pd.DataFrame,
                  khoang_cach_giay: float) -> tuple[np.ndarray, pd.DataFrame, np.ndarray]:
        """Tim moi chuoi cung toc do lien tiep tren tung doan duong.

        Tham so:
            df: bang da chuyen kieu (khong can sap xep; khong bi sua).
            khoang_cach_giay: khoang cach toi da giua hai lan do lien tiep trong mot chuoi.

        Tra ve:
            Bo ba (ma chuoi cua tung dong theo thu tu cua df, NaN neu dong la xung dot;
            bang chuoi; mang danh dau dong xung dot theo thu tu cua df).
        """
        cot_doan, cot_tg, cot_v = self._cot()
        bang = df[[cot_doan, cot_tg, cot_v]].reset_index(drop=True)
        bang = bang.sort_values([cot_doan, cot_tg], kind="stable")
        xung_dot = bang.groupby([cot_doan, cot_tg])[cot_v].transform("nunique").gt(1)
        hop_le = ~xung_dot
        khoang_cach = bang[cot_tg] - bang[cot_tg].shift()
        noi_tiep = (hop_le & hop_le.shift(fill_value=False)
                    & bang[cot_doan].eq(bang[cot_doan].shift())
                    & bang[cot_v].eq(bang[cot_v].shift())
                    & (khoang_cach <= pd.Timedelta(seconds=khoang_cach_giay)).fillna(False))
        ma = (~noi_tiep).cumsum().astype(float).where(hop_le)
        chuoi = bang.assign(ma_chuoi=ma).dropna(subset=["ma_chuoi"]).groupby("ma_chuoi").agg(
            doan_duong=(cot_doan, "first"), toc_do=(cot_v, "first"),
            bat_dau=(cot_tg, "min"), ket_thuc=(cot_tg, "max"),
            so_lan_do=(cot_v, "size"), so_thoi_diem=(cot_tg, "nunique"))
        # Thoi luong chinh xac (Timedelta) dung de so sanh; chi lam tron khi xuat bang/hinh.
        chuoi["thoi_luong"] = chuoi["ket_thuc"] - chuoi["bat_dau"]
        chuoi["thoi_luong_phut"] = chuoi["thoi_luong"].dt.total_seconds() / 60
        return ma.sort_index().to_numpy(), chuoi, xung_dot.sort_index().to_numpy()

    def la_chuoi_nghi_van(self, chuoi: pd.DataFrame, thoi_luong_phut: float,
                          so_thoi_diem: int) -> pd.Series:
        """Danh dau chuoi cua toc do muc tieu dat ca nguong thoi luong va so thoi diem.

        Tham so:
            chuoi: bang chuoi tu tim_chuoi.
            thoi_luong_phut: thoi luong toi thieu (phut), so sanh >=.
            so_thoi_diem: so thoi diem do phan biet toi thieu, so sanh >=.

        Tra ve:
            Cot logic theo chi so cua bang chuoi.
        """
        return ((chuoi["toc_do"] == self._cau_hinh["nghi_van_lap"]["toc_do"])
                & (chuoi["thoi_luong"] >= pd.Timedelta(minutes=thoi_luong_phut))
                & (chuoi["so_thoi_diem"] >= so_thoi_diem))

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Loai cac dong thuoc chuoi nghi van (neu 'nghi_van_lap.bat' = true).

        Tham so:
            df: bang dau vao da bo trung (khong bi sua).

        Tra ve:
            Cap (bang moi giu nguyen thu tu dong con lai, so dong bi loai).
        """
        tham_so = self._cau_hinh["nghi_van_lap"]
        cot_doan, cot_tg, cot_v = self._cot()
        self.bang_vao = df
        la_muc_tieu = (df[cot_v] == tham_so["toc_do"]).to_numpy()
        ma, chuoi, xung_dot = self.tim_chuoi(df, tham_so["khoang_cach_toi_da_giay"])
        nghi_van = chuoi[self.la_chuoi_nghi_van(
            chuoi, tham_so["thoi_luong_toi_thieu_phut"], tham_so["so_thoi_diem_toi_thieu"])]
        if not tham_so["bat"]:
            nghi_van = nghi_van.iloc[0:0]
        bi_loai = np.isin(ma, nghi_van.index.to_numpy())
        self.bang_chuoi = nghi_van.reset_index().assign(ma_ly_do=self.MA_LY_DO)[self.COT_CHUOI]
        self.danh_dau = pd.DataFrame({"thoi_gian": df[cot_tg].to_numpy(),
                                      "doan_duong": df[cot_doan].to_numpy(),
                                      "la_muc_tieu": la_muc_tieu, "bi_loai": bi_loai})
        self.dong_bi_loai = int(bi_loai.sum())
        self.chi_tiet = {
            "toc_do_lap_truoc_loc": int(la_muc_tieu.sum()),
            "dong_loai_chuoi_lap": self.dong_bi_loai,
            "so_chuoi_lap_bi_loai": len(nghi_van),
            "toc_do_lap_con_giu": int((la_muc_tieu & ~bi_loai).sum()),
            "dong_xung_dot_thoi_diem": int(xung_dot.sum()),
        }
        nhat_ky.info("  loai lap: bo %d dong thuoc %d chuoi toc do = %g (khoang cach <= %ss, "
                     ">= %s phut, >= %s thoi diem; bat=%s); con giu %d dong toc do = %g",
                     self.dong_bi_loai, len(nghi_van), tham_so["toc_do"],
                     tham_so["khoang_cach_toi_da_giay"], tham_so["thoi_luong_toi_thieu_phut"],
                     tham_so["so_thoi_diem_toi_thieu"], tham_so["bat"],
                     self.chi_tiet["toc_do_lap_con_giu"], tham_so["toc_do"])
        return df[~bi_loai], self.dong_bi_loai

class BaoCaoLamSach:
    """Ghi so o/dong da xu ly cua bon loai khuyet tat, so lieu bo sung va so dong vao/ra."""

    KHOA: ClassVar[tuple[str, ...]] = (
        "gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")

    def __init__(self, so_dong_vao: int) -> None:
        """Tao bao cao rong.

        Tham so:
            so_dong_vao: so dong cua bang truoc lam sach.

        Tra ve:
            None.
        """
        self.so_dong_vao = so_dong_vao
        self.so_dong_ra = so_dong_vao
        self._dem = {khoa: 0 for khoa in self.KHOA}
        self.chi_tiet: dict[str, int] = {}
        self.dong_bi_loai: dict[str, int] = {}
        self.lich_su: list[dict[str, object]] = []

    def ghi(self, buoc: BuocLamSach, so_luong: int, so_dong_sau: int) -> None:
        """Ghi ket qua cua mot buoc.

        Tham so:
            buoc: buoc vua chay.
            so_luong: so o hoac so dong buoc da xu ly.
            so_dong_sau: so dong cua bang sau buoc.

        Tra ve:
            None.
        """
        if buoc.khoa_thong_ke in self._dem:
            self._dem[buoc.khoa_thong_ke] += so_luong
        self.chi_tiet.update(buoc.chi_tiet)
        if buoc.dong_bi_loai:
            self.dong_bi_loai[buoc.khoa_thong_ke] = buoc.dong_bi_loai
        self.lich_su.append({"buoc": type(buoc).__name__, "so_dong_vao": self.so_dong_ra,
                             "so_dong_ra": so_dong_sau,
                             "so_dong_bi_loai": self.so_dong_ra - so_dong_sau,
                             "ly_do_loai": buoc.khoa_thong_ke if buoc.dong_bi_loai else ""})
        self.so_dong_ra = so_dong_sau

    def __getitem__(self, khoa: str) -> int:
        """Lay so luong cua mot loai khuyet tat, vi du bao_cao['kieu_sai'].

        Tham so:
            khoa: mot trong KHOA.

        Tra ve:
            So nguyen.
        """
        return self._dem[khoa]

    def thanh_tu_dien(self) -> dict[str, int]:
        """Tra ve tu dien bon khoa theo dung thu tu yeu cau.

        Tham so:
            (khong co)

        Tra ve:
            Tu dien {ten khuyet tat: so nguyen}.
        """
        return {khoa: int(self[khoa]) for khoa in self.KHOA}


class BoLamSach:
    """Chay lan luot cac buoc lam sach tren mot ban sao cua du lieu va lap bao cao."""

    def __init__(self, cau_hinh: CauHinh, cac_buoc: list[BuocLamSach] | None = None) -> None:
        """Tao bo lam sach.

        Tham so:
            cau_hinh: cau hinh cua du an.
            cac_buoc: danh sach buoc theo thu tu chay; mac dinh la nam buoc chuan.

        Tra ve:
            None.
        """
        self._cau_hinh = cau_hinh
        self._cac_buoc = cac_buoc if cac_buoc is not None else [
            ChuyenKieuDuLieu(cau_hinh), ChuanHoaDanhMuc(cau_hinh),
            XuLyGiaTriThieu(cau_hinh), LoaiBanGhiTrung(cau_hinh), LoaiChuoiGiaTriLap(cau_hinh),
        ]

    def __len__(self) -> int:
        """So buoc lam sach.

        Tra ve:
            So nguyen.
        """
        return len(self._cac_buoc)

    def __iter__(self) -> Iterator[BuocLamSach]:
        """Duyet cac buoc theo thu tu chay.

        Tra ve:
            Bo lap cac doi tuong BuocLamSach.
        """
        return iter(self._cac_buoc)

    def __repr__(self) -> str:
        """Chuoi mo ta bo lam sach, dung trong nhat ky.

        Tra ve:
            So buoc va ten cac buoc.
        """
        return f"BoLamSach({len(self)} buoc: {[type(b).__name__ for b in self]})"

    def _kiem_tra_cot_toan_thieu(self, df: pd.DataFrame) -> None:
        """Phat CotToanGiaTriThieuError neu cot bat buoc thieu toan bo sau lam sach."""
        for ten_cot in self._cau_hinh["cot_bat_buoc"]:
            if df[ten_cot].isna().all():
                raise CotToanGiaTriThieuError(
                    f"Cot bat buoc '{ten_cot}' khong co gia tri hop le nao (du lieu lam sach)")

    def lam_sach(self, df: pd.DataFrame) -> tuple[pd.DataFrame, BaoCaoLamSach]:
        """Chay moi buoc lam sach.

        Tham so:
            df: bang du lieu tho (khong bi sua).

        Tra ve:
            Cap (bang sach co chi so 0..n-1, bao cao lam sach).

        Ngoai le:
            DuLieuRongError: khi df khong co dong nao, hoac khong con dong hop le sau mot buoc.
            ThieuCotError: khi df thieu cot bat buoc.
            CotToanGiaTriThieuError: khi cot bat buoc khong con gia tri hop le nao.
        """
        if df.empty:
            raise DuLieuRongError("Bang du lieu dau vao lam_sach khong co dong nao")
        kiem_tra_cot(df, self._cau_hinh["cot_bat_buoc"], "du lieu dau vao lam_sach")
        bao_cao = BaoCaoLamSach(len(df))
        ket_qua = df.copy()
        nhat_ky.info("Lam sach bang %r: bat dau voi %d dong, %d cot", self, len(df), df.shape[1])
        for buoc in self:
            ket_qua, so_luong = buoc.ap_dung(ket_qua)
            bao_cao.ghi(buoc, so_luong, len(ket_qua))
            if isinstance(buoc, ChuyenKieuDuLieu):
                self._kiem_tra_cot_toan_thieu(ket_qua)
            if ket_qua.empty:
                raise DuLieuRongError(
                    f"Khong con dong hop le sau buoc {buoc!r}; so dong bi loai theo ly do: "
                    f"{bao_cao.dong_bi_loai}")
        nhat_ky.info("Lam sach: %d dong vao, %d dong ra, dong bi loai theo ly do: %s; "
                     "so lieu bo sung: %s", bao_cao.so_dong_vao, bao_cao.so_dong_ra,
                     bao_cao.dong_bi_loai, bao_cao.chi_tiet)
        return ket_qua.reset_index(drop=True), bao_cao


class DoLuongLoi:
    """Do muc do tung khuyet tat tren bang tho, theo cot va theo thang, de bao cao va ve bieu do."""

    def __init__(self, truoc: pd.DataFrame, cau_hinh: CauHinh) -> None:
        """Chay bo lam sach tren bang tho va giu lai cac buoc de doc so lieu chi tiet.

        Tham so:
            truoc: bang du lieu tho (khong bi sua).
            cau_hinh: cau hinh cua du an.

        Tra ve:
            None.

        Ngoai le:
            DuLieuRongError, ThieuCotError, CotToanGiaTriThieuError: nhu BoLamSach.lam_sach.
        """
        self._truoc = truoc
        self._cau_hinh = cau_hinh
        self._bo_lam_sach = BoLamSach(cau_hinh)
        self._sau, self._bao_cao = self._bo_lam_sach.lam_sach(truoc)
        self._buoc = {type(b).__name__: b for b in self._bo_lam_sach}

    @property
    def so_dong(self) -> int:
        """So dong cua bang tho."""
        return len(self._truoc)

    @property
    def chi_tiet(self) -> dict[str, int]:
        """So lieu bo sung ngoai bon khoa: ngoai mien, thieu giu lai, xung dot, dong vao/ra."""
        return {**self._bao_cao.chi_tiet, "so_dong_vao": self._bao_cao.so_dong_vao,
                "so_dong_ra": self._bao_cao.so_dong_ra,
                "dong_bi_loai_do_thieu": self._bao_cao.dong_bi_loai.get("gia_tri_thieu", 0),
                "dong_bi_loai_do_trung": self._bao_cao.dong_bi_loai.get("ban_ghi_trung", 0),
                "dong_bi_loai_do_lap": self._bao_cao.dong_bi_loai.get("nghi_van_lap", 0)}

    @property
    def du_lieu_truoc_loc_lap(self) -> pd.DataFrame:
        """Bang da lam sach nhung CHUA loai chuoi lap (kich ban giu toan bo de kiem chung)."""
        return self._buoc["LoaiChuoiGiaTriLap"].bang_vao.reset_index(drop=True)

    def so_dong_theo_buoc(self) -> pd.DataFrame:
        """So dong vao, ra va bi loai cua tung buoc lam sach.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: buoc, so_dong_vao, so_dong_ra, so_dong_bi_loai, ly_do_loai.
        """
        return pd.DataFrame(self._bao_cao.lich_su)

    def bang_chuoi_nghi_van(self) -> pd.DataFrame:
        """Bang truy vet cac chuoi lap bi loai (moi dong mot chuoi).

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: ma_chuoi, doan_duong, toc_do, bat_dau, ket_thuc, thoi_luong_phut,
            so_lan_do, so_thoi_diem, ma_ly_do (thoi gian gio dia phuong, chuoi ISO den mili giay).
        """
        bang = self._buoc["LoaiChuoiGiaTriLap"].bang_chuoi.copy()
        for cot in ("bat_dau", "ket_thuc"):
            bang[cot] = [t.isoformat(timespec="milliseconds") for t in pd.to_datetime(bang[cot])]
        bang["ma_chuoi"] = bang["ma_chuoi"].astype(int)
        bang["thoi_luong_phut"] = bang["thoi_luong_phut"].astype(float).round(2)
        return bang

    def loai_lap_theo_nhom(self) -> pd.DataFrame:
        """Thong ke dong toc do muc tieu truoc loc, bi loai va con giu theo nhom.

        Cac nhom: 'gio' (du 24 gio), 'ngay', 'doan_duong' (chi gom cac doan co dong bi loai).

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: nhom, gia_tri, so_ban_ghi, so_toc_do_lap, so_bi_loai, so_toc_do_lap_con_giu,
            ty_le_bi_loai_pt (% so ban ghi cua nhom).
        """
        danh_dau = self._buoc["LoaiChuoiGiaTriLap"].danh_dau
        thoi_gian = pd.to_datetime(danh_dau["thoi_gian"])
        cac_nhom = {"gio": thoi_gian.dt.hour, "ngay": thoi_gian.dt.strftime("%Y-%m-%d"),
                    "doan_duong": danh_dau["doan_duong"]}
        ket_qua = []
        for ten, khoa in cac_nhom.items():
            bang = danh_dau.assign(gia_tri=khoa, con_giu=danh_dau["la_muc_tieu"]
                                   & ~danh_dau["bi_loai"].astype(bool))
            bang = bang.groupby("gia_tri").agg(
                so_ban_ghi=("bi_loai", "size"), so_toc_do_lap=("la_muc_tieu", "sum"),
                so_bi_loai=("bi_loai", "sum"), so_toc_do_lap_con_giu=("con_giu", "sum"))
            if ten == "gio":
                bang = bang.reindex(range(24), fill_value=0)
            if ten == "doan_duong":
                bang = bang[bang["so_bi_loai"] > 0].copy()
            bang["ty_le_bi_loai_pt"] = (
                bang["so_bi_loai"] / bang["so_ban_ghi"].where(bang["so_ban_ghi"] > 0) * 100
            ).round(2)
            ket_qua.append(bang.rename_axis("gia_tri").reset_index().assign(nhom=ten))
        bang = pd.concat(ket_qua, ignore_index=True)
        return bang[["nhom", "gia_tri", "so_ban_ghi", "so_toc_do_lap", "so_bi_loai",
                     "so_toc_do_lap_con_giu", "ty_le_bi_loai_pt"]]

    def thoi_luong_chuoi_dai_nhat(self, so_toc_do: int) -> pd.DataFrame:
        """Thoi luong chuoi lap dai nhat cua cac toc do xuat hien nhieu nhat (khoang cach chon).

        Tham so:
            so_toc_do: so gia tri toc do pho bien nhat can lay.

        Tra ve:
            Bang cot: toc_do, so_ban_ghi, thoi_luong_dai_nhat_phut, sap theo toc do.
        """
        buoc = self._buoc["LoaiChuoiGiaTriLap"]
        _, chuoi, _ = buoc.tim_chuoi(
            buoc.bang_vao, self._cau_hinh["nghi_van_lap"]["khoang_cach_toi_da_giay"])
        cot_v = self._cau_hinh["phan_tich"]["cot_toc_do"]
        pho_bien = buoc.bang_vao[cot_v].value_counts().head(so_toc_do)
        dai_nhat = chuoi.groupby("toc_do")["thoi_luong_phut"].max()
        return pd.DataFrame({"toc_do": pho_bien.index.astype(float),
                             "so_ban_ghi": pho_bien.to_numpy(),
                             "thoi_luong_dai_nhat_phut":
                                 dai_nhat.reindex(pho_bien.index).round(2).to_numpy()
                             }).sort_values("toc_do").reset_index(drop=True)

    def bang_loi_theo_cot(self) -> pd.DataFrame:
        """Lap bang khuyet tat cua tung cot cua bang tho.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: cot, so_o_thieu_tho, ty_le_thieu_tho_pt, so_o_sai_kieu, so_o_ngoai_mien,
            so_o_thieu_da_xu_ly, so_o_thieu_con_lai, ty_le_thieu_con_lai_pt, cach_xu_ly_thieu.
        """
        chuyen_kieu = self._buoc["ChuyenKieuDuLieu"]
        xu_ly = self._buoc["XuLyGiaTriThieu"]
        quy_tac = self._cau_hinh["xu_ly_thieu"]
        so_dong_sau = max(len(self._sau), 1)
        dong = []
        for ten_cot in self._truoc.columns:
            thieu = int(_lam_trong_thanh_thieu(self._truoc[ten_cot]).isna().sum())
            con_lai = int(self._sau[ten_cot].isna().sum()) if ten_cot in self._sau.columns else 0
            dong.append({
                "cot": ten_cot,
                "so_o_thieu_tho": thieu,
                "ty_le_thieu_tho_pt": round(thieu / self.so_dong * 100, 2),
                "so_o_sai_kieu": chuyen_kieu.so_sai_kieu_theo_cot.get(ten_cot, 0),
                "so_o_ngoai_mien": chuyen_kieu.so_ngoai_mien_theo_cot.get(ten_cot, 0),
                "so_o_thieu_da_xu_ly": xu_ly.so_xu_ly_theo_cot.get(ten_cot, 0),
                "so_o_thieu_con_lai": con_lai,
                "ty_le_thieu_con_lai_pt": round(con_lai / so_dong_sau * 100, 2),
                "cach_xu_ly_thieu": quy_tac.get(ten_cot, {}).get("cach", "khong co quy tac"),
            })
        return pd.DataFrame(dong)

    def toc_do_tho(self) -> pd.Series:
        """Cot toc do tho chuyen sang so, chua loai gia tri ngoai mien.

        Tham so:
            (khong co)

        Tra ve:
            Cot so thuc; o khong doc duoc thanh NaN.
        """
        cot = self._cau_hinh["phan_tich"]["cot_toc_do"]
        return pd.to_numeric(_lam_trong_thanh_thieu(self._truoc[cot]), errors="coerce")

    def trung_theo_thang(self) -> pd.DataFrame:
        """Dem ban ghi trung su kien va dong xung dot theo thang, tren cac dong vao buoc loai trung.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: thang, so_ban_ghi, so_ban_ghi_trung, ty_le_trung_pt, so_dong_xung_dot.
        """
        danh_dau = self._buoc["LoaiBanGhiTrung"].danh_dau
        thang = danh_dau["thoi_gian"].dt.strftime("%Y-%m")
        ket_qua = danh_dau.assign(thang=thang).groupby("thang").agg(
            so_ban_ghi=("trung", "size"), so_ban_ghi_trung=("trung", "sum"),
            so_dong_xung_dot=("xung_dot", "sum")).reset_index()
        ket_qua["ty_le_trung_pt"] = (
            ket_qua["so_ban_ghi_trung"] / ket_qua["so_ban_ghi"] * 100).round(2)
        return ket_qua[["thang", "so_ban_ghi", "so_ban_ghi_trung", "ty_le_trung_pt",
                        "so_dong_xung_dot"]]

    def bang_toc_do_dang_nghi(self) -> pd.DataFrame:
        """Thong ke rieng cac toc do hop le nhung dang khao sat them (0 va 1 km/h).

        Cac dong nay KHONG bi coi la loi va khong bi loai.

        Tham so:
            (khong co)

        Tra ve:
            Bang cot: toc_do_kmh, so_ban_ghi, ty_le_pt, so_doan_duong.
        """
        cot_toc_do = self._cau_hinh["phan_tich"]["cot_toc_do"]
        cot_doan = self._cau_hinh["nguon"]["trang_thai"]["khoa"]
        dong = []
        for toc_do in self._cau_hinh["phan_tich"]["toc_do_dang_nghi"]:
            chon = self._sau[cot_toc_do] == toc_do
            dong.append({
                "toc_do_kmh": toc_do,
                "so_ban_ghi": int(chon.sum()),
                "ty_le_pt": round(float(chon.mean()) * 100, 2),
                "so_doan_duong": int(self._sau.loc[chon, cot_doan].nunique()),
            })
        return pd.DataFrame(dong)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu tho: chuyen kieu, chuan hoa danh muc, xu ly thieu, bo trung.

    Tham so:
        df: bang du lieu tho tu nap_du_lieu; khong bi sua.

    Tra ve:
        Bang moi da lam sach; goi hai lan tren cung df cho cung ket qua. Cot khong thiet yeu
        nhu max_velocity co the van con gia tri thieu (duoc chu dong giu lai).

    Ngoai le:
        DuLieuRongError: khi df khong co dong nao hoac khong con dong hop le sau lam sach.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanGiaTriThieuError: khi cot bat buoc toan gia tri thieu.
    """
    return BoLamSach(CauHinh.mac_dinh()).lam_sach(df)[0]


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o/dong da xu ly cho tung loai khuyet tat giua bang truoc va sau lam sach.

    Tham so:
        truoc: bang du lieu tho.
        sau: bang ket qua lam_sach(truoc).

    Tra ve:
        Tu dien bon khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa (so nguyen).

    Ngoai le:
        KhongKhopError: khi `sau` khac ket qua lam sach thuc su cua `truoc` (gia tri o, kieu,
            ten cot, chi so hoac thu tu dong).
        DuLieuRongError, ThieuCotError, CotToanGiaTriThieuError: nhu lam_sach.
    """
    ket_qua, bao_cao = BoLamSach(CauHinh.mac_dinh()).lam_sach(truoc)
    try:
        pd.testing.assert_frame_equal(sau, ket_qua, check_exact=False)
    except AssertionError as loi:
        mo_ta = " ".join(str(loi).split())[:300]
        raise KhongKhopError(
            f"Bang 'sau' khong khop ket qua lam_sach(truoc): {mo_ta}") from None
    return bao_cao.thanh_tu_dien()