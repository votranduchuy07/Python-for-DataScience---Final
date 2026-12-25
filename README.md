# Phân tích hiệu năng lưu thông mạng lưới đường bộ Thành phố Hồ Chí Minh theo đoạn đường

Đồ án cuối kỳ môn MTH10605 – Python cho Khoa học Dữ liệu, Nhóm 22. Chương trình nạp hai bảng dữ
liệu giao thông, làm sạch, tính thống kê và vẽ biểu đồ bằng một lệnh duy nhất.

| MSSV | Họ và tên |
|---|---|
| 25280060 | Võ Trần Đức Huy |
| 25280107 | Đinh Thanh Huy |
| 25280064 | Nguyễn Kim |
| 25280054 | Phan Nguyễn Tường Vy |

Phần việc của từng người nằm trong [PHAN_CONG.md](PHAN_CONG.md).

## Cau hoi phan tich

Vận tốc lưu thông và tỷ lệ ùn tắc khác nhau thế nào giữa các cấp đường, loại đường, và những tuyến
đường nào là điểm nghẽn thường xuyên nhất tại TP.HCM?

Trong đồ án, một lần đo được tính là **ùn tắc** khi `velocity < 5` km/h (đúng 5 km/h thì không
tính). Đây là ngưỡng quy ước của nhóm, đặt tại `phan_tich.nguong_un_tac` trong `cau_hinh.yaml`.

## Nguon du lieu

Bộ dữ liệu [Traffic Flow data in Ho Chi Minh City, Viet Nam](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam)
do Thanh Nguyen công bố trên Kaggle, phiên bản 6, giấy phép CC0 1.0. Nhóm dùng hai tệp:

| Tệp | Mỗi dòng là | Số dòng | Số cột | Link tải |
|---|---|---|---|---|
| `segment_status.csv` | một lần đo vận tốc trên một đoạn đường | 90.938 | 4 | [Kaggle](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam?select=segment_status.csv) |
| `segments.csv` | một đoạn đường: tên, cấp, loại, chiều dài, hai nút đầu cuối | 84.633 | 11 | [Kaggle](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam?select=segments.csv) |

- **Cách ghép:** ghép trái theo `segment_status.segment_id = segments._id`. Cả 90.938 lần đo đều
  tìm được đoạn đường tương ứng.
- **Thời gian đo:** từ 03/07/2020 đến 22/04/2021, đã đổi từ UTC sang giờ Việt Nam.
- **Ý nghĩa, đơn vị và miền giá trị từng cột:** xem
  [tai_lieu/tu_dien_du_lieu.md](tai_lieu/tu_dien_du_lieu.md).

## Cach chay

Cần Python 3.12 trở lên. Các lệnh dưới đây chạy từ thư mục gốc của đồ án.

**Bước 1. Tải mã nguồn** (bỏ qua nếu đã có thư mục đồ án):

```bash
git clone https://github.com/votranduchuy07/Python-for-DataScience---Final.git
cd Python-for-DataScience---Final
```

**Bước 2. Kiểm tra dữ liệu thô.** Thư mục `data/raw/` phải có `segments.csv` và
`segment_status.csv`. Nếu thiếu, tải hai tệp dưới đây rồi chép vào `data/raw/`, giữ nguyên tên tệp:

- `segments.csv`: <https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam?select=segments.csv>
- `segment_status.csv`: <https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam?select=segment_status.csv>

**Bước 3. Tạo môi trường ảo, cài thư viện và chạy toàn bộ.**

Windows:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Linux hoặc macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Lệnh cuối mất khoảng 30 đến 70 giây tuỳ máy. Chạy thành công thì màn hình hiện:

```text
[xong] nap
[xong] lam-sach
[xong] phan-tich
[xong] bieu-do
```

Kết quả nằm trong `ket_qua/`: 17 bảng CSV, 6 biểu đồ PNG, `tom_tat.json` và `nhat_ky.log`.

**Chạy riêng từng giai đoạn** (theo đúng thứ tự, vì giai đoạn sau đọc kết quả của giai đoạn trước):

