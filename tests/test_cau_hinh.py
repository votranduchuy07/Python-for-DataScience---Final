"""Kiem thu lop CauHinh: cau hinh hop le va cac cau hinh sai tieu bieu."""

import copy
from pathlib import Path

import pytest
import yaml

from giao_thong.cau_hinh import CauHinh
from giao_thong.lop_co_so import CauHinhError

TEP_CAU_HINH = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"


@pytest.fixture
def du_lieu_goc() -> dict:
    """Ban sao tu dien cau hinh that cua du an."""
    return yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8"))


def tao(du_lieu: dict, tmp_path: Path) -> CauHinh:
    """Tao CauHinh tu tu dien voi thu muc goc tam (khong can thu muc dau ra ton tai)."""
    return CauHinh(copy.deepcopy(du_lieu), thu_muc_goc=tmp_path)


def test_cau_hinh_hop_le(du_lieu_goc: dict, tmp_path: Path) -> None:
    cau_hinh = tao(du_lieu_goc, tmp_path)
    assert cau_hinh.seed == du_lieu_goc["seed"]
    assert cau_hinh.duong_dan("raw") == tmp_path / "data/raw"
    assert "street_level" in cau_hinh["cot_bat_buoc"]


def test_cau_hinh_tep_that_doc_duoc() -> None:
    assert CauHinh.tu_tep(TEP_CAU_HINH)["mui_gio"] == "Asia/Ho_Chi_Minh"


