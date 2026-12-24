# Cơ sở phân tích dữ liệu

Tài liệu này giải thích cách tính từng chỉ số, các ngưỡng đang dùng và cách đọc kết quả.

**Nguồn số liệu.**
- Lần chạy `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml` ngày 10/12/2026.
- Dữ liệu: **82.158 dòng sạch**, 10.000 đoạn, 120 ngày. Các chuỗi `velocity = 1` lặp kéo dài đã bị loại,
  xem `quyet_dinh_lam_sach.md` mục 3.4.
- Kết quả lấy từ `ket_qua/tom_tat.json` và các bảng `ket_qua/bang/b1`, `b2`, `b6`, `b7`, `b11`–`b16`.

**Phương pháp.**
- Chỉ dùng thống kê mô tả: đếm, tỷ lệ, trung bình, trung vị, phân vị.
- Không dùng mô hình, không kiểm định thống kê.

## 1. Câu hỏi nghiên cứu và các biến sử dụng

> Vận tốc lưu thông và tỷ lệ ùn tắc khác nhau thế nào giữa các cấp đường, loại đường, và những đoạn
> đường nào là điểm nghẽn thường xuyên nhất tại TP.HCM?

| Biến | Nguồn | Vai trò |
|---|---|---|
| `velocity` (km/h) | `segment_status.csv` | Đại lượng chính: vận tốc ghi nhận trên một đoạn |
| `updated_at` | `segment_status.csv` | Thời điểm đo, đã đổi từ UTC sang giờ Việt Nam (UTC+7) |
| `segment_id` | `segment_status.csv` | Đơn vị của điểm nghẽn: một đoạn = một ID, không gộp theo tên đường |
| `street_level` (1–4) | `segments.csv` | Cấp đường: **mã từ nguồn**; không có tài liệu nào giải thích nghĩa từng mã, nên nhóm không suy diễn |
| `street_type` | `segments.csv` | Loại đường OSM đã chuẩn hoá; nhãn không phải đường được gộp thành `khac` |
| `street_name` | `segments.csv` | Chỉ dùng để hiển thị; nhiều đoạn khác ID có thể trùng tên |
| `gio`, `ngay` | dẫn xuất | Giờ (0–23) và ngày địa phương của `updated_at` |
| `la_un_tac` | dẫn xuất | `velocity < 5` |

**Đơn vị đếm là bản ghi đo**, không phải số phương tiện hay thời lượng.
- "Tỷ lệ ùn tắc" là tỷ lệ **bản ghi** dưới 5 km/h.
- Tần suất đo khác nhau rất nhiều giữa các đoạn, các giờ và các ngày (mục 5). Vì vậy đây **không**
  phải tỷ lệ thời gian ùn tắc, cũng không phải tỷ lệ phương tiện bị kẹt.

## 2. Công thức các chỉ số

**Theo nhóm** (cấp đường ở B1, loại đường ở B2; hàm `PhanTichTocDo.thong_ke_nhom`):

| Cột | Công thức |
|---|---|
| `so_ban_ghi`, `so_doan`, `so_ngay` | Đếm bản ghi, số đoạn khác nhau, số ngày khác nhau trong nhóm |
| `toc_do_tb`, `toc_do_trung_vi`, `toc_do_q1`, `toc_do_q3`, `do_lech_chuan` | Thống kê `velocity` trên mọi bản ghi của nhóm (phân vị nội suy tuyến tính) |
| `ty_le_un_tac_pt` | số bản ghi `velocity < 5` / số bản ghi × 100 |
| `trung_vi_cua_trung_vi_doan` | Trung vị của trung vị vận tốc từng đoạn. Mỗi đoạn có trọng số như nhau |
| `tb_ty_le_un_tac_doan_pt` | Trung bình tỷ lệ bản ghi ùn tắc của từng đoạn. Mỗi đoạn có trọng số như nhau |
| `du_mau` | ≥ 200 bản ghi **và** ≥ 30 đoạn **và** ≥ 10 ngày |
| `duoc_xep_hang` | `du_mau` và nhóm không nằm trong `nhom_khong_xep_hang` (`khac`) |

Cách chọn nhóm "chậm nhất" và "ùn tắc cao nhất":
- Chỉ chọn trong các nhóm được xếp hạng.
- **Chậm nhất** là nhóm có trung vị nhỏ nhất. Hoà thì chọn nhóm có mã nhỏ hơn.
- **Ùn tắc cao nhất** là nhóm có tỷ lệ bản ghi ùn tắc lớn nhất. Hoà thì chọn nhóm có trung vị nhỏ hơn,
  rồi theo tên nhóm.
