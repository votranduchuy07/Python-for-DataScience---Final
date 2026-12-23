# Quyết định làm sạch dữ liệu

Tài liệu bổ sung theo yêu cầu của nhóm (không thay thế các tệp bắt buộc của đề). Mọi con số
dưới đây lấy từ lần chạy `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml` ngày
10/12/2026 (Python 3.14.8, Windows 11): `ket_qua/tom_tat.json`, `ket_qua/bang/b3–b5`, `b8–b11`, `b15`, `b16`,
`ket_qua/nhat_ky.log` và notebook `notebooks/1.0-khao-sat-ban-dau.ipynb`.

## 1. Nguồn dữ liệu và phạm vi khảo sát

| | `segments.csv` (đoạn đường) | `segment_status.csv` (tốc độ đo) |
|---|---|---|
| Số dòng × số cột (thô) | 84.633 × 11 | 90.938 × 4 |
| Khoá | `_id` | `segment_id` (tham chiếu `segments._id`) |
| Mốc thời gian | `created_at` 18/10/2020 | `updated_at` 03/07/2020 – 22/04/2021 (UTC) |

- **Hợp nhất**: ghép trái `segment_status` với `segments` theo `segment_id = _id`, bỏ hai cột
  `created_at`, `updated_at` của bảng đoạn đường (thông tin quản trị, trùng tên với cột thời gian đo).
  Kết quả: **90.938 dòng × 12 cột**. Không có khoá mồ côi (0 dòng tốc độ không tìm thấy đoạn
  đường); 74.606 đoạn đường không có bản ghi tốc độ nào (chỉ ghi nhận, không ảnh hưởng số dòng).
  Khoá được chuẩn hoá **trước** khi kiểm tra trùng (bỏ khoảng trắng hai đầu, chuỗi rỗng thành thiếu).
  Khoá thiếu không bao giờ ghép với khoá thiếu. Nếu cùng một `_id` xuất hiện nhiều lần trong bảng
  đoạn đường, các dòng chỉ được gộp khi mọi thông tin giống nhau (sau khi bỏ khoảng trắng); nếu
  khác nhau, chương trình dừng với `XungDotKhoaError` nêu rõ khoá, không tự giữ dòng đầu. Dữ liệu
  thật (`data/interim/thong_tin_nguon.json`): 0 khoá trái thiếu, 0 dòng đoạn đường khoá thiếu,
  0 dòng đoạn đường trùng khoá. Khoá đoạn trùng (bảng tra cứu) khác với sự kiện đo trùng (mục 3.3)
  và được đếm riêng.
- **Sau làm sạch**: **82.158 dòng × 12 cột**. Theo từng bước (bảng B10): chuyển kiểu 90.938 →
  90.938; chuẩn hoá danh mục 90.938 → 90.938; xử lý thiếu 90.938 → 90.831 (loại 107); loại trùng
  90.831 → 90.831 (loại 0); loại chuỗi lặp nghi vấn 90.831 → 82.158 (loại 8.673). Các nhóm dòng bị
  loại không chồng nhau (mỗi dòng bị loại ở đúng một bước).
- Phạm vi khảo sát: toàn bộ hai tệp; không lấy mẫu.

## 2. Bảng quyết định làm sạch

Đơn vị: **ô** = một giá trị trong một cột của một dòng; **dòng** = cả bản ghi. Số liệu tính trên
bảng sau hợp nhất (90.938 dòng), trừ khi ghi "thô".

