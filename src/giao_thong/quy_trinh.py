"""Lop dieu phoi bon giai doan cua chuong trinh va ghi tep tong hop ket qua."""

from __future__ import annotations

import json
import logging
import platform
import random
import time
from typing import Any, ClassVar

import numpy as np
import pandas as pd

from . import lam_sach, thong_ke_lam_sach, tra_loi_cau_hoi, ve_bieu_do
from .bieu_do import BoVeBieuDo
from .cau_hinh import CauHinh
from .lam_sach import DoLuongLoi
from .lop_co_so import TepKhongTonTaiError
from .nap import BoNapDuLieu
from .phan_tich import BangTruocSauLamSach, DoNhayNguongChuoi, PhanTichDoNhay

nhat_ky = logging.getLogger(__name__)


class QuyTrinh:
    """Chay tung giai doan nap, lam-sach, phan-tich, bieu-do; giao tiep qua tep trung gian.

    Giai doan sau doc ket qua cua giai doan truoc tu data/interim va data/processed.
    """

    GIAI_DOAN: ClassVar[tuple[str, ...]] = ("nap", "lam-sach", "phan-tich", "bieu-do")

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao quy trinh.

        Tham so:
            cau_hinh: cau hinh du an (cung la cau hinh ma sau ham cong khai dang dung).

        Tra ve:
            None.
        """
        self._cau_hinh = cau_hinh
        self._bat_dau = time.perf_counter()
        random.seed(cau_hinh.seed)
        np.random.seed(cau_hinh.seed)

    def _doc_bang(self, ten: str, giai_doan_truoc: str) -> pd.DataFrame:
        """Doc bang pickle trung gian; chua co tep thi bao TepKhongTonTaiError."""
        duong_dan = self._cau_hinh.duong_dan(ten)
        if not duong_dan.is_file():
            raise TepKhongTonTaiError(
                f"Chua co tep {self._cau_hinh.tuong_doi(duong_dan)}; "
                f"hay chay giai doan '{giai_doan_truoc}' truoc")
        return pd.read_pickle(duong_dan)

    def _ghi_json(self, ten: str, noi_dung: dict[str, Any]) -> None:
        """Ghi tu dien ra JSON UTF-8 (allow_nan=False)."""
        duong_dan = self._cau_hinh.duong_dan(ten)
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        noi_dung_json = json.dumps(noi_dung, ensure_ascii=False, indent=2, allow_nan=False)
        duong_dan.write_text(noi_dung_json, encoding="utf-8")

    def _doc_json(self, ten: str, giai_doan_truoc: str) -> dict[str, Any]:
        """Doc tep JSON trung gian; chua co tep thi bao TepKhongTonTaiError."""
        duong_dan = self._cau_hinh.duong_dan(ten)
        if not duong_dan.is_file():
            raise TepKhongTonTaiError(
                f"Chua co tep {self._cau_hinh.tuong_doi(duong_dan)}; "
                f"hay chay giai doan '{giai_doan_truoc}' truoc")
        return json.loads(duong_dan.read_text(encoding="utf-8"))

    def _ghi_bang(self, bang: pd.DataFrame, ten_tep: str) -> str:
        """Ghi bang ra CSV UTF-8 trong thu muc bang; tra ve duong dan tuong doi."""
        thu_muc = self._cau_hinh.duong_dan("bang")
        thu_muc.mkdir(parents=True, exist_ok=True)
        bang.to_csv(thu_muc / ten_tep, index=False, encoding="utf-8")
        return self._cau_hinh.tuong_doi(thu_muc / ten_tep)

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan theo ten.

        Tham so:
            giai_doan: mot trong GIAI_DOAN.

        Tra ve:
            None.
        """
        nhat_ky.info("=== Bat dau giai doan %s", giai_doan)
        {"nap": self.nap, "lam-sach": self.lam_sach, "phan-tich": self.phan_tich,
         "bieu-do": self.bieu_do}[giai_doan]()
        nhat_ky.info("=== Xong giai doan %s", giai_doan)

    def nap(self) -> None:
        """Nap va hop nhat du lieu tho, ghi bang hop nhat vao data/interim.

        Tham so:
            (khong co)

        Tra ve:
            None.
        """
        bo_nap = BoNapDuLieu(self._cau_hinh)
        df = bo_nap.nap(self._cau_hinh.duong_dan("raw"))
        duong_dan = self._cau_hinh.duong_dan("du_lieu_hop_nhat")
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        df.to_pickle(duong_dan)
        self._ghi_json("thong_tin_nguon", {
            "nguon_du_lieu": [
                {"ten": n.duong_dan.stem, "loai": n.loai,
                 "duong_dan": self._cau_hinh.tuong_doi(n.duong_dan)}
                for n in bo_nap.nguon_da_doc],
            "so_khoa_mo_coi": bo_nap.bo_hop_nhat.so_khoa_mo_coi,
            "so_doan_khong_co_ban_ghi": bo_nap.bo_hop_nhat.so_doan_khong_co_ban_ghi,
            "so_khoa_trai_thieu": bo_nap.bo_hop_nhat.so_khoa_trai_thieu,
            "so_doan_khoa_thieu": bo_nap.bo_hop_nhat.so_doan_khoa_thieu,
            "so_dong_doan_trung_tuong_duong": bo_nap.bo_hop_nhat.so_dong_doan_trung_tuong_duong,
        })
        nhat_ky.info("Nap: so dong vao %s, so dong ra %d, so dong bi loai 0 (ghep trai giu moi "
                     "dong trang thai; %d dong co khoa mo coi), ghi %s",
                     bo_nap.so_dong_moi_nguon, len(df),
                     bo_nap.bo_hop_nhat.so_khoa_mo_coi, self._cau_hinh.tuong_doi(duong_dan))

    def lam_sach(self) -> None:
        """Lam sach bang hop nhat, ghi bang sach, thong ke va bang khuyet tat.

        Tham so:
            (khong co)

        Tra ve:
            None.
        """
        truoc = self._doc_bang("du_lieu_hop_nhat", "nap")
        sau = lam_sach(truoc)
        thong_ke = thong_ke_lam_sach(truoc, sau)
        duong_dan = self._cau_hinh.duong_dan("du_lieu_sach")
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        sau.to_pickle(duong_dan)
        do_luong = DoLuongLoi(truoc, self._cau_hinh)
        do_luong.du_lieu_truoc_loc_lap.to_pickle(
            self._cau_hinh.duong_dan("du_lieu_sach_chua_loc_lap"))
        bang = [
            self._ghi_bang(do_luong.bang_loi_theo_cot(), "b3_khuyet_tat_theo_cot.csv"),
            self._ghi_bang(BangTruocSauLamSach(
                do_luong.bang_loi_theo_cot(), thong_ke, do_luong.chi_tiet, sau, len(truoc),
                self._cau_hinh).bang(), "b4_truoc_sau_lam_sach.csv"),
            self._ghi_bang(do_luong.bang_toc_do_dang_nghi(), "b5_toc_do_dang_nghi.csv"),
            self._ghi_bang(do_luong.bang_chuoi_nghi_van(), "b8_chuoi_lap_nghi_van.csv"),
            self._ghi_bang(do_luong.loai_lap_theo_nhom(), "b9_loai_lap_theo_nhom.csv"),
            self._ghi_bang(do_luong.so_dong_theo_buoc(), "b10_so_dong_theo_buoc.csv"),
        ]
        self._ghi_json("thong_ke_lam_sach", {
            "so_dong_tho": len(truoc), "so_dong_sach": len(sau),
            "thong_ke_lam_sach": thong_ke, "chi_tiet": do_luong.chi_tiet, "bang": bang,
        })
        nhat_ky.info("Lam sach: so dong vao %d, so dong ra %d, so dong bi loai %d (ly do: %s); "
                     "thong ke %s; so lieu bo sung %s", len(truoc), len(sau),
                     len(truoc) - len(sau), {k: v for k, v in do_luong.chi_tiet.items()
                                             if k.startswith("dong_bi_loai")},
                     thong_ke, do_luong.chi_tiet)

    def phan_tich(self) -> None:
        """Tong hop bang sach, tra loi cau hoi va kiem chung do on dinh, ghi bang ket qua.

        Tham so:
            (khong co)

        Tra ve:
            None.
        """
        sau = self._doc_bang("du_lieu_sach", "lam-sach")
        giu_toan_bo = self._doc_bang("du_lieu_sach_chua_loc_lap", "lam-sach")
        t = self._cau_hinh["phan_tich"]
        do_nhay = PhanTichDoNhay(sau, giu_toan_bo, self._cau_hinh)
        phan_tich = do_nhay.chinh
        tuyen = phan_tich.thong_ke_tuyen_duong()
        bang = [
            self._ghi_bang(phan_tich.thong_ke_nhom(t["cot_cap_duong"]).round(2),
                           "b1_thong_ke_theo_cap_duong.csv"),
            self._ghi_bang(phan_tich.thong_ke_nhom(t["cot_loai_duong"]).round(2),
                           "b2_thong_ke_theo_loai_duong.csv"),
            self._ghi_bang(phan_tich.thong_ke_doan().round(2), "b6_thong_ke_theo_doan.csv"),
            self._ghi_bang(phan_tich.diem_nghen().round(2), "b7_diem_nghen_top.csv"),
            self._ghi_bang(DoNhayNguongChuoi(giu_toan_bo, self._cau_hinh).bang_ket_qua(),
                           "b11_do_nhay_nguong_chuoi_lap.csv"),
            self._ghi_bang(phan_tich.bang_mat_can_doi(), "b12_mat_can_doi_mau.csv"),
            self._ghi_bang(phan_tich.phan_bo_do_phu_doan(), "b13_phan_bo_do_phu_doan.csv"),
            self._ghi_bang(phan_tich.kiem_tra_ngay_chi_phoi(), "b14_kiem_tra_ngay_chi_phoi.csv"),
            self._ghi_bang(do_nhay.bang_so_sanh_nhom(), "b15_so_sanh_kich_ban_nhom.csv"),
            self._ghi_bang(do_nhay.bang_so_sanh_diem_nghen(), "b16_do_nhay_diem_nghen.csv"),
            self._ghi_bang(tuyen, "b17_un_tac_theo_ten_duong.csv"),
        ]
        ket_qua = tra_loi_cau_hoi(sau)
        ket_qua.update({f"bo_sung_{k}": v for k, v in do_nhay.tom_tat().items()})
        ket_qua["tuyen_un_tac_cao_nhat"] = None if tuyen.empty else str(tuyen.at[0, "ten_duong"])
        ket_qua["ty_le_ban_ghi_un_tac_tuyen_cao_nhat_pt"] = (
            None if tuyen.empty else float(tuyen.at[0, "ty_le_ban_ghi_un_tac_pt"]))
        self._ghi_json("ket_qua_phan_tich", {"ket_qua": ket_qua, "bang": bang})
        nhat_ky.info("Phan tich: so dong vao %d, so dong bi loai 0 (chi tong hop), "
                     "ra %d bang; ket qua %s", len(sau), len(bang), ket_qua)

    def bieu_do(self) -> None:
        """Ve bieu do tra loi cau hoi, do nhay va khuyet tat, roi ghi ket_qua/tom_tat.json.

        Tham so:
            (khong co)

        Tra ve:
            None.
        """
        truoc = self._doc_bang("du_lieu_hop_nhat", "nap")
        sau = self._doc_bang("du_lieu_sach", "lam-sach")
        thong_ke = self._doc_json("thong_ke_lam_sach", "lam-sach")
        thu_muc = self._cau_hinh.duong_dan("hinh")
        hinh = ve_bieu_do(sau, thu_muc)
        hinh += BoVeBieuDo.cho_khuyet_tat(
            truoc, sau, thong_ke["thong_ke_lam_sach"], self._cau_hinh).luu_tat_ca(thu_muc)
        nhat_ky.info("Bieu do: so dong vao %d (tho) va %d (sach), so dong bi loai 0; ghi %d hinh "
                     "vao %s", len(truoc), len(sau), len(hinh), self._cau_hinh.tuong_doi(thu_muc))
        self.ghi_tom_tat([self._cau_hinh.tuong_doi(h) for h in hinh])

    def ghi_tom_tat(self, hinh: list[str]) -> None:
        """Gom ket qua cac giai doan thanh ket_qua/tom_tat.json.

        Tham so:
            hinh: danh sach duong dan tuong doi cua cac bieu do.

        Tra ve:
            None.
        """
        nguon = self._doc_json("thong_tin_nguon", "nap")
        thong_ke = self._doc_json("thong_ke_lam_sach", "lam-sach")
        phan_tich = self._doc_json("ket_qua_phan_tich", "phan-tich")
        tom_tat = {
            "nhom": str(self._cau_hinh["nhom"]),
            "thanh_vien": [str(m) for m in self._cau_hinh["thanh_vien"]],
            "cau_hoi": self._cau_hinh["cau_hoi"],
            "nguon_du_lieu": nguon["nguon_du_lieu"],
            "so_dong_tho": thong_ke["so_dong_tho"],
            "so_dong_sach": thong_ke["so_dong_sach"],
            "thong_ke_lam_sach": thong_ke["thong_ke_lam_sach"],
            "ket_qua": phan_tich["ket_qua"],
            "hinh": hinh,
            "bang": sorted(phan_tich["bang"] + thong_ke["bang"]),
            "seed": self._cau_hinh.seed,
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(time.perf_counter() - self._bat_dau, 1),
        }
        duong_dan = self._cau_hinh.duong_dan("tom_tat")
        noi_dung_json = json.dumps(tom_tat, ensure_ascii=False, indent=2, allow_nan=False)
        duong_dan.write_text(noi_dung_json, encoding="utf-8")
        nhat_ky.info("Ghi %s", self._cau_hinh.tuong_doi(duong_dan))
