"""Kiem thu buoc loai chuoi velocity lap keo dai (LoaiChuoiGiaTriLap) va tich hop vao lam_sach.

Cau hinh that: velocity = 1, khoang cach <= 60 giay, thoi luong >= 30 phut, >= 30 thoi diem.
Dap an tinh tay ghi trong tung ham va trong tests/du_lieu_mau/DAP_AN.md (muc 4).
"""

import copy
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from giao_thong import lam_sach, thong_ke_lam_sach
from giao_thong.cau_hinh import CauHinh
from giao_thong.lam_sach import BoLamSach, DoLuongLoi, LoaiChuoiGiaTriLap
from giao_thong.lop_co_so import DuLieuRongError

TEP_CAU_HINH = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"
GOC = pd.Timestamp("2020-12-01 10:00", tz="Asia/Ho_Chi_Minh")


def chuoi(doan: int, so_lan: int, buoc_giay: float, toc_do: float = 1.0,
          bat_dau_phut: float = 0.0) -> list[tuple]:
    """Tao `so_lan` lan do tren mot doan, moi lan cach `buoc_giay` giay."""
    return [(doan, GOC + pd.Timedelta(minutes=bat_dau_phut, seconds=k * buoc_giay), toc_do)
            for k in range(so_lan)]


def bang(dong: list[tuple]) -> pd.DataFrame:
    """Bang da chuyen kieu (dau vao cua buoc loai chuoi lap) tu (doan, thoi diem, toc do)."""
    return pd.DataFrame({
        "_id": pd.array(range(len(dong)), dtype="Int64"),
        "segment_id": pd.array([d[0] for d in dong], dtype="Int64"),
        "updated_at": pd.DatetimeIndex([d[1] for d in dong]),
        "velocity": [float(d[2]) for d in dong],
    })


def ap_dung(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> tuple[pd.DataFrame, dict]:
    """Chay buoc loai chuoi lap, tra ve bang con lai va so lieu chi tiet."""
    buoc = LoaiChuoiGiaTriLap(cau_hinh or CauHinh.mac_dinh())
    ket_qua, _ = buoc.ap_dung(df)
    return ket_qua, buoc.chi_tiet


def cau_hinh_sua(tmp_path: Path, **thay_doi: object) -> CauHinh:
    """Cau hinh hop le lay tu tep that, chi doi mot so khoa trong 'nghi_van_lap'."""
    du_lieu = copy.deepcopy(yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8")))
    du_lieu["nghi_van_lap"].update(thay_doi)
    return CauHinh(du_lieu, thu_muc_goc=tmp_path)


def test_lam_sach_chuoi_dai_dung_bien_nguong_bi_loai() -> None:
    # 31 lan do cach dung 60 giay: thoi luong dung 30 phut, 31 thoi diem -> dat ca 3 bien
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 31, 60)))
    assert ket_qua.empty
    assert chi_tiet["dong_loai_chuoi_lap"] == 31 and chi_tiet["so_chuoi_lap_bi_loai"] == 1


def test_lam_sach_chuoi_ngan_duoc_giu() -> None:
    # 30 lan do cach 60 giay: chi 29 phut < 30 phut
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 30, 60)))
    assert len(ket_qua) == 30 and chi_tiet["dong_loai_chuoi_lap"] == 0
    assert chi_tiet["toc_do_lap_con_giu"] == 30


def test_lam_sach_khoang_cach_vuot_nguong_ngat_chuoi() -> None:
    # cach 61 giay > 60: moi lan do la mot chuoi rieng
    ket_qua, _ = ap_dung(bang(chuoi(1, 31, 61)))
    assert len(ket_qua) == 31


def test_lam_sach_so_thoi_diem_duoi_nguong(tmp_path: Path) -> None:
    cau_hinh = cau_hinh_sua(tmp_path, so_thoi_diem_toi_thieu=40,
                            luoi_khao_sat={"khoang_cach_giay": [60], "thoi_luong_phut": [30],
                                           "so_thoi_diem": [40]})
    ket_qua, _ = ap_dung(bang(chuoi(1, 31, 60)), cau_hinh)
    assert len(ket_qua) == 31  # 31 thoi diem < 40


def test_lam_sach_v1_roi_rac_duoc_giu() -> None:
    dong = []
    for k in range(40):  # xen ke 1 va 20 km/h, cach 30 giay
        dong += chuoi(1, 1, 0, 1.0 if k % 2 == 0 else 20.0, bat_dau_phut=k * 0.5)
    ket_qua, chi_tiet = ap_dung(bang(dong))
    assert len(ket_qua) == 40 and chi_tiet["toc_do_lap_truoc_loc"] == 20


def test_lam_sach_khac_doan_ngat_chuoi() -> None:
    # 16 lan do o doan 1 roi 15 lan o doan 2 noi tiep thoi gian: moi doan < 30 phut
    dong = chuoi(1, 16, 60) + chuoi(2, 15, 60, bat_dau_phut=16)
    ket_qua, _ = ap_dung(bang(dong))
    assert len(ket_qua) == 31


