"""Kiem thu ham ve_bieu_do va bo bieu do khuyet tat."""

from pathlib import Path

import pandas as pd
import pytest
import yaml
from matplotlib.figure import Figure
from matplotlib.image import imread

from giao_thong import lam_sach, thong_ke_lam_sach, ve_bieu_do
from giao_thong.bieu_do import BoVeBieuDo, HinhCapDuong, HinhDiemNghen, HinhTuyenDuong
from giao_thong.cau_hinh import CauHinh
from giao_thong.lop_co_so import DuLieuRongError, ThieuCotError
from giao_thong.phan_tich import PhanTichTocDo


def test_ve_bieu_do_tao_tep_png(bang_sach: pd.DataFrame, tmp_path: Path) -> None:
    cac_tep = ve_bieu_do(bang_sach, tmp_path)
    assert [t.name.split("_")[0] for t in cac_tep] == ["h1", "h2", "h3", "h5"]
    for tep in cac_tep:
        assert tep.parent == tmp_path and tep.suffix == ".png"
        assert imread(tep).shape[1] >= 9 * 150  # rong 9 inch x 150 dpi


def test_ve_bieu_do_tao_thu_muc_chua_co(bang_sach: pd.DataFrame, tmp_path: Path) -> None:
    thu_muc = tmp_path / "a" / "b"
    cac_tep = ve_bieu_do(bang_sach, thu_muc)
    assert all(tep.is_file() for tep in cac_tep)


def test_ve_bieu_do_bang_rong(bang_sach: pd.DataFrame, tmp_path: Path) -> None:
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang_sach.iloc[0:0], tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_ve_bieu_do_thieu_cot_thoi_gian(bang_sach: pd.DataFrame, tmp_path: Path) -> None:
    with pytest.raises(ThieuCotError):
        ve_bieu_do(bang_sach.drop(columns=["updated_at"]), tmp_path)


def test_ve_bieu_do_khuyet_tat_du_sau_hinh(bang_tho: pd.DataFrame, bang_sach: pd.DataFrame,
                                          tmp_path: Path) -> None:
    thong_ke = thong_ke_lam_sach(bang_tho, bang_sach)
    bo_ve = BoVeBieuDo.cho_khuyet_tat(bang_tho, bang_sach, thong_ke, CauHinh.mac_dinh())
    assert len(bo_ve) == 4
    cac_tep = bo_ve.luu_tat_ca(tmp_path)
    assert [t.name.split("_")[0] for t in cac_tep] == ["h4", "h6", "h7", "h9"]


def test_ve_bieu_do_khi_khong_nhom_nao_du_mau(bang_sach: pd.DataFrame, tmp_path: Path) -> None:
    # bang mau chi co 7 dong: khong nhom/doan nao du mau, hinh van xuat kem thong bao
    cac_tep = ve_bieu_do(bang_sach.iloc[:2], tmp_path)
    assert all(tep.is_file() for tep in cac_tep)


def test_ve_bieu_do_khuyet_tat_bo_h6_h9_khi_khong_co_loi(tmp_path: Path) -> None:
    # du lieu khong co o sai kieu va khong co ban ghi trung -> khong sinh H6, H9
    tho = pd.DataFrame({
        "_id": [str(i) for i in range(6)],
        "updated_at": [f"2020-08-01T0{i}:00:00.000Z" for i in range(6)],
        "segment_id": ["1", "1", "2", "2", "3", "3"],
        "velocity": ["10", "20", "30", "1", "5", "40"],
        "street_level": ["1", "1", "2", "2", "3", "3"],
    })
    sau = lam_sach(tho)
    bo_ve = BoVeBieuDo.cho_khuyet_tat(tho, sau, thong_ke_lam_sach(tho, sau), CauHinh.mac_dinh())
    ten = [b.ten_tep.split("_")[0] for b in bo_ve]
    assert ten == ["h4", "h7"]


def test_ve_bieu_do_so_lieu_hinh_khop_bang(bang_sach: pd.DataFrame) -> None:
    # cot ty le un tac cua H1 phai bang dung bang thong ke theo cap duong
    cau_hinh = CauHinh.mac_dinh()
    phan_tich = PhanTichTocDo(bang_sach, cau_hinh)
    hinh = Figure()
    HinhCapDuong("h1.png", cau_hinh, phan_tich, "street_level").ve(hinh)
    cao = [khoi.get_height() for khoi in hinh.axes[1].patches]
    assert cao == phan_tich.thong_ke_nhom("street_level")["ty_le_un_tac_pt"].tolist()


