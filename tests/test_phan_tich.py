"""Kiem thu tong_hop, tra_loi_cau_hoi va cac lop phan tich (cap duong, loai duong, diem nghen).

Dap an tinh tay: tests/du_lieu_mau/DAP_AN.md, muc 6.
"""

import copy
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from giao_thong import tong_hop, tra_loi_cau_hoi
from giao_thong.cau_hinh import CauHinh
from giao_thong.lop_co_so import DuLieuRongError, ThieuCotError
from giao_thong.phan_tich import DoNhayNguongChuoi, PhanTichDoNhay, PhanTichTocDo
from giao_thong import thong_ke_lam_sach
from giao_thong.lam_sach import DoLuongLoi
from giao_thong.phan_tich import BangTruocSauLamSach

TEP_CAU_HINH = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"


def tao_bang(dong: list[tuple]) -> pd.DataFrame:
    """Bang da lam sach tu (ngay gio dia phuong, doan, toc do, cap, loai, ten)."""
    return pd.DataFrame({
        "updated_at": pd.to_datetime([d[0] for d in dong]).tz_localize("Asia/Ho_Chi_Minh"),
        "segment_id": pd.array([d[1] for d in dong], dtype="Int64"),
        "velocity": [float(d[2]) for d in dong],
        "street_level": pd.array([d[3] for d in dong], dtype="Int64"),
        "street_type": [d[4] for d in dong],
        "street_name": [d[5] for d in dong],
    })


@pytest.fixture
def bang_d() -> pd.DataFrame:
    """12 dong, 5 doan (xem DAP_AN.md muc 6)."""
    return tao_bang([
        ("2020-08-01 08:00", 1, 4, 1, "trunk", "A"),
        ("2020-08-01 09:00", 1, 10, 1, "trunk", "A"),
        ("2020-08-02 08:00", 1, 3, 1, "trunk", "A"),
        ("2020-08-01 08:00", 2, 5, 1, "trunk", "A"),
        ("2020-08-02 08:00", 2, 2, 1, "trunk", "A"),
        ("2020-08-03 08:00", 2, 20, 1, "trunk", "A"),
        ("2020-08-01 10:00", 3, 1, 2, "primary", "B"),
        ("2020-08-01 08:00", 4, 30, 2, "primary", "C"),
        ("2020-08-02 08:00", 4, 0, 2, "primary", "C"),
        ("2020-08-02 09:00", 4, 6, 2, "primary", "C"),
        ("2020-08-01 08:00", 5, 40, 3, "khac", "D"),
        ("2020-08-02 08:00", 5, 50, 3, "khac", "D"),
    ])


