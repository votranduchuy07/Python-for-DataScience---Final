# Đáp án tính tay cho bộ dữ liệu mẫu

Dữ liệu: `segments.csv` (5 đoạn đường) và `segment_status.csv` (11 bản ghi tốc độ).
Bảng hợp nhất: 11 dòng (ghép trái `segment_status.segment_id` = `segments._id`).
Ký hiệu `dòng k` = bản ghi có `_id = k` trong `segment_status.csv`.

## Bốn khoá của `thong_ke_lam_sach`

| Khoá | Đáp số | Chi tiết |
|---|---|---|
| `kieu_sai` | 1 | velocity `"20 km/h"` (dòng 4) không đọc trực tiếp được thành số → tách bằng regex thành 20 |
| `danh_muc_chuan_hoa` | 5 | "Quốc lộ 1" → "Quốc Lộ 1" (dòng 2, 10; hai dạng hoà 2–2, chọn dạng đứng trước khi sắp xếp); " Bàu Cát " → "Bàu Cát" (dòng 3, 6); `house` → `khac` (dòng 5) |
| `gia_tri_thieu` | 6 | Bỏ dòng: `updated_at` trống (dòng 6), `velocity` trống sau khi đánh dấu 250 ngoài miền (dòng 3), `street_level` trống do khoá mồ côi 99 (dòng 7) = 3 ô. Điền: `street_name` của dòng 5 = 1 ô; `length` của dòng 2, 10 (giá trị 0 ngoài miền, điền trung vị nhóm `trunk` = 100) = 2 ô |
| `ban_ghi_trung` | 1 | Dòng 9 trùng chính xác dòng 8 (cùng đoạn 3, cùng `updated_at` 11:00:00Z, cùng tốc độ 25) |

## Số liệu bổ sung (không thuộc bốn khoá)

| Số liệu | Đáp số | Chi tiết |
|---|---|---|
| Ô ngoài miền | 3 | velocity 250 > 120 (dòng 3); length 0 < 1 (dòng 2, 10) |
| Ô thiếu được giữ lại | 3 | `max_velocity` của dòng 2, 10 (đoạn 1) và dòng 5 (đoạn 4): giữ nguyên, không điền |
| Dòng xung đột | 2 | Dòng 2 và 10: cùng đoạn 1, cùng thời điểm 03:00:00Z nhưng tốc độ 45 và 40 → giữ cả hai |
| Dòng giữ lại dù cùng tốc độ | 2 | Dòng 0 và 1: cùng đoạn 0, cùng tốc độ 30 nhưng khác thời điểm (00:10:00 và 00:10:20) → không phải trùng |

Số dòng: 11 vào → bỏ 3 dòng thiếu cột thiết yếu (dòng 3, 6, 7) → bỏ 1 dòng trùng (dòng 9) → còn 7 dòng
(`_id` 0, 1, 2, 10, 4, 5, 8 theo thứ tự thời gian rồi `_id`).

## 1. Phân tích trên dữ liệu mẫu đã làm sạch (`tests/test_phan_tich.py`, `tests/test_bieu_do.py`)

Quy ước: giờ Việt Nam (UTC+7), ùn tắc khi `velocity < 5` (đúng 5 km/h không tính). Ngưỡng thật trong
`cau_hinh.yaml`: nhóm đủ mẫu khi ≥ 200 bản ghi, ≥ 30 đoạn, ≥ 10 ngày; đoạn đủ mẫu khi ≥ 20 lần đo,
≥ 5 ngày, ≥ 3 khung giờ.

| Dòng | Đoạn | Cấp | Tốc độ | Ùn tắc |
|---|---|---|---|---|
| 0, 1 | 0 | 1 | 30, 30 | không |
| 2, 10 | 1 | 1 | 45, 40 | không |
| 4, 8 | 3 | 2 | 20, 25 | không |
| 5 | 4 | 4 | 5 | **không** (5 không nhỏ hơn 5) |

- `tong_hop(df, ["street_level"])`: cấp 1 có 4 bản ghi, 2 đoạn, trung vị 35; cấp 2 có 2 bản ghi, 1 đoạn,
  trung vị 22,5; cấp 4 có 1 bản ghi, trung vị 5. Tỷ lệ ùn tắc mọi cấp là 0%.
- Với ngưỡng thật: không cấp, không loại, không đoạn nào đủ mẫu, nên mọi kết luận xếp hạng là `null`
  và `ghi_chu` nêu lý do. Hình H1–H3, H10, H12 vẫn được xuất, kèm thông báo.
