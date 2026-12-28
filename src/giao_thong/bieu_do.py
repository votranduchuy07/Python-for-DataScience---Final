"""Ve bieu do ket qua phan tich va bieu do khuyet tat du lieu."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from typing import ClassVar
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator

from .cau_hinh import CauHinh
from .lam_sach import DoLuongLoi
from .phan_tich import PhanTichTocDo

nhat_ky = logging.getLogger(__name__)


def so_vn(so: int) -> str:
    """Viet so nguyen kieu Viet Nam, dau cham ngan hang nghin (vd 82.158)."""
    return f"{so:,}".replace(",", ".")


class BieuDo(ABC):
    """Mot bieu do luu ra mot tep PNG; lop con chi can viet cach ve."""

    kich_thuoc: tuple[float, float] = (9.0, 5.0)
    luoi: str = "both"
    KIEU_CHU: ClassVar[dict[str, object]] = {
        "font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 12.5,
        "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
        "legend.fontsize": 10, "figure.titlesize": 15, "text.color": "#000000",
        "axes.labelcolor": "#000000", "xtick.color": "#000000", "ytick.color": "#000000",
    }

    def __init__(self, ten_tep: str, cau_hinh: CauHinh) -> None:
        """Tao bieu do.

        Tham so:
            ten_tep: ten tep PNG, khong kem thu muc.
            cau_hinh: cau hinh chua muc 'bieu_do'.
        """
        self._ten_tep = ten_tep
        self._cau_hinh = cau_hinh
        self._kieu = cau_hinh["bieu_do"]

    @property
    def ten_tep(self) -> str:
        """Ten tep PNG cua bieu do."""
        return self._ten_tep

    @abstractmethod
    def ve(self, hinh: Figure) -> None:
        """Ve noi dung bieu do len hinh (Figure rong)."""

    def _trang_tri(self, truc: Axes) -> None:
        """Bo vien tren/phai, chu mau den, ke luoi nhe theo truc can luoi."""
        for canh in ("top", "right"):
            truc.spines[canh].set_visible(False)
        for canh in ("left", "bottom"):
            truc.spines[canh].set_color("#000000")
            truc.spines[canh].set_linewidth(0.8)
        truc.tick_params(colors="#000000")
        truc.title.set_color("#000000")
        truc.grid(axis=self.luoi, color="#808080", alpha=0.22, linewidth=0.8)
        truc.set_axisbelow(True)

    def _ghi_gia_tri(self, truc: Axes, cac_khoi: Iterable[Rectangle], nhan: list[str],
                     ngang: bool = False) -> None:
        """Ghi gia tri o cuoi thanh ngang hoac tren dau cot dung.

        Tham so:
            truc: truc chua cac cot.
            cac_khoi: cac hinh chu nhat cua cot / thanh.
            nhan: chu ghi cho tung cot, da dinh dang so.
            ngang: True neu la thanh ngang.
        """
        for khoi, chu in zip(cac_khoi, nhan):
            if ngang:
                truc.annotate(chu, (khoi.get_width(), khoi.get_y() + khoi.get_height() / 2),
                              xytext=(4, 0), textcoords="offset points", va="center",
                              fontsize=10)
            else:
                truc.annotate(chu, (khoi.get_x() + khoi.get_width() / 2, khoi.get_height()),
                              xytext=(0, 3), textcoords="offset points", ha="center",
                              fontsize=10)

    def _thong_bao(self, truc: Axes, noi_dung: str) -> None:
        """Ghi thong bao giua khung khi khong co du lieu hop le de ve."""
        truc.text(0.5, 0.5, noi_dung, transform=truc.transAxes, ha="center", va="center",
                  fontsize=10, color=self._kieu["mau_chu"], wrap=True)

    def luu(self, thu_muc: Path) -> Path:
        """Ve roi luu bieu do thanh PNG trong thu_muc (da ton tai); tra ve duong dan tep."""
        duong_dan = Path(thu_muc) / self.ten_tep
        with mpl.rc_context(self.KIEU_CHU):
            hinh = Figure(figsize=self.kich_thuoc, layout="constrained")
            self.ve(hinh)
            for truc in hinh.axes:
                self._trang_tri(truc)
            hinh.savefig(duong_dan, dpi=self._kieu["dpi"], facecolor="white")
        return duong_dan

    def __repr__(self) -> str:
        """Tra ve ten lop va ten tep PNG, dung khi ghi nhat ky."""
        return f"{type(self).__name__}('{self.ten_tep}')"


class HinhNhom(BieuDo):
    """Khung chung cho hinh so sanh theo nhom (cap / loai duong): van toc va un tac.

    Nhom duoc xep hang to mau chinh (van toc xanh, un tac cam), nhom thieu mau to xam.
    """

    luoi = "y"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo,
                 cot: str) -> None:
        """Tao bieu do so sanh theo mot cot nhom.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: PhanTichTocDo da nap du lieu sach.
            cot: cot nhom (cap duong hoac loai duong).
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich
        self._cot = cot
        self._bang = phan_tich.thong_ke_nhom(cot)

    def _mau_nhom(self, mau: str) -> list[str]:
        """Mau cho tung nhom: nhom duoc xep hang dung mau cho truoc, con lai mau xam."""
        return [mau if x else self._kieu["mau_phu"] for x in self._bang["duoc_xep_hang"]]

    def _chu_thich_xam(self, truc: Axes) -> None:
        """Them chu giai mau xam khi co nhom khong duoc xep hang."""
        if not self._bang["duoc_xep_hang"].all():
            truc.legend(handles=[Patch(color=self._kieu["mau_phu"],
                                       label="Thiếu mẫu hoặc chỉ mô tả (không xếp hạng)")],
                        frameon=False, loc="lower right")

    def _ghi_chu_duoi(self, hinh: Figure) -> None:
        """Ghi duoi hinh dieu kien du mau (doc tu YAML) va quy uoc un tac."""
        nhom = self._cau_hinh["phan_tich"]["nhom_du_mau"]
        chi_mo_ta = ", ".join(nhom["nhom_khong_xep_hang"])
        hinh.supxlabel(
            f"Ùn tắc: velocity < {self._phan_tich.nguong_un_tac:g} km/h (đúng "
            f"{self._phan_tich.nguong_un_tac:g} km/h không tính); tỷ lệ tính trên bản ghi đo, "
            "không phải thời gian. n = số bản ghi.\n"
            f"Đủ mẫu để xếp hạng: ≥ {so_vn(nhom['so_ban_ghi_toi_thieu'])} bản ghi, ≥ "
            f"{nhom['so_doan_toi_thieu']} đoạn, ≥ {nhom['so_ngay_toi_thieu']} ngày"
            + (f"; nhóm '{chi_mo_ta}' chỉ mô tả." if chi_mo_ta else "."), fontsize=10)
        

