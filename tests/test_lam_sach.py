"""Kiem thu ham lam_sach va thong_ke_lam_sach. Dap an tinh tay: tests/du_lieu_mau/DAP_AN.md."""

import pandas as pd
import pytest

from giao_thong import lam_sach, thong_ke_lam_sach
from giao_thong.cau_hinh import CauHinh
from giao_thong.lam_sach import BoLamSach, ChuanHoaDanhMuc, ChuyenKieuDuLieu
from giao_thong.lop_co_so import (
    CotToanGiaTriThieuError,
    DuLieuRongError,
    KhongKhopError,
    ThieuCotError,
)


def test_lam_sach_truong_hop_thuong(bang_tho: pd.DataFrame) -> None:
    sau = lam_sach(bang_tho)
    assert sau["_id"].tolist() == [0, 1, 2, 10, 4, 5, 8]
    assert sau["velocity"].notna().all() and sau["street_level"].notna().all()
    assert set(sau["street_name"]) == {"Quốc Lộ 1", "Bàu Cát", "Khong ro"}
    assert set(sau["street_type"]) == {"trunk", "primary", "khac"}
    assert str(sau["updated_at"].dt.tz) == "Asia/Ho_Chi_Minh"


def test_lam_sach_giu_hai_lan_do_khac_thoi_diem_cung_toc_do(bang_tho: pd.DataFrame) -> None:
    sau = lam_sach(bang_tho)
    # dong 0 va 1: cung doan 0, cung toc do 30, cach nhau 20 giay -> hai quan sat hop le
    assert {0, 1} <= set(sau["_id"])
    # dong 9 trung chinh xac dong 8 -> bi loai
    assert 8 in set(sau["_id"]) and 9 not in set(sau["_id"])


def test_lam_sach_giu_ca_hai_dong_xung_dot(bang_tho: pd.DataFrame) -> None:
    sau = lam_sach(bang_tho)
    xung_dot = sau[sau["_id"].isin([2, 10])]
    assert sorted(xung_dot["velocity"].tolist()) == [40.0, 45.0]
    _, bao_cao = BoLamSach(CauHinh.mac_dinh()).lam_sach(bang_tho)
    assert bao_cao.chi_tiet["dong_xung_dot"] == 2


def test_lam_sach_giu_nguyen_max_velocity_thieu(bang_tho: pd.DataFrame) -> None:
    sau = lam_sach(bang_tho)
    thieu = sau.loc[sau["max_velocity"].isna(), "_id"]
    assert sorted(thieu.tolist()) == [2, 5, 10]
    assert sau.loc[sau["_id"] == 0, "max_velocity"].iloc[0] == 60.0


def test_lam_sach_max_velocity_toan_thieu_van_chay(bang_tho: pd.DataFrame) -> None:
    sau = lam_sach(bang_tho.assign(max_velocity=None))
    assert len(sau) == 7 and sau["max_velocity"].isna().all()


def test_lam_sach_khong_sua_dau_vao_va_on_dinh(bang_tho: pd.DataFrame) -> None:
    ban_sao = bang_tho.copy()
    lan_1 = lam_sach(bang_tho)
    lan_2 = lam_sach(bang_tho)
    pd.testing.assert_frame_equal(bang_tho, ban_sao)
    pd.testing.assert_frame_equal(lan_1, lan_2)


