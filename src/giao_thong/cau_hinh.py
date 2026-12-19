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

         # ------------------------------------------------------------- kiem tra gia tri
        
            def _kiem_tra(self) -> None:
                """Goi lan luot cac ham kiem tra tung muc cua cau hinh."""
                self._kiem_tra_chung()
                self._kiem_tra_duong_dan()
                self._kiem_tra_nguon()
                self._kiem_tra_cot()
                self._kiem_tra_mien_gia_tri()
                self._kiem_tra_chuan_hoa()
                self._kiem_tra_xu_ly_thieu()
                self._kiem_tra_ban_ghi_trung()
                self._kiem_tra_phan_tich()
                self._kiem_tra_diem_nghen()
                self._kiem_tra_nghi_van_lap()
                self._kiem_tra_bieu_do()
        
            def _muc(self, khoa: str, cac_khoa_con: tuple[str, ...]) -> dict[str, Any]:
                """Lay mot muc dang tu dien va kiem tra du khoa con bat buoc."""
                muc = self._du_lieu[khoa]
                if not isinstance(muc, dict):
                    raise _loi(khoa, muc, "phai la tu dien")
                for khoa_con in cac_khoa_con:
                    if khoa_con not in muc:
                        raise _loi(khoa, list(muc), f"thieu khoa con '{khoa_con}'")
                return muc
        
            @staticmethod
            def _danh_sach_chuoi(khoa: str, gia_tri: Any, cho_phep_rong: bool = False) -> list[str]:
                """Kiem tra gia tri la danh sach chuoi khac rong, khong lap."""
                if not isinstance(gia_tri, list) or not all(isinstance(v, str) and v for v in gia_tri):
                    raise _loi(khoa, gia_tri, "phai la danh sach ten (chuoi khac rong)")
                if not gia_tri and not cho_phep_rong:
                    raise _loi(khoa, gia_tri, "danh sach khong duoc rong")
                if len(set(gia_tri)) != len(gia_tri):
                    raise _loi(khoa, gia_tri, "danh sach co ten bi lap")
                return gia_tri
        
            @staticmethod
            def _chuoi(khoa: str, gia_tri: Any) -> str:
                """Kiem tra gia tri la chuoi khac rong."""
                if not isinstance(gia_tri, str) or not gia_tri.strip():
                    raise _loi(khoa, gia_tri, "phai la chuoi khac rong")
                return gia_tri
        
            def _kiem_tra_chung(self) -> None:
                """Kiem tra cac khoa chung: nhom, thanh_vien, cau_hoi, seed, mui_gio."""
                self._chuoi("nhom", str(self._du_lieu["nhom"]))
                thanh_vien = self._du_lieu["thanh_vien"]
                if not isinstance(thanh_vien, list):
                    raise _loi("thanh_vien", thanh_vien, "phai la danh sach MSSV")
                self._danh_sach_chuoi("thanh_vien", [str(m) for m in thanh_vien])
                self._chuoi("cau_hoi", self._du_lieu["cau_hoi"])
                seed = self._du_lieu["seed"]
                if not _la_so_nguyen(seed) or not 0 <= seed < 2**32:
                    raise _loi("seed", seed, "phai la so nguyen trong [0, 2^32)")
                mui_gio = self._du_lieu["mui_gio"]
                try:
                    ZoneInfo(self._chuoi("mui_gio", mui_gio))
                except (ZoneInfoNotFoundError, ValueError) as loi:
                    raise _loi("mui_gio", mui_gio, "khong phai mui gio IANA hop le") from loi
        
            def _kiem_tra_duong_dan(self) -> None:
                """Kiem tra duong dan tuong doi, nam trong du an va khong ghi vao raw/external."""
                muc = self._muc("duong_dan", self.DUONG_DAN_DAU_VAO + self.DUONG_DAN_DAU_RA)
                goc = self._thu_muc_goc.resolve()
                tuyet_doi: dict[str, Path] = {}
                for ten, gia_tri in muc.items():
                    khoa = f"duong_dan.{ten}"
                    self._chuoi(khoa, gia_tri)
                    if Path(gia_tri).is_absolute() or PurePosixPath(gia_tri).is_absolute() \
                            or re.match(r"^[A-Za-z]:", gia_tri):
                        raise _loi(khoa, gia_tri, "phai la duong dan tuong doi tinh tu thu muc goc")
                    day_du = (goc / gia_tri).resolve()
                    if not day_du.is_relative_to(goc):
                        raise _loi(khoa, gia_tri, "khong duoc tro ra ngoai thu muc du an")
                    tuyet_doi[ten] = day_du
                for ten in self.DUONG_DAN_DAU_RA:
                    for dau_vao in self.DUONG_DAN_DAU_VAO:
                        if tuyet_doi[ten].is_relative_to(tuyet_doi[dau_vao]):
                            raise _loi(f"duong_dan.{ten}", muc[ten],
                                       f"duong dan dau ra khong duoc nam trong '{muc[dau_vao]}' "
                                       "(thu muc chi doc)")
        
            def _kiem_tra_nguon(self) -> None:
                """Kiem tra mo ta hai nguon: cot nhan dien, cot khoa va cot bo qua."""
                muc = self._muc("nguon", ("doan_duong", "trang_thai"))
                for vai_tro in ("doan_duong", "trang_thai"):
                    mo_ta = muc[vai_tro]
                    khoa = f"nguon.{vai_tro}"
                    if not isinstance(mo_ta, dict):
                        raise _loi(khoa, mo_ta, "phai la tu dien")
                    for khoa_con in ("cot_nhan_dien", "khoa"):
                        if khoa_con not in mo_ta:
                            raise _loi(khoa, list(mo_ta), f"thieu khoa con '{khoa_con}'")
                    cot = self._danh_sach_chuoi(f"{khoa}.cot_nhan_dien", mo_ta["cot_nhan_dien"])
                    if self._chuoi(f"{khoa}.khoa", mo_ta["khoa"]) not in cot:
                        raise _loi(f"{khoa}.khoa", mo_ta["khoa"], "cot khoa phai nam trong cot_nhan_dien")
                self._danh_sach_chuoi("nguon.doan_duong.cot_bo_qua",
                                      muc["doan_duong"].get("cot_bo_qua", []), cho_phep_rong=True)
        
            def _kiem_tra_cot(self) -> None:
                """Kiem tra cot bat buoc, kieu cot khong khai bao trung va don vi chap nhan."""
                bat_buoc = self._danh_sach_chuoi("cot_bat_buoc", self._du_lieu["cot_bat_buoc"])
                kieu = self._muc("kieu_cot", ("so_nguyen", "so_thuc", "thoi_gian"))
                da_gap: set[str] = set()
                for nhom in ("so_nguyen", "so_thuc", "thoi_gian"):
                    cot = self._danh_sach_chuoi(f"kieu_cot.{nhom}", kieu[nhom], cho_phep_rong=True)
                    trung = da_gap & set(cot)
                    if trung:
                        raise _loi(f"kieu_cot.{nhom}", cot, f"cot {sorted(trung)} da khai bao kieu khac")
                    da_gap |= set(cot)
                don_vi = kieu.get("don_vi_chap_nhan", {})
                if not isinstance(don_vi, dict):
                    raise _loi("kieu_cot.don_vi_chap_nhan", don_vi, "phai la tu dien {cot: [don vi]}")
                for cot, danh_sach in don_vi.items():
                    if cot not in set(kieu["so_nguyen"]) | set(kieu["so_thuc"]):
                        raise _loi(f"kieu_cot.don_vi_chap_nhan.{cot}", danh_sach,
                                   "chi khai bao don vi cho cot so")
                    self._danh_sach_chuoi(f"kieu_cot.don_vi_chap_nhan.{cot}", danh_sach)
                thieu_kieu = [c for c in bat_buoc if c not in da_gap]
                if thieu_kieu:
                    raise _loi("cot_bat_buoc", bat_buoc, f"cot {thieu_kieu} chua khai bao trong kieu_cot")
        
            def _kiem_tra_mien_gia_tri(self) -> None:
                """Kiem tra mien cot so: [thap, cao] la so huu han hoac null, thap <= cao."""
                muc = self._du_lieu["mien_gia_tri"]
                if not isinstance(muc, dict):
                    raise _loi("mien_gia_tri", muc, "phai la tu dien {cot: [thap, cao]}")
                kieu = self._du_lieu["kieu_cot"]
                cot_so = set(kieu["so_nguyen"]) | set(kieu["so_thuc"])
                for cot, mien in muc.items():
                    khoa = f"mien_gia_tri.{cot}"
                    if cot not in cot_so:
                        raise _loi(khoa, mien, "chi dat mien cho cot so khai bao trong kieu_cot")
                    if not isinstance(mien, list) or len(mien) != 2:
                        raise _loi(khoa, mien, "phai la [thap, cao]")
                    if not all(v is None or _la_so(v) for v in mien) or mien == [None, None]:
                        raise _loi(khoa, mien, "moi can la so huu han hoac null, it nhat mot can la so")
                    if None not in mien and mien[0] > mien[1]:
                        raise _loi(khoa, mien, "can duoi khong duoc lon hon can tren")
        
            def _cot_da_biet(self) -> set[str]:
                """Tap ten cot ma cau hinh khai bao o bat ky muc nao (dung de kiem tra tham chieu)."""
                kieu = self._du_lieu["kieu_cot"]
                chuan_hoa = self._du_lieu["chuan_hoa_danh_muc"]
                cot = set(kieu["so_nguyen"]) | set(kieu["so_thuc"]) | set(kieu["thoi_gian"])
                cot |= set(chuan_hoa["cot_ten"]) | {chuan_hoa["cot_loai"]}
                for mo_ta in self._du_lieu["nguon"].values():
                    cot |= set(mo_ta["cot_nhan_dien"])
                return cot
        
            def _kiem_tra_xu_ly_thieu(self) -> None:
                """Kiem tra quy tac xu ly thieu tung cot va gia tri dien."""
                muc = self._du_lieu["xu_ly_thieu"]
                if not isinstance(muc, dict) or not muc:
                    raise _loi("xu_ly_thieu", muc, "phai la tu dien {cot: {cach: ...}} khac rong")
                kieu = self._du_lieu["kieu_cot"]
                mien_gia_tri = self._du_lieu["mien_gia_tri"]
                chuan_hoa = self._du_lieu["chuan_hoa_danh_muc"]
                cot_da_biet = self._cot_da_biet()
                khoa_cho_phep = {"loai_dong": {"cach"}, "giu_nguyen": {"cach"},
                                 "dien_gia_tri": {"cach", "gia_tri"},
                                 "dien_trung_vi_theo": {"cach", "nhom"}}
                for cot, quy_tac in muc.items():
                    khoa = f"xu_ly_thieu.{cot}"
                    if not isinstance(quy_tac, dict) or quy_tac.get("cach") not in self.CACH_XU_LY_THIEU:
                        raise _loi(khoa, quy_tac, f"'cach' phai la mot trong {self.CACH_XU_LY_THIEU}")
                    if cot not in cot_da_biet:
                        raise _loi(khoa, quy_tac, "cot chua duoc khai bao o kieu_cot, nguon hoac "
                                   "chuan_hoa_danh_muc")
                    cach = quy_tac["cach"]
                    if set(quy_tac) != khoa_cho_phep[cach]:
                        raise _loi(khoa, quy_tac, f"cach '{cach}' can dung cac khoa "
                                   f"{sorted(khoa_cho_phep[cach])}")
                    if cach == "dien_gia_tri":
                        self._kiem_tra_gia_tri_dien(cot, quy_tac["gia_tri"], kieu, mien_gia_tri,
                                                    chuan_hoa)
                    if cach == "dien_trung_vi_theo":
                        if cot not in kieu["so_thuc"]:
                            raise _loi(khoa, quy_tac, "chi tinh trung vi cho cot so thuc (khong cho cot "
                                       "so nguyen, thoi gian hay chuoi)")
                        nhom = self._chuoi(f"{khoa}.nhom", quy_tac["nhom"])
                        if nhom == cot or nhom not in cot_da_biet:
                            raise _loi(f"{khoa}.nhom", nhom, "phai la mot cot khac da khai bao")
                for cot in self._du_lieu["cot_bat_buoc"]:
                    if muc.get(cot, {}).get("cach") != "loai_dong":
                        raise _loi(f"xu_ly_thieu.{cot}", muc.get(cot),
                                   "cot bat buoc phai dung cach 'loai_dong' (khong dien gia tri gia)")
        
            @staticmethod
            def _kiem_tra_gia_tri_dien(cot: str, gia_tri: Any, kieu: dict, mien_gia_tri: dict,
                                       chuan_hoa: dict) -> None:
                """Kiem tra gia tri hang so dung de dien o thieu khop kieu va mien cua cot."""
                khoa = f"xu_ly_thieu.{cot}.gia_tri"
                if cot in kieu["thoi_gian"]:
                    raise _loi(khoa, gia_tri, "khong dien hang so cho cot thoi gian")
                if cot in kieu["so_nguyen"] or cot in kieu["so_thuc"]:
                    if not _la_so(gia_tri):
                        raise _loi(khoa, gia_tri, "cot so can gia tri so huu han")
                    if cot in kieu["so_nguyen"] and not _la_so_nguyen(gia_tri):
                        raise _loi(khoa, gia_tri, "cot so nguyen can gia tri so nguyen")
                    mien = mien_gia_tri.get(cot)
                    if mien is not None and ((mien[0] is not None and gia_tri < mien[0])
                                             or (mien[1] is not None and gia_tri > mien[1])):
                        raise _loi(khoa, gia_tri, f"nam ngoai mien gia tri {mien} cua cot")
                    return
                if not isinstance(gia_tri, str) or not gia_tri.strip():
                    raise _loi(khoa, gia_tri, "cot chuoi can gia tri chuoi khac rong")
                if cot == chuan_hoa["cot_loai"] and gia_tri not in (
                        set(chuan_hoa["loai_hop_le"]) | {chuan_hoa["gia_tri_khac"]}):
                    raise _loi(khoa, gia_tri, "phai la mot loai hop le hoac gia_tri_khac")
        
            def _kiem_tra_chuan_hoa(self) -> None:
                """Kiem tra muc chuan hoa danh muc: cot ten, cot loai, loai hop le, nhan khac."""
                muc = self._muc("chuan_hoa_danh_muc",
                                ("cot_ten", "cot_loai", "loai_hop_le", "gia_tri_khac"))
                self._danh_sach_chuoi("chuan_hoa_danh_muc.cot_ten", muc["cot_ten"], cho_phep_rong=True)
                self._chuoi("chuan_hoa_danh_muc.cot_loai", muc["cot_loai"])
                hop_le = self._danh_sach_chuoi("chuan_hoa_danh_muc.loai_hop_le", muc["loai_hop_le"])
                khac = self._chuoi("chuan_hoa_danh_muc.gia_tri_khac", muc["gia_tri_khac"])
                if khac in hop_le:
                    raise _loi("chuan_hoa_danh_muc.gia_tri_khac", khac,
                               "khong duoc trung voi mot loai hop le")
        
            def _kiem_tra_ban_ghi_trung(self) -> None:
                """Kiem tra khoa su kien va khoa xung dot cua buoc loai trung."""
                cac_khoa = ("khoa_su_kien", "khoa_xung_dot", "cot_thoi_gian", "cot_ma_ban_ghi")
                muc = self._muc("ban_ghi_trung", cac_khoa)
                thua = [k for k in muc if k not in cac_khoa]
                if thua:
                    raise _loi("ban_ghi_trung", list(muc),
                               f"khoa {thua} khong duoc dung (quy tac trung chi so khop chinh xac)")
                su_kien = self._danh_sach_chuoi("ban_ghi_trung.khoa_su_kien", muc["khoa_su_kien"])
                xung_dot = self._danh_sach_chuoi("ban_ghi_trung.khoa_xung_dot", muc["khoa_xung_dot"])
                cot_tg = self._chuoi("ban_ghi_trung.cot_thoi_gian", muc["cot_thoi_gian"])
                ma = self._chuoi("ban_ghi_trung.cot_ma_ban_ghi", muc["cot_ma_ban_ghi"])
                if cot_tg not in su_kien or cot_tg not in self._du_lieu["kieu_cot"]["thoi_gian"]:
                    raise _loi("ban_ghi_trung.cot_thoi_gian", cot_tg,
                               "phai la cot thoi gian va nam trong khoa_su_kien")
                thieu = [c for c in su_kien if c not in self._cot_da_biet()]
                if thieu:
                    raise _loi("ban_ghi_trung.khoa_su_kien", su_kien, f"cot {thieu} chua duoc khai bao")
                if ma in su_kien:
                    raise _loi("ban_ghi_trung.cot_ma_ban_ghi", ma,
                               "ma ban ghi khong duoc nam trong khoa su kien")
                if not set(xung_dot) < set(su_kien):
                    raise _loi("ban_ghi_trung.khoa_xung_dot", xung_dot,
                               "phai la tap con that su cua khoa_su_kien")
        
            def _kiem_tra_nghi_van_lap(self) -> None:
                """Kiem tra quy tac chuoi velocity lap va luoi khao sat do nhay."""
                muc = self._muc("nghi_van_lap", (
                    "bat", "toc_do", "khoang_cach_toi_da_giay", "thoi_luong_toi_thieu_phut",
                    "so_thoi_diem_toi_thieu", "luoi_khao_sat"))
                if not isinstance(muc["bat"], bool):
                    raise _loi("nghi_van_lap.bat", muc["bat"], "phai la true hoac false")
                mien = self._du_lieu["mien_gia_tri"].get(self._du_lieu["phan_tich"]["cot_toc_do"],
                                                         [None, None])
                toc_do = muc["toc_do"]
                if (not _la_so(toc_do) or (mien[0] is not None and toc_do < mien[0])
                        or (mien[1] is not None and toc_do > mien[1])):
                    raise _loi("nghi_van_lap.toc_do", toc_do, f"phai la so nam trong mien toc do {mien}")
                for khoa in ("khoang_cach_toi_da_giay", "thoi_luong_toi_thieu_phut"):
                    if not _la_so(muc[khoa]) or muc[khoa] <= 0:
                        raise _loi(f"nghi_van_lap.{khoa}", muc[khoa], "phai la so duong huu han")
                if not _la_so_nguyen(muc["so_thoi_diem_toi_thieu"]) or muc["so_thoi_diem_toi_thieu"] < 2:
                    raise _loi("nghi_van_lap.so_thoi_diem_toi_thieu", muc["so_thoi_diem_toi_thieu"],
                               "phai la so nguyen >= 2")
                if muc["thoi_luong_toi_thieu_phut"] * 60 < muc["khoang_cach_toi_da_giay"]:
                    raise _loi("nghi_van_lap.thoi_luong_toi_thieu_phut", muc["thoi_luong_toi_thieu_phut"],
                               "thoi luong toi thieu phai dai hon mot khoang cach toi da giua hai lan do")
                luoi = muc["luoi_khao_sat"]
                cap_luoi = (("khoang_cach_giay", "khoang_cach_toi_da_giay"),
                            ("thoi_luong_phut", "thoi_luong_toi_thieu_phut"),
                            ("so_thoi_diem", "so_thoi_diem_toi_thieu"))
                if not isinstance(luoi, dict):
                    raise _loi("nghi_van_lap.luoi_khao_sat", luoi, "phai la tu dien")
                for khoa_luoi, khoa_chon in cap_luoi:
                    gia_tri = luoi.get(khoa_luoi)
                    if (not isinstance(gia_tri, list) or not gia_tri
                            or not all(_la_so(v) and v > 0 for v in gia_tri)):
                        raise _loi(f"nghi_van_lap.luoi_khao_sat.{khoa_luoi}", gia_tri,
                                   "phai la danh sach so duong khac rong")
                    if muc[khoa_chon] not in gia_tri:
                        raise _loi(f"nghi_van_lap.{khoa_chon}", muc[khoa_chon],
                                   f"gia tri chon phai nam trong luoi_khao_sat.{khoa_luoi} {gia_tri}")
        
            def _kiem_tra_phan_tich(self) -> None:
                """Kiem tra nguong un tac, ten cot phan tich va nguong nhom du mau."""
                muc = self._muc("phan_tich", (
                    "nguong_un_tac", "cot_toc_do", "cot_cap_duong", "cot_loai_duong", "cot_ten_duong",
                    "cot_doan_duong", "nhom_du_mau", "toc_do_dang_nghi"))
                nguong = muc["nguong_un_tac"]
                if not _la_so(nguong) or nguong < 0:
                    raise _loi("phan_tich.nguong_un_tac", nguong, "phai la so huu han, khong am")
                cot = {k: self._chuoi(f"phan_tich.{k}", muc[k]) for k in (
                    "cot_toc_do", "cot_cap_duong", "cot_loai_duong", "cot_ten_duong", "cot_doan_duong")}
                for khoa in ("cot_toc_do", "cot_cap_duong", "cot_doan_duong"):
                    if cot[khoa] not in self._du_lieu["cot_bat_buoc"]:
                        raise _loi(f"phan_tich.{khoa}", cot[khoa], "phai nam trong cot_bat_buoc")
                for khoa in ("cot_loai_duong", "cot_ten_duong"):
                    if cot[khoa] not in self._cot_da_biet():
                        raise _loi(f"phan_tich.{khoa}", cot[khoa], "cot chua duoc khai bao")
                if cot["cot_doan_duong"] != self._du_lieu["nguon"]["trang_thai"]["khoa"]:
                    raise _loi("phan_tich.cot_doan_duong", cot["cot_doan_duong"],
                               "phai trung voi nguon.trang_thai.khoa (cot dinh danh doan duong)")
                nhom = muc["nhom_du_mau"]
                if not isinstance(nhom, dict):
                    raise _loi("phan_tich.nhom_du_mau", nhom, "phai la tu dien")
                for khoa in ("so_ban_ghi_toi_thieu", "so_doan_toi_thieu", "so_ngay_toi_thieu"):
                    if not _la_so_nguyen(nhom.get(khoa)) or nhom[khoa] <= 0:
                        raise _loi(f"phan_tich.nhom_du_mau.{khoa}", nhom.get(khoa),
                                   "phai la so nguyen duong")
                self._danh_sach_chuoi("phan_tich.nhom_du_mau.nhom_khong_xep_hang",
                                      nhom.get("nhom_khong_xep_hang"), cho_phep_rong=True)
                dang_nghi = muc["toc_do_dang_nghi"]
                if not isinstance(dang_nghi, list) or not all(_la_so(v) and v >= 0 for v in dang_nghi):
                    raise _loi("phan_tich.toc_do_dang_nghi", dang_nghi,
                               "phai la danh sach toc do khong am")
        
            def _kiem_tra_diem_nghen(self) -> None:
                """Kiem tra nguong doan du mau, so diem nghen va thu tu xep hang."""
                muc = self._muc("diem_nghen", (
                    "so_lan_do_toi_thieu", "so_ngay_toi_thieu", "so_khung_gio_toi_thieu", "so_diem_nghen",
                    "thu_tu_xep_hang"))
                for khoa in ("so_lan_do_toi_thieu", "so_ngay_toi_thieu", "so_khung_gio_toi_thieu",
                             "so_diem_nghen"):
                    if not _la_so_nguyen(muc[khoa]) or muc[khoa] <= 0:
                        raise _loi(f"diem_nghen.{khoa}", muc[khoa], "phai la so nguyen duong")
                if muc["so_khung_gio_toi_thieu"] > 24:
                    raise _loi("diem_nghen.so_khung_gio_toi_thieu", muc["so_khung_gio_toi_thieu"],
                               "khong vuot qua 24 gio")
                if muc["so_lan_do_toi_thieu"] < muc["so_ngay_toi_thieu"]:
                    raise _loi("diem_nghen.so_lan_do_toi_thieu", muc["so_lan_do_toi_thieu"],
                               "phai >= so_ngay_toi_thieu (moi ngay quan sat co it nhat mot lan do)")
                thu_tu = muc["thu_tu_xep_hang"]
                if not isinstance(thu_tu, list) or not thu_tu:
                    raise _loi("diem_nghen.thu_tu_xep_hang", thu_tu, "phai la danh sach [cot, giam|tang]")
                da_gap: set[str] = set()
                for cap in thu_tu:
                    if (not isinstance(cap, list) or len(cap) != 2 or cap[0] not in self.COT_XEP_HANG_DOAN
                            or cap[1] not in ("giam", "tang") or cap[0] in da_gap):
                        raise _loi("diem_nghen.thu_tu_xep_hang", cap,
                                   f"moi phan tu la [cot, giam|tang] khong lap, cot thuoc "
                                   f"{list(self.COT_XEP_HANG_DOAN)}")
                    da_gap.add(cap[0])
        
            def _kiem_tra_bieu_do(self) -> None:
                """Kiem tra dpi >= 150 va cac ma mau dang #RRGGBB."""
                muc = self._muc("bieu_do", ("dpi", "mau", "mau_phu", "mau_chu"))
                if not _la_so_nguyen(muc["dpi"]) or muc["dpi"] < 150:
                    raise _loi("bieu_do.dpi", muc["dpi"], "phai la so nguyen >= 150")
                mau = muc["mau"]
                if not isinstance(mau, list) or len(mau) < 2:
                    raise _loi("bieu_do.mau", mau, "can it nhat 2 ma mau")
                for khoa, gia_tri in [("mau", m) for m in mau] + [("mau_phu", muc["mau_phu"]),
                                                                  ("mau_chu", muc["mau_chu"])]:
                    if not isinstance(gia_tri, str) or not MAU_HEX.match(gia_tri):
                        raise _loi(f"bieu_do.{khoa}", gia_tri, "phai la ma mau dang #RRGGBB")