| Cột | Loại khuyết tật | Bằng chứng | Trước xử lý | Cách xử lý | Đã xử lý | Còn lại | Lý do | Hạn chế |
|---|---|---|---|---|---|---|---|---|
| `max_velocity` | Giá trị thiếu | Ô trống: 74.762/84.633 đoạn đường (88,34%, thô); 82.320/90.938 dòng (90,52%) sau hợp nhất | 82.320 ô | **Giữ nguyên** (`giu_nguyen`): không điền, không bỏ dòng | 0 ô | 82.237 ô (90,54% của 90.831 dòng) | Cột không phục vụ câu hỏi; điền 90% bằng trung vị sẽ tạo ra dữ liệu giả | Không dùng được cột này cho phân tích tốc độ tương đối |
| `street_name` | Giá trị thiếu | 152 đoạn đường tên trống (thô); 1 dòng sau hợp nhất | 1 ô | Điền "Khong ro" | 1 ô | 0 | Tên không dùng để tính toán; bỏ dòng sẽ mất một phép đo hợp lệ | Không biết tên thật |
| `velocity` | Ngoài miền | 107 dòng có tốc độ > 120 km/h (lớn nhất 200) | 107 ô | Đánh dấu thiếu → bỏ dòng (cột thiết yếu) | 107 ô / 107 dòng | 0 | Tốc độ > 120 km/h trong nội đô không khả tín; giữ lại làm lệch trung vị và tỷ lệ ùn tắc | Ngưỡng 120 là quy ước của nhóm, chưa có tài liệu nguồn xác nhận |
| `length` | Ngoài miền | 154 đoạn đường dài 0 m (thô); 162 dòng sau hợp nhất | 162 ô | Đánh dấu thiếu → điền trung vị theo `street_type`; sau khi điền kiểm tra lại miền (vi phạm thì dừng với `GiaTriDienKhongHopLeError`); nếu cả cột thiếu thì giữ nguyên ô thiếu và ghi cảnh báo, không bịa giá trị | 162 ô | 0 | Đoạn đường không thể dài 0 m; cột phụ nên điền, không bỏ phép đo tốc độ | Giá trị điền là ước lượng; cột không dùng trong phân tích |
| `street_name` | Danh mục chưa chuẩn hoá | Cùng tên viết khác: "Quốc Lộ 1"/"Quốc lộ 1", "Bàu Cát "/"Bàu Cát", … | 695 giá trị khác nhau | Chuẩn hoá Unicode NFC, gộp khoảng trắng, gộp biến thể hoa/thường về dạng xuất hiện nhiều nhất | 1.150 ô | 687 giá trị | Nếu không gộp, cùng một đường bị tách nhóm | Gộp theo chữ hoa/thường có thể gộp nhầm hai tên khác nghĩa (chưa thấy trường hợp nào) |
| `street_type` | Danh mục chưa chuẩn hoá | Nhãn OSM không phải loại đường: house, school, company, fuel, bank, … | 26 giá trị | Gộp mọi giá trị ngoài danh sách `loai_hop_le` thành "khac" | 151 ô | 13 giá trị | Các nhãn này là thuộc tính địa điểm, không phải loại đường | Danh sách loại hợp lệ do nhóm lập từ chuẩn OSM |
| `segment_id`, `updated_at`, `velocity` | Bản ghi trùng | Kiểm tra trùng toàn dòng, trùng `_id`, trùng khoá sự kiện chính xác | 0 dòng | Loại dòng trùng chính xác theo (`segment_id`, `updated_at`, `velocity`) | 0 dòng | 0 | Không tìm thấy bản ghi trùng theo định nghĩa có căn cứ | Không phát hiện được trùng nếu hệ thống ghi lại cùng phép đo với dấu thời gian khác |
| `segment_id`, `updated_at` | Xung đột khoá | Cùng đoạn, cùng thời điểm nhưng khác tốc độ | 0 dòng | Giữ cả hai, chỉ đếm | — | 0 | Không có căn cứ chọn dòng nào đúng | — |
| `s_node_id`, `e_node_id` (bảng đoạn đường) | Khoá mâu thuẫn (ghi nhận) | 4 cặp đoạn đường cùng cặp nút nhưng khác `street_id` (1 cặp khác cả tên và loại đường) | 4 cặp | Chỉ ghi nhận trong notebook, không sửa | 0 | 4 | Mỗi đoạn có `_id` riêng nên không nhân dòng khi ghép; không đủ căn cứ để chọn | Chưa kiểm chứng đoạn nào đúng |
| `velocity` = 1 | Nghi vấn giá trị bị kẹt (không thuộc 4 khoá của đề) | Chuỗi 1 km/h lặp liên tục tới 280 phút; mọi tốc độ khác lặp tối đa 8,9 phút (mục 3.4) | 21.235 dòng velocity = 1 | Loại các dòng thuộc chuỗi velocity = 1, mỗi lần đo cách ≤ 60 giây, kéo dài ≥ 30 phút, ≥ 30 thời điểm | 8.673 dòng (18 chuỗi, 14 đoạn) | 12.562 dòng velocity = 1 còn giữ | Không tốc độ nào khác có chuỗi tương tự; chọn ngưỡng bảo thủ | Có thể loại nhầm giai đoạn kẹt xe thật bị ghi lặp; chuỗi 15–30 phút vẫn còn |
| Các cột số, cột thời gian | Sai kiểu | Đọc chặt chẽ mọi ô số (`ChuyenKieuDuLieu.doc_so`) và thời gian | 0 ô | Chỉ chấp nhận chuỗi khớp **đầy đủ** dạng số (dấu chấm thập phân), có thể kèm đơn vị đã khai báo cho cột (`kieu_cot.don_vi_chap_nhan`: chỉ `km/h` cho `velocity`, `max_velocity`). "20 km/h" → 20 (đếm là sai kiểu đã sửa); "20 mph", "abc1xyz", "10-20", "12,5", "inf", "1e3" → thiếu (sai kiểu). Số nguyên đọc bằng `Decimal`, kiểm tra nguyên chính xác và phạm vi int64, rồi dựng thẳng mảng `Int64` (không đi qua float, kể cả khi cột có ô thiếu: 9007199254740993 giữ đúng) | 0 ô | 0 | Không tự suy diễn đơn vị hay lấy "số đầu tiên" trong chuỗi mơ hồ | Dữ liệu thật không có ô sai kiểu; `length` chưa khai báo đơn vị vì "mét" chưa được xác minh |

