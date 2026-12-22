"""Fixture dung chung cho kiem thu: chi doc du lieu trong tests/du_lieu_mau."""

from pathlib import Path

import pandas as pd
import pytest

from giao_thong import lam_sach, nap_du_lieu

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


@pytest.fixture
def thu_muc_mau() -> Path:
    """Thu muc chua hai tep mau segments.csv va segment_status.csv."""
    return THU_MUC_MAU


@pytest.fixture
def bang_tho(thu_muc_mau: Path) -> pd.DataFrame:
    """Bang hop nhat 11 dong tu du lieu mau."""
    return nap_du_lieu(thu_muc_mau)


@pytest.fixture
def bang_sach(bang_tho: pd.DataFrame) -> pd.DataFrame:
    """Bang mau da lam sach (7 dong)."""
    return lam_sach(bang_tho)