class HinhCapDuong(HinhNhom):
    """Hai cot dung canh nhau theo cap duong: van toc trung vi (xanh) va ty le un tac (cam)."""

    kich_thuoc = (12.0, 5.6)

    def ve(self, hinh: Figure) -> None:
        """Ve trung vi van toc va ty le un tac theo cap duong, cap tang dan."""
        trai, phai = hinh.subplots(1, 2)
        bang = self._bang
        x = np.arange(len(bang))
        nhan = [f"Cấp {k}\nn = {so_vn(int(n))}"
                for k, n in zip(bang[self._cot], bang["so_ban_ghi"])]
        for truc, cot, mau, dinh_dang, tieu_de, nhan_truc in (
                (trai, "toc_do_trung_vi", self._kieu["mau"][0], "{:g}", "Vận tốc trung vị",
                 "Vận tốc trung vị (km/h)"),
                (phai, "ty_le_un_tac_pt", self._kieu["mau"][1], "{:.2f}%",
                 "Tỷ lệ bản ghi ùn tắc", "Tỷ lệ bản ghi ùn tắc (%)")):
            cac_cot = truc.bar(x, bang[cot], width=0.6, color=self._mau_nhom(mau))
            self._ghi_gia_tri(truc, cac_cot,
                              [dinh_dang.format(v).replace(".", ",") for v in bang[cot]])
            truc.set_xticks(x, nhan)
            truc.set_ylim(0, max(float(bang[cot].max()), 1) * 1.15)
            truc.set_xlabel("Cấp đường (street_level, mã từ nguồn)")
            truc.set_ylabel(nhan_truc)
            truc.set_title(tieu_de)
        self._chu_thich_xam(phai)
        hinh.suptitle("Vận tốc và tỷ lệ ùn tắc theo cấp đường")
        self._ghi_chu_duoi(hinh)