Kết quả `thong_ke_lam_sach` (bốn khoá theo đề, giá trị là số nguyên):

| Khoá | Giá trị | Gồm |
|---|---|---|
| `gia_tri_thieu` | 270 | Ô thiếu **đã xử lý**: 107 ô `velocity` (bỏ dòng) + 162 ô `length` (điền) + 1 ô `street_name` (điền). Không tính 82.237 ô `max_velocity` được giữ lại |
| `ban_ghi_trung` | 0 | Dòng trùng chính xác theo khoá sự kiện |
| `kieu_sai` | 0 | Ô không đọc trực tiếp được đúng kiểu |
| `danh_muc_chuan_hoa` | 1.301 | 1.150 ô `street_name` + 151 ô `street_type` |

Số liệu bổ sung (không thuộc bốn khoá, có trong `data/interim/thong_ke_lam_sach.json`, bảng B3,
B8–B10): ngoài miền 269 ô; thiếu được giữ lại 82.237 ô; dòng xung đột 0; dòng bị loại do thiếu cột
thiết yếu 107 (đều do đánh dấu ngoài miền); **dòng bị loại do chuỗi lặp nghi vấn 8.673** (18 chuỗi).
Chuỗi lặp **không** được cộng vào bốn khoá của đề vì đây không phải bản ghi trùng, sai kiểu, thiếu
hay danh mục, mà là dữ liệu nghi vấn bị loại theo giả định phân tích.

Bảng so sánh từng loại khuyết tật trước xử lý, đã xử lý và còn lại sau làm sạch (kể cả số dòng)
nằm trong `ket_qua/bang/b4_truoc_sau_lam_sach.csv`.