```bash
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

**Chạy kiểm thử** (101 hàm kiểm thử, 176 ca):

```bash
pytest -q
```

## Cau truc thu muc

```text
.
|-- README.md
|-- PHAN_CONG.md              bảng phân công và số commit
|-- requirements.txt          thư viện, ghim phiên bản chính xác
|-- cau_hinh.yaml             mọi đường dẫn, ngưỡng và tham số
|-- chay.py                   điểm vào duy nhất của chương trình
|-- pyproject.toml            cấu hình pytest
|-- .gitignore
|-- data/
|   |-- raw/                  dữ liệu gốc, chỉ đọc
|   |-- external/             bảng tra cứu ngoài (chưa dùng)
|   |-- interim/              dữ liệu trung gian, sinh ra từ mã
|   `-- processed/            dữ liệu sạch, sinh ra từ mã
|-- src/
|   `-- giao_thong/
|       |-- __init__.py       xuất sáu hàm công khai
|       |-- cau_hinh.py       đọc và kiểm tra cau_hinh.yaml
|       |-- lop_co_so.py      lớp trừu tượng và các ngoại lệ
|       |-- nap.py            đọc và ghép hai nguồn
|       |-- lam_sach.py       các bước làm sạch
|       |-- phan_tich.py      thống kê, xếp hạng, độ nhạy
|       |-- bieu_do.py        vẽ biểu đồ
|       `-- quy_trinh.py      nối bốn giai đoạn
|-- tests/                    7 tệp test_*.py, conftest.py
|   `-- du_lieu_mau/          dữ liệu nhỏ kèm đáp án tính tay
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/                  sinh ra từ mã
|   |-- hinh/
|   |-- bang/
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    |-- tu_dien_du_lieu.md
    |-- quyet_dinh_lam_sach.md
    |-- co_so_phan_tich.md
    `-- tra_loi_cau_hoi.md
```

`data/` và `ket_qua/` nằm trong `.gitignore`, nên bảng và biểu đồ chỉ xuất hiện sau khi chạy chương trình.

## Danh sach lop

Chương trình có 42 lớp. Tên tệp tính từ `src/giao_thong/`.