class HinhLoaiDuong(HinhNhom):
    """Hai thanh ngang chung truc theo loai duong: van toc trung vi (xanh) va ty le un tac (cam)."""

    kich_thuoc = (13.0, 7.2)
    luoi = "x"

    def ve(self, hinh: Figure) -> None:
        """Ve theo loai duong: nhom du mau xep theo trung vi tang dan, nhom thieu mau o cuoi."""
        trai, phai = hinh.subplots(1, 2, sharey=True)
        thu_tu = ["toc_do_trung_vi", self._cot]
        bang = pd.concat([self._bang[self._bang["duoc_xep_hang"]].sort_values(thu_tu),
                          self._bang[~self._bang["duoc_xep_hang"]].sort_values(thu_tu)])
        self._bang = bang
        y = np.arange(len(bang))
        nhan = [f"{k} (n = {so_vn(int(n))})" for k, n in zip(bang[self._cot], bang["so_ban_ghi"])]
        for truc, cot, mau, dinh_dang, tieu_de, nhan_truc in (
                (trai, "toc_do_trung_vi", self._kieu["mau"][0], "{:g}", "Vận tốc trung vị",
                 "Vận tốc trung vị (km/h)"),
                (phai, "ty_le_un_tac_pt", self._kieu["mau"][1], "{:.2f}%",
                 "Tỷ lệ bản ghi ùn tắc", "Tỷ lệ bản ghi ùn tắc (%)")):
            cac_thanh = truc.barh(y, bang[cot], height=0.6, color=self._mau_nhom(mau))
            self._ghi_gia_tri(truc, cac_thanh,
                              [dinh_dang.format(v).replace(".", ",") for v in bang[cot]],
                              ngang=True)
            truc.set_xlim(0, max(float(bang[cot].max()), 1) * 1.2)
            truc.set_xlabel(nhan_truc)
            truc.set_title(tieu_de)
        trai.set_yticks(y, nhan)
        trai.invert_yaxis()
        trai.set_ylabel("Loại đường (street_type đã chuẩn hoá)")
        self._chu_thich_xam(phai)
        hinh.suptitle("Vận tốc và tỷ lệ ùn tắc theo loại đường")
        self._ghi_chu_duoi(hinh)