## 3. Giải thích các quyết định quan trọng

### 3.1. Vì sao giữ `velocity = 0` và phần lớn `velocity = 1`

- Cả hai nằm trong miền hợp lệ [0, 120] km/h của `cau_hinh.yaml`. Tốc độ 0–1 km/h có thể là xe
  đứng yên khi kẹt xe, nên không thể coi là lỗi chỉ vì giá trị thấp.
- Trước bước loại chuỗi lặp: `velocity = 1` có 21.235 bản ghi (23,38% của 90.831 dòng),
  `velocity = 0` có 448. Sau bước này (bảng B5, 82.158 dòng): `velocity = 1` còn **12.562** bản ghi
  (15,29%, 1.363 đoạn), `velocity = 0` giữ nguyên **448** (0,55%, 421 đoạn).
- `velocity = 0` **không** bị xử lý: không có chuỗi lặp nào (chuỗi 0 km/h dài nhất 0 phút).
- `velocity = 1` rời rạc hoặc chuỗi ngắn được **giữ**; chỉ chuỗi lặp kéo dài (mục 3.4) bị loại.
  Không có cờ chất lượng hay mô tả nguồn nào xác nhận 1 km/h là mã lỗi, nên không loại toàn bộ.

### 3.2. Vì sao không điền `max_velocity`

- Cột thiếu 90,52% trên bảng hợp nhất. Điền trung vị (theo cấp đường hay trung vị chung) nghĩa là
  hơn 9/10 giá trị là do nhóm tạo ra, không phải quan sát.
- Câu hỏi nghiên cứu chỉ dùng `velocity`, `updated_at`, `street_level`; `max_velocity` không phải
  cột thiết yếu nên không cần đầy đủ.
- Hệ quả: **dữ liệu sạch không đồng nghĩa với mọi cột đều không có NaN**. Bảng sạch vẫn còn
  82.237 ô `max_velocity` thiếu, được ghi rõ là "giữ lại có chủ đích" (bảng B3).

### 3.3. Tiêu chí xác định bản ghi trùng và ảnh hưởng của quy tắc cũ

- **Quy tắc hiện tại**: hai dòng là trùng khi giống **chính xác** cả `segment_id`, `updated_at`
  (đến mili giây, không làm tròn) và `velocity`. `_id` là mã bản ghi, không thuộc khoá sự kiện.
  Hai lần đo cùng tốc độ ở hai thời điểm khác nhau là hai quan sát hợp lệ.
- **Quy tắc cũ (đã bỏ)**: coi là trùng nếu cùng `segment_id`, `velocity` trong cùng một phút.
  Quy tắc này đã loại 16.376 dòng, trong đó 14.736 dòng (90%) có `velocity = 1`.
  Không có căn cứ nào cho thấy đó là bản ghi gửi lặp.
- Ảnh hưởng tới kết quả (cùng mã phân tích, chỉ khác quy tắc trùng và cách xử lý `max_velocity`):

| Chỉ số | Quy tắc cũ | Quy tắc mới |
|---|---|---|
| Số dòng sạch | 74.455 | 90.831 |
| `thong_ke_lam_sach` | thiếu 82.590; trùng 16.376; kiểu sai 269; danh mục 1.301 | thiếu 270; trùng 0; kiểu sai 0; danh mục 1.301 |
| Tốc độ trung vị giờ cao điểm | 20,0 km/h | 17,0 km/h |
| Tốc độ trung vị ngoài giờ cao điểm | 31,0 km/h | 18,0 km/h |
| Mức giảm trong giờ cao điểm | 35,48% | 5,56% |
| Giờ ùn tắc nhất (tỷ lệ < 10 km/h) | 9h (52,33%) | 9h (75,49%) |
| Tỷ lệ ùn tắc chung (< 10 km/h) | 27,43% | 39,42% |
| Cấp đường chậm nhất | cấp 4 (21,0 km/h) | cấp 4 (15,0 km/h) |