| Tên lớp | Tệp | Trách nhiệm |
|---|---|---|
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml` và kiểm tra tham số trước khi chạy. |
| `NguonDuLieu` (trừu tượng) | `lop_co_so.py` | Quy định giao diện chung cho một nguồn dữ liệu dạng tệp. |
| `NapCsv` | `nap.py` | Đọc một tệp CSV và giữ mọi ô ở dạng chuỗi. |
| `NapJson` | `nap.py` | Đọc một tệp JSON, kể cả JSON lồng nhau, và làm phẳng thành bảng. |
| `HopNhatNguon` | `nap.py` | Ghép bảng vận tốc với bảng đoạn đường và đếm khoá không khớp. |
| `BoNapDuLieu` | `nap.py` | Tìm tệp, chọn lớp nạp theo đuôi tệp rồi gọi bước ghép. |
| `BuocLamSach` (trừu tượng) | `lam_sach.py` | Quy định giao diện chung `ap_dung()` cho một bước làm sạch. |
| `ChuyenKieuDuLieu` | `lam_sach.py` | Chuyển cột số và thời gian về đúng kiểu, đổi ô sai kiểu hoặc ngoài miền thành ô thiếu. |
| `ChuanHoaDanhMuc` | `lam_sach.py` | Đưa các cách viết khác nhau của cùng một danh mục về một dạng chuẩn. |
| `XuLyGiaTriThieu` | `lam_sach.py` | Xử lý ô thiếu theo quy tắc riêng của từng cột. |
| `LoaiBanGhiTrung` | `lam_sach.py` | Loại các lần đo trùng chính xác theo khoá sự kiện. |
| `LoaiChuoiGiaTriLap` | `lam_sach.py` | Loại các chuỗi 1 km/h lặp kéo dài bị nghi là giá trị kẹt. |
| `BaoCaoLamSach` | `lam_sach.py` | Ghi lại số ô và số dòng đã xử lý theo từng loại khuyết tật. |
| `BoLamSach` | `lam_sach.py` | Chạy lần lượt các bước làm sạch trên bản sao của dữ liệu. |
| `DoLuongLoi` | `lam_sach.py` | Đo mức độ từng khuyết tật để lập bảng và vẽ hình. |
| `PhanTichTocDo` | `phan_tich.py` | Tính vận tốc, tỷ lệ ùn tắc và xếp hạng điểm nghẽn. |
| `BangTruocSauLamSach` | `phan_tich.py` | Lập bảng so sánh khuyết tật trước và sau làm sạch. |
| `PhanTichDoNhay` | `phan_tich.py` | So sánh kết quả chính với kịch bản giữ toàn bộ số đo 1 km/h. |
| `DoNhayNguongChuoi` | `phan_tich.py` | Kiểm tra kết luận có đổi không khi thay ngưỡng lọc chuỗi lặp. |
| `BieuDo` (trừu tượng) | `bieu_do.py` | Quy định cách vẽ và lưu một biểu đồ ra tệp PNG. |
| `HinhNhom` | `bieu_do.py` | Giữ phần vẽ chung cho các hình so sánh theo nhóm đường. |
| `HinhCapDuong` | `bieu_do.py` | Vẽ vận tốc trung vị và tỷ lệ ùn tắc theo cấp đường. |
| `HinhLoaiDuong` | `bieu_do.py` | Vẽ vận tốc trung vị và tỷ lệ ùn tắc theo loại đường. |
| `HinhDiemNghen` | `bieu_do.py` | Vẽ tỷ lệ ngày có ùn tắc của các điểm nghẽn đứng đầu. |
| `HinhTuyenDuong` | `bieu_do.py` | Vẽ tỷ lệ ùn tắc của các tuyến sau khi gộp đoạn theo tên đường. |
| `HinhLoi` | `bieu_do.py` | Giữ phần dữ liệu chung cho các hình về khuyết tật. |
| `HinhLoiTongQuan` | `bieu_do.py` | Vẽ tổng quan khuyết tật trong dữ liệu thô. |
| `HinhSaiKieuTheoCot` | `bieu_do.py` | Vẽ số ô sai kiểu và ngoài miền của từng cột. |
| `HinhPhanBoTocDo` | `bieu_do.py` | Vẽ phân bố vận tốc trước và sau làm sạch. |
| `HinhBanGhiTrungTheoThang` | `bieu_do.py` | Vẽ tỷ lệ bản ghi trùng theo tháng. |
| `BoVeBieuDo` | `bieu_do.py` | Giữ danh sách biểu đồ và lưu tất cả vào một thư mục. |
| `QuyTrinh` | `quy_trinh.py` | Điều phối bốn giai đoạn và ghi `tom_tat.json`. |
| `LoiDoAn` | `lop_co_so.py` | Làm lớp gốc cho mọi ngoại lệ riêng của chương trình. |
| `CauHinhError` | `lop_co_so.py` | Báo cấu hình thiếu khoá hoặc có giá trị không hợp lệ. |
| `TepKhongTonTaiError` | `lop_co_so.py` | Báo không tìm thấy tệp hoặc thư mục dữ liệu. |
| `DinhDangKhongHoTroError` | `lop_co_so.py` | Báo đuôi tệp chưa có lớp nạp tương ứng. |
| `ThieuCotError` | `lop_co_so.py` | Báo bảng thiếu cột bắt buộc. |
| `DuLieuRongError` | `lop_co_so.py` | Báo bảng không có dòng dữ liệu nào. |
| `CotToanGiaTriThieuError` | `lop_co_so.py` | Báo một cột cần thiết chỉ toàn ô thiếu. |
| `GiaTriDienKhongHopLeError` | `lop_co_so.py` | Báo giá trị điền vào ô thiếu nằm ngoài miền của cột. |
| `XungDotKhoaError` | `lop_co_so.py` | Báo cùng một khoá đoạn đường có thông tin khác nhau. |
| `KhongKhopError` | `lop_co_so.py` | Báo bảng sạch không khớp với kết quả làm sạch lại từ bảng thô. |

**Kế thừa**

- `NguonDuLieu` có hai lớp con `NapCsv` và `NapJson`.
- `BuocLamSach` có năm lớp con, mỗi lớp là một bước làm sạch.
- `BieuDo` có các nhánh `HinhNhom`, `HinhDiemNghen`, `HinhTuyenDuong` và `HinhLoi`.
- `LoiDoAn` có chín lớp ngoại lệ con.

**Quan hệ chứa**

- `BoNapDuLieu` chứa `HopNhatNguon`.
- `BoLamSach` chứa danh sách `BuocLamSach`.
- `BoVeBieuDo` chứa danh sách `BieuDo`.
- `PhanTichDoNhay` chứa hai đối tượng `PhanTichTocDo`, mỗi kịch bản một đối tượng.

## Quyet dinh lam sach du lieu

Số liệu tính trên bảng sau khi ghép (90.938 dòng).

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Thiếu `max_velocity`: 82.320 ô (90,52%) | Giữ nguyên ô trống; bảng sạch còn 73.564 ô | Câu hỏi không dùng cột này, và điền hơn 90% số ô là tạo ra dữ liệu giả. |
| Thiếu `street_name`: 1 ô | Điền "Khong ro" | Tên đường không ảnh hưởng số đo, bỏ dòng sẽ mất một lần đo hợp lệ. |
| `velocity` trên 120 km/h: 107 ô | Coi là thiếu rồi bỏ 107 dòng | Vận tốc này không đáng tin trong đô thị, và thiếu vận tốc thì dòng không trả lời được câu hỏi. |
| `length` bằng 0: 162 ô | Coi là thiếu rồi điền trung vị theo `street_type` | Đoạn đường không thể dài 0 m, nhưng lần đo vận tốc vẫn dùng được. |
| Tên đường viết không thống nhất: 1.150 ô | Chuẩn hoá Unicode, khoảng trắng và chữ hoa/thường | Nếu để nguyên, cùng một đường bị tách thành nhiều nhóm. |
| `street_type` không phải loại đường (house, school, ...): 151 ô | Gộp thành `khac` | Đây là nhãn địa điểm, không phải loại đường. |
| Chuỗi 1 km/h lặp kéo dài: 8.673 dòng, 18 chuỗi | Bỏ chuỗi dài từ 30 phút, có từ 30 thời điểm đo, các lần đo cách nhau không quá 60 giây | Không vận tốc nào khác lặp quá 8,9 phút, trong khi 1 km/h lặp tới 280 phút, nên nghi là giá trị bị kẹt. |
| `velocity` bằng 0 hoặc 1 km/h còn lại: 448 và 12.562 dòng | Giữ lại | Vẫn trong miền hợp lệ và có thể là xe đang đứng yên. |
| Bản ghi trùng: 0 dòng | Kiểm tra trùng theo `segment_id`, `updated_at`, `velocity` | Hai lần đo khác thời điểm là hai quan sát khác nhau, dù cùng vận tốc. |
| Sai kiểu dữ liệu: 0 ô | Chỉ nhận ô khớp đầy đủ dạng số hoặc thời gian | Không tự đoán giá trị từ chuỗi mơ hồ. |

**Số dòng qua từng bước:** 90.938 → 90.831 (bỏ 107 dòng vận tốc ngoài miền) → 82.158 (bỏ 8.673 dòng
thuộc chuỗi lặp).

**Số liệu `thong_ke_lam_sach`:** `gia_tri_thieu` 270, `ban_ghi_trung` 0, `kieu_sai` 0,
`danh_muc_chuan_hoa` 1.301. Số 270 gồm 107 ô `velocity`, 162 ô `length` và 1 ô `street_name`.

Việc bỏ chuỗi 1 km/h là giả định của nhóm, chưa có nguồn nào xác nhận đó là lỗi đo. Bằng chứng đầy
đủ nằm trong [tai_lieu/quyet_dinh_lam_sach.md](tai_lieu/quyet_dinh_lam_sach.md).

## Ket qua chinh

Số liệu lấy từ `ket_qua/tom_tat.json` và các bảng trong `ket_qua/bang/`. Dữ liệu sạch có 82.158 lần
đo trên 10.000 đoạn đường. Tính chung, vận tốc trung vị là **21 km/h** và **23,96%** số lần đo là ùn tắc.

**1. Theo cấp đường** (bảng `b1`, hình `h1`): cấp 4 chậm nhất và có tỷ lệ ùn tắc cao nhất.

| Cấp đường | Số lần đo | Số đoạn | Vận tốc trung vị (km/h) | Tỷ lệ ùn tắc |
|---|---|---|---|---|
| 1 | 2.777 | 575 | 48 | 10,48% |
| 2 | 23.214 | 2.707 | 23 | 25,01% |
| 3 | 9.692 | 1.664 | 24 | 14,15% |
| 4 | 46.475 | 5.054 | **18** | **26,28%** |

Nguồn dữ liệu không giải thích ý nghĩa của mã cấp 1 đến 4, nên nhóm chỉ so sánh giữa các mã.

**2. Theo loại đường** (bảng `b2`, hình `h2`): 9 trong 13 loại đủ mẫu để xếp hạng.

- Chậm nhất là `residential`, trung vị 15 km/h, nhưng loại này chỉ có 202 lần đo.
- Ùn tắc nhiều nhất là `tertiary` với 26,57%. Ba loại kế tiếp rất sát: `primary_link` 25,96%,
  `unclassified` 25,49% và `primary` 25,01%.
- Nhanh nhất là `trunk`, trung vị 48 km/h.

**3. Điểm nghẽn thường xuyên nhất** (bảng `b7`, hình `h3`): nhóm xếp hạng 330 đoạn đủ mẫu, trước hết
theo tỷ lệ ngày có ùn tắc. Cả 10 đoạn đứng đầu đều thuộc cấp 4.

| Hạng | Mã đoạn | Tên đường | Ngày có ùn tắc / ngày có đo | Tỷ lệ lần đo ùn tắc |
|---|---|---|---|---|
| 1 | 5826 | Tân Quý | 8/8 | 84,62% |
| 2 | 21263 | Trương Định | 12/12 | 92,00% |
| 3 | 57782 | Đường Lý Thường Kiệt | 16/17 | 75,07% |
| 4 | 47407 | Đường Lý Thường Kiệt | 14/15 | 93,76% |
| 5 | 47393 | Đường Lý Thường Kiệt | 11/12 | 61,82% |
| 6 | 5827 | Tân Quý | 10/11 | 86,57% |
| 7 | 21262 | Nguyễn Bỉnh Khiêm | 8/9 | 60,91% |
| 8 | 47406 | Đường Lý Thường Kiệt | 6/7 | 86,86% |
| 9 | 57767 | Đường Lý Thường Kiệt | 6/7 | 97,50% |
| 10 | 57763 | Đường Lý Thường Kiệt | 6/7 | 92,41% |

Khi gộp các đoạn theo tên đường (bảng `b17`, hình `h5`), Trương Định có tỷ lệ ùn tắc cao nhất:
83,43% (1.047 trên 1.255 lần đo).

**Điều kiện đủ mẫu**

- Cấp và loại đường: từ 200 lần đo, 30 đoạn và 10 ngày.
- Đoạn đường: từ 20 lần đo, 5 ngày và 3 khung giờ.
- Tuyến đường: từ 500 lần đo và 5 đoạn.

**Giới hạn khi đọc kết quả**

- Tỷ lệ ùn tắc là tỷ lệ **số lần đo**, không phải tỷ lệ thời gian hay số xe.
- Dữ liệu đo không đều: riêng ngày 03/08/2020 chiếm 43,93% số lần đo, nên kết quả không đại diện cho
  toàn thành phố.
- Nhóm ùn tắc nhiều nhất phụ thuộc cách xử lý số đo 1 km/h. Nếu giữ toàn bộ, cấp 2 đứng đầu với
  37,13% thay vì cấp 4. Cấp 4 chậm nhất và danh sách 10 điểm nghẽn thì không đổi.

Câu trả lời đầy đủ nằm trong [tai_lieu/tra_loi_cau_hoi.md](tai_lieu/tra_loi_cau_hoi.md).

## Moi truong

| Hệ điều hành | Phiên bản Python | Đã chạy thử |
|---|---|---|
| Windows 11 | 3.14.8 | Toàn bộ chương trình |
| Linux | 3.14.6 | Toàn bộ chương trình và 176 ca kiểm thử |
| Linux | 3.12 | 176 ca kiểm thử |

Thư viện chính: pandas 3.1.1, NumPy 2.5.5, Matplotlib 3.11.2, PyYAML 6.0.3 và pytest 9.2.0. Danh sách
đầy đủ nằm trong `requirements.txt`. Hạt giống ngẫu nhiên cố định `seed: 20262` trong `cau_hinh.yaml`.