class HinhDiemNghen(BieuDo):
    """Thanh ngang ty le ngay co un tac cua cac diem nghen, theo thu hang."""

    kich_thuoc = (11.0, 6.4)
    luoi = "x"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo) -> None:
        """Tao bieu do diem nghen.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: PhanTichTocDo da nap du lieu sach.
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich

    def ve(self, hinh: Figure) -> None:
        """Ve ty le ngay co un tac cua Top diem nghen, hang 1 o tren cung.

        Nhan tren thanh ghi ty le va so ngay un tac / so ngay quan sat; chu thich duoi hinh
        lay nguong do phu tu muc 'diem_nghen'.
        """
        truc = hinh.subplots()
        top = self._phan_tich.diem_nghen().sort_values("hang").iloc[::-1]
        cot_doan = self._cau_hinh["phan_tich"]["cot_doan_duong"]
        nguong = self._cau_hinh["diem_nghen"]
        if top.empty:
            self._thong_bao(truc, "Không có đoạn đủ mẫu nào có ngày ùn tắc")
        else:
            nhan = [f"{int(h)}. {t} (ID {int(m)})"
                    for h, t, m in zip(top["hang"], top["ten_duong"], top[cot_doan])]
            thanh = truc.barh(nhan, top["ty_le_ngay_un_tac_pt"], height=0.6,
                              color=self._kieu["mau"][1])
            self._ghi_gia_tri(truc, thanh, [
                f"{v:.1f}%".replace(".", ",") + f" ({int(c)}/{int(n)} ngày)"
                for v, c, n in zip(top["ty_le_ngay_un_tac_pt"], top["so_ngay_co_un_tac"],
                                   top["so_ngay"])], ngang=True)
        truc.set_xlim(0, 135)
        truc.set_xticks(range(0, 101, 20))
        truc.set_xlabel("Tỷ lệ ngày có ùn tắc (%)")
        truc.set_ylabel("Đoạn đường (hạng. tên, segment_id)")
        hinh.suptitle(f"{len(top)} đoạn đường có dấu hiệu ùn tắc thường xuyên")
        so_du_mau = int(self._phan_tich.thong_ke_doan()["du_mau"].sum())
        hinh.supxlabel(
            f"Đoạn đủ mẫu: ≥ {nguong['so_lan_do_toi_thieu']} lần đo, ≥ "
            f"{nguong['so_ngay_toi_thieu']} ngày, ≥ {nguong['so_khung_gio_toi_thieu']} khung giờ "
            f"({so_vn(so_du_mau)} đoạn đủ mẫu).\n"
            "Xếp hạng theo tỷ lệ ngày có ùn tắc; hoà thì theo các tiêu chí phụ trong "
            "cau_hinh.yaml.", fontsize=10)

class HinhTuyenDuong(BieuDo):
    """Thanh ngang ty le ban ghi un tac cua cac tuyen (gop doan theo ten duong)."""

    kich_thuoc = (11.5, 6.4)
    luoi = "x"
    MAU_CHU_PHU: ClassVar[str] = "#595959"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo) -> None:
        """Tao bieu do tuyen duong.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: PhanTichTocDo da nap du lieu sach.
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich

    def ve(self, hinh: Figure) -> None:
        """Ve Top tuyen theo ty le ban ghi un tac, cao nhat o tren cung.

        Khong tuyen nao dat nguong thi ghi thong bao giua khung, giong cac hinh khac.
        """
        truc = hinh.subplots()
        bang = self._phan_tich.thong_ke_tuyen_duong().iloc[::-1]
        nguong = self._cau_hinh["phan_tich"]["tuyen_duong"]
        if bang.empty:
            self._thong_bao(truc, "Không có tuyến đường nào đạt ngưỡng số bản ghi và số đoạn")
        else:
            thanh = truc.barh(bang["ten_duong"], bang["ty_le_ban_ghi_un_tac_pt"], height=0.6,
                              color=self._kieu["mau"][1])
            self._ghi_gia_tri(truc, thanh, [
                f"{v:.1f}%".replace(".", ",") for v in bang["ty_le_ban_ghi_un_tac_pt"]],
                ngang=True)
            for vi_tri, (_, d) in enumerate(bang.iterrows()):
                truc.text(1.02, vi_tri, f"{so_vn(int(d['so_lan_un_tac']))}/"
                          f"{so_vn(int(d['so_lan_do']))} · {so_vn(int(d['so_doan']))} đoạn · "
                          f"{so_vn(int(d['so_ngay']))} ngày",
                          transform=truc.get_yaxis_transform(), va="center", fontsize=10,
                          color=self.MAU_CHU_PHU)
        truc.set_xlim(0, 112)
        truc.set_xticks(range(0, 101, 20))
        truc.set_xlabel("Tỷ lệ bản ghi ùn tắc (%)")
        truc.set_ylabel("Tên tuyến đường")
        truc.set_title(f"Gộp các đoạn theo tên đường đã chuẩn hoá · ≥ "
                       f"{so_vn(nguong['so_ban_ghi_toi_thieu'])} bản ghi và ≥ "
                       f"{nguong['so_doan_toi_thieu']} đoạn mỗi tuyến")
        hinh.suptitle(f"{len(bang)} tuyến đường có tỷ lệ ùn tắc cao nhất")
        hinh.supxlabel(
            f"Ùn tắc: velocity < {self._phan_tich.nguong_un_tac:g} km/h. Tỷ lệ = bản ghi ùn tắc / "
            "tổng bản ghi của tuyến; đoạn được đo nhiều có trọng số lớn hơn;\n"
            "không đại diện tỷ lệ thời gian ùn tắc.", fontsize=10)