def test_lam_sach_toc_do_khac_xen_giua_ngat_chuoi() -> None:
    dong = chuoi(1, 31, 60)
    dong[15] = (1, dong[15][1], 5.0)  # lan do thu 16 la 5 km/h -> hai nua 14 phut
    ket_qua, _ = ap_dung(bang(dong))
    assert len(ket_qua) == 31


def test_lam_sach_velocity_0_keo_dai_khong_bi_loai() -> None:
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 31, 60, toc_do=0.0)))
    assert len(ket_qua) == 31 and chi_tiet["toc_do_lap_truoc_loc"] == 0
    assert (ket_qua["velocity"] == 0).all()  # khong doi gia tri


def test_lam_sach_khong_co_velocity_1() -> None:
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 31, 60, toc_do=20.0)))
    assert len(ket_qua) == 31
    assert chi_tiet == {"toc_do_lap_truoc_loc": 0, "dong_loai_chuoi_lap": 0,
                        "so_chuoi_lap_bi_loai": 0, "toc_do_lap_con_giu": 0,
                        "dong_xung_dot_thoi_diem": 0}


def test_lam_sach_du_lieu_khong_sap_xep() -> None:
    dong = chuoi(1, 31, 60) + chuoi(2, 5, 60, toc_do=30.0)
    df = bang(dong).sample(frac=1.0, random_state=20262)
    ket_qua, chi_tiet = ap_dung(df)
    assert chi_tiet["dong_loai_chuoi_lap"] == 31
    assert ket_qua["_id"].tolist() == [i for i in df["_id"] if i >= 31]  # giu thu tu dau vao


def test_lam_sach_thoi_diem_xung_dot_ngat_chuoi() -> None:
    dong = chuoi(1, 31, 60)
    dong.append((1, dong[15][1], 3.0))  # cung doan, cung thoi diem voi lan do 16, khac toc do
    ket_qua, chi_tiet = ap_dung(bang(dong))
    assert len(ket_qua) == 32  # hai nua 14 phut, khong chuoi nao du 30 phut
    assert chi_tiet["dong_xung_dot_thoi_diem"] == 2


def test_lam_sach_thoi_diem_trung_cung_toc_do() -> None:
    dong = chuoi(1, 31, 60)
    dong.append(dong[10])  # trung chinh xac (khong phai xung dot)
    ket_qua, chi_tiet = ap_dung(bang(dong))
    assert ket_qua.empty and chi_tiet["dong_loai_chuoi_lap"] == 32


def test_lam_sach_tat_quy_tac_giu_toan_bo(tmp_path: Path) -> None:
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 31, 60)), cau_hinh_sua(tmp_path, bat=False))
    assert len(ket_qua) == 31 and chi_tiet["dong_loai_chuoi_lap"] == 0


def test_lam_sach_buoc_chuoi_lap_khong_sua_dau_vao() -> None:
    df = bang(chuoi(1, 31, 60) + chuoi(2, 3, 60, toc_do=7.0))
    ban_sao = df.copy()
    ap_dung(df)
    pd.testing.assert_frame_equal(df, ban_sao)