def test_lam_sach_bang_rong(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(DuLieuRongError):
        lam_sach(bang_tho.iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError, match="velocity"):
        lam_sach(bang_tho.drop(columns=["velocity"]))


def test_lam_sach_thieu_cot_street_level(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError, match="street_level"):
        lam_sach(bang_tho.drop(columns=["street_level"]))


def test_lam_sach_cot_toan_gia_tri_thieu(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(CotToanGiaTriThieuError, match="velocity"):
        lam_sach(bang_tho.assign(velocity=None))


def test_lam_sach_street_level_toan_thieu(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(CotToanGiaTriThieuError, match="street_level"):
        lam_sach(bang_tho.assign(street_level=None))


def test_lam_sach_rong_sau_khi_loc(bang_tho: pd.DataFrame) -> None:
    # Dong 3 (velocity ngoai mien), 6 (thieu updated_at), 7 (khoa mo coi -> thieu street_level):
    # moi cot thiet yeu van con gia tri o dong khac nen di qua kiem tra dau vao,
    # nhung ca ba dong deu bi loai o buoc xu ly thieu.
    dau_vao = bang_tho[bang_tho["_id"].isin(["3", "6", "7"])]
    assert len(dau_vao) == 3
    with pytest.raises(DuLieuRongError, match="Khong con dong hop le sau buoc XuLyGiaTriThieu"):
        lam_sach(dau_vao)


def test_lam_sach_doi_don_vi_hop_le() -> None:
    # Thay test cu 'tach_so': nay chi chap nhan so day du kem don vi da khai bao (km/h);
    # "toc do 12,5" khong con duoc doc thanh 12,5 (xem test_sua_loi.py).
    assert ChuyenKieuDuLieu.doc_so("20 km/h", ("km/h",), False) == (20.0, "doi_don_vi")
    assert ChuyenKieuDuLieu.doc_so("toc do 12,5", ("km/h",), False) == (None, "sai_kieu")


def test_lam_sach_chuan_hoa_chuoi_khoang_trang() -> None:
    assert ChuanHoaDanhMuc.chuan_hoa_chuoi("  Bàu   Cát ") == "Bàu Cát"
    assert ChuanHoaDanhMuc.chuan_hoa_chuoi("   ") is None


def test_thong_ke_lam_sach_bat_bien_voi_dap_an_tinh_tay(bang_tho: pd.DataFrame,
                                                       bang_sach: pd.DataFrame) -> None:
    # Dap an tinh tay: xem tests/du_lieu_mau/DAP_AN.md
    assert thong_ke_lam_sach(bang_tho, bang_sach) == {
        "gia_tri_thieu": 6, "ban_ghi_trung": 1, "kieu_sai": 1, "danh_muc_chuan_hoa": 5,
    }


def test_thong_ke_lam_sach_so_lieu_bo_sung(bang_tho: pd.DataFrame) -> None:
    _, bao_cao = BoLamSach(CauHinh.mac_dinh()).lam_sach(bang_tho)
    # Bo sung giai doan 3: so lieu buoc loai chuoi lap (du lieu mau khong co velocity = 1);
    # dong 2 va 10 xung dot thoi diem nen cung duoc buoc nay dem (2 dong).
    assert bao_cao.chi_tiet == {
        "ngoai_mien": 3, "thieu_giu_lai": 3, "dong_xung_dot": 2,
        "toc_do_lap_truoc_loc": 0, "dong_loai_chuoi_lap": 0, "so_chuoi_lap_bi_loai": 0,
        "toc_do_lap_con_giu": 0, "dong_xung_dot_thoi_diem": 2}
    assert bao_cao.dong_bi_loai == {"gia_tri_thieu": 3, "ban_ghi_trung": 1}


def test_thong_ke_lam_sach_sau_hop_le_co_max_velocity_thieu(bang_tho: pd.DataFrame,
                                                           bang_sach: pd.DataFrame) -> None:
    assert bang_sach["max_velocity"].isna().any()
    ket_qua = thong_ke_lam_sach(bang_tho, bang_sach)
    assert all(isinstance(v, int) for v in ket_qua.values())


def test_thong_ke_lam_sach_bang_sau_khong_khop_so_dong(bang_tho: pd.DataFrame,
                                                      bang_sach: pd.DataFrame) -> None:
    with pytest.raises(KhongKhopError):
        thong_ke_lam_sach(bang_tho, bang_sach.iloc[:2])


def test_thong_ke_lam_sach_bang_sau_sai_gia_tri_velocity(bang_tho: pd.DataFrame,
                                                        bang_sach: pd.DataFrame) -> None:
    sai = bang_sach.copy()
    sai.loc[0, "velocity"] = 99.0
    assert sai.shape == bang_sach.shape and list(sai.columns) == list(bang_sach.columns)
    with pytest.raises(KhongKhopError, match="velocity"):
        thong_ke_lam_sach(bang_tho, sai)


def test_thong_ke_lam_sach_bang_rong(bang_tho: pd.DataFrame) -> None:
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(bang_tho.iloc[0:0], bang_tho.iloc[0:0])
