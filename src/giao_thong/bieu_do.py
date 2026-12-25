"""Lop va ham ve bieu do: bieu do ket qua phan tich va bieu do khuyet tat du lieu."""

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
    """Dinh dang so nguyen theo kieu Viet Nam (dau cham ngan cach hang nghin), vd 82.158.

    Tham so:
        so: so nguyen.

    Tra ve:
        Chuoi da dinh dang.
    """
    return f"{so:,}".replace(",", ".")


class BieuDo(ABC):
    """Mot bieu do luu ra mot tep PNG; lop con chi can cai dat cach ve len hinh."""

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

        Tra ve:
            None.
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
        """Ve noi dung bieu do len hinh.

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
        """

    def _trang_tri(self, truc: Axes) -> None:
        """Bo vien tren/phai, chu den, luoi nhe (alpha 0,22) theo thuoc tinh luoi."""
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
        """Ghi nhan gia tri o cuoi thanh ngang hoac tren dau cot dung.

        Tham so:
            truc: truc chua cac cot.
            cac_khoi: cac hinh chu nhat cua cot / thanh.
            nhan: chuoi ghi cho tung cot (da dinh dang so kieu Viet Nam).
            ngang: True neu la thanh ngang.

        Tra ve:
            None.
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
        """Ghi thong bao giua khung hinh khi khong co du lieu hop le de ve."""
        truc.text(0.5, 0.5, noi_dung, transform=truc.transAxes, ha="center", va="center",
                  fontsize=10, color=self._kieu["mau_chu"], wrap=True)

    def luu(self, thu_muc: Path) -> Path:
        """Ve va luu bieu do thanh tep PNG.

        Tham so:
            thu_muc: thu muc dich (phai ton tai).

        Tra ve:
            Duong dan tep PNG vua ghi.
        """
        duong_dan = Path(thu_muc) / self.ten_tep
        with mpl.rc_context(self.KIEU_CHU):
            hinh = Figure(figsize=self.kich_thuoc, layout="constrained")
            self.ve(hinh)
            for truc in hinh.axes:
                self._trang_tri(truc)
            hinh.savefig(duong_dan, dpi=self._kieu["dpi"], facecolor="white")
        return duong_dan

    def __repr__(self) -> str:
        """Chuoi mo ta bieu do, dung trong nhat ky.

        Tra ve:
            Ten lop va ten tep PNG.
        """
        return f"{type(self).__name__}('{self.ten_tep}')"


class HinhNhom(BieuDo):
    """Lop chung cho hinh so sanh theo nhom (cap duong / loai duong): hai khung van toc va un tac.

    Nhom duoc xep hang to mau chinh (van toc xanh, un tac cam); nhom thieu mau hoac chi mo ta to
    mau xam o ca hai khung.
    """

    luoi = "y"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo,
                 cot: str) -> None:
        """Tao bieu do so sanh theo mot cot nhom.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: doi tuong PhanTichTocDo da nap du lieu sach.
            cot: ten cot nhom (cap duong hoac loai duong).

        Tra ve:
            None.
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich
        self._cot = cot
        self._bang = phan_tich.thong_ke_nhom(cot)

    def _mau_nhom(self, mau: str) -> list[str]:
        """Mau tung nhom: nhom duoc xep hang dung mau cho truoc, nhom con lai mau xam."""
        return [mau if x else self._kieu["mau_phu"] for x in self._bang["duoc_xep_hang"]]

    def _chu_thich_xam(self, truc: Axes) -> None:
        """Them chu giai mau xam khi co nhom khong duoc xep hang."""
        if not self._bang["duoc_xep_hang"].all():
            truc.legend(handles=[Patch(color=self._kieu["mau_phu"],
                                       label="Thiếu mẫu hoặc chỉ mô tả (không xếp hạng)")],
                        frameon=False, loc="lower right")

    def _ghi_chu_duoi(self, hinh: Figure) -> None:
        """Ghi chu dieu kien du mau (doc tu YAML) va quy uoc un tac duoi hinh."""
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
    """Hai cot dung canh nhau: van toc trung vi (xanh) va ty le ban ghi un tac (cam) theo cap."""

    kich_thuoc = (12.0, 5.6)

    def ve(self, hinh: Figure) -> None:
        """Ve trung vi van toc va ty le ban ghi un tac theo cap duong (cap tang dan).

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
        """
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
    """Hai thanh ngang chung truc tung: van toc trung vi (xanh) va ty le un tac (cam) theo loai."""

    kich_thuoc = (13.0, 7.2)
    luoi = "x"

    def ve(self, hinh: Figure) -> None:
        """Ve theo loai duong: nhom du mau theo trung vi tang dan, nhom thieu mau o cuoi.

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
        """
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
    """Thanh ngang ty le ngay co un tac cua cac doan diem nghen, theo thu hang theo doan."""

    kich_thuoc = (11.0, 6.4)
    luoi = "x"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo) -> None:
        """Tao bieu do diem nghen.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: doi tuong PhanTichTocDo da nap du lieu sach.

        Tra ve:
            None.
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich

    def ve(self, hinh: Figure) -> None:
        """Ve ty le ngay co un tac cua Top diem nghen theo cot hang (hang 1 o tren cung).

        Khong hien so lieu theo ban ghi. Nhan tren thanh: ty le ngay va so ngay co un tac /
        so ngay quan sat; chu thich duoi hinh doc nguong do phu tu muc 'diem_nghen'.

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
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
    """Thanh ngang ty le ban ghi un tac cua cac tuyen (gop doan theo ten duong da chuan hoa)."""

    kich_thuoc = (11.5, 6.4)
    luoi = "x"
    MAU_CHU_PHU: ClassVar[str] = "#595959"

    def __init__(self, ten_tep: str, cau_hinh: CauHinh, phan_tich: PhanTichTocDo) -> None:
        """Tao bieu do tuyen duong.

        Tham so:
            ten_tep: ten tep PNG.
            cau_hinh: cau hinh du an.
            phan_tich: doi tuong PhanTichTocDo da nap du lieu sach.

        Tra ve:
            None.
        """
        super().__init__(ten_tep, cau_hinh)
        self._phan_tich = phan_tich

    def ve(self, hinh: Figure) -> None:
        """Ve Top tuyen theo ty le ban ghi un tac (cao nhat o tren cung) kem co mau tung tuyen.

        Khi khong ten nao dat nguong, ghi thong bao giua khung (nhu cac hinh khac).

        Tham so:
            hinh: doi tuong Figure rong.

        Tra ve:
            None.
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
        truc.set_title(f"Gộp các đoạn theo tên đường đã chuẩn hoá · ≥ "
                       f"{so_vn(nguong['so_ban_ghi_toi_thieu'])} bản ghi và ≥ "
                       f"{nguong['so_doan_toi_thieu']} đoạn mỗi tuyến")
        hinh.suptitle(f"{len(bang)} tuyến đường có tỷ lệ ùn tắc cao nhất")
        hinh.supxlabel(
            f"Ùn tắc: velocity < {self._phan_tich.nguong_un_tac:g} km/h. Tỷ lệ = bản ghi ùn tắc / "
            "tổng bản ghi của tuyến; đoạn được đo nhiều có trọng số lớn hơn;\n"
            "không đại diện tỷ lệ thời gian ùn tắc.", fontsize=10)


