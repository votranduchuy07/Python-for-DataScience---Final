"""Lop truu tuong va lop dung chung: cac lop ngoai le va giao dien nap mot nguon du lieu."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDoAn(Exception):
    """Ngoai le goc cua chuong trinh; moi ngoai le rieng deu ke thua lop nay."""


class CauHinhError(LoiDoAn):
    """Tep cau hinh thieu khoa hoac co gia tri khong hop le."""


class TepKhongTonTaiError(LoiDoAn):
    """Duong dan du lieu khong ton tai hoac khong co tep nao doc duoc."""


class DinhDangKhongHoTroError(LoiDoAn):
    """Tep co phan mo rong ma chuong trinh chua co lop nap tuong ung."""


class ThieuCotError(LoiDoAn):
    """Bang du lieu thieu mot hoac nhieu cot bat buoc."""


class DuLieuRongError(LoiDoAn):
    """Bang du lieu khong co dong nao."""


class CotToanGiaTriThieuError(LoiDoAn):
    """Cot can thiet chi toan gia tri thieu nen khong xu ly duoc."""


class GiaTriDienKhongHopLeError(LoiDoAn):
    """Gia tri dien vao o thieu nam ngoai mien hop le cua cot."""


class XungDotKhoaError(LoiDoAn):
    """Mot khoa xuat hien nhieu lan trong bang tra cuu nhung thong tin khac nhau."""


class KhongKhopError(LoiDoAn):
    """Bang sau lam sach khong khop voi ket qua lam sach bang truoc."""


def kiem_tra_cot(df: pd.DataFrame, cot_can: list[str], ten_bang: str = "du lieu") -> None:
    """Kiem tra bang co du cac cot bat buoc.

    Tham so:
        df: bang can kiem tra.
        cot_can: cac cot phai co.
        ten_bang: ten bang, dung trong thong bao loi.

    Ngoai le:
        ThieuCotError: khi thieu it nhat mot cot.
    """
    thieu = [cot for cot in cot_can if cot not in df.columns]
    if thieu:
        raise ThieuCotError(f"Bang '{ten_bang}' thieu cot bat buoc: {', '.join(thieu)}")


class NguonDuLieu(ABC):
    """Mot nguon du lieu dang tep; moi loai tep la mot lop con tu cai ham doc.

    Gia tri doc vao giu dang chuoi de buoc lam sach tu kiem tra kieu.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Tao nguon tu duong dan tep.

        Ngoai le:
            TepKhongTonTaiError: khi tep khong ton tai.
        """
        self._duong_dan = Path(duong_dan)
        if not self._duong_dan.is_file():
            raise TepKhongTonTaiError(f"Khong tim thay tep du lieu: {self._duong_dan}")

    @property
    def duong_dan(self) -> Path:
        """Duong dan toi tep cua nguon."""
        return self._duong_dan

    @property
    @abstractmethod
    def loai(self) -> str:
        """Ten ngan cua dinh dang tep, vi du 'csv'."""

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc ca tep thanh bang, moi o la chuoi hoac gia tri thieu.

        Ngoai le:
            DuLieuRongError: khi tep khong co dong du lieu nao.
        """

    def __repr__(self) -> str:
        """Tra ve ten lop va ten tep, dung khi ghi nhat ky."""
        return f"{type(self).__name__}(duong_dan='{self._duong_dan.name}')"