- Bản "theo đoạn" dùng hai cột theo đoạn ở bảng trên.
- Trả về `None` kèm lý do khi không nhóm nào đủ mẫu, hoặc khi mọi nhóm có tỷ lệ 0%.

**Theo đoạn** (B6; hàm `PhanTichTocDo.thong_ke_doan`):

| Cột | Công thức |
|---|---|
| `so_lan_do`, `so_ngay`, `so_khung_gio`, `so_o_ngay_gio` | Số bản ghi; số ngày, số giờ và số ô (ngày, giờ) khác nhau có đo |
| `so_lan_un_tac`, `so_ngay_co_un_tac`, `so_o_co_un_tac` | Số bản ghi < 5; số ngày / ô có **ít nhất một** bản ghi < 5 |
| `ty_le_ngay_un_tac_pt` | `so_ngay_co_un_tac` / `so_ngay` × 100 (**tiêu chí xếp hạng chính**) |
| `ty_le_o_un_tac_pt` | `so_o_co_un_tac` / `so_o_ngay_gio` × 100 |
| `ty_le_ban_ghi_un_tac_pt` | `so_lan_un_tac` / `so_lan_do` × 100 |
| `toc_do_trung_vi` | Trung vị `velocity` của đoạn |
| `ty_le_toc_do_dang_nghi_pt` | Tỷ lệ bản ghi 0 hoặc 1 km/h, để người đọc thấy phần dữ liệu đáng nghi |
| `du_mau`, `ly_do` | ≥ 20 lần đo, ≥ 5 ngày, ≥ 3 khung giờ. Nếu không đạt, `ly_do` nêu tiêu chí thiếu |
| `hang` | Thứ hạng trong các đoạn đủ mẫu **có ít nhất một ngày ùn tắc** |

Thứ tự xếp hạng (`diem_nghen.thu_tu_xep_hang`):
1. Tỷ lệ ngày có ùn tắc, giảm dần.
2. Tỷ lệ ô ngày × giờ có ùn tắc, giảm dần.
3. Tỷ lệ bản ghi ùn tắc, giảm dần.
4. Trung vị vận tốc, tăng dần.
5. Số ngày, giảm dần.
6. Nếu vẫn hoà: mã đoạn tăng dần, nên kết quả không phụ thuộc thứ tự dòng.

Top lấy tối đa 10 đoạn (`so_diem_nghen`). Nếu ít hơn 10 đoạn đủ điều kiện thì chỉ báo số đoạn có, và
**không hạ ngưỡng** để lấp cho đủ.

**Vì sao xếp theo tỷ lệ ngày, không theo tỷ lệ bản ghi.**
- "Điểm nghẽn thường xuyên" nghĩa là ùn tắc lặp lại **qua nhiều ngày**.
- Tỷ lệ bản ghi bị chi phối bởi tần suất đo. Ví dụ đoạn 47407 có 1.169 lần đo trong 15 ngày: một buổi
  kẹt được đo dày có thể nâng tỷ lệ bản ghi lên rất cao.
- Tỷ lệ ngày ít phụ thuộc mật độ đo hơn. Tỷ lệ ô ngày × giờ và tỷ lệ bản ghi chỉ dùng làm tiêu chí phụ.

## 3. Cơ sở lựa chọn các ngưỡng

### 3.1. Ngưỡng ùn tắc duy nhất: `velocity < 5` km/h

- Chỉ dùng **một** ngưỡng (`phan_tich.nguong_un_tac: 5`).
- Điều kiện là **nhỏ hơn hẳn**: 0, 1, 4 km/h là ùn tắc; **đúng 5 km/h thì không**. Dữ liệu sạch có
  1.801 bản ghi đúng 5 km/h.
- **Chưa tìm được và chưa xác minh được nguồn chính thức** cho con số 5 km/h. Đây là **ngưỡng quy ước
  của nghiên cứu**. Nhóm không thử ngưỡng khác để chọn kết quả đẹp.

### 3.2. Nhóm đủ mẫu: ≥ 200 bản ghi, ≥ 30 đoạn, ≥ 10 ngày (`phan_tich.nhom_du_mau`)

- **200 bản ghi:** một bản ghi chỉ thay đổi tỷ lệ tối đa 0,5 điểm %.
- **30 đoạn:** kết quả không phụ thuộc vào vài đoạn đo dày.
- **10 ngày:** nhóm không bị một vài ngày chi phối.
- Hệ quả trên dữ liệu thật: cả 4 cấp đều đủ mẫu, 9/13 loại được xếp hạng.