Kết luận "giờ cao điểm chậm hơn 35%" trước đây chủ yếu là hệ quả của việc loại bớt các bản ghi
1 km/h, không phải của dữ liệu.

*Ghi chú*: bảng trên dùng câu hỏi và ngưỡng ùn tắc 10 km/h của giai đoạn 1 (giờ cao điểm),
giữ lại làm bằng chứng lịch sử cho việc bỏ quy tắc trùng cũ. Câu hỏi hiện hành (cấp đường, loại
đường, điểm nghẽn) dùng ngưỡng duy nhất `velocity < 5` km/h; kết quả nằm trong
`co_so_phan_tich.md` và `tra_loi_cau_hoi.md`.

### 3.4. Chuỗi `velocity = 1` lặp kéo dài (nghi vấn giá trị bị kẹt)

**Dấu hiệu** (tính lại bằng mã từ raw, notebook mục 9, bảng B11):

| Dấu hiệu | velocity = 1 | Tốc độ khác |
|---|---|---|
| Lần đo có lần đo trước cùng đoạn trong ≤ 60 giây **cùng tốc độ** (chỉ xét lần đo có lần trước ≤ 60 giây, để loại ảnh hưởng tần suất lấy mẫu) | 92,9% | 23,08% |
| Chuỗi lặp dài nhất (các lần đo cách ≤ 60 giây) | 280,3 phút (đoạn 69363, 2.097 lần đo) | 8,9 phút; với 12 tốc độ phổ biến nhất ≤ 2,5 phút |
| Khoảng cách trung vị giữa hai lần đo trong chuỗi | 9 giây | — |
| Tỷ lệ theo ngày (ngày có ≥ 100 bản ghi) | 0% – 97,6% | — |

Các chuỗi dài nhất: đoạn 69363 (280 phút, 06/12/2020), 33246 (221 phút, 28/12/2020), 18274 (153 phút),
39038 (146 phút). Không tốc độ nào khác, kể cả 0, 2, 3 km/h, có chuỗi lặp tương tự ở cùng tần suất đo.

**Cách xác định chuỗi.** Sau chuyển kiểu, kiểm tra miền, xử lý thiếu và loại trùng chính xác, sắp
xếp riêng theo (`segment_id`, `updated_at`). Hai lần đo liên tiếp thuộc cùng chuỗi khi cùng đoạn,
cùng tốc độ, cách nhau ≤ khoảng cách tối đa. Chuỗi kết thúc khi đổi đoạn, đổi tốc độ, vượt khoảng
cách, thời gian không hợp lệ, hoặc gặp **thời điểm xung đột** (cùng đoạn, cùng thời điểm, khác tốc
độ): các dòng xung đột không thuộc chuỗi nào và được đếm riêng (dữ liệu thật: 0). Mỗi chuỗi có
thời lượng = thời điểm cuối − thời điểm đầu và số thời điểm đo phân biệt. So sánh với ngưỡng dùng
**thời lượng chính xác** (`Timedelta`, đến nano giây) và khoảng cách chính xác; chỉ làm tròn khi
xuất bảng/hình. Ví dụ 31 lần đo cách 59,995 giây (tổng 1.799,85 giây) **không** đạt 30 phút; bản
trước làm tròn lên 30,00 phút nên loại nhầm (đã sửa, có test). Với dữ liệu thật, sửa lỗi này
không làm đổi kết quả (vẫn 18 chuỗi, 8.673 dòng).

**Lưới ngưỡng và độ nhạy thật sự** (bảng B11, lớp `DoNhayNguongChuoi`): khoảng cách 30/60/120
giây × thời lượng 15/30/60/120 phút × số thời điểm 10/30/60 = 36 tổ hợp. Với **mỗi** tổ hợp, chương
trình lọc thật trên cùng tập sạch trước lọc (90.831 dòng, không lọc chồng), rồi tính lại toàn bộ chỉ
số của câu hỏi. Trích các tổ hợp tiêu biểu (số thời điểm 30):