# ------------------------------------------------------------- bieu do khuyet tat


class HinhLoi(BieuDo):
    """Bieu do khuyet tat du lieu: giu bo do luong loi, bang sach va thong ke lam sach."""

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, do_luong: DoLuongLoi,
                 sau: pd.DataFrame, thong_ke: dict[str, int]) -> None:
        """Tao bieu do khuyet tat.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            do_luong: DoLuongLoi da tinh tren bang tho.
            sau: bang da lam sach.
            thong_ke: ket qua thong_ke_lam_sach.
        """
        super().__init__(ten_tep, cau_hinh)
        self._cau_hinh = cau_hinh
        self._do_luong = do_luong
        self._sau = sau
        self._thong_ke = thong_ke

    def _ghi_so(self, truc: Axes, cac_cot: Iterable[Rectangle],
                ngang: bool = False) -> None:
        """Ghi gia tri (dau cham ngan hang nghin) o dau moi cot; ngang=True cho thanh ngang."""
        for khoi in cac_cot:
            gia_tri = khoi.get_width() if ngang else khoi.get_height()
            if ngang:
                truc.annotate(f"{gia_tri:,.0f}".replace(",", "."),
                              (gia_tri, khoi.get_y() + khoi.get_height() / 2),
                              xytext=(3, 0), textcoords="offset points", va="center",
                              fontsize=10,
                              color=self._kieu["mau_chu"])
            else:
                truc.annotate(f"{gia_tri:,.0f}".replace(",", "."),
                              (khoi.get_x() + khoi.get_width() / 2, gia_tri),
                              xytext=(0, 3), textcoords="offset points", ha="center",
                              fontsize=10,
                              color=self._kieu["mau_chu"])