- Hình H1: chiều cao cột tỷ lệ ùn tắc bằng đúng cột `ty_le_un_tac_pt` của bảng thống kê theo cấp.

## 2. Bảng D (tạo trong `tests/test_phan_tich.py`, 12 dòng, 5 đoạn, giờ Việt Nam)

| Đoạn | Tên | Cấp / loại | Lần đo (ngày giờ → km/h) |
|---|---|---|---|
| 1 | A | 1 / trunk | 01/08 8h → 4; 01/08 9h → 10; 02/08 8h → 3 |
| 2 | A | 1 / trunk | 01/08 8h → 5; 02/08 8h → 2; 03/08 8h → 20 |
| 3 | B | 2 / primary | 01/08 10h → 1 |
| 4 | C | 2 / primary | 01/08 8h → 30; 02/08 8h → 0; 02/08 9h → 6 |
| 5 | D | 3 / khac | 01/08 8h → 40; 02/08 8h → 50 |

Ngưỡng kiểm thử: nhóm đủ mẫu khi ≥ 2 bản ghi, 1 đoạn, 1 ngày; đoạn đủ mẫu khi ≥ 2 lần đo, 2 ngày,
1 khung giờ; Top 3.

**Toàn bảng.** Tốc độ đã sắp xếp: 0, 1, 2, 3, 4, 5, 6, 10, 20, 30, 40, 50.
- Trung vị = (5 + 6) / 2 = 5,5.
- Ùn tắc 5/12 = 41,67%.
- Ranh giới: 0, 1, 4 là ùn tắc; 5, 6 thì không.

**Cấp đường.**

| Cấp | Bản ghi / đoạn / ngày | Trung vị (Q1–Q3) | Ùn tắc (bản ghi) | Trung vị của trung vị đoạn | TB tỷ lệ ùn tắc đoạn |
|---|---|---|---|---|---|
| 1 | 6 / 2 / 3 | 4,5 (3,25–8,75) | 3/6 = 50% | trung vị(4; 5) = 4,5 | (66,67 + 33,33) / 2 = 50% |
| 2 | 4 / 2 / 2 | trung vị(0, 1, 6, 30) = 3,5 | 2/4 = 50% | trung vị(1; 6) = 3,5 | (100 + 33,33) / 2 = 66,67% |
| 3 | 2 / 1 / 2 | 45 | 0% | 45 | 0% |

- Cấp 1 và cấp 2 hoà nhau ở 50% bản ghi ùn tắc. Tiêu chí phụ là trung vị nhỏ hơn, nên cấp 2 (3,5 < 4,5)
  được chọn là cấp ùn tắc cao nhất.
- Cấp chậm nhất cũng là cấp 2.
- Tính theo đoạn, cấp 2 vẫn ùn tắc cao nhất (66,67%).
- Loại `khac` chỉ được mô tả, không xếp hạng. Chỉ trunk và primary được xếp hạng (2 loại); loại chậm
  nhất là primary.
- Nếu `street_type` thiếu toàn bộ: không có loại nào được xếp hạng (`null`), còn kết quả cấp đường
  không đổi.
- Với ngưỡng thật, không nhóm nào đủ mẫu, nhưng bảng loại đường vẫn mô tả đủ 3 loại.

**Đoạn đường.**

| Đoạn | Lần đo | Ngày | Khung giờ | Ô ngày × giờ | Lần ùn tắc | Ngày có ùn tắc | Ô có ùn tắc | Tỷ lệ ngày | Trung vị | Đủ mẫu | Hạng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3 | 2 | 2 | 3 | 2 | 2 | 2 | 100% | 4 | có | 1 |
| 4 | 3 | 2 | 2 | 3 | 1 | 1 | 1 | 50% | 6 | có | 2 |
| 2 | 3 | 3 | 1 | 3 | 1 | 1 | 1 | 33,33% | 5 | có | 3 |
| 5 | 2 | 2 | 1 | 2 | 0 | 0 | 0 | 0% | 45 | có | — (không có ngày ùn tắc) |
| 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 100% | 1 | **không** (`so_lan_do 1 < 2`) | — |

- Đoạn 1 và 2 cùng tên "A" nhưng được tính riêng theo ID.
- Đoạn 3 có 100% bản ghi ùn tắc nhưng chỉ đo một lần, nên không được xếp hạng.
- Kết quả: 4 đoạn đủ mẫu; điểm nghẽn là `"1;4;2"`.
- Nếu đặt Top 10: chỉ có 3 đoạn, `ghi_chu` ghi "chi 3 doan du mau …". Không hạ ngưỡng để lấp đủ 10.
- Với ngưỡng thật: 0 đoạn đủ mẫu, `diem_nghen_ma_doan = ""`, `ghi_chu` ghi "khong xac dinh diem nghen".
- Xáo trộn thứ tự dòng không làm đổi kết quả, và bảng đầu vào không bị sửa.

