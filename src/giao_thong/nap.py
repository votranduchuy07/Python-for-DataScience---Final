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
    