| Khoảng cách | Thời lượng | Chuỗi v = 1 bị loại (dòng) | Tốc độ khác đạt cùng điều kiện | Tỷ lệ ùn tắc | Cấp chậm / ùn tắc nhất | Loại ùn tắc nhất | Top 10 trùng quy tắc chính |
|---|---|---|---|---|---|---|---|
| (không lọc) | — | 0 | — | 31,22% | 4 / **2** | primary | 10/10 |
| ≤ 30 giây | ≥ 30 phút | 16 (8.417) | 0 | 24,19% | 4 / 4 | tertiary | 10/10 |
| ≤ 60 giây | ≥ 15 phút | 35 (10.180) | 0 | 22,54% | 4 / 4 | primary_link | 10/10 |
| **≤ 60 giây** | **≥ 30 phút** | **18 (8.673)** | **0** | **23,96%** | **4 / 4** | **tertiary** | — |
| ≤ 60 giây | ≥ 60 phút | 4 (5.979) | 0 | 26,37% | 4 / 4 | unclassified | 10/10 |
| ≤ 120 giây | ≥ 15 phút | 37 (10.637) | 1 | 22,09% | 4 / 4 | primary_link | 10/10 |
| (bỏ mọi v = 1, cực đoan) | — | 21.235 dòng | — | 10,23% | 4 / 4 | primary_link | 9/10 |

Kết quả trên 36 tổ hợp:
- Tỷ lệ ùn tắc dao động **22,09% – 26,37%**.
- Cấp chậm nhất và cấp ùn tắc nhất luôn là **4**; loại chậm nhất luôn là **residential**.
- Top 10 điểm nghẽn luôn trùng **10/10** với quy tắc chính.
- **Loại ùn tắc nhất thay đổi** giữa tertiary, unclassified và primary_link.
- Ở khoảng cách 120 giây, đã có 1–2 chuỗi tốc độ khác đạt điều kiện 15 phút, tức ngưỡng này quá lỏng.

Kết quả này **không** được dùng để chọn ngưỡng cho "đẹp".

**Quy tắc chọn** (`cau_hinh.yaml`, mục `nghi_van_lap`): `velocity = 1`, khoảng cách ≤ **60 giây**,
thời lượng ≥ **30 phút**, ≥ **30** thời điểm đo. Lý do:
- 60 giây bao phủ tần suất đo thực tế trong chuỗi (trung vị 9 giây) mà không nối các lần đo rời rạc;
  120 giây quá lỏng (tốc độ khác đã có chuỗi 25 phút).
- 30 phút lớn hơn 3 lần chuỗi dài nhất của mọi tốc độ khác (8,9 phút) và lớn hơn cả 25,2 phút ở
  khoảng cách 120 giây; 15 phút cũng an toàn với dữ liệu này nhưng nhóm chọn 30 để bảo thủ hơn.
- 30 thời điểm: với khoảng cách ≤ 60 giây, chuỗi ≥ 30 phút tự động có ≥ 31 thời điểm; ngưỡng này
  giữ vai trò an toàn khi đổi khoảng cách, không làm thay đổi kết quả hiện tại.
- Không chọn ngưỡng theo con số 33,8 km/h trên báo chí hay theo kết quả đẹp hơn: con số đó là trung
  bình (không phải trung vị), phạm vi khảo sát có thể khác; trung bình hiện tại là 22,65 km/h.

**Kết quả** (bảng B8 truy vết từng chuỗi, B9 theo giờ/ngày/đoạn, B10 theo bước): loại **8.673 dòng**
thuộc **18 chuỗi** trên **14 đoạn**, **13 ngày**; còn giữ **12.562** dòng `velocity = 1`. Dòng bị loại
nhiều nhất ở 16h (42,58% số bản ghi giờ đó), 17h (37,15%), 18h (33,82%). Ngày 06/12/2020 mất 66,04% số bản ghi.

