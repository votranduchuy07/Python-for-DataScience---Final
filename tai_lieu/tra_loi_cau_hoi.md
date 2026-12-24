# Trả lời câu hỏi phân tích

> Vận tốc lưu thông và tỷ lệ ùn tắc khác nhau thế nào giữa các cấp đường, loại đường, và những đoạn
> đường nào là điểm nghẽn thường xuyên nhất tại TP.HCM?

**Phạm vi dữ liệu.**
- 82.158 bản ghi sạch, 10.000 đoạn, 120 ngày (03/07/2020 – 22/04/2021). Đã loại 8.673 dòng thuộc
  chuỗi `velocity = 1` lặp kéo dài.
- Số liệu lấy từ `ket_qua/tom_tat.json` và `ket_qua/bang/`. Cách tính và ngưỡng ở
  `co_so_phan_tich.md`.

**Quy ước.**
- Ùn tắc nghĩa là `velocity < 5` km/h; đúng 5 km/h không tính.
- Mọi tỷ lệ là tỷ lệ **bản ghi đo**, không phải tỷ lệ thời gian hay phương tiện.

Toàn bộ dữ liệu: trung vị 21,0 km/h, tỷ lệ bản ghi ùn tắc 23,96%.

## 1. Theo cấp đường (B1, H1)

`street_level` là mã từ nguồn. Không có tài liệu giải thích nghĩa của từng mã, nên phần này chỉ so
sánh giữa các mã. Cả 4 cấp đều đủ mẫu (≥ 200 bản ghi, ≥ 30 đoạn, ≥ 10 ngày).

| Cấp | Bản ghi | Đoạn | Ngày | Trung vị (Q1–Q3) km/h | Bản ghi ùn tắc | Trung vị của trung vị đoạn | TB tỷ lệ ùn tắc đoạn |
|---|---|---|---|---|---|---|---|
| 1 | 2.777 | 575 | 46 | 48 (27–49) | 10,48% | 40,0 | 6,10% |
| 2 | 23.214 | 2.707 | 90 | 23 (4–34) | 25,01% | 28,5 | 7,97% |
| 3 | 9.692 | 1.664 | 68 | 24 (10–36) | 14,15% | 27,0 | 8,43% |
| 4 | 46.475 | 5.054 | 114 | **18** (4–33) | **26,28%** | **22,5** | **9,92%** |

**Trả lời.**
- **Cấp 1 nhanh nhất rõ rệt**: trung vị 48 km/h, ùn tắc 10,48%.
- **Cấp 4 chậm nhất**: trung vị 18 km/h. Kết luận này giữ nguyên ở mọi kiểm tra độ nhạy.
- Cấp 4 cũng có tỷ lệ bản ghi ùn tắc cao nhất (26,28%), nhưng chỉ hơn cấp 2 (25,01%) là 1,27 điểm %.
  Khi giữ toàn bộ `velocity = 1`, cấp 2 lên cao nhất (37,13%). Vì vậy chỉ nên nói **cấp 2 và cấp 4 có
  tỷ lệ ùn tắc cao tương đương, gấp khoảng 2,4–2,5 lần cấp 1**.

## 2. Theo loại đường (B2, H2)

9/13 loại được xếp hạng. Bốn loại chỉ mô tả, không xếp hạng:
- `khac` (nhóm gom nhãn lạ);
- `motorway` (2 ngày);
- `motorway_link` (2 ngày);
- `tertiary_link` (28 đoạn).

| Loại | Bản ghi | Đoạn | Ngày | Trung vị km/h | Bản ghi ùn tắc | Xếp hạng |
|---|---|---|---|---|---|---|
| trunk | 2.662 | 538 | 46 | 48 | 9,84% | có |
| trunk_link | 378 | 142 | 40 | 33 | 9,26% | có |
| secondary | 8.020 | 1.341 | 65 | 24 | 12,87% | có |
| primary | 23.216 | 2.708 | 90 | 23 | 25,01% | có |
| unclassified | 4.727 | 468 | 78 | 20 | 25,49% | có |
| secondary_link | 397 | 44 | 35 | 19 | 18,89% | có |
| tertiary | 41.166 | 4.492 | 105 | 17 | **26,57%** | có |
| primary_link | 882 | 130 | 59 | 17 | 25,96% | có |
| residential | 202 | 33 | 28 | **15** | 11,88% | có |
| tertiary_link | 227 | 28 | 23 | 20 | 13,22% | không (28 đoạn) |
| motorway | 115 | 37 | 2 | 52 | 25,22% | không (2 ngày) |
| motorway_link | 15 | 7 | 2 | 65 | 0,00% | không (2 ngày) |
| khac | 151 | 32 | 5 | 23 | 11,92% | không (chỉ mô tả) |

**Trả lời.**
- **trunk nhanh nhất**: trung vị 48 km/h, ùn tắc 9,84%.
- **residential chậm nhất theo bản ghi** (15 km/h). Nhóm này chỉ có 202 bản ghi và 33 đoạn, vừa đủ
  ngưỡng. Tính theo đoạn, loại chậm nhất là secondary_link.
- **Ùn tắc cao nhất theo bản ghi là tertiary (26,57%)**, nhưng bốn loại tertiary, primary_link,
  unclassified và primary đều nằm trong khoảng 25–27%. Thứ tự giữa chúng đổi khi đổi cách xử lý
  `velocity = 1`, nên chỉ nên kết luận ở mức nhóm bốn loại này.

## 3. Điểm nghẽn thường xuyên (B6, B7, H3)

