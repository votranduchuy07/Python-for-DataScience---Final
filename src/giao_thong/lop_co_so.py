"""Lop truu tuong va lop dung chung: cac lop ngoai le va giao dien nap mot nguon du lieu."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDoAn(Exception):
    """Lop ngoai le goc cua chuong trinh; moi ngoai le chu dong phat ra deu ke thua lop nay."""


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
    """Mot cot can thiet chi chua gia tri thieu nen khong the xu ly."""


class GiaTriDienKhongHopLeError(LoiDoAn):
    """Gia tri dien cho o thieu lam du lieu vi pham mien gia tri cua cot."""


class XungDotKhoaError(LoiDoAn):
    """Cung mot khoa xuat hien nhieu lan trong bang tra cuu voi thong tin khac nhau."""


class KhongKhopError(LoiDoAn):
    """Bang sau lam sach khong khop voi ket qua lam sach bang truoc."""


def kiem_tra_cot(df: pd.DataFrame, cot_can: list[str], ten_bang: str = "du lieu") -> None:
    """Kiem tra bang co du cac cot can thiet.

    Tham so:
        df: bang can kiem tra.
        cot_can: danh sach ten cot phai co.
        ten_bang: ten bang dung trong thong bao loi.

    Tra ve:
        None.

    Ngoai le:
        ThieuCotError: khi co it nhat mot cot trong `cot_can` khong co trong df.
    """
    thieu = [cot for cot in cot_can if cot not in df.columns]
    if thieu:
        raise ThieuCotError(f"Bang '{ten_bang}' thieu cot bat buoc: {', '.join(thieu)}")


class NguonDuLieu(ABC):
    """Mot nguon du lieu dang tep; moi loai tep la mot lop con cai de phuong thuc doc.

    Gia tri doc vao duoc giu nguyen dang chuoi de khau lam sach tu kiem tra kieu.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Khoi tao nguon tu duong dan tep.

        Tham so:
            duong_dan: duong dan toi tep du lieu.

        Tra ve:
            None.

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
        """Doc toan bo tep thanh bang, moi o la chuoi hoac gia tri thieu.

        Tham so:
            (khong co)

        Tra ve:
            Bang du lieu tho.

        Ngoai le:
            DuLieuRongError: khi tep khong co dong du lieu nao.
        """

    def __repr__(self) -> str:
        """Chuoi mo ta nguon, dung trong nhat ky.

        Tra ve:
            Ten lop va ten tep.
        """
        return f"{type(self).__name__}(duong_dan='{self._duong_dan.name}')"