def tho(dong: list[tuple]) -> pd.DataFrame:
    """Bang dang chuoi nhu dau ra cua nap_du_lieu (cho lam_sach day du)."""
    return pd.DataFrame({
        "_id": [str(i) for i in range(len(dong))],
        "updated_at": [d[1].tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%S.000Z") for d in dong],
        "segment_id": [str(d[0]) for d in dong],
        "velocity": [f"{d[2]:g}" for d in dong],
        "street_level": ["2"] * len(dong),
    })


def test_lam_sach_toan_bo_dong_bi_loc_vi_chuoi_lap() -> None:
    with pytest.raises(DuLieuRongError, match="LoaiChuoiGiaTriLap"):
        lam_sach(tho(chuoi(1, 31, 60)))


def test_thong_ke_lam_sach_khop_nhat_ky_va_bang_buoc(caplog: pytest.LogCaptureFixture) -> None:
    dau_vao = tho(chuoi(1, 31, 60) + chuoi(2, 4, 60, toc_do=12.0))
    with caplog.at_level(logging.INFO, logger="giao_thong.lam_sach"):
        sau, bao_cao = BoLamSach(CauHinh.mac_dinh()).lam_sach(dau_vao)
    assert len(sau) == 4
    assert bao_cao.dong_bi_loai == {"nghi_van_lap": 31}
    assert "bo 31 dong thuoc 1 chuoi" in caplog.text
    # chuoi lap khong bi dem vao bon khoa cua de
    assert thong_ke_lam_sach(dau_vao, sau) == {
        "gia_tri_thieu": 0, "ban_ghi_trung": 0, "kieu_sai": 0, "danh_muc_chuan_hoa": 0}
    do_luong = DoLuongLoi(dau_vao, CauHinh.mac_dinh())
    buoc = do_luong.so_dong_theo_buoc()
    assert buoc["so_dong_bi_loai"].sum() == len(dau_vao) - len(sau)
    assert buoc.iloc[-1].to_dict() == {"buoc": "LoaiChuoiGiaTriLap", "so_dong_vao": 35,
                                       "so_dong_ra": 4, "so_dong_bi_loai": 31,
                                       "ly_do_loai": "nghi_van_lap"}
    chuoi_bi_loai = do_luong.bang_chuoi_nghi_van()
    assert chuoi_bi_loai[["so_lan_do", "so_thoi_diem", "thoi_luong_phut"]].values.tolist() == [
        [31, 31, 30.0]]
    assert chuoi_bi_loai["ma_ly_do"].tolist() == ["LAP_KEO_DAI"]
    assert len(do_luong.du_lieu_truoc_loc_lap) == 35


def test_thong_ke_lam_sach_bang_nhom_va_thoi_luong() -> None:
    dau_vao = tho(chuoi(1, 31, 60) + chuoi(2, 4, 60, toc_do=12.0))
    do_luong = DoLuongLoi(dau_vao, CauHinh.mac_dinh())
    nhom = do_luong.loai_lap_theo_nhom()
    # Cau hoi moi khong dung gio cao diem nen B9 khong con nhom 'cao_diem'
    assert set(nhom["nhom"]) == {"gio", "ngay", "doan_duong"}
    gio = nhom[nhom["nhom"] == "gio"]
    assert len(gio) == 24 and gio["so_bi_loai"].sum() == 31
    doan = nhom[nhom["nhom"] == "doan_duong"]
    assert doan["gia_tri"].tolist() == [1] and doan["ty_le_bi_loai_pt"].tolist() == [100.0]
    dai_nhat = do_luong.thoi_luong_chuoi_dai_nhat(5).set_index("toc_do")
    assert dai_nhat.loc[1.0, "thoi_luong_dai_nhat_phut"] == 30.0
    assert dai_nhat.loc[12.0, "thoi_luong_dai_nhat_phut"] == 3.0
    assert np.isfinite(dai_nhat["thoi_luong_dai_nhat_phut"]).all()


def test_lam_sach_thoi_luong_ngay_duoi_bien_khong_bi_loai() -> None:
    # 31 lan do cach 59,995 giay: tong 1799,85 giay < 1800 giay (khong lam tron len 30 phut)
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 31, 59.995)))
    assert len(ket_qua) == 31 and chi_tiet["dong_loai_chuoi_lap"] == 0


def test_lam_sach_thoi_luong_tren_bien_bi_loai() -> None:
    # 32 lan do cach 59,995 giay: 1859,845 giay >= 1800 giay -> loai
    ket_qua, chi_tiet = ap_dung(bang(chuoi(1, 32, 59.995)))
    assert ket_qua.empty and chi_tiet["dong_loai_chuoi_lap"] == 32


def test_lam_sach_khoang_cach_ngay_tren_bien_ngat_chuoi() -> None:
    # cach 60,005 giay > 60 giay: moi lan do mot chuoi rieng
    ket_qua, _ = ap_dung(bang(chuoi(1, 40, 60.005)))
    assert len(ket_qua) == 40


def test_lam_sach_dem_thoi_diem_phan_biet(tmp_path: Path) -> None:
    # 30 thoi diem phan biet + 10 ban sao chinh xac: 40 dong nhung chi 30 thoi diem; thoi luong
    # 29 phut x 60 = du khoang cach nhung voi nguong 31 thoi diem thi khong bi loai
    dong = chuoi(1, 30, 62) + chuoi(1, 10, 62)
    cau_hinh = cau_hinh_sua(tmp_path, so_thoi_diem_toi_thieu=31,
                            luoi_khao_sat={"khoang_cach_giay": [62], "thoi_luong_phut": [29],
                                           "so_thoi_diem": [31]},
                            khoang_cach_toi_da_giay=62, thoi_luong_toi_thieu_phut=29)
    ket_qua, chi_tiet = ap_dung(bang(dong), cau_hinh)
    assert len(ket_qua) == 40 and chi_tiet["so_chuoi_lap_bi_loai"] == 0
    cau_hinh_30 = cau_hinh_sua(tmp_path, so_thoi_diem_toi_thieu=30,
                               luoi_khao_sat={"khoang_cach_giay": [62], "thoi_luong_phut": [29],
                                              "so_thoi_diem": [30]},
                               khoang_cach_toi_da_giay=62, thoi_luong_toi_thieu_phut=29)
    ket_qua, _ = ap_dung(bang(dong), cau_hinh_30)
    assert ket_qua.empty