@pytest.mark.parametrize("sua, khoa_trong_loi", [
    (lambda d: d["ban_ghi_trung"].update(cua_so="1min"), "ban_ghi_trung"),
    (lambda d: d["mien_gia_tri"].update(velocity=[120, 0]), "mien_gia_tri.velocity"),
    (lambda d: d["mien_gia_tri"].update(velocity=[0, float("inf")]), "mien_gia_tri.velocity"),
    (lambda d: d["phan_tich"]["nhom_du_mau"].update(so_doan_toi_thieu=0),
     "phan_tich.nhom_du_mau.so_doan_toi_thieu"),
    (lambda d: d["phan_tich"]["nhom_du_mau"].update(so_ngay_toi_thieu=2.5),
     "phan_tich.nhom_du_mau.so_ngay_toi_thieu"),
    (lambda d: d["phan_tich"]["nhom_du_mau"].update(nhom_khong_xep_hang="khac"),
     "phan_tich.nhom_du_mau.nhom_khong_xep_hang"),
    (lambda d: d["phan_tich"].update(nguong_un_tac=-1), "nguong_un_tac"),
    (lambda d: d["phan_tich"]["nhom_du_mau"].update(so_ban_ghi_toi_thieu=0),
     "phan_tich.nhom_du_mau.so_ban_ghi_toi_thieu"),
    (lambda d: d["phan_tich"].update(cot_loai_duong="loai"), "phan_tich.cot_loai_duong"),
    (lambda d: d["phan_tich"].update(toc_do_dang_nghi=[-1]), "phan_tich.toc_do_dang_nghi"),
    (lambda d: d["diem_nghen"].update(so_lan_do_toi_thieu=0), "diem_nghen.so_lan_do_toi_thieu"),
    (lambda d: d["diem_nghen"].update(so_lan_do_toi_thieu=3), "diem_nghen.so_lan_do_toi_thieu"),
    (lambda d: d["diem_nghen"].update(so_khung_gio_toi_thieu=25),
     "diem_nghen.so_khung_gio_toi_thieu"),
    (lambda d: d["diem_nghen"].update(so_diem_nghen=True), "diem_nghen.so_diem_nghen"),
    (lambda d: d["diem_nghen"].update(thu_tu_xep_hang=[["velocity", "giam"]]),
     "diem_nghen.thu_tu_xep_hang"),
    (lambda d: d["diem_nghen"].update(thu_tu_xep_hang=[["so_ngay", "giam"], ["so_ngay", "tang"]]),
     "diem_nghen.thu_tu_xep_hang"),
    (lambda d: d["diem_nghen"].update(thu_tu_xep_hang=[]), "diem_nghen.thu_tu_xep_hang"),
    (lambda d: d["bieu_do"].update(dpi=100), "bieu_do.dpi"),
    (lambda d: d["nghi_van_lap"].update(bat="co"), "nghi_van_lap.bat"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_gia_tri", "gia_tri": "50"}),
     "xu_ly_thieu.length.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_gia_tri", "gia_tri": 0}),
     "xu_ly_thieu.length.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_gia_tri",
                                               "gia_tri": float("inf")}),
     "xu_ly_thieu.length.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(street_id={"cach": "dien_gia_tri", "gia_tri": 1.5}),
     "xu_ly_thieu.street_id.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(updated_at={"cach": "dien_gia_tri", "gia_tri": "x"}),
     "xu_ly_thieu.updated_at"),
    (lambda d: d["xu_ly_thieu"].update(street_type={"cach": "dien_gia_tri", "gia_tri": "cho"}),
     "xu_ly_thieu.street_type.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(street_name={"cach": "dien_gia_tri", "gia_tri": ""}),
     "xu_ly_thieu.street_name.gia_tri"),
    (lambda d: d["xu_ly_thieu"].update(street_id={"cach": "dien_trung_vi_theo",
                                                  "nhom": "street_type"}),
     "xu_ly_thieu.street_id"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_trung_vi_theo", "nhom": "length"}),
     "xu_ly_thieu.length.nhom"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_trung_vi_theo", "nhom": "quan"}),
     "xu_ly_thieu.length.nhom"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "loai_dong", "gia_tri": 1}),
     "xu_ly_thieu.length"),
    (lambda d: d["xu_ly_thieu"].update(quan_huyen={"cach": "giu_nguyen"}),
     "xu_ly_thieu.quan_huyen"),
    (lambda d: d["kieu_cot"].update(don_vi_chap_nhan={"street_name": ["km/h"]}),
     "kieu_cot.don_vi_chap_nhan.street_name"),
    (lambda d: d["phan_tich"].update(cot_doan_duong="street_level"),
     "phan_tich.cot_doan_duong"),
    (lambda d: d["nghi_van_lap"].update(toc_do=500), "nghi_van_lap.toc_do"),
    (lambda d: d["nghi_van_lap"].update(khoang_cach_toi_da_giay=0),
     "nghi_van_lap.khoang_cach_toi_da_giay"),
    (lambda d: d["nghi_van_lap"].update(so_thoi_diem_toi_thieu=1),
     "nghi_van_lap.so_thoi_diem_toi_thieu"),
    (lambda d: d["nghi_van_lap"].update(thoi_luong_toi_thieu_phut=45),
     "nghi_van_lap.thoi_luong_toi_thieu_phut"),
    (lambda d: d["nghi_van_lap"]["luoi_khao_sat"].update(khoang_cach_giay=[]),
     "nghi_van_lap.luoi_khao_sat.khoang_cach_giay"),
    (lambda d: d["duong_dan"].update(du_lieu_sach_chua_loc_lap="data/raw/x.pkl"),
     "duong_dan.du_lieu_sach_chua_loc_lap"),
    (lambda d: d["phan_tich"].update(cot_doan_duong="street_id"), "phan_tich.cot_doan_duong"),
    (lambda d: d.update(seed=True), "seed"),
    (lambda d: d.update(mui_gio="Sao_Hoa/Thanh_Pho"), "mui_gio"),
    (lambda d: d["duong_dan"].update(processed="C:/du_lieu/sach"), "duong_dan.processed"),
    (lambda d: d["duong_dan"].update(ket_qua="../ngoai_du_an"), "duong_dan.ket_qua"),
    (lambda d: d["duong_dan"].update(du_lieu_sach="data/raw/sach.pkl"), "duong_dan.du_lieu_sach"),
    (lambda d: d["xu_ly_thieu"].update(velocity={"cach": "giu_nguyen"}), "xu_ly_thieu.velocity"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_gia_tri"}), "xu_ly_thieu.length"),
    (lambda d: d["xu_ly_thieu"].update(length={"cach": "doan_bua"}), "xu_ly_thieu.length"),
    (lambda d: d.update(cot_bat_buoc=[]), "cot_bat_buoc"),
    (lambda d: d["ban_ghi_trung"].update(khoa_xung_dot=["segment_id", "velocity", "updated_at"]),
     "khoa_xung_dot"),
])
def test_cau_hinh_gia_tri_sai(du_lieu_goc: dict, tmp_path: Path, sua, khoa_trong_loi: str) -> None:
    sua(du_lieu_goc)
    with pytest.raises(CauHinhError, match=khoa_trong_loi.replace(".", r"\.")):
        tao(du_lieu_goc, tmp_path)


def test_cau_hinh_thieu_khoa(du_lieu_goc: dict, tmp_path: Path) -> None:
    del du_lieu_goc["phan_tich"]
    with pytest.raises(CauHinhError, match="phan_tich"):
        tao(du_lieu_goc, tmp_path)


def test_cau_hinh_tep_khong_ton_tai(tmp_path: Path) -> None:
    with pytest.raises(CauHinhError):
        CauHinh.tu_tep(tmp_path / "khong_co.yaml")


@pytest.mark.parametrize("sua", [
    lambda d: d["xu_ly_thieu"].update(length={"cach": "dien_gia_tri", "gia_tri": 50}),
    lambda d: d["xu_ly_thieu"].update(street_type={"cach": "dien_gia_tri",
                                                   "gia_tri": "residential"}),
    lambda d: d["xu_ly_thieu"].update(max_velocity={"cach": "dien_trung_vi_theo",
                                                    "nhom": "street_level"}),
    lambda d: d["kieu_cot"].update(don_vi_chap_nhan={}),
])
def test_cau_hinh_xu_ly_thieu_hop_le(du_lieu_goc: dict, tmp_path: Path, sua) -> None:
    sua(du_lieu_goc)
    tao(du_lieu_goc, tmp_path)