**Ngày chi phối.**
- Ngày 01/08 có 6 bản ghi, nhiều nhất.
- Toàn bộ dữ liệu: điểm nghẽn giao với chính nó là 3.
- Chỉ giữ ngày 01/08: mỗi đoạn còn 1 ngày, nên 0 đoạn đủ mẫu.

## 3. Ca biên phân tích

**Hoà thứ hạng.**
- Đoạn 9 và đoạn 7 đều có 2 lần đo 2 km/h, vào 01/08 và 02/08 lúc 8h.
- Các chỉ số giống hệt nhau, nên sắp theo mã đoạn tăng dần: 7 hạng 1, 9 hạng 2. Kết quả không phụ thuộc
  thứ tự dòng.

**Hai kịch bản khác độ phủ.**
- Kịch bản giữ toàn bộ = bảng D thêm 2 lần đo 1 km/h của đoạn 3, vào 02/08 và 03/08 lúc 10h.
- Ở kịch bản này, đoạn 3 có 3 lần đo, 3 ngày, 1 khung giờ, nên đủ mẫu: ngày 100%, ô 3/3 = 100%.
  Đoạn 3 xếp trên đoạn 1 (ngày 100%, ô 2/3).
- Điểm nghẽn: chính {1, 4, 2}; giữ toàn bộ {3, 1, 4}.
  - Giao nhau 2 đoạn, tức 2/3 = 66,67%.
  - Số đoạn đủ mẫu: 4 (chính), 5 (giữ toàn bộ), 4 (chung).
  - Đoạn 3: `khong_con_du_mau_o_kich_ban_chinh`.
  - Đoạn 1: hạng 1 → 2 (`doi_hang`).
  - Cấp 2: 4 → 6 bản ghi.
- Một dòng 30 km/h ở cả hai kịch bản: 0 điểm nghẽn, tỷ lệ giao là `null` (không chia cho 0).

**Hình H3.**
- Đoạn 1: 2 km/h (01/08) và 30 km/h (02/08), tức 1/2 ngày = 50%.
- Đoạn 2: 3 km/h và 4 km/h, tức 2/2 = 100%.
- Thứ hạng [2, 1]. Thanh vẽ từ dưới lên có độ rộng [50, 100].

## 4. Chuỗi `velocity = 1` lặp kéo dài (`tests/test_chuoi_lap.py`)

Cấu hình thật: khoảng cách ≤ 60 giây, thời lượng ≥ 30 phút, ≥ 30 thời điểm. Mốc 01/12/2020 10:00 (UTC+7).

| Ca | Dữ liệu | Thời lượng | Số thời điểm | Đáp án |
|---|---|---|---|---|
| Chuỗi dài đúng biên | 31 lần đo 1 km/h, cách đúng 60 giây | 30 phút | 31 | loại 31 dòng, 1 chuỗi |
| Chuỗi ngắn | 30 lần đo, cách 60 giây | 29 phút | 30 | giữ cả 30 |
| Khoảng cách vượt ngưỡng | 31 lần đo, cách 61 giây | mỗi chuỗi 0 phút | 1 | giữ cả 31 |
| Số thời điểm dưới ngưỡng (cấu hình 40) | 31 lần đo, cách 60 giây | 30 phút | 31 < 40 | giữ cả 31 |
| 1 km/h rời rạc | 40 lần đo xen kẽ 1 và 20 km/h, cách 30 giây | 0 phút | 1 | giữ cả 40 (20 dòng 1 km/h) |
| Khác đoạn | đoạn 1: 16 lần (15 phút), đoạn 2: 15 lần (14 phút) | < 30 | — | giữ cả 31 |
| Tốc độ khác xen giữa | 31 lần, lần thứ 16 là 5 km/h | 14 + 14 phút | 15 + 15 | giữ cả 31 |
| velocity = 0 kéo dài | 31 lần 0 km/h, cách 60 giây | 30 phút | 31 | giữ (chỉ xét 1 km/h) |
| Không có velocity = 1 | 31 lần 20 km/h | — | — | giữ, mọi số liệu = 0 |
| Không sắp xếp | chuỗi dài + 5 lần 30 km/h đoạn 2, xáo trộn | 30 phút | 31 | loại 31, giữ 5 đúng thứ tự vào |
| Thời điểm xung đột | chuỗi dài + 1 dòng 3 km/h cùng thời điểm lần thứ 16 | 14 + 14 phút | 15 + 15 | giữ cả 32; 2 dòng xung đột |
| Trùng chính xác trong chuỗi | chuỗi dài + 1 bản sao lần thứ 11 | 30 phút | 31 | loại cả 32 dòng |
| Tắt quy tắc (`bat: false`) | chuỗi dài | 30 phút | 31 | giữ cả 31 |
| Toàn bộ bị lọc (`lam_sach`) | chỉ có chuỗi dài | — | — | `DuLieuRongError` sau bước `LoaiChuoiGiaTriLap` |
| Nhật ký và bảng khớp | chuỗi dài + 4 lần 12 km/h đoạn 2 | — | — | 35 → 4 dòng; `dong_bi_loai = {nghi_van_lap: 31}`; bốn khoá của đề đều 0; B8: 1 chuỗi, 31 lần đo, 30,0 phút |

