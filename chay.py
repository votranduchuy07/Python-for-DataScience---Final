"""Diem vao duy nhat cua chuong trinh.

Cach goi:
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap | lam-sach | phan-tich | bieu-do
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

THU_MUC_GOC = Path(__file__).resolve().parent
CAC_GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"]


def doc_tham_so(danh_sach: list[str] | None = None) -> argparse.Namespace:
    """Doc tham so dong lenh.

    Tham so:
        danh_sach: danh sach tham so; None thi doc tu sys.argv.

    Tra ve:
        Namespace co hai thuoc tinh giai_doan va cau_hinh.
    """
    bo_doc = argparse.ArgumentParser(description="Phan tich toc do giao thong TP.HCM")
    bo_doc.add_argument("--giai-doan", required=True, choices=CAC_GIAI_DOAN,
                        help="giai doan can chay")
    bo_doc.add_argument("--cau-hinh", default="cau_hinh.yaml",
                        help="tep cau hinh YAML (mac dinh: cau_hinh.yaml o thu muc goc)")
    return bo_doc.parse_args(danh_sach)


def cai_dat_nhat_ky(duong_dan: Path) -> None:
    """Ghi nhat ky muc INFO vao tep, ghi de lan chay truoc.

    Tham so:
        duong_dan: tep nhat ky.

    Tra ve:
        None.
    """
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, force=True,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(duong_dan, mode="w", encoding="utf-8")],
    )
    logging.getLogger("matplotlib").setLevel(logging.WARNING)


def main(danh_sach: list[str] | None = None) -> int:
    """Chay cac giai doan duoc yeu cau va tra ve ma thoat.

    Tham so:
        danh_sach: danh sach tham so dong lenh; None thi doc tu sys.argv.

    Tra ve:
        0 khi thanh cong, 1 khi co loi.
    """
    tham_so = doc_tham_so(danh_sach)
    sys.path.insert(0, str(THU_MUC_GOC / "src"))
    from giao_thong.cau_hinh import CauHinh
    from giao_thong.lop_co_so import LoiDoAn
    from giao_thong.quy_trinh import QuyTrinh

    try:
        tep_cau_hinh = Path(tham_so.cau_hinh)
        if not tep_cau_hinh.is_absolute():
            tep_cau_hinh = THU_MUC_GOC / tep_cau_hinh
        CauHinh.dat_tep_mac_dinh(tep_cau_hinh)
        cau_hinh = CauHinh.mac_dinh()
        cai_dat_nhat_ky(cau_hinh.duong_dan("nhat_ky"))
        logging.getLogger("chay").info("Dung %r tu tep %s", cau_hinh, tep_cau_hinh.name)
        quy_trinh = QuyTrinh(cau_hinh)
        cac_buoc = QuyTrinh.GIAI_DOAN if tham_so.giai_doan == "tat-ca" else [tham_so.giai_doan]
        for giai_doan in cac_buoc:
            quy_trinh.chay(giai_doan)
            print(f"[xong] {giai_doan}", flush=True)
    except LoiDoAn as loi:
        if logging.getLogger().handlers:
            logging.getLogger("chay").error("%s: %s", type(loi).__name__, loi)
        print(f"[loi] {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    except Exception as loi:  # loi khong luong truoc: khong de truy vet tran ra man hinh
        if logging.getLogger().handlers:
            logging.getLogger("chay").exception("Loi khong luong truoc")
        print(f"[loi] {type(loi).__name__}: {loi} (chi tiet trong ket_qua/nhat_ky.log)",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