| Loại không xếp hạng | Lý do |
|---|---|
| `khac` | Nhóm gom nhãn lạ, chỉ mô tả |
| `motorway` | 2 ngày |
| `motorway_link` | 2 ngày |
| `tertiary_link` | 28 đoạn |

Đây là **quy ước lọc mẫu để mô tả**, không phải ngưỡng bảo đảm ý nghĩa thống kê.

### 3.3. Đoạn đủ mẫu: ≥ 20 lần đo, ≥ 5 ngày, ≥ 3 khung giờ (`diem_nghen`)

Phân bố độ phủ theo đoạn (B13):
- Trung vị 5 lần đo, 1 ngày, 2 khung giờ mỗi đoạn.
- p90: 12 lần đo, 5 ngày, 5 khung giờ.
- 62,5% số đoạn chỉ được quan sát trong 1 ngày.
- Có 150 đoạn với 100% bản ghi ùn tắc. Phần lớn chỉ có 1–2 lần đo, và **không đoạn nào trong số đó
  đủ mẫu**.

Lý do chọn từng ngưỡng:
- **≥ 5 ngày** để có thể gọi là "thường xuyên".
- **≥ 3 khung giờ** để loại đoạn chỉ có ảnh chụp tại một thời điểm.
- **≥ 20 lần đo** để một lần đo không thay đổi tỷ lệ bản ghi quá 5 điểm %.

| Đoạn đạt từng tiêu chí | Số đoạn |
|---|---|
| ≥ 20 lần đo | 404 |
| ≥ 5 ngày | 1.067 |
| ≥ 3 khung giờ | 2.425 |
| **Đạt cả ba** | **330** |
| Đạt cả ba và có ít nhất 1 ngày ùn tắc | 163 |

## 4. Độ nhạy theo cách xử lý `velocity = 1`

**Quy tắc chính.**
- Loại chuỗi `velocity = 1` lặp liên tục (cách nhau ≤ 60 giây), kéo dài ≥ 30 phút, có ≥ 30 thời điểm
  đo: 18 chuỗi, 8.673 dòng, thuộc 14 đoạn.
- Vẫn giữ 12.562 dòng 1 km/h không thuộc chuỗi.

**Kịch bản giữ toàn bộ so với kịch bản chính** (B15, B16; lớp `PhanTichDoNhay`):

| Chỉ số | Giữ toàn bộ (90.831) | **Chính (82.158)** |
|---|---|---|
| Trung vị / tỷ lệ ùn tắc chung | 17,0 km/h / 31,22% | **21,0 km/h / 23,96%** |
| Cấp chậm nhất | 4 (15 km/h) | **4 (18 km/h)** |
| Cấp ùn tắc cao nhất | **2** (37,13%) | **4** (26,28%; cấp 2: 25,01%) |
| Loại chậm nhất | residential | **residential** |
| Loại ùn tắc cao nhất | **primary** (37,13%) | **tertiary** (26,57%) |
| Đoạn đủ mẫu | 333 | **330** (330 chung) |
| Top 10 điểm nghẽn | 10 đoạn giống hệt, cùng thứ hạng | — |

Chuỗi bị loại chỉ nằm ở cấp 2/4 và loại primary/tertiary/unclassified. Các nhóm khác có số liệu giống
hệt nhau ở hai kịch bản (B15).

**Lưới ngưỡng** (B11; lớp `DoNhayNguongChuoi`):
- Lưới gồm 36 tổ hợp: khoảng cách 30/60/120 giây × thời lượng 15/30/60/120 phút × số thời điểm
  10/30/60.
- Với mỗi tổ hợp, chương trình lọc thật trên cùng tập trước lọc rồi tính lại.

| Kết quả | Trên 36 tổ hợp | Ổn định? |
|---|---|---|
| Tỷ lệ ùn tắc chung | 22,09% – 26,37% | Tương đối |
| Cấp chậm nhất / cấp ùn tắc cao nhất | luôn 4 / luôn 4 | Có |
| Loại chậm nhất | luôn residential | Có |
| Loại ùn tắc cao nhất | tertiary, unclassified hoặc primary_link | **Không** |
| Số đoạn đủ mẫu | 330–331 | Có |
| Top 10 trùng với quy tắc chính | 10/10 ở mọi tổ hợp | Có |
| Kiểm tra cực đoan: bỏ mọi v = 1 | loại chậm nhất secondary_link, loại ùn tắc nhất primary_link, Top 10 trùng 9/10 | — |

## 5. Mất cân đối mẫu và độ phủ