def test_ve_bieu_do_diem_nghen_khop_top(tmp_path: Path) -> None:
    # hai doan du mau (2 lan do, 2 ngay): H3 ve dung ty le ngay un tac theo thu hang
    dong = [("2020-08-01 08:00", 1, 2), ("2020-08-02 09:00", 1, 30),
            ("2020-08-01 08:00", 2, 3), ("2020-08-02 09:00", 2, 4)]
    bang = pd.DataFrame({
        "updated_at": pd.to_datetime([d[0] for d in dong]).tz_localize("Asia/Ho_Chi_Minh"),
        "segment_id": pd.array([d[1] for d in dong], dtype="Int64"),
        "velocity": [float(d[2]) for d in dong],
        "street_level": pd.array([1] * 4, dtype="Int64"),
        "street_type": ["trunk"] * 4, "street_name": ["A"] * 4,
    })
    du_lieu = yaml.safe_load((Path(__file__).resolve().parents[1] / "cau_hinh.yaml")
                             .read_text(encoding="utf-8"))
    du_lieu["diem_nghen"].update(so_lan_do_toi_thieu=2, so_ngay_toi_thieu=2,
                                 so_khung_gio_toi_thieu=1)
    cau_hinh = CauHinh(du_lieu, thu_muc_goc=tmp_path)
    phan_tich = PhanTichTocDo(bang, cau_hinh)
    hinh = Figure()
    HinhDiemNghen("h3.png", cau_hinh, phan_tich).ve(hinh)
    rong = [khoi.get_width() for khoi in hinh.axes[0].patches]
    # ve tu duoi len: hang 2 (doan 1, 50%) o duoi, hang 1 (doan 2, 100%) o tren
    assert rong == [50.0, 100.0]
    assert phan_tich.diem_nghen()["segment_id"].tolist() == [2, 1]


def _bang_tuyen() -> pd.DataFrame:
    """Hai ten duong: X (2 doan, 3/4 ban ghi un tac) va Y (2 doan, 1/4)."""
    dong = [(1, "X", 2), (1, "X", 3), (2, "X", 4), (2, "X", 40),
            (3, "Y", 1), (3, "Y", 30), (4, "Y", 30), (4, "Y", 30)]
    return pd.DataFrame({
        "updated_at": pd.to_datetime([f"2020-08-0{1 + i % 2} 08:00" for i in range(8)])
        .tz_localize("Asia/Ho_Chi_Minh"),
        "segment_id": pd.array([d[0] for d in dong], dtype="Int64"),
        "velocity": [float(d[2]) for d in dong],
        "street_level": pd.array([1] * 8, dtype="Int64"),
        "street_type": ["trunk"] * 8, "street_name": [d[1] for d in dong],
    })


def test_ve_bieu_do_tuyen_duong_khop_bang(tmp_path: Path) -> None:
    du_lieu = yaml.safe_load((Path(__file__).resolve().parents[1] / "cau_hinh.yaml")
                             .read_text(encoding="utf-8"))
    du_lieu["phan_tich"]["tuyen_duong"].update(so_ban_ghi_toi_thieu=4, so_doan_toi_thieu=2)
    cau_hinh = CauHinh(du_lieu, thu_muc_goc=tmp_path)
    phan_tich = PhanTichTocDo(_bang_tuyen(), cau_hinh)
    hinh = Figure()
    HinhTuyenDuong("h5.png", cau_hinh, phan_tich).ve(hinh)
    # ve tu duoi len: Y (25%) o duoi, X (75%) o tren cung
    assert [k.get_width() for k in hinh.axes[0].patches] == [25.0, 75.0]
    chu = [t.get_text() for t in hinh.axes[0].texts]
    assert "3/4 · 2 đoạn · 2 ngày" in chu and "75,0%" in chu
    assert hinh.get_suptitle() == "2 tuyến đường có tỷ lệ ùn tắc cao nhất"


def test_ve_bieu_do_tuyen_duong_khong_ten_dat_nguong(tmp_path: Path) -> None:
    # nguong that (500 ban ghi, 5 doan): khong ten nao dat -> thong bao, khong ve thanh
    phan_tich = PhanTichTocDo(_bang_tuyen(), CauHinh.mac_dinh())
    tep = HinhTuyenDuong("h5_un_tac_theo_ten_duong.png", CauHinh.mac_dinh(), phan_tich).luu(
        tmp_path)
    assert tep.is_file()
    hinh = Figure()
    HinhTuyenDuong("h5.png", CauHinh.mac_dinh(), phan_tich).ve(hinh)
    assert len(hinh.axes[0].patches) == 0
    assert any("Không có tuyến đường nào" in t.get_text() for t in hinh.axes[0].texts)