**Đơn vị và điều kiện đủ mẫu.**
- Điểm nghẽn được xét theo **từng đoạn (ID)**, không gộp theo tên đường.
- Đoạn đủ mẫu khi có ≥ 20 lần đo, ≥ 5 ngày, ≥ 3 khung giờ: **330/10.000 đoạn**.
- 163 đoạn đủ mẫu có ít nhất một ngày ùn tắc.
- Có 150 đoạn với 100% bản ghi ùn tắc, nhưng phần lớn chỉ có 1 lần đo, và không đoạn nào đủ mẫu.

**Cách xếp hạng.**
1. Tỷ lệ ngày có ít nhất một lần ùn tắc.
2. Tỷ lệ ô ngày × giờ có ùn tắc.
3. Tỷ lệ bản ghi ùn tắc.

| Hạng | ID | Tên đường | Cấp / loại | Lần đo | Ngày có ùn tắc / ngày | Ô ngày × giờ | Bản ghi ùn tắc | Trung vị | 0–1 km/h |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 5826 | Tân Quý | 4 / unclassified | 39 | 8/8 (100%) | 10/10 | 84,62% | 1 | 56,41% |
| 2 | 21263 | Trương Định | 4 / tertiary | 1.087 | 12/12 (100%) | 28/31 | 92,00% | 1 | 84,82% |
| 3 | 57782 | Đường Lý Thường Kiệt | 4 / tertiary | 381 | 16/17 (94,12%) | 30/38 | 75,07% | 1 | 56,17% |
| 4 | 47407 | Đường Lý Thường Kiệt | 4 / tertiary | 1.169 | 14/15 (93,33%) | 35/37 | 93,76% | 1 | 81,35% |
| 5 | 47393 | Đường Lý Thường Kiệt | 4 / tertiary | 110 | 11/12 (91,67%) | 18/20 | 61,82% | 4 | 7,27% |
| 6 | 5827 | Tân Quý | 4 / unclassified | 216 | 10/11 (90,91%) | 16/17 | 86,57% | 1 | 75,46% |
| 7 | 21262 | Nguyễn Bỉnh Khiêm | 4 / tertiary | 197 | 8/9 (88,89%) | 17/24 | 60,91% | 2 | 46,70% |
| 8 | 47406 | Đường Lý Thường Kiệt | 4 / tertiary | 137 | 6/7 (85,71%) | 15/17 | 86,86% | 1 | 64,96% |
| 9 | 57767 | Đường Lý Thường Kiệt | 4 / tertiary | 641 | 6/7 (85,71%) | 14/16 | 97,50% | 1 | 84,87% |
| 10 | 57763 | Đường Lý Thường Kiệt | 4 / tertiary | 237 | 6/7 (85,71%) | 11/14 | 92,41% | 1 | 80,59% |

**Trả lời.**
- Trong 330 đoạn đủ mẫu, mười đoạn trên có ùn tắc lặp lại ở **85–100% số ngày được quan sát**.
- Cả 10 đoạn thuộc cấp 4.
- Sáu đoạn mang tên Lý Thường Kiệt, nhưng là sáu ID khác nhau, nên được tính riêng. Hai đoạn thuộc
  Tân Quý.

**Độ ổn định của Top 10.**

| Kiểm tra | Top 10 trùng với kịch bản chính |
|---|---|
| Giữ toàn bộ `velocity = 1` (B16) | 10/10, thứ hạng không đổi |
| Mỗi tổ hợp trong 36 tổ hợp ngưỡng chuỗi lặp (B11) | 10/10 |
| Bỏ ngày chi phối 03/08/2020 (B14) | 9/10 |
| Kiểm tra cực đoan: bỏ mọi `velocity = 1` | 9/10 |

**Lưu ý khi đọc.**
- Trung vị vận tốc của 9/10 đoạn là 1–2 km/h. Tỷ lệ bản ghi 0–1 km/h lên tới 85%.
- Ba đoạn 21263, 47407 và 57782 đã bị loại chuỗi 1 km/h lặp nghi vấn, nhưng phần 1 km/h còn lại vẫn
  lớn.
- Chưa xác minh được 1 km/h là kẹt xe thật hay giá trị mặc định của nguồn. Vì vậy đây là các đoạn
  **có dấu hiệu ùn tắc lặp lại trong dữ liệu**, cần đối chiếu thêm trước khi khẳng định là điểm nghẽn
  thực tế.

## 4. Hạn chế

- Không đại diện cho toàn TP.HCM:
  - chỉ 10.000/84.633 đoạn có dữ liệu;
  - chỉ 330 đoạn đủ mẫu để xét điểm nghẽn;
  - ngày 03/08/2020 chiếm 43,93% bản ghi;
  - 7h chiếm 38,43% bản ghi.
- Ngưỡng 5 km/h và các ngưỡng đủ mẫu là quy ước của nhóm, chưa có nguồn chính thức.
- Đây là thống kê mô tả. Không kiểm định ý nghĩa và không suy luận nhân quả.

## 5. Hình dùng cho slide

- `ket_qua/hinh/h1_toc_do_un_tac_theo_cap_duong.png`: vận tốc và tỷ lệ ùn tắc theo cấp.
- `ket_qua/hinh/h2_toc_do_un_tac_theo_loai_duong.png`: theo loại đường. Loại không xếp hạng tô
  xám, đặt cuối.
- `ket_qua/hinh/h3_diem_nghen_top.png`: Top 10 điểm nghẽn kèm cỡ mẫu.