## 5. Các lỗi đã sửa (`tests/test_sua_loi.py`, `tests/test_chuoi_lap.py`, `tests/test_phan_tich.py`)

### 5.1. Biên thời lượng chuỗi (so sánh chính xác, không làm tròn trước)

| Dữ liệu | Thời lượng chính xác | Đáp án |
|---|---|---|
| 31 lần đo cách 59,995 giây | 30 × 59,995 = 1.799,85 giây < 1.800 | giữ cả 31 (bản cũ làm tròn 30,00 phút nên loại nhầm) |
| 32 lần đo cách 59,995 giây | 31 × 59,995 = 1.859,845 giây ≥ 1.800 | loại 32 |
| 40 lần đo cách 60,005 giây | mỗi khoảng > 60 giây | mỗi lần đo một chuỗi, giữ 40 |
| 30 thời điểm cách 62 giây + 10 bản sao chính xác (khoảng cách 62, thời lượng 29 phút) | 29 × 62 = 1.798 giây ≥ 1.740 | 40 dòng nhưng 30 thời điểm: ngưỡng 31 → giữ; ngưỡng 30 → loại cả 40 |

### 5.2. Đọc số chặt chẽ

| Chuỗi | Cột / đơn vị khai báo | Kết quả |
|---|---|---|
| "20 mph", "abc1xyz", "10-20", "inf", "nan", "1e3", "12,5", "--5", "5 km/h 5" | velocity / km/h | thiếu, sai kiểu |
| "30", " 30 ", "12.5", "-3" | velocity | 30; 30; 12,5; −3 (hợp lệ) |
| "20 km/h", "20km/h", "20 KM/H" | velocity | 20, đếm sai kiểu đã đổi đơn vị |
| "20 m" | length / (không khai báo) | thiếu, sai kiểu |
| "3.0"; "3.5"; "-0" | số nguyên | 3; thiếu; 0 |
| "9223372036854775807"; "9223372036854775808" | số nguyên | giữ nguyên; tràn int64 → thiếu |
| "9007199254740993" (2^53 + 1) | `s_node_id` | giữ chính xác 9007199254740993 (không qua float) |
| Cột velocity: "20 mph", "abc1xyz", "10-20", "inf", "20 km/h", "30", "250", thiếu | velocity | sai kiểu = 4 + 1 = 5; ngoài miền = 1 (250); giá trị còn lại 20 và 30 |

### 5.3. Hợp nhất khoá đoạn đường

Trạng thái: khoá " 1", "2 ", None, "9", "". Đoạn đường: "1" (Nguyen Hue), "2" (Le Loi), None (X), "2" (" Le Loi ").
- Khoá đoạn "2" lặp lại nhưng sau khi bỏ khoảng trắng thông tin giống nhau → gộp, đếm 1 dòng trùng tương đương.
- Dòng đoạn đường có khoá thiếu bị bỏ (1 dòng), không ghép với khoá thiếu bên trạng thái.
- Kết quả 5 dòng: " 1" → Nguyen Hue; "2 " → Le Loi; None, "9", "" → khoá mồ côi (3; trong đó 2 khoá thiếu).
- Nếu hai dòng "2" có tên khác nhau ("Le Loi" và "Hai Ba Trung") → `XungDotKhoaError` nêu khoá '2'.

### 5.4. Độ nhạy theo lưới ngưỡng (cấu hình thật, lưới thu nhỏ: 60 giây × {30, 60} phút × 30 thời điểm)

Dữ liệu:
- Đoạn 1 (cấp 1, trunk): 31 lần đo 1 km/h, từ 7:00 đến 7:30, cách nhau 60 giây.
- Đoạn 2 (cấp 2, primary): 1 lần đo 20 km/h lúc 12:00.

