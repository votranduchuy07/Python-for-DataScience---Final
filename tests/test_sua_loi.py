"""Kiem thu cac loi da sua: doc so chat che, hop nhat khoa doan duong, ban sao sau loc,
xu ly thieu khi khong tinh duoc trung vi. Dap an tinh tay ghi trong tung ham (DAP_AN.md muc 5).
"""

import logging
import warnings

import pandas as pd
import pytest

from giao_thong import lam_sach, thong_ke_lam_sach
from giao_thong.cau_hinh import CauHinh
from giao_thong.lam_sach import BoLamSach, ChuyenKieuDuLieu
from giao_thong.lop_co_so import XungDotKhoaError
from giao_thong.nap import HopNhatNguon

KM_H = ("km/h",)


# ------------------------------------------------------------ doc so chat che


@pytest.mark.parametrize("chuoi", ["20 mph", "abc1xyz", "10-20", "inf", "nan", "1e3", "12,5",
                                   "20km/h/x", "", "  ", "--5", "5 km/h 5"])
def test_lam_sach_doc_so_tu_choi_chuoi_khong_hop_le(chuoi: str) -> None:
    assert ChuyenKieuDuLieu.doc_so(chuoi, KM_H, la_so_nguyen=False) == (None, "sai_kieu")


@pytest.mark.parametrize("chuoi, gia_tri, trang_thai", [
    ("30", 30.0, "hop_le"), (" 30 ", 30.0, "hop_le"), ("12.5", 12.5, "hop_le"),
    ("-3", -3.0, "hop_le"), ("20 km/h", 20.0, "doi_don_vi"), ("20km/h", 20.0, "doi_don_vi"),
    ("20 KM/H", 20.0, "doi_don_vi"),
])
def test_lam_sach_doc_so_chap_nhan_so_hop_le(chuoi: str, gia_tri: float, trang_thai: str) -> None:
    assert ChuyenKieuDuLieu.doc_so(chuoi, KM_H, la_so_nguyen=False) == (gia_tri, trang_thai)


def test_lam_sach_doc_so_don_vi_khong_khai_bao_cho_cot() -> None:
    # length khong khai bao don vi nao: "20 m" la sai kieu, khong tu suy dien met
    assert ChuyenKieuDuLieu.doc_so("20 m", (), la_so_nguyen=False) == (None, "sai_kieu")


@pytest.mark.parametrize("chuoi, ket_qua", [
    ("3.0", (3, "hop_le")), ("3.5", (None, "sai_kieu")), ("-0", (0, "hop_le")),
    ("5468660805", (5468660805, "hop_le")),
    ("9223372036854775807", (9223372036854775807, "hop_le")),
    ("9223372036854775808", (None, "sai_kieu")),
    ("99999999999999999999", (None, "sai_kieu")),
])
def test_lam_sach_doc_so_nguyen_chinh_xac_va_tran_so(chuoi: str, ket_qua: tuple) -> None:
    assert ChuyenKieuDuLieu.doc_so(chuoi, (), la_so_nguyen=True) == ket_qua


def test_lam_sach_chuyen_kieu_dem_sai_kieu_va_ngoai_mien_rieng() -> None:
    # 4 chuoi khong doc duoc + 1 chuoi doi don vi = 5 sai kieu; 250 ngoai mien [0, 120] = 1
    tho = pd.DataFrame({"velocity": ["20 mph", "abc1xyz", "10-20", "inf", "20 km/h", "30",
                                     "250", None]})
    buoc = ChuyenKieuDuLieu(CauHinh.mac_dinh())
    ket_qua, so_sai_kieu = buoc.ap_dung(tho)
    assert so_sai_kieu == 5 and buoc.chi_tiet["ngoai_mien"] == 1
    assert ket_qua["velocity"].tolist()[4:6] == [20.0, 30.0]
    assert ket_qua["velocity"].isna().tolist() == [True] * 4 + [False, False, True, True]


def test_lam_sach_chuyen_kieu_so_nguyen_lon_khong_mat_chinh_xac() -> None:
    tho = pd.DataFrame({"s_node_id": ["9007199254740993", "5468660805"]})  # 2**53 + 1
    ket_qua, _ = ChuyenKieuDuLieu(CauHinh.mac_dinh()).ap_dung(tho)
    assert ket_qua["s_node_id"].tolist() == [9007199254740993, 5468660805]
    assert str(ket_qua["s_node_id"].dtype) == "Int64"


# -------------------------------------------------- hop nhat khoa doan duong


def bang_hop_nhat(doan_ten_2: tuple[str, str] = ("Le Loi", " Le Loi ")) -> tuple:
    """Bang trang thai (5 dong) va bang doan duong (4 dong, khoa '2' lap lai)."""
    trang_thai = pd.DataFrame({"_id": ["0", "1", "2", "3", "4"],
                               "segment_id": [" 1", "2 ", None, "9", ""],
                               "velocity": ["10", "20", "30", "40", "50"]})
    doan_duong = pd.DataFrame({"_id": ["1", "2", None, "2"],
                               "street_name": ["Nguyen Hue", doan_ten_2[0], "X", doan_ten_2[1]],
                               "street_level": ["1", "2", "3", "2"]})
    return trang_thai, doan_duong