class HinhLoiTongQuan(HinhLoi):
    """Khuyet tat trong du lieu tho, chia hai khung theo don vi: o va dong.

    Khung trai (o): gia tri thieu, ngoai mien (lay tu B3), danh muc chua chuan hoa va sai kieu.
    Khung phai (dong): ban ghi trung va chuoi lap nghi van. Chi doc so da tinh. Muc bang 0 khong
    ve cot ma ghi o chu thich; khung khong con cot nao thi bo.
    """

    kich_thuoc = (12.5, 6.15)
    luoi = "y"
    RONG_COT: ClassVar[float] = 0.5
    INCH_MOI_COT: ClassVar[float] = 1.9
    INCH_LE: ClassVar[float] = 1.8

    def _ve_cot(self, truc: Axes, cac_cot: list[tuple[str, str, int, str]]) -> None:
        """Ve cac cot cung be ngang RONG_COT va ghi so tren moi cot.

        Tham so:
            truc: truc can ve.
            cac_cot: danh sach (khoa, nhan, gia tri > 0, mau) theo thu tu tu trai sang.
        """
        for vi_tri, (_, _, gia_tri, mau) in enumerate(cac_cot):
            khoi = truc.bar(vi_tri, gia_tri, width=self.RONG_COT, color=mau)
            truc.bar_label(khoi, labels=[so_vn(gia_tri)], padding=3, fontweight="bold")
        truc.set_xticks(range(len(cac_cot)), [n for _, n, _, _ in cac_cot])
        truc.set_xlim(-0.5, len(cac_cot) - 0.5)

    def ve(self, hinh: Figure) -> None:
        """Ve so khuyet tat cua du lieu tho tren hai khung cung thang do.

        Muc bang 0 khong ve, chi ghi o chu thich. Do rong moi khung ti le voi so cot cua no nen
        moi cot tren anh rong bang nhau.
        """
        bang = self._do_luong.bang_loi_theo_cot()
        chi_tiet = self._do_luong.chi_tiet
        xanh, xam = self._kieu["mau"][0], self._kieu["mau_phu"]
        toc_do_lap = self._cau_hinh["nghi_van_lap"]["toc_do"]
        cot_o = [("thieu", "Giá trị thiếu", int(bang["so_o_thieu_tho"].sum()), xanh),
                 ("ngoai_mien", "Ngoài miền", int(bang["so_o_ngoai_mien"].sum()), xanh),
                 ("danh_muc", "Danh mục\nchưa chuẩn hoá",
                  int(self._thong_ke["danh_muc_chuan_hoa"]), xanh),
                 ("kieu_sai", "Sai kiểu", int(self._thong_ke["kieu_sai"]), xanh)]
        cot_dong = [("trung", "Bản ghi trùng", int(self._thong_ke["ban_ghi_trung"]), xanh),
                    ("chuoi_lap", f"Chuỗi lặp {toc_do_lap:g} km/h\nnghi vấn",
                     int(chi_tiet["dong_loai_chuoi_lap"]), xam)]
        an = [f"{n.replace(chr(10), ' ')} = 0" for _, n, v, _ in cot_o + cot_dong if v == 0]
        cac_khung = [(cot, ten) for cot, ten in (
            ([c for c in cot_o if c[2] > 0], "o"),
            ([c for c in cot_dong if c[2] > 0], "dong")) if cot]
        if not cac_khung:
            self._thong_bao(hinh.subplots(), "Không có khuyết tật nào khác 0 trong dữ liệu thô")
            return

        tong_cot = sum(len(cot) for cot, _ in cac_khung)
        cac_truc = hinh.subplots(1, len(cac_khung), squeeze=False, sharey=True,
                                 width_ratios=[len(cot) for cot, _ in cac_khung])[0]
        lon_nhat = max(v for cot, _ in cac_khung for _, _, v, _ in cot)
        cac_truc[0].set_ylim(0, lon_nhat * 1.155)
        cac_truc[0].yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        cac_truc[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: so_vn(int(v))))
        cac_truc[0].set_ylabel("Số lượng")
        for truc, (cot, ten) in zip(cac_truc, cac_khung):
            self._ve_cot(truc, cot)
            if ten == "o":
                truc.set_title("Đơn vị: ô")
                giu_nguyen = bang[(bang["cach_xu_ly_thieu"] == "giu_nguyen")
                                  & (bang["so_o_thieu_tho"] > 0)]
                vi_tri = [k for k, c in enumerate(cot) if c[0] == "thieu"]
                if not giu_nguyen.empty and vi_tri:
                    ghi_chu = "; ".join(f"{c}: {so_vn(int(n))} (giữ nguyên)" for c, n in
                                        zip(giu_nguyen["cot"], giu_nguyen["so_o_thieu_tho"]))
                    truc.annotate(ghi_chu, (vi_tri[0], 0), xycoords=("data", "axes fraction"),
                                  xytext=(0, -32), textcoords="offset points", ha="center",
                                  va="top", fontsize=9)
            else:
                truc.set_title("Đơn vị: dòng")

        chu_thich = (f"Giá trị thiếu = ô trống sẵn, không gồm "
                     f"{so_vn(int(bang['so_o_ngoai_mien'].sum()))} ô ngoài miền.")
        if an:
            chu_thich += " " + ", ".join(an) + " (không vẽ)."
        cao = self.kich_thuoc[1]
        hinh.set_size_inches(self.INCH_MOI_COT * tong_cot + self.INCH_LE, cao)
        hinh.set_layout_engine(None)
        hinh.subplots_adjust(left=0.10, right=0.985, bottom=0.22, top=0.86,
                             wspace=0.06)
        tam = 0.54
        hinh.suptitle(f"Khuyết tật trong dữ liệu thô ({so_vn(self._do_luong.so_dong)} dòng sau "
                      "hợp nhất, trước mọi bước xử lý)", x=tam, y=0.975, fontsize=13)
        hinh.legend(handles=[Patch(color=xanh, label="Khuyết tật theo đề"),
                             Patch(color=xam, label="Thống kê bổ sung")],
                    frameon=False, ncols=2, loc="lower center", bbox_to_anchor=(tam, 0.068))
        hinh.text(tam, 0.025, chu_thich, ha="center", va="bottom", fontsize=9)


