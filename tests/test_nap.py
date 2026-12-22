"""Kiem thu ham nap_du_lieu."""

import json
from pathlib import Path

import pytest

from giao_thong import nap_du_lieu
from giao_thong.lop_co_so import DinhDangKhongHoTroError, DuLieuRongError, TepKhongTonTaiError


def test_nap_du_lieu_thu_muc_hop_nhat_hai_nguon(thu_muc_mau: Path) -> None:
    df = nap_du_lieu(thu_muc_mau)
    assert len(df) == 11
    assert {"segment_id", "velocity", "street_name", "street_level"} <= set(df.columns)
    # dong co khoa mo coi (segment_id = 99) van duoc giu, cot doan duong de trong
    mo_coi = df[df["segment_id"] == "99"]
    assert len(mo_coi) == 1 and mo_coi["street_level"].isna().all()


def test_nap_du_lieu_mot_tep_csv_giu_dang_chuoi(thu_muc_mau: Path) -> None:
    df = nap_du_lieu(thu_muc_mau / "segments.csv")
    assert df.shape == (5, 11)
    assert df.loc[2, "street_name"] == " Bàu Cát "
    assert df["max_velocity"].isna().sum() == 3


def test_nap_du_lieu_tep_json_long_nhau(tmp_path: Path) -> None:
    tep = tmp_path / "trang_thai.json"
    tep.write_text(json.dumps({"data": [
        {"segment_id": 1, "velocity": 20, "thoi_gian": {"utc": "2020-08-01T00:00:00Z"}},
        {"segment_id": 2, "velocity": None, "thoi_gian": {"utc": "2020-08-01T01:00:00Z"}},
    ]}), encoding="utf-8")
    df = nap_du_lieu(tep)
    assert list(df.columns) == ["segment_id", "velocity", "thoi_gian.utc"]
    assert df.loc[0, "velocity"] == "20" and df["velocity"].isna().sum() == 1


def test_nap_du_lieu_duong_dan_khong_ton_tai(tmp_path: Path) -> None:
    with pytest.raises(TepKhongTonTaiError):
        nap_du_lieu(tmp_path / "khong_co.csv")


def test_nap_du_lieu_dinh_dang_khong_ho_tro(tmp_path: Path) -> None:
    tep = tmp_path / "du_lieu.txt"
    tep.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(DinhDangKhongHoTroError):
        nap_du_lieu(tep)


def test_nap_du_lieu_thu_muc_thieu_mot_nguon(tmp_path: Path, thu_muc_mau: Path) -> None:
    (tmp_path / "segments.csv").write_bytes((thu_muc_mau / "segments.csv").read_bytes())
    with pytest.raises(TepKhongTonTaiError):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_tep_csv_rong(tmp_path: Path) -> None:
    tep = tmp_path / "rong.csv"
    tep.write_text("", encoding="utf-8")
    with pytest.raises(DuLieuRongError):
        nap_du_lieu(tep)
