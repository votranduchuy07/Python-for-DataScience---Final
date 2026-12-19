"""Lop va ham nap du lieu: doc tung nguon, nhan dien vai tro, hop nhat theo khoa."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    DinhDangKhongHoTroError,
    DuLieuRongError,
    NguonDuLieu,
    TepKhongTonTaiError,
    XungDotKhoaError,
    kiem_tra_cot,
)

nhat_ky = logging.getLogger(__name__)


def _ve_chuoi(df: pd.DataFrame) -> pd.DataFrame:
    """Chuyen moi o ve chuoi, giu nguyen gia tri thieu (khong bien NaN thanh 'nan')."""
    return df.astype(object).where(df.notna(), None).map(
        lambda gia_tri: None if gia_tri is None else str(gia_tri)
    )


class NapCsv(NguonDuLieu):
    """Doc mot tep CSV ma hoa UTF-8, moi cot giu dang chuoi."""

    @property
    def loai(self) -> str:
        """Ten dinh dang: 'csv'."""
        return "csv"

    def doc(self) -> pd.DataFrame:
        """Doc tep CSV.

        Tham so:
            (khong co)

        Tra ve:
            Bang du lieu tho, o rong duoc doc thanh gia tri thieu.

        Ngoai le:
            DuLieuRongError: khi tep khong co dong du lieu nao.
        """
        try:
            df = pd.read_csv(self.duong_dan, dtype=str, encoding="utf-8-sig")
        except pd.errors.EmptyDataError as loi:
            raise DuLieuRongError(f"Tep {self.duong_dan} rong") from loi
        return _ve_chuoi(df)


class NapJson(NguonDuLieu):
    """Doc mot tep JSON dang danh sach ban ghi (co the long nhau) va lam phang."""

    @property
    def loai(self) -> str:
        """Ten dinh dang: 'json'."""
        return "json"

    def doc(self) -> pd.DataFrame:
        """Doc tep JSON, chap nhan danh sach ban ghi hoac tu dien co khoa 'data'.

        Tham so:
            (khong co)

        Tra ve:
            Bang du lieu tho da lam phang, moi o la chuoi.

        Ngoai le:
            DuLieuRongError: khi tep khong co ban ghi nao.
        """
        noi_dung = json.loads(self.duong_dan.read_text(encoding="utf-8"),
                              parse_int=str, parse_float=str)
        if isinstance(noi_dung, dict):
            noi_dung = noi_dung.get("data", [noi_dung])
        if not noi_dung:
            raise DuLieuRongError(f"Tep {self.duong_dan} khong co ban ghi nao")
        return _ve_chuoi(pd.json_normalize(noi_dung))

    class HopNhatNguon:
    """Ghep bang trang thai toc do voi bang doan duong theo khoa va dem khoa khong khop.

    Khoa duoc chuan hoa (bo khoang trang, chuoi rong thanh thieu) TRUOC khi kiem tra trung.
    Khoa thieu khong bao gio duoc ghep voi khoa thieu. Cac dong doan duong cung khoa chi duoc
    gop khi moi thong tin (sau chuan hoa khoang trang) giong nhau; neu khac nhau thi phat
    XungDotKhoaError thay vi tuy tien giu dong dau. Khoa doan trung (bang tra cuu) khac voi su
    kien do trung (buoc LoaiBanGhiTrung) va duoc dem rieng.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao bo hop nhat.

        Tham so:
            cau_hinh: cau hinh chua muc 'nguon'.

        Tra ve:
            None.
        """
        self._nguon = cau_hinh["nguon"]
        self.so_khoa_mo_coi = 0
        self.so_khoa_trai_thieu = 0
        self.so_doan_khong_co_ban_ghi = 0
        self.so_doan_khoa_thieu = 0
        self.so_dong_doan_trung_tuong_duong = 0

    @staticmethod
    def chuan_hoa_khoa(cot: pd.Series) -> pd.Series:
        """Bo khoang trang hai dau cua khoa; chuoi rong hoac thieu thanh None.

        Tham so:
            cot: cot khoa dang chuoi.

        Tra ve:
            Cot khoa da chuan hoa (kieu object).
        """
        sach = cot.astype(object).map(lambda v: v.strip() if isinstance(v, str) else v)
        return sach.where(sach.notna() & (sach != ""), None)

    def _gop_doan_trung(self, phai: pd.DataFrame) -> pd.DataFrame:
        """Gop dong doan duong trung khoa neu tuong duong, nguoc lai phat XungDotKhoaError."""
        trung = phai.duplicated("_khoa_doan_duong", keep=False)
        self.so_dong_doan_trung_tuong_duong = 0
        if not trung.any():
            return phai
        nhom = phai[trung].map(lambda v: v.strip() if isinstance(v, str) else v)
        so_gia_tri = nhom.groupby("_khoa_doan_duong").nunique(dropna=False)
        khoa_xung_dot = so_gia_tri.index[(so_gia_tri > 1).any(axis=1)].tolist()
        if khoa_xung_dot:
            raise XungDotKhoaError(
                f"Nguon '{self._nguon['doan_duong'].get('ten', 'doan_duong')}' co "
                f"{len(khoa_xung_dot)} khoa trung voi thong tin khac nhau, vi du: "
                f"{khoa_xung_dot[:5]}")
        self.so_dong_doan_trung_tuong_duong = int(phai.duplicated("_khoa_doan_duong").sum())
        return phai.drop_duplicates("_khoa_doan_duong", keep="first")

    def hop_nhat(self, trang_thai: pd.DataFrame, doan_duong: pd.DataFrame) -> pd.DataFrame:
        """Ghep trai bang trang thai voi bang doan duong.

        Dong trang thai co khoa khong co trong bang doan duong, hoac khoa thieu (khoa mo coi),
        van duoc giu, cac cot cua doan duong de trong; khau lam sach xu ly nhu gia tri thieu.

        Tham so:
            trang_thai: bang trang thai toc do (khong bi sua).
            doan_duong: bang thong tin doan duong (khong bi sua).

        Tra ve:
            Bang hop nhat, so dong bang so dong cua bang trang thai.

        Ngoai le:
            ThieuCotError: khi mot bang thieu cot khoa.
            XungDotKhoaError: khi bang doan duong co khoa trung voi thong tin khac nhau.
        """
        khoa_trai = self._nguon["trang_thai"]["khoa"]
        khoa_phai = self._nguon["doan_duong"]["khoa"]
        kiem_tra_cot(trang_thai, [khoa_trai], "trang_thai")
        kiem_tra_cot(doan_duong, [khoa_phai], "doan_duong")

        cot_bo = [c for c in self._nguon["doan_duong"]["cot_bo_qua"] if c in doan_duong.columns]
        phai = doan_duong.drop(columns=cot_bo).rename(columns={khoa_phai: "_khoa_doan_duong"})
        phai["_khoa_doan_duong"] = self.chuan_hoa_khoa(phai["_khoa_doan_duong"])
        self.so_doan_khoa_thieu = int(phai["_khoa_doan_duong"].isna().sum())
        phai = self._gop_doan_trung(phai.dropna(subset=["_khoa_doan_duong"]))
        khoa_chuan = self.chuan_hoa_khoa(trang_thai[khoa_trai])
        self.so_khoa_trai_thieu = int(khoa_chuan.isna().sum())

        ket_qua = trang_thai.assign(_khoa_noi=khoa_chuan).merge(
            phai, how="left", left_on="_khoa_noi", right_on="_khoa_doan_duong",
            indicator=True, validate="many_to_one",
        )
        self.so_khoa_mo_coi = int((ket_qua["_merge"] == "left_only").sum())
        self.so_doan_khong_co_ban_ghi = int(
            (~phai["_khoa_doan_duong"].isin(khoa_chuan.dropna())).sum())
        nhat_ky.info(
            "Hop nhat: %d dong trang thai, %d doan duong -> %d dong; %d dong co khoa mo coi "
            "(trong do %d khoa thieu); %d doan duong khong co ban ghi toc do; %d dong doan duong "
            "khoa thieu bi bo; %d dong doan duong trung khoa tuong duong duoc gop",
            len(trang_thai), len(doan_duong), len(ket_qua), self.so_khoa_mo_coi,
            self.so_khoa_trai_thieu, self.so_doan_khong_co_ban_ghi, self.so_doan_khoa_thieu,
            self.so_dong_doan_trung_tuong_duong,
        )
        return ket_qua.drop(columns=["_khoa_noi", "_khoa_doan_duong", "_merge"])


class BoNapDuLieu:
    """Tim cac tep trong duong dan, chon lop nap theo duoi tep va hop nhat hai nguon."""

    LOP_NAP: dict[str, type[NguonDuLieu]] = {".csv": NapCsv, ".json": NapJson}

    def __init__(self, cau_hinh: CauHinh, bo_hop_nhat: HopNhatNguon | None = None) -> None:
        """Tao bo nap.

        Tham so:
            cau_hinh: cau hinh chua muc 'nguon'.
            bo_hop_nhat: doi tuong ghep hai bang; mac dinh tao moi tu cau_hinh.

        Tra ve:
            None.
        """
        self._cau_hinh = cau_hinh
        self.bo_hop_nhat = bo_hop_nhat or HopNhatNguon(cau_hinh)
        self.nguon_da_doc: list[NguonDuLieu] = []
        self.so_dong_moi_nguon: dict[str, int] = {}

    @classmethod
    def tao_nguon(cls, duong_dan: str | Path) -> NguonDuLieu:
        """Tao doi tuong nguon phu hop voi duoi tep.

        Tham so:
            duong_dan: duong dan toi tep.

        Tra ve:
            Doi tuong lop con cua NguonDuLieu.

        Ngoai le:
            DinhDangKhongHoTroError: khi duoi tep chua duoc ho tro.
        """
        duoi = Path(duong_dan).suffix.lower()
        if duoi not in cls.LOP_NAP:
            raise DinhDangKhongHoTroError(f"Chua ho tro dinh dang '{duoi}' cua tep {duong_dan}")
        return cls.LOP_NAP[duoi](duong_dan)

    def nap(self, duong_dan: str | Path) -> pd.DataFrame:
        """Nap mot tep, hoac nap va hop nhat moi tep trong mot thu muc.

        Tham so:
            duong_dan: duong dan toi mot tep, hoac thu muc chua tep doan duong va tep trang thai.

        Tra ve:
            Bang du lieu tho (da hop nhat neu duong_dan la thu muc).

        Ngoai le:
            TepKhongTonTaiError: khi duong dan khong ton tai hoac thu muc thieu mot nguon.
            DinhDangKhongHoTroError: khi tep co duoi chua ho tro.
        """
        duong_dan = Path(duong_dan)
        if duong_dan.is_file():
            nguon = self.tao_nguon(duong_dan)
            self.nguon_da_doc = [nguon]
            df = nguon.doc()
            self.so_dong_moi_nguon = {duong_dan.name: len(df)}
            nhat_ky.info("Nap %r: %d dong, %d cot", nguon, len(df), df.shape[1])
            return df
        if not duong_dan.is_dir():
            raise TepKhongTonTaiError(f"Khong tim thay duong dan du lieu: {duong_dan}")
        bang = self._nap_theo_vai_tro(duong_dan)
        return self.bo_hop_nhat.hop_nhat(bang["trang_thai"], bang["doan_duong"])

    def _nap_theo_vai_tro(self, thu_muc: Path) -> dict[str, pd.DataFrame]:
        """Doc moi tep ho tro trong thu muc va gan vai tro theo tap cot nhan dien."""
        bang: dict[str, pd.DataFrame] = {}
        self.nguon_da_doc, self.so_dong_moi_nguon = [], {}
        for tep in sorted(thu_muc.iterdir()):
            if tep.suffix.lower() not in self.LOP_NAP:
                continue
            nguon = self.tao_nguon(tep)
            df = nguon.doc()
            for vai_tro, mo_ta in self._cau_hinh["nguon"].items():
                if vai_tro not in bang and set(mo_ta["cot_nhan_dien"]) <= set(df.columns):
                    bang[vai_tro] = df
                    self.nguon_da_doc.append(nguon)
                    self.so_dong_moi_nguon[tep.name] = len(df)
                    nhat_ky.info("Nap %r lam nguon '%s': %d dong, %d cot",
                                 nguon, vai_tro, len(df), df.shape[1])
                    break
        thieu = [vai_tro for vai_tro in self._cau_hinh["nguon"] if vai_tro not in bang]
        if thieu:
            raise TepKhongTonTaiError(
                f"Thu muc {thu_muc} khong co tep nao khop cot cua nguon: {', '.join(thieu)}"
            )
        return bang


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap du lieu tho tu mot tep hoac tu thu muc chua hai nguon roi hop nhat.

    Tham so:
        duong_dan: tep CSV/JSON, hoac thu muc chua tep doan duong va tep trang thai toc do.

    Tra ve:
        Bang du lieu tho, moi o la chuoi hoac gia tri thieu; khong ghi tep nao.

    Ngoai le:
        TepKhongTonTaiError: khi duong dan khong ton tai hoac thieu nguon.
        DinhDangKhongHoTroError: khi tep co duoi chua ho tro.
        DuLieuRongError: khi tep khong co dong du lieu nao.
    """
    return BoNapDuLieu(CauHinh.mac_dinh()).nap(duong_dan)

    