**Tác động lên câu hỏi** (bảng B11, B15, B16):

| Chỉ số | Giữ toàn bộ velocity = 1 | **Loại chuỗi nghi vấn (chính)** | Bỏ mọi velocity = 1 (kiểm tra cực đoan, không dùng kết luận) |
|---|---|---|---|
| Số bản ghi | 90.831 | **82.158** | 69.596 |
| Trung vị chung / tỷ lệ ùn tắc (< 5 km/h) | 17,0 km/h / 31,22% | **21,0 km/h / 23,96%** | 26,0 km/h / 10,23% |
| Cấp chậm nhất | 4 (15 km/h) | **4 (18 km/h)** | 4 |
| Cấp ùn tắc nhất | 2 (37,13%) | **4 (26,28%)** | 4 |
| Loại chậm nhất / ùn tắc nhất | residential / primary | **residential / tertiary** | secondary_link / primary_link |
| Đoạn đủ mẫu / Top 10 trùng quy tắc chính | 333 / 10 | **330 / —** | 311 / 9 |

**Phân tích theo đoạn bị ảnh hưởng.**
- Các đoạn **không** có chuỗi bị loại: 76.049 dòng, giống hệt nhau ở hai kịch bản. Trung vị 23 km/h,
  tỷ lệ ùn tắc 18,63%.
- 14 đoạn có chuỗi bị loại: 14.782 dòng khi giữ toàn bộ. Trung vị 1 km/h, 95,97% bản ghi < 5 km/h.
  Các đoạn này thuộc cấp 2 (5 đoạn, primary) và cấp 4 (9 đoạn, tertiary/unclassified).
- Vì vậy chênh lệch giữa hai kịch bản nằm gần như hoàn toàn ở cấp 2, cấp 4 và các loại primary,
  tertiary, unclassified. Các nhóm khác giống hệt nhau (B15).
- Ba đoạn có chuỗi bị loại (21263, 47407, 57782) vẫn nằm trong Top 10 điểm nghẽn ở cả hai kịch bản.

**Vì sao không loại hết velocity = 1, không coi là lỗi chắc chắn.** 12.562 dòng còn lại là các lần đo
rời rạc hoặc chuỗi ngắn, phân bố như các tốc độ thấp khác. Không có tài liệu nguồn hay mã sentinel
xác nhận 1 km/h là giá trị lỗi. Ngay cả các chuỗi bị loại cũng **chưa được chứng minh** là cảm biến
hỏng (không có dữ liệu đối chứng). Kiểm tra lân cận (notebook mục 9): tốc độ ngay trước/sau chuỗi
thường thấp (1–5 km/h) ở nhiều chuỗi, nhưng cũng có chuỗi chen giữa 50–61 km/h. Chỉ 2/18 chuỗi có
dữ liệu đoạn kề cùng lúc, và các đoạn kề đó cũng ghi 1 km/h. Vì vậy có thể bên dưới vài chuỗi là kẹt
xe thật bị ghi lặp: **rủi ro loại nhầm** làm giảm tỷ lệ ùn tắc ở 15–18h.

**Lựa chọn kết quả chính.** Bằng chứng về hành vi lặp bất thường là mạnh (độc nhất ở 1 km/h, dài
gấp hơn 30 lần mọi tốc độ khác), nên nhóm dùng tập đã loại chuỗi nghi vấn làm kết quả chính. Kịch
bản giữ toàn bộ vẫn chạy lại được (`nghi_van_lap.bat: false`, và luôn có trong bảng B15, B16).

## 4. Phân biệt các khái niệm và các thống kê chồng lặp