def test_nap_du_lieu_hop_nhat_chuan_hoa_khoa_va_khoa_thieu() -> None:
    trang_thai, doan_duong = bang_hop_nhat()
    ban_sao = (trang_thai.copy(), doan_duong.copy())
    bo = HopNhatNguon(CauHinh.mac_dinh())
    ket_qua = bo.hop_nhat(trang_thai, doan_duong)
    assert len(ket_qua) == 5  # khong tang so dong
    assert ket_qua["street_name"].tolist()[:2] == ["Nguyen Hue", "Le Loi"]
    # khoa thieu (None, "") khong ghep voi dong doan duong co khoa thieu ("X")
    assert ket_qua["street_name"].iloc[2:].isna().all()
    assert (bo.so_khoa_mo_coi, bo.so_khoa_trai_thieu) == (3, 2)
    assert (bo.so_doan_khoa_thieu, bo.so_dong_doan_trung_tuong_duong) == (1, 1)
    assert bo.so_doan_khong_co_ban_ghi == 0
    pd.testing.assert_frame_equal(trang_thai, ban_sao[0])
    pd.testing.assert_frame_equal(doan_duong, ban_sao[1])


def test_nap_du_lieu_hop_nhat_khoa_trung_xung_dot() -> None:
    trang_thai, doan_duong = bang_hop_nhat(("Le Loi", "Hai Ba Trung"))
    with pytest.raises(XungDotKhoaError, match="'2'"):
        HopNhatNguon(CauHinh.mac_dinh()).hop_nhat(trang_thai, doan_duong)


def test_nap_du_lieu_hop_nhat_dem_doan_khong_co_quan_sat() -> None:
    trang_thai, doan_duong = bang_hop_nhat()
    bo = HopNhatNguon(CauHinh.mac_dinh())
    bo.hop_nhat(trang_thai.iloc[[0]], doan_duong)
    assert bo.so_doan_khong_co_ban_ghi == 1  # doan '2' (sau gop) khong co quan sat


# ------------------------------------------- ban sao sau loc va xu ly thieu


def test_lam_sach_khong_phat_setting_with_copy_warning(bang_tho: pd.DataFrame) -> None:
    ban_sao = bang_tho.copy()
    with warnings.catch_warnings(record=True) as cac_canh_bao:
        warnings.simplefilter("always")
        lam_sach(bang_tho)
    ten = [type(c.message).__name__ for c in cac_canh_bao]
    assert "SettingWithCopyWarning" not in ten
    pd.testing.assert_frame_equal(bang_tho, ban_sao)


def test_lam_sach_cot_dien_trung_vi_toan_thieu_giu_nguyen(
        bang_tho: pd.DataFrame, caplog: pytest.LogCaptureFixture) -> None:
    # length toan thieu: khong tinh duoc trung vi -> giu nguyen 8 o thieu (8 dong sau khi bo
    # 3 dong thieu cot thiet yeu), canh bao trong nhat ky; gia_tri_thieu = 3 bo dong + 1 ten = 4
    dau_vao = bang_tho.assign(length=None)
    with caplog.at_level(logging.WARNING, logger="giao_thong.lam_sach"):
        sau, bao_cao = BoLamSach(CauHinh.mac_dinh()).lam_sach(dau_vao)
    assert sau["length"].isna().all()
    assert bao_cao.chi_tiet["thieu_giu_lai"] == 8 + 3
    assert bao_cao["gia_tri_thieu"] == 4
    assert "length toan gia tri thieu" in caplog.text
    assert thong_ke_lam_sach(dau_vao, sau)["gia_tri_thieu"] == 4


def test_lam_sach_so_nguyen_lon_co_o_thieu_khong_qua_float() -> None:
    # Cot so nguyen co o thieu: 2**53 + 1 va bien int64 phai giu nguyen (khong ep sang float)
    tho = pd.DataFrame({"s_node_id": ["9007199254740993", None, "9223372036854775807",
                                      "-9223372036854775807", "9223372036854775808"]})
    ket_qua, so_sai = ChuyenKieuDuLieu(CauHinh.mac_dinh()).ap_dung(tho)
    gia_tri = ket_qua["s_node_id"]
    assert str(gia_tri.dtype) == "Int64" and so_sai == 1  # so cuoi tran int64
    assert gia_tri.iloc[0] == 9007199254740993 and pd.isna(gia_tri.iloc[1])
    assert gia_tri.iloc[2] == 9223372036854775807 and gia_tri.iloc[3] == -9223372036854775807
    assert pd.isna(gia_tri.iloc[4])
