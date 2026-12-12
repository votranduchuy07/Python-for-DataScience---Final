"""Doc tep cau_hinh.yaml, kiem tra cau truc, kieu va mien gia tri cua tung tham so."""

from __future__ import annotations

import math
import re
from pathlib import Path, PurePosixPath
from typing import Any, ClassVar
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml

from .lop_co_so import CauHinhError

THU_MUC_GOC = Path(__file__).resolve().parents[2]

MAU_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _loi(khoa: str, gia_tri: Any, mo_ta: str) -> CauHinhError:
    """Tao ngoai le CauHinhError neu ro khoa, gia tri sai va yeu cau dung."""
    return CauHinhError(f"Cau hinh '{khoa}' = {gia_tri!r} khong hop le: {mo_ta}")


def _la_so(gia_tri: Any) -> bool:
    """True khi gia tri la so thuc huu han (khong tinh kieu bool)."""
    return (isinstance(gia_tri, (int, float)) and not isinstance(gia_tri, bool)
            and math.isfinite(gia_tri))


def _la_so_nguyen(gia_tri: Any) -> bool:
    """True khi gia tri la so nguyen (khong tinh kieu bool)."""
    return isinstance(gia_tri, int) and not isinstance(gia_tri, bool)


class CauHinh:
    """Giu toan bo tham so cua chuong trinh doc tu mot tep YAML, truy cap theo khoa."""

    KHOA_BAT_BUOC: ClassVar[tuple[str, ...]] = (
        "nhom", "thanh_vien", "cau_hoi", "seed", "duong_dan", "nguon", "cot_bat_buoc",
        "kieu_cot", "mien_gia_tri", "mui_gio", "xu_ly_thieu", "chuan_hoa_danh_muc",
        "ban_ghi_trung", "nghi_van_lap", "phan_tich", "diem_nghen", "bieu_do",
    )
    DUONG_DAN_DAU_VAO: ClassVar[tuple[str, ...]] = ("raw", "external")
    DUONG_DAN_DAU_RA: ClassVar[tuple[str, ...]] = (
        "interim", "processed", "ket_qua", "hinh", "bang", "nhat_ky", "tom_tat",
        "du_lieu_hop_nhat", "du_lieu_sach", "du_lieu_sach_chua_loc_lap", "thong_ke_lam_sach",
        "thong_tin_nguon",
        "ket_qua_phan_tich",
    )
    CACH_XU_LY_THIEU: ClassVar[tuple[str, ...]] = (
        "loai_dong", "dien_gia_tri", "dien_trung_vi_theo", "giu_nguyen")
    COT_XEP_HANG_DOAN: ClassVar[tuple[str, ...]] = (
        "ty_le_ngay_un_tac_pt", "ty_le_o_un_tac_pt", "ty_le_ban_ghi_un_tac_pt", "toc_do_trung_vi",
        "so_ngay", "so_lan_do", "so_khung_gio", "so_o_ngay_gio", "so_ngay_co_un_tac",
        "so_lan_un_tac", "so_o_co_un_tac")
    _duong_dan_mac_dinh: ClassVar[Path] = THU_MUC_GOC / "cau_hinh.yaml"
    _ban_mac_dinh: ClassVar[CauHinh | None] = None

    def __init__(self, du_lieu: dict[str, Any], thu_muc_goc: Path = THU_MUC_GOC) -> None:
        """Tao cau hinh tu tu dien da doc va kiem tra toan bo gia tri.

        Tham so:
            du_lieu: tu dien doc tu YAML.
            thu_muc_goc: thu muc goc kho, dung de giai duong dan tuong doi.

        Tra ve:
            None.

        Ngoai le:
            CauHinhError: khi thieu khoa, sai kieu, sai mien gia tri hoac mau thuan giua cac
                tham so; thong bao neu ro khoa va gia tri sai.
        """
        if not isinstance(du_lieu, dict):
            raise CauHinhError("Tep cau hinh phai la mot tu dien YAML")
        thieu = [khoa for khoa in self.KHOA_BAT_BUOC if khoa not in du_lieu]
        if thieu:
            raise CauHinhError(f"Tep cau hinh thieu khoa: {', '.join(thieu)}")
        self._du_lieu = du_lieu
        self._thu_muc_goc = thu_muc_goc
        self._kiem_tra()

    # ------------------------------------------------------------------ doc cau hinh

    @classmethod
    def tu_tep(cls, duong_dan: str | Path) -> CauHinh:
        """Doc cau hinh tu tep YAML.

        Tham so:
            duong_dan: duong dan toi tep YAML.

        Tra ve:
            Doi tuong CauHinh.

        Ngoai le:
            CauHinhError: khi tep khong ton tai, sai cu phap YAML hoac co gia tri khong hop le.
        """
        duong_dan = Path(duong_dan)
        if not duong_dan.is_file():
            raise CauHinhError(f"Khong tim thay tep cau hinh: {duong_dan}")
        try:
            du_lieu = yaml.safe_load(duong_dan.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhError(f"Tep cau hinh {duong_dan} sai cu phap YAML: {loi}") from loi
        return cls(du_lieu, thu_muc_goc=duong_dan.resolve().parent)

    @classmethod
    def dat_tep_mac_dinh(cls, duong_dan: str | Path) -> None:
        """Doi tep cau hinh ma cac ham cong khai se dung.

        Tham so:
            duong_dan: duong dan toi tep YAML moi.

        Tra ve:
            None.

        Ngoai le:
            CauHinhError: khi tep khong doc duoc hoac khong hop le.
        """
        cls._ban_mac_dinh = cls.tu_tep(duong_dan)
        cls._duong_dan_mac_dinh = Path(duong_dan)

    @classmethod
    def mac_dinh(cls) -> CauHinh:
        """Tra ve cau hinh dang dung (doc mot lan, dung lai cho cac lan sau).

        Tham so:
            (khong co)

        Tra ve:
            Doi tuong CauHinh.

        Ngoai le:
            CauHinhError: khi tep cau hinh mac dinh khong doc duoc hoac khong hop le.
        """
        if cls._ban_mac_dinh is None:
            cls._ban_mac_dinh = cls.tu_tep(cls._duong_dan_mac_dinh)
        return cls._ban_mac_dinh

    def __getitem__(self, khoa: str) -> Any:
        """Lay gia tri theo khoa cap ngoai cung, vi du cau_hinh['seed'].

        Tham so:
            khoa: khoa cap ngoai cung.

        Tra ve:
            Gia tri tuong ung.

        Ngoai le:
            CauHinhError: khi khoa khong ton tai.
        """
        if khoa not in self._du_lieu:
            raise CauHinhError(f"Tep cau hinh khong co khoa '{khoa}'")
        return self._du_lieu[khoa]

    def __repr__(self) -> str:
        """Chuoi mo ta cau hinh, dung trong nhat ky.

        Tra ve:
            Ten thu muc goc va so khoa.
        """
        return f"CauHinh(thu_muc_goc='{self._thu_muc_goc.name}', so_khoa={len(self._du_lieu)})"

    @property
    def seed(self) -> int:
        """Gia tri seed dung cho moi yeu to ngau nhien."""
        return int(self["seed"])

    def duong_dan(self, ten: str) -> Path:
        """Giai mot duong dan trong muc 'duong_dan' thanh duong dan day du.

        Tham so:
            ten: ten khoa trong muc 'duong_dan', vi du 'raw'.

        Tra ve:
            Duong dan tinh tu thu muc goc kho.

        Ngoai le:
            CauHinhError: khi khong co khoa `ten` trong muc 'duong_dan'.
        """
        bang_duong_dan = self["duong_dan"]
        if ten not in bang_duong_dan:
            raise CauHinhError(f"Muc 'duong_dan' trong cau hinh khong co khoa '{ten}'")
        return self._thu_muc_goc / bang_duong_dan[ten]

    def tuong_doi(self, duong_dan: Path) -> str:
        """Bieu dien duong dan duoi dang tuong doi so voi thu muc goc, dung dau '/'.

        Tham so:
            duong_dan: duong dan bat ky nam trong kho.

        Tra ve:
            Chuoi duong dan tuong doi.
        """
        try:
            return Path(duong_dan).resolve().relative_to(self._thu_muc_goc.resolve()).as_posix()
        except ValueError:
            return Path(duong_dan).as_posix()