| Kịch bản | Dòng còn lại | Tỷ lệ ùn tắc chung |
|---|---|---|
| Không lọc | 32 | 31/32 = 96,88% |
| ≥ 30 phút (quy tắc chính, `la_quy_tac_chon`) | 1 | 0% |
| ≥ 60 phút (chuỗi chỉ dài 30 phút → không loại) | 32 | 96,88% |
| Bỏ mọi v = 1 | 1 | 0% |

### 5.5. Số nguyên lớn có ô thiếu

Cột số nguyên (`s_node_id`) có "9007199254740993" (2^53 + 1) và một ô trống:
- Kết quả là kiểu `Int64` với giá trị 9007199254740993 chính xác, ô trống là `<NA>`.
- Không đi qua float, nên không mất chính xác và không báo lỗi "cannot safely cast".

## 6. Tổng hợp theo tuyến (`tests/test_phan_tich.py`, `tests/test_bieu_do.py`)

Khoá gộp tên chỉ dùng tạm trong `thong_ke_tuyen_duong` (không đổi `street_name`, không thuộc khâu
làm sạch), nên bốn khoá của `thong_ke_lam_sach` ở đầu tệp không đổi.

**Theo tuyến trên bảng D** (ngưỡng thử: ≥ 3 bản ghi, ≥ 1 đoạn):

| Tên | Đoạn | Lần đo | Lần ùn tắc (< 5) | Tỷ lệ | Số ngày | Có trong bảng? |
|---|---|---|---|---|---|---|
| A | 1, 2 | 6 | 3 (4, 3, 2) | 50% | 3 | có |
| C | 4 | 3 | 1 (0) | 33,33% | 2 | có |
| B | 3 | 1 | — | — | — | không (1 < 3 bản ghi) |
| D | 5 | 2 | — | — | — | không (2 < 3 bản ghi) |

Với ngưỡng thật (500 bản ghi, 5 đoạn), bảng rỗng.

**Hình H5** (bảng tự tạo trong `tests/test_bieu_do.py`):
- Tuyến X gồm 2 đoạn, tốc độ 2, 3, 4, 40 → 3/4 = 75%.
- Tuyến Y gồm 2 đoạn, tốc độ 1, 30, 30, 30 → 1/4 = 25%.
- Ngưỡng thử ≥ 4 bản ghi, ≥ 2 đoạn: thanh vẽ từ dưới lên là [25, 75], nhãn xám "3/4 · 2 đoạn · 2 ngày".
- Ngưỡng thật: không tuyến nào đạt, hình chỉ hiện thông báo.

## 7. Bảng trước / sau làm sạch b4 (`tests/test_phan_tich.py`)

Lấy từ B3, `thong_ke_lam_sach` và số liệu bổ sung của dữ liệu mẫu (11 → 7 dòng).

| Loại | Đơn vị | Trước | Đã xử lý | Sau | Cách tính tay |
|---|---|---|---|---|---|
| Giá trị thiếu | ô | 15 | 6 | 3 | ô trống sẵn sau hợp nhất: `max_velocity` 6 (dòng 2, 3, 5, 6, 7, 10), `street_name` 2 (dòng 5, 7), `updated_at` 1 (dòng 6), khoá mồ côi 99 (dòng 7) thiếu `s_node_id`, `e_node_id`, `length`, `street_id`, `street_level`, `street_type` = 6 → 15. Sau xử lý còn 3 ô `max_velocity` giữ nguyên (dòng 2, 10, 5) |
| Ngoài miền | ô | 3 | 3 | 0 | velocity 250 (dòng 3) = 1; length 0 (dòng 2, 10) = 2 |
| Danh mục chưa chuẩn hoá | ô | 5 | 5 | 0 | như mục "Bốn khoá" |
| Chuỗi lặp 1 km/h nghi vấn | dòng | 0 | 0 | 0 | dữ liệu mẫu không có velocity = 1 |
| Sai kiểu | ô | 1 | 1 | 0 | "20 km/h" (dòng 4) |
| Bản ghi trùng | dòng | 1 | 1 | 0 | dòng 9 trùng dòng 8 |
| Tổng số dòng | dòng | 11 | (trống) | 7 | |

Cột "Sau" của các dòng danh mục, sai kiểu, ngoài miền, trùng và chuỗi lặp được kiểm bằng cách chạy lại
các bước phát hiện có sẵn trên bản sao của bảng sạch; bảng sạch không bị sửa.