- **Sai kiểu** ≠ **ngoài miền**. Sai kiểu: ô có giá trị nhưng không đọc trực tiếp được thành
  kiểu đúng (vd "20 km/h", "abc", 3,5 ở cột số nguyên). Ngoài miền: đọc được thành số nhưng nằm
  ngoài `mien_gia_tri` (vd 250 km/h, chiều dài 0 m). Chỉ sai kiểu được tính vào khoá `kieu_sai`;
  ngoài miền được đếm riêng (269 ô).
- **Chồng lặp có chủ đích**: ô ngoài miền được đổi thành thiếu rồi được bước xử lý thiếu xử lý,
  nên 269 ô ngoài miền (107 `velocity` + 162 `length`) **cũng nằm trong** 270 ô `gia_tri_thieu`.
  Không được cộng hai con số này với nhau.
- **Ô và dòng**: `gia_tri_thieu`, `kieu_sai`, `danh_muc_chuan_hoa` đếm **ô**; `ban_ghi_trung` đếm
  **dòng**. 107 ô `velocity` thiếu dẫn tới bỏ 107 dòng.
- **Thô và sau hợp nhất**: một đoạn đường thiếu tên được lặp lại ở mọi dòng tốc độ của nó,
  nên số ô trên bảng hợp nhất khác số đoạn đường trong tệp thô (vd `street_name`: 152 đoạn thô
  nhưng chỉ 1 dòng sau hợp nhất, vì phần lớn các đoạn thiếu tên không có bản ghi tốc độ).

### Về điều kiện "ít nhất ba trong bốn khuyết tật" (mục 3.11 của đề)

Bằng chứng từ dữ liệu thật chỉ cho thấy **hai** trong bốn loại khuyết tật của đề:
**giá trị thiếu** và **danh mục chưa chuẩn hoá**. Ngoài ra có **giá trị ngoài miền** và **chuỗi giá
trị lặp nghi vấn**, nhưng không loại nào là "kiểu dữ liệu sai" hay "bản ghi trùng", nên không được
tính thay. **Không có** bản ghi trùng theo định nghĩa có căn cứ và **không có**
ô sai kiểu. Nhóm **không** khẳng định dữ liệu đạt 3/4 khuyết tật. **Cần hỏi giảng viên** xem giá trị
ngoài miền (hoặc 4 cặp đoạn đường mâu thuẫn khoá) có được chấp nhận thay cho một khuyết tật
hay không, trước khi quyết định đổi hoặc bổ sung nguồn dữ liệu. Nhóm không tạo lỗi giả để đủ điều kiện.

## 5. Những điều chưa kiểm chứng được

- Ý nghĩa của `velocity = 1`: chưa có tài liệu nguồn; các chuỗi bị loại là nghi vấn, chưa có dữ
  liệu đối chứng để xác nhận cảm biến/hệ thống bị kẹt. Chuỗi 15–30 phút (17 chuỗi, 1.507 dòng ở
  khoảng cách 60 giây) vẫn được giữ.
- Đơn vị của `length` (giả định là mét) và nguồn gốc ngưỡng 120 km/h.
- Giờ 7h có 31.576 bản ghi thô (35% toàn bộ), cao bất thường so với các giờ khác; chưa rõ do
  cách thu thập hay do lưu lượng thật.
- 4 cặp đoạn đường trùng cặp nút: chưa xác định đoạn nào đúng.
- Nguồn tải và giấy phép của bộ dữ liệu: nhóm cần bổ sung.
- Cấp / loại đường ùn tắc nhất nhạy với cách xử lý `velocity = 1` (cấp 4 → cấp 2, tertiary →
  primary khi giữ toàn bộ). Cấp chậm nhất và Top 10 điểm nghẽn thì ổn định; xem
  `co_so_phan_tich.md`.
- Bảng B9 (loại chuỗi theo nhóm) nay chỉ còn nhóm giờ / ngày / đoạn. Nhóm "cao điểm" thuộc câu hỏi cũ
  nên đã bỏ.