def cau_hinh_sua(tmp_path: Path, nhom: dict | None = None,
                 diem_nghen: dict | None = None) -> CauHinh:
    """Cau hinh hop le lay tu tep that, chi ha nguong du mau cho du lieu nho."""
    du_lieu = copy.deepcopy(yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8")))
    du_lieu["phan_tich"]["nhom_du_mau"].update(nhom or {})
    du_lieu["diem_nghen"].update(diem_nghen or {})
    return CauHinh(du_lieu, thu_muc_goc=tmp_path)


@pytest.fixture
def cau_hinh_nho(tmp_path: Path) -> CauHinh:
    """Nhom: >= 2 ban ghi, 1 doan, 1 ngay; doan: >= 2 lan do, 2 ngay, 1 gio; top 3."""
    return cau_hinh_sua(
        tmp_path, nhom={"so_ban_ghi_toi_thieu": 2, "so_doan_toi_thieu": 1, "so_ngay_toi_thieu": 1},
        diem_nghen={"so_lan_do_toi_thieu": 2, "so_ngay_toi_thieu": 2, "so_khung_gio_toi_thieu": 1,
                    "so_diem_nghen": 3})


# ------------------------------------------------------------------- tong_hop


def test_tong_hop_theo_cap_duong(bang_sach: pd.DataFrame) -> None:
    bang = tong_hop(bang_sach, ["street_level"])
    assert bang["street_level"].tolist() == [1, 2, 4]
    assert bang["so_ban_ghi"].tolist() == [4, 2, 1]
    assert bang["so_doan"].tolist() == [2, 1, 1]
    assert bang["toc_do_trung_vi"].tolist() == [35.0, 22.5, 5.0]
    assert bang["ty_le_un_tac_pt"].tolist() == [0.0, 0.0, 0.0]  # 5 km/h khong phai un tac


def test_tong_hop_q1_q3_va_ngay(bang_d: pd.DataFrame) -> None:
    cap_1 = tong_hop(bang_d, ["street_level"]).iloc[0]
    assert (cap_1["toc_do_q1"], cap_1["toc_do_trung_vi"], cap_1["toc_do_q3"]) == (3.25, 4.5, 8.75)
    assert cap_1["so_ngay"] == 3 and cap_1["ty_le_un_tac_pt"] == 50.0


def test_tong_hop_thieu_cot(bang_sach: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError):
        tong_hop(bang_sach, ["quan_huyen"])


def test_tong_hop_bang_rong(bang_sach: pd.DataFrame) -> None:
    with pytest.raises(DuLieuRongError):
        tong_hop(bang_sach.iloc[0:0], ["street_level"])


def test_tong_hop_nguong_un_tac_nho_hon_5() -> None:
    bang = tao_bang([("2020-08-01 08:00", 1, v, 1, "trunk", "A") for v in (0, 1, 4, 5, 6)])
    phan_tich = PhanTichTocDo(bang, CauHinh.mac_dinh())
    assert phan_tich.du_lieu["la_un_tac"].tolist() == [True, True, True, False, False]


# ---------------------------------------------------------- cap / loai duong


def test_tra_loi_cau_hoi_nhom_trong_so_ban_ghi_va_doan(bang_d: pd.DataFrame,
                                                     cau_hinh_nho: CauHinh) -> None:
    phan_tich = PhanTichTocDo(bang_d, cau_hinh_nho)
    cap = phan_tich.thong_ke_nhom("street_level").set_index("street_level")
    assert cap.loc[2, "toc_do_trung_vi"] == 3.5 and cap.loc[2, "trung_vi_cua_trung_vi_doan"] == 3.5
    assert cap.loc[1, "tb_ty_le_un_tac_doan_pt"] == pytest.approx(50.0)
    assert cap.loc[2, "tb_ty_le_un_tac_doan_pt"] == pytest.approx(66.667, abs=1e-3)
    ket_qua = phan_tich.tra_loi_cau_hoi()
    # cap 1 va 2 hoa 50% ban ghi un tac -> chon cap co trung vi nho hon (cap 2: 3,5 < 4,5)
    assert ket_qua["cap_cham_nhat"] == 2 and ket_qua["cap_un_tac_cao_nhat"] == 2
    assert ket_qua["ty_le_un_tac_cap_cao_nhat_pt"] == 50.0
    assert ket_qua["cap_un_tac_cao_nhat_theo_doan"] == 2
    # 'khac' chi mo ta, khong xep hang
    assert ket_qua["loai_cham_nhat"] == "primary" and ket_qua["so_loai_du_mau_xep_hang"] == 2
    assert ket_qua["toc_do_trung_vi_chung_kmh"] == 5.5
    assert ket_qua["ty_le_un_tac_chung_pt"] == pytest.approx(41.67)


def test_tra_loi_cau_hoi_nhom_khong_du_mau(bang_d: pd.DataFrame) -> None:
    # nguong that (200 ban ghi, 30 doan, 10 ngay): khong nhom nao du mau -> None kem ly do
    ket_qua = tra_loi_cau_hoi(bang_d)
    assert ket_qua["cap_cham_nhat"] is None and ket_qua["loai_un_tac_cao_nhat"] is None
    assert "khong co nhom street_level nao du mau" in ket_qua["ghi_chu"]
    loai = PhanTichTocDo(bang_d, CauHinh.mac_dinh()).thong_ke_nhom("street_type")
    assert len(loai) == 3 and not loai["du_mau"].any()  # van mo ta du ba loai


def test_tra_loi_cau_hoi_loai_duong_toan_thieu(bang_d: pd.DataFrame,
                                               cau_hinh_nho: CauHinh) -> None:
    ket_qua = PhanTichTocDo(bang_d.assign(street_type=None), cau_hinh_nho).tra_loi_cau_hoi()
    assert ket_qua["loai_cham_nhat"] is None and ket_qua["so_loai_du_mau_xep_hang"] == 0
    assert ket_qua["cap_cham_nhat"] == 2  # ve cap duong khong bi anh huong


# ------------------------------------------------------------------ diem nghen


def test_tra_loi_cau_hoi_bang_doan(bang_d: pd.DataFrame, cau_hinh_nho: CauHinh) -> None:
    doan = PhanTichTocDo(bang_d, cau_hinh_nho).thong_ke_doan().set_index("segment_id")
    d1 = doan.loc[1]
    assert (d1["so_lan_do"], d1["so_ngay"], d1["so_khung_gio"], d1["so_o_ngay_gio"]) == (3, 2, 2, 3)
    assert (d1["so_lan_un_tac"], d1["so_ngay_co_un_tac"], d1["so_o_co_un_tac"]) == (2, 2, 2)
    assert d1["ty_le_ngay_un_tac_pt"] == 100.0 and d1["toc_do_trung_vi"] == 4.0
    # doan 3: mot lan do 1 km/h = 100% nhung thieu mau -> khong xep hang
    assert doan.loc[3, "ty_le_ban_ghi_un_tac_pt"] == 100.0 and not doan.loc[3, "du_mau"]
    assert "so_lan_do 1 < 2" in doan.loc[3, "ly_do"] and pd.isna(doan.loc[3, "hang"])
    # doan 5 du mau nhung khong co ngay un tac -> khong co hang
    assert doan.loc[5, "du_mau"] and pd.isna(doan.loc[5, "hang"])
    # doan 1 va 2 cung ten 'A' nhung la hai doan khac nhau
    assert doan.loc[2, "ten_duong"] == "A" and doan.loc[2, "ty_le_ngay_un_tac_pt"] == pytest.approx(
        33.333, abs=1e-3)


def test_tra_loi_cau_hoi_diem_nghen_xep_hang(bang_d: pd.DataFrame, cau_hinh_nho: CauHinh) -> None:
    ket_qua = PhanTichTocDo(bang_d, cau_hinh_nho).tra_loi_cau_hoi()
    assert ket_qua["diem_nghen_ma_doan"] == "1;4;2"  # 100% > 50% > 33,33% ngay
    assert ket_qua["so_doan_du_mau_diem_nghen"] == 4
    assert ket_qua["diem_nghen_1_ma_doan"] == 1 and ket_qua["diem_nghen_1_ten_duong"] == "A"
    assert ket_qua["diem_nghen_1_ty_le_ngay_un_tac_pt"] == 100.0
    assert ket_qua["diem_nghen_1_so_ngay"] == 2


def test_tra_loi_cau_hoi_it_hon_top_n(bang_d: pd.DataFrame, tmp_path: Path) -> None:
    cau_hinh = cau_hinh_sua(tmp_path, diem_nghen={
        "so_lan_do_toi_thieu": 2, "so_ngay_toi_thieu": 2, "so_khung_gio_toi_thieu": 1,
        "so_diem_nghen": 10})
    ket_qua = PhanTichTocDo(bang_d, cau_hinh).tra_loi_cau_hoi()
    assert ket_qua["so_diem_nghen"] == 3 and "chi 3 doan du mau" in ket_qua["ghi_chu"]


def test_tra_loi_cau_hoi_khong_co_doan_du_mau(bang_d: pd.DataFrame) -> None:
    ket_qua = tra_loi_cau_hoi(bang_d)  # nguong that: >= 20 lan do, 5 ngay -> khong doan nao
    assert ket_qua["so_doan_du_mau_diem_nghen"] == 0 and ket_qua["so_diem_nghen"] == 0
    assert ket_qua["diem_nghen_ma_doan"] == "" and ket_qua["diem_nghen_1_ma_doan"] is None
    assert "khong xac dinh diem nghen" in ket_qua["ghi_chu"]
    json.dumps(ket_qua, allow_nan=False)


def test_tra_loi_cau_hoi_hoa_thu_hang_theo_ma_doan(cau_hinh_nho: CauHinh) -> None:
    # hai doan giong het chi so -> ma doan nho hon dung truoc, khong phu thuoc thu tu dong
    dong = [(f"2020-08-0{n} 08:00", ma, 2, 1, "trunk", "X") for ma in (9, 7) for n in (1, 2)]
    bang = tao_bang(dong).sample(frac=1.0, random_state=20262)
    top = PhanTichTocDo(bang, cau_hinh_nho).diem_nghen()
    assert top["segment_id"].tolist() == [7, 9] and top["hang"].tolist() == [1, 2]


def test_tra_loi_cau_hoi_khong_sap_xep_va_bat_bien(bang_d: pd.DataFrame,
                                                    cau_hinh_nho: CauHinh) -> None:
    ban_sao = bang_d.copy()
    a = PhanTichTocDo(bang_d, cau_hinh_nho).tra_loi_cau_hoi()
    b = PhanTichTocDo(bang_d.sample(frac=1.0, random_state=1), cau_hinh_nho).tra_loi_cau_hoi()
    assert a == b
    pd.testing.assert_frame_equal(bang_d, ban_sao)


def test_tra_loi_cau_hoi_bang_rong(bang_sach: pd.DataFrame) -> None:
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(bang_sach.iloc[0:0])


def test_tra_loi_cau_hoi_thieu_cot_loai_duong(bang_sach: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError, match="street_type"):
        tra_loi_cau_hoi(bang_sach.drop(columns=["street_type"]))


def test_tra_loi_cau_hoi_thieu_cot_toc_do(bang_sach: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(bang_sach.drop(columns=["velocity"]))


# ----------------------------------------------------------- do on dinh


def test_tra_loi_cau_hoi_hai_kich_ban_khac_do_phu(bang_d: pd.DataFrame,
                                                 cau_hinh_nho: CauHinh) -> None:
    # kich ban giu toan bo co them 2 lan do 1 km/h cua doan 3 -> doan 3 du mau, hang 1
    them = tao_bang([("2020-08-02 10:00", 3, 1, 2, "primary", "B"),
                     ("2020-08-03 10:00", 3, 1, 2, "primary", "B")])
    giu = pd.concat([bang_d, them], ignore_index=True)
    do_nhay = PhanTichDoNhay(bang_d, giu, cau_hinh_nho)
    tom_tat = do_nhay.tom_tat()
    assert (tom_tat["so_doan_du_mau_chinh"], tom_tat["so_doan_du_mau_giu_toan_bo"],
            tom_tat["so_doan_du_mau_chung"]) == (4, 5, 4)
    assert tom_tat["so_diem_nghen_giao_nhau"] == 2  # {1, 4, 2} va {3, 1, 4}
    assert tom_tat["ty_le_giao_diem_nghen_pt"] == pytest.approx(66.67)
    bang = do_nhay.bang_so_sanh_diem_nghen().set_index("segment_id")
    assert bang.loc[3, "tinh_trang"] == "khong_con_du_mau_o_kich_ban_chinh"
    assert bang.loc[1, "hang_chinh"] == 1 and bang.loc[1, "hang_giu_toan_bo"] == 2
    assert bang.loc[1, "tinh_trang"] == "doi_hang"
    nhom = do_nhay.bang_so_sanh_nhom()
    cap_2 = nhom[(nhom["theo"] == "street_level") & (nhom["nhom"] == 2)].iloc[0]
    assert cap_2["so_ban_ghi_chinh"] == 4 and cap_2["so_ban_ghi_giu_toan_bo"] == 6


def test_tra_loi_cau_hoi_do_nhay_khong_chia_0(cau_hinh_nho: CauHinh) -> None:
    bang = tao_bang([("2020-08-01 08:00", 1, 30, 1, "trunk", "A")])  # khong doan nao du mau
    tom_tat = PhanTichDoNhay(bang, bang, cau_hinh_nho).tom_tat()
    assert tom_tat["so_diem_nghen_chinh"] == 0 and tom_tat["ty_le_giao_diem_nghen_pt"] is None


def test_tra_loi_cau_hoi_ngay_chi_phoi(bang_d: pd.DataFrame, cau_hinh_nho: CauHinh) -> None:
    # 01/08 co 6 ban ghi (nhieu nhat); bo ngay do thi moi doan con toi da 2 ngay
    bang = PhanTichTocDo(bang_d, cau_hinh_nho).kiem_tra_ngay_chi_phoi().set_index("tap")
    assert (bang["ngay"] == "2020-08-01").all() and bang.loc["chi_ngay_chi_phoi", "so_ban_ghi"] == 6
    assert bang.loc["toan_bo", "giao_diem_nghen_voi_toan_bo"] == 3
    assert bang.loc["chi_ngay_chi_phoi", "so_doan_du_mau_diem_nghen"] == 0


def test_tra_loi_cau_hoi_do_nhay_luoi_nguong(tmp_path: Path) -> None:
    # 31 lan do 1 km/h lien tiep (doan 1) + doan 2 binh thuong; luoi thu nho 60 giay x {30, 60}
    du_lieu = copy.deepcopy(yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8")))
    du_lieu["nghi_van_lap"]["luoi_khao_sat"] = {
        "khoang_cach_giay": [60], "thoi_luong_phut": [30, 60], "so_thoi_diem": [30]}
    cau_hinh = CauHinh(du_lieu, thu_muc_goc=tmp_path)
    dong = [(f"2020-08-01 07:{k:02d}", 1, 1, 1, "trunk", "A") for k in range(31)]
    dong += [("2020-08-01 12:00", 2, 20, 2, "primary", "B")]
    bang = DoNhayNguongChuoi(tao_bang(dong), cau_hinh).bang_ket_qua()
    assert bang["kich_ban"].tolist() == ["khong_loc", "loc_chuoi", "loc_chuoi", "bo_moi_v1"]
    assert bang["so_dong_con_lai"].tolist() == [32, 1, 32, 1]
    assert bang.iloc[1]["la_quy_tac_chon"] and bang.iloc[1]["ty_le_un_tac_chung_pt"] == 0.0
    assert bang.iloc[0]["ty_le_un_tac_chung_pt"] == pytest.approx(96.88)


def test_tong_hop_theo_tuyen_duong(bang_d: pd.DataFrame, tmp_path: Path) -> None:
    # ten A gom doan 1, 2 (6 lan do, 3 un tac); C: doan 4 (3 lan do, 1 un tac); B, D < 3 lan do
    du_lieu = copy.deepcopy(yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8")))
    du_lieu["phan_tich"]["tuyen_duong"].update(so_ban_ghi_toi_thieu=3, so_doan_toi_thieu=1)
    bang = PhanTichTocDo(bang_d, CauHinh(du_lieu, thu_muc_goc=tmp_path)).thong_ke_tuyen_duong()
    assert bang["ten_duong"].tolist() == ["A", "C"]
    assert bang.iloc[0][["so_lan_do", "so_lan_un_tac", "so_doan", "so_ngay"]].tolist() == [
        6, 3, 2, 3]
    assert bang["ty_le_ban_ghi_un_tac_pt"].tolist() == [50.0, 33.33]
    # nguong that (500 ban ghi, 5 doan): khong ten nao dat -> bang rong du cot
    rong = PhanTichTocDo(bang_d, CauHinh.mac_dinh()).thong_ke_tuyen_duong()
    assert rong.empty and "ty_le_ban_ghi_un_tac_pt" in rong.columns


def test_bang_truoc_sau_lam_sach_du_lieu_mau(bang_tho: pd.DataFrame,
                                            bang_sach: pd.DataFrame) -> None:
    # Dap an tinh tay: tests/du_lieu_mau/DAP_AN.md muc 7
    cau_hinh = CauHinh.mac_dinh()
    do_luong = DoLuongLoi(bang_tho, cau_hinh)
    ban_sao = bang_sach.copy()
    bang = BangTruocSauLamSach(do_luong.bang_loi_theo_cot(),
                               thong_ke_lam_sach(bang_tho, bang_sach), do_luong.chi_tiet,
                               bang_sach, len(bang_tho), cau_hinh).bang()
    assert bang.columns.tolist() == ["loai_khuyet_tat", "don_vi", "truoc_xu_ly", "da_xu_ly",
                                     "sau_xu_ly", "la_khoa_de_bai", "ghi_chu"]
    assert bang["truoc_xu_ly"].tolist() == [15, 3, 5, 0, 1, 1, 11]
    assert bang["da_xu_ly"].tolist()[:6] == [6, 3, 5, 0, 1, 1]
    assert pd.isna(bang["da_xu_ly"].iloc[6])
    assert bang["sau_xu_ly"].tolist() == [3, 0, 0, 0, 0, 0, 7]
    assert bang["la_khoa_de_bai"].tolist() == [True, False, True, False, True, True, False]
    assert bang.at[0, "ghi_chu"].startswith("sau xu ly con 3 o max_velocity giu nguyen")
    assert bang.at[1, "ghi_chu"] == "velocity ngoai [0, 120] km/h: 1; length < 1: 2"
    pd.testing.assert_frame_equal(bang_sach, ban_sao)


def test_bang_truoc_sau_lam_sach_dau_vao_rong(bang_tho: pd.DataFrame,
                                             bang_sach: pd.DataFrame) -> None:
    do_luong = DoLuongLoi(bang_tho, CauHinh.mac_dinh())
    with pytest.raises(DuLieuRongError):
        BangTruocSauLamSach(do_luong.bang_loi_theo_cot(), {}, {}, bang_sach.iloc[0:0], 0,
                            CauHinh.mac_dinh())