Phần này chỉ mô tả. Nhóm **không** tự cân bằng mẫu bằng cách xoá hay nhân bản dòng.

**Theo giờ và ngày** (B12):
- 7h có 31.573 bản ghi (38,43%). Các giờ 0–4 cộng lại chỉ có 74 bản ghi.
- **Ngày chi phối:** 03/08/2020 có 36.096 bản ghi (43,93% dữ liệu sạch).

**Kiểm tra ngày chi phối** (B14). Chỉ để kiểm tra độ nhạy, **không** xoá dữ liệu.

| Tập | Bản ghi | Cấp chậm / ùn tắc nhất | Loại chậm / ùn tắc nhất | Đoạn đủ mẫu | Top 10 trùng với toàn bộ |
|---|---|---|---|---|---|
| Toàn bộ | 82.158 | 4 / 4 | residential / tertiary | 330 | — |
| Bỏ 03/08/2020 | 46.062 | 4 / 4 | tertiary / tertiary | 288 | 9/10 |
| Chỉ 03/08/2020 | 36.096 | không xác định | không xác định | 0 | 0 |

Chỉ có một ngày thì không nhóm nào đạt ≥ 10 ngày và không đoạn nào đạt ≥ 5 ngày. Ngưỡng ngày ngăn một
ngày đơn lẻ tạo ra kết luận.

**Theo đoạn** (B13, B6):
- Đoạn đo dày nhất có 1.364 lần đo; trung vị là 5.
- B6 liệt kê toàn bộ 10.000 đoạn, kèm cờ đủ mẫu và lý do. Nhiều đoạn 100% ùn tắc là đoạn ít lần đo.

**Kết luận về độ ổn định.**
- Ổn định:
  - **Cấp 4** là cấp chậm nhất (trung vị 18 km/h), ở mọi kiểm tra.
  - Danh sách **điểm nghẽn** giữ ít nhất 9/10 đoạn ở mọi kiểm tra.
- Không ổn định: **cấp / loại ùn tắc cao nhất**.
  - Ở kịch bản chính, cấp 4 chỉ hơn cấp 2 1,27 điểm %. Tertiary chỉ hơn primary_link 0,61 điểm % và
    hơn primary 1,56 điểm %.
  - Thứ tự đổi khi giữ toàn bộ velocity = 1 hoặc khi đổi ngưỡng chuỗi.
  - Nên trình bày là "các cấp 2, 4 và các loại primary, tertiary, unclassified, primary_link có tỷ lệ
    tương đương, khoảng 25–27%". Không nên khẳng định một nhóm duy nhất.
- Tính theo đoạn, thứ tự nhóm cũng đổi. Ví dụ loại chậm nhất theo đoạn là secondary_link, không phải
  residential. Lý do: đoạn ít lần đo có trọng số ngang đoạn đo dày.

## 6. Giới hạn dữ liệu và phạm vi diễn giải

- **Không đại diện cho toàn TP.HCM.** Chỉ 10.000 đoạn có bản ghi (trên 84.633 đoạn). 120 ngày rải
  trên 10 tháng (03/07/2020 – 22/04/2021), trong đó một ngày chiếm 43,93% dữ liệu. Chỉ 330 đoạn đủ
  mẫu để xét điểm nghẽn.
- **Tỷ lệ là tỷ lệ bản ghi**, không phải tỷ lệ thời gian hay phương tiện.
- **Điểm nghẽn là danh sách trong 330 đoạn đủ mẫu.** Một đoạn ít dữ liệu vẫn có thể là điểm nghẽn
  thật nhưng không xác định được.
- **`velocity = 1` và 0 km/h.** Nhiều điểm nghẽn có tỷ lệ bản ghi 0–1 km/h cao (7%–85%). Chưa xác minh
  được đó là kẹt xe thật hay giá trị mặc định của nguồn. Ba đoạn 21263, 47407 và 57782 đã bị loại
  chuỗi lặp nghi vấn nhưng vẫn đứng đầu.
- **Cấp đường là mã nguồn**, không suy ra "trục chính" hay "đường nhỏ".
- **Ngưỡng là quy ước:** < 5 km/h; 200/30/10 cho nhóm; 20/5/3 cho đoạn; quy tắc chuỗi 60 giây / 30
  phút / 30 lần đo. Tất cả đều chưa có nguồn chính thức.
- **Mô tả, không nhân quả.** Không kiểm định ý nghĩa thống kê.
- **Điều kiện dữ liệu của đề:** mới có bằng chứng cho 2/4 loại khuyết tật (`ra_soat_do_an.md`).