class BoVeBieuDo:
    """Giu danh sach bieu do va luu tat ca vao mot thu muc."""

    def __init__(self, cac_bieu_do: list[BieuDo]) -> None:
        """Tao bo ve tu danh sach bieu do, theo thu tu luu."""
        self._cac_bieu_do = list(cac_bieu_do)

    @classmethod
    def cho_ket_qua(cls, df: pd.DataFrame, cau_hinh: CauHinh) -> BoVeBieuDo:
        """Tao bo bieu do tra loi cau hoi (h1, h2, h3, h5) tu bang da lam sach.

        Ngoai le:
            DuLieuRongError, ThieuCotError: nhu PhanTichTocDo.
        """
        phan_tich = PhanTichTocDo(df, cau_hinh)
        t = cau_hinh["phan_tich"]
        return cls([
            HinhCapDuong("h1_toc_do_un_tac_theo_cap_duong.png", cau_hinh, phan_tich,
                         t["cot_cap_duong"]),
            HinhLoaiDuong("h2_toc_do_un_tac_theo_loai_duong.png", cau_hinh, phan_tich,
                          t["cot_loai_duong"]),
            HinhDiemNghen("h3_diem_nghen_top.png", cau_hinh, phan_tich),
            HinhTuyenDuong("h5_un_tac_theo_ten_duong.png", cau_hinh, phan_tich),
        ])

    @classmethod
    def cho_khuyet_tat(cls, truoc: pd.DataFrame, sau: pd.DataFrame,
                       thong_ke: dict[str, int], cau_hinh: CauHinh) -> BoVeBieuDo:
        """Tao bo bieu do khuyet tat du lieu (h4).

        Tham so:
            truoc: bang du lieu tho.
            sau: bang da lam sach.
            thong_ke: ket qua thong_ke_lam_sach(truoc, sau).
            cau_hinh: cau hinh du an.
        """
        do_luong = DoLuongLoi(truoc, cau_hinh)
        cac_lop = [
            ("h4_loi_tong_quan.png", HinhLoiTongQuan, True),
        ]
        cac_hinh: list[BieuDo] = [lop(ten, cau_hinh, do_luong, sau, thong_ke)
                                  for ten, lop, can_ve in cac_lop if can_ve]
        return cls(cac_hinh)

    def __len__(self) -> int:
        """Tra ve so bieu do trong bo."""
        return len(self._cac_bieu_do)

    def __iter__(self) -> Iterator[BieuDo]:
        """Duyet cac bieu do theo thu tu luu."""
        return iter(self._cac_bieu_do)

    def luu_tat_ca(self, thu_muc: str | Path) -> list[Path]:
        """Luu moi bieu do vao thu_muc (tao moi neu chua co); tra ve cac duong dan PNG."""
        thu_muc = Path(thu_muc)
        thu_muc.mkdir(parents=True, exist_ok=True)
        cac_tep = []
        for bieu_do in self:
            cac_tep.append(bieu_do.luu(thu_muc))
            nhat_ky.info("Luu bieu do %r", bieu_do)
        return cac_tep


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi tu bang da lam sach va luu vao thu_muc_ra.

    Tham so:
        df: bang da lam sach.
        thu_muc_ra: thu muc ghi PNG, tao moi neu chua co.

    Tra ve:
        Danh sach duong dan cac tep PNG da ghi.

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi df thieu cot toc do hoac thoi gian.
    """
    return BoVeBieuDo.cho_ket_qua(df, CauHinh.mac_dinh()).luu_tat_ca(thu_muc_ra)