## 7. Danh sách bảng và biểu đồ

**Hình đề xuất cho slide:**
- **H1** (cấp đường);
- **H2** (loại đường);
- **H3** (điểm nghẽn).

**Phụ lục báo cáo:** H5 (bổ sung theo tuyến đường), H4, H7.

**H6** (sai kiểu theo cột) và **H9** (bản ghi trùng theo tháng) không được sinh, vì dữ liệu thật có 0 ô
sai kiểu và 0 bản ghi trùng. Số 0 vẫn có trong B3, nhật ký và `tom_tat.json`.

| Tệp | Nội dung | Kết luận có thể rút ra |
|---|---|---|
| `bang/b1_thong_ke_theo_cap_duong.csv` | 4 cấp: số bản ghi/đoạn/ngày, trung vị, Q1–Q3, tỷ lệ ùn tắc, chỉ số theo đoạn, cờ đủ mẫu | Cấp 4 chậm nhất; cấp 2 và 4 ùn tắc tương đương |
| `bang/b2_thong_ke_theo_loai_duong.csv` | 13 loại, cùng cột với B1, kèm lý do không xếp hạng | residential chậm nhất; trunk nhanh nhất |
| `bang/b6_thong_ke_theo_doan.csv` | 10.000 đoạn: độ phủ, tỷ lệ ngày / ô / bản ghi ùn tắc, lý do thiếu mẫu, hạng | Cơ sở xếp hạng điểm nghẽn |
| `bang/b7_diem_nghen_top.csv` | Top 10 đoạn đủ mẫu | Cả 10 đoạn là cấp 4, phần lớn trên Lý Thường Kiệt |
| `bang/b11_do_nhay_nguong_chuoi_lap.csv` | 36 tổ hợp, cộng không lọc và bỏ mọi v = 1 | Cấp và điểm nghẽn ổn định; loại ùn tắc nhất thì không |
| `bang/b12_mat_can_doi_mau.csv` | Theo giờ / ngày | Mất cân đối mạnh |
| `bang/b13_phan_bo_do_phu_doan.csv` | Phân vị độ phủ, số đoạn đạt từng ngưỡng | Cơ sở ngưỡng đoạn đủ mẫu |
| `bang/b14_kiem_tra_ngay_chi_phoi.csv` | Toàn bộ / bỏ / chỉ ngày 03/08/2020 | Top 10 trùng 9/10 khi bỏ ngày chi phối |
| `bang/b15_so_sanh_kich_ban_nhom.csv` | Từng cấp / loại ở hai kịch bản v = 1 | Chỉ cấp 2/4 và loại primary/tertiary/unclassified thay đổi |
| `bang/b16_do_nhay_diem_nghen.csv` | Thứ hạng điểm nghẽn ở hai kịch bản | Giữ nguyên 10/10 |
| `bang/b3`–`b5`, `b8`–`b10` | Khuyết tật dữ liệu, chuỗi lặp | Xem `quyet_dinh_lam_sach.md` |
| `hinh/h1_toc_do_un_tac_theo_cap_duong.png` | Hai cột đứng: vận tốc trung vị (xanh) và tỷ lệ bản ghi ùn tắc (cam) theo cấp, kèm n | Cấp 1 nhanh hơn rõ; cấp 4 chậm nhất |
| `hinh/h2_toc_do_un_tac_theo_loai_duong.png` | Hai thanh ngang chung trục: trung vị (xanh) và tỷ lệ ùn tắc (cam); loại không xếp hạng tô xám, đặt cuối | Khác biệt giữa trunk và nhóm tertiary/primary |
| `hinh/h3_diem_nghen_top.png` | Top 10 theo cột `hang`: tỷ lệ ngày có ùn tắc, nhãn "tỷ lệ% (x/y ngày)"; không hiện số liệu theo bản ghi (xem B7) | Điểm nghẽn kèm số ngày quan sát |
| `hinh/h5_un_tac_theo_ten_duong.png` | Bổ sung: Top 10 tuyến (gộp đoạn theo tên đường đã chuẩn hoá, ≥ 500 bản ghi, ≥ 5 đoạn) theo tỷ lệ bản ghi ùn tắc, kèm bản ghi ùn tắc/tổng, số đoạn, số ngày (bảng B17) | Trương Định 83,43%; đoạn đo nhiều có trọng số lớn hơn |
| `hinh/h4`, `h7` | Khuyết tật dữ liệu: H4 hai khung theo đơn vị (ô / dòng), hiện cả khoá bằng 0; H7 phân bố tốc độ | Xem `quyet_dinh_lam_sach.md` |
