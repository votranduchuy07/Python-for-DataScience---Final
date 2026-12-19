# Tu dien du lieu

## Nguon 1 — `data/raw/segments.csv` (doan duong, 84.633 dong, 11 cot)

| Cot | Kieu sau lam sach | Don vi | Mien gia tri | Y nghia |
|---|---|---|---|---|
| `_id` | Int64 | — | 0 – 84.632, duy nhat | Ma doan duong; khoa ghep voi `segment_id` |
| `created_at` | (bo khi hop nhat) | ISO 8601 UTC | 2020-10-18 | Thoi diem tao ban ghi doan duong |
| `updated_at` | (bo khi hop nhat) | ISO 8601 UTC | 2020-10-18 – 2021-04 | Thoi diem cap nhat ban ghi doan duong |
| `s_node_id` | Int64 | — | ma nut OpenStreetMap | Nut dau doan |
| `e_node_id` | Int64 | — | ma nut OpenStreetMap | Nut cuoi doan |
| `length` | float | met | ≥ 1 (gia tri 0 coi la sai) | Chieu dai doan duong |
| `street_id` | Int64 | — | ma duong OpenStreetMap | Duong chua doan |
| `max_velocity` | float, **co the NaN** | km/h | 5 – 120 hoac NaN | Toc do toi da cho phep; 88,34% doan duong trong o ban tho; **giu nguyen o thieu** (khong dien) vi khong thiet yeu cho cau hoi |
| `street_level` | Int64 | ma cap | 1 – 4, khong NaN | Cap duong theo ma cua nguon; **khong co tai lieu giai thich y nghia tung ma** nen do an khong suy dien (vd "truc chinh", "duong nho"); **cot thiet yeu** |
| `street_name` | chuoi | — | ten duong tieng Viet; "Khong ro" khi thieu | Ten duong |
| `street_type` | chuoi | — | loai duong OSM hop le (xem `cau_hinh.yaml`) hoac "khac" | Loai duong theo OpenStreetMap |

Ghi chu doc so: o so chi hop le khi khop day du dang so (dau cham thap phan); `velocity`,
`max_velocity` chap nhan them don vi `km/h` (vd "20 km/h"); moi chuoi khac (vd "20 mph", "10-20",
"12,5", "inf") thanh thieu va dem la sai kieu. `length` khong chap nhan don vi vi don vi met chua
duoc xac minh.

## Nguon 2 — `data/raw/segment_status.csv` (trang thai toc do, 90.938 dong, 4 cot)

| Cot | Kieu sau lam sach | Don vi | Mien gia tri | Y nghia |
|---|---|---|---|---|
| `_id` | Int64 | — | duy nhat | Ma ban ghi trang thai |
| `updated_at` | datetime (Asia/Ho_Chi_Minh) | thoi diem | 2020-07-03 – 2021-04-22, khong NaN | Thoi diem ghi nhan toc do; tep goc o UTC, doi sang gio dia phuong; **cot thiet yeu** |
| `segment_id` | Int64 | — | tham chieu `segments._id`, khong NaN | Doan duong duoc ghi nhan; **cot thiet yeu** |
| `velocity` | float | km/h | 0 – 120, khong NaN | Toc do ghi nhan tren doan duong; **cot thiet yeu**. Gia tri 0 va 1 hop le; cac dong thuoc chuoi velocity = 1 lap keo dai (nghi van) bi loai o buoc lam sach cuoi, cac dong 1 km/h con lai duoc giu (bang B5) |

## Bang da lam sach — `data/processed/du_lieu_sach.pkl` (82.158 dong, 12 cot)

Tap chinh cho phan tich: da loai 8.673 dong thuoc 18 chuoi velocity = 1 lap keo dai. Ban truoc khi
loai chuoi lap (90.831 dong, cung 12 cot) luu o `data/interim/du_lieu_sach_chua_loc_lap.pkl`, chi
dung cho kich ban kiem chung "giu toan bo".

Gom 4 cot cua nguon 2 va 8 cot cua nguon 1 (khong co `created_at`, `updated_at` cua nguon 1).
Du lieu sach **khong** dong nghia moi cot deu khong co NaN: chi cac cot thiet yeu (`segment_id`,
`updated_at`, `velocity`, `street_level`) va cac cot duoc dien deu day du; `max_velocity` con
82.237 o thieu duoc giu lai co chu dich.
Cot dan xuat duoc tao trong khau phan tich (`PhanTichTocDo`), khong luu vao tep:

| Cot | Kieu | Don vi | Mien gia tri | Y nghia |
|---|---|---|---|---|
| `gio` | int | gio | 0 – 23 | Gio dia phuong cua `updated_at` |
| `ngay` | date | ngay | 03/07/2020 – 22/04/2021 | Ngay dia phuong cua `updated_at` |
| `la_un_tac` | bool | — | True/False | `velocity < phan_tich.nguong_un_tac` (5 km/h); dung 5 km/h la False |

## Bang ket qua

Quy uoc chung: "%" la phan tram so ban ghi (hoac so ngay / o ngay x gio khi ten cot ghi ro), lam
tron 2 chu so; o trong = khong xac dinh (khong co du lieu hoac khong du mau).

| Tep | Noi dung |
|---|---|
| `ket_qua/bang/b1_thong_ke_theo_cap_duong.csv` | Moi cap duong: so_ban_ghi, so_doan, so_ngay, toc_do_tb, toc_do_trung_vi, toc_do_q1, toc_do_q3, do_lech_chuan (km/h), so_ban_ghi_un_tac, ty_le_un_tac_pt (%), trung_vi_cua_trung_vi_doan (km/h), tb_ty_le_un_tac_doan_pt (%), du_mau (>= 200 ban ghi, 30 doan, 10 ngay), duoc_xep_hang, ly_do |
| `ket_qua/bang/b2_thong_ke_theo_loai_duong.csv` | Nhu B1, theo `street_type`; `khac` co duoc_xep_hang = False (chi mo ta) |
| `ket_qua/bang/b3_khuyet_tat_theo_cot.csv` | Moi cot: so o thieu tho (va %), so o sai kieu, so o ngoai mien, so o thieu da xu ly, so o thieu con lai (va %), cach xu ly thieu |
| `ket_qua/bang/b5_toc_do_dang_nghi.csv` | Toc do 0 va 1 km/h con lai trong du lieu sach: so ban ghi, ty le (%), so doan |
| `ket_qua/bang/b6_thong_ke_theo_doan.csv` | Moi doan (10.000): segment_id, ten_duong, cap_duong, loai_duong, so_lan_do, so_ngay, so_khung_gio, so_o_ngay_gio, so_lan_un_tac, toc_do_trung_vi (km/h), so_ngay_co_un_tac, so_o_co_un_tac, ty_le_ban_ghi_un_tac_pt, ty_le_toc_do_dang_nghi_pt (% ban ghi 0 hoac 1 km/h), ty_le_ngay_un_tac_pt (% so ngay), ty_le_o_un_tac_pt (% so o ngay x gio), ly_do (tieu chi du mau chua dat), du_mau (>= 20 lan do, 5 ngay, 3 khung gio), hang (trong neu khong du mau hoac khong co ngay un tac) |
| `ket_qua/bang/b7_diem_nghen_top.csv` | Toi da 10 dong dau cua B6 theo `hang` (cung cot, bo ly_do) |
| `ket_qua/bang/b8_chuoi_lap_nghi_van.csv` | Moi chuoi bi loai: ma_chuoi, doan_duong, toc_do (km/h), bat_dau, ket_thuc (gio Viet Nam, ISO den mili giay), thoi_luong_phut, so_lan_do, so_thoi_diem, ma_ly_do (LAP_KEO_DAI) |
| `ket_qua/bang/b9_loai_lap_theo_nhom.csv` | nhom (gio / ngay / doan_duong), gia_tri, so_ban_ghi, so_toc_do_lap (dong velocity = 1 truoc loc), so_bi_loai, so_toc_do_lap_con_giu, ty_le_bi_loai_pt (% so ban ghi cua nhom; trong neu nhom khong co ban ghi) |
| `ket_qua/bang/b10_so_dong_theo_buoc.csv` | Moi buoc lam sach: so_dong_vao, so_dong_ra, so_dong_bi_loai, ly_do_loai |
| `ket_qua/bang/b11_do_nhay_nguong_chuoi_lap.csv` | Moi dong mot kich ban: kich_ban (khong_loc / loc_chuoi / bo_moi_v1), khoang_cach_giay, thoi_luong_phut, so_thoi_diem, la_quy_tac_chon, so_chuoi_loai, so_dong_loai, so_chuoi_toc_do_khac_dat, so_dong_con_lai, ty_le_dong_loai_pt, toc_do_trung_vi_chung_kmh, ty_le_un_tac_chung_pt, cap/loai cham nhat va un tac cao nhat, so_doan_du_mau_diem_nghen, so_diem_nghen, diem_nghen_ma_doan (ma doan noi bang ";"), ghi_chu, giao_diem_nghen_voi_quy_tac_chinh (so doan Top trung voi quy tac chinh) |
| `ket_qua/bang/b12_mat_can_doi_mau.csv` | nhom (gio / ngay), gia_tri, so_ban_ghi, ty_trong_pt (%), so_doan_duong, so_ngay, trung_vi_ban_ghi_moi_doan, trung_vi_khoang_cach_giay (giay toi lan do truoc cua cung doan), ty_le_un_tac_pt |
| `ket_qua/bang/b13_phan_bo_do_phu_doan.csv` | chi_so (so_lan_do / so_ngay / so_khung_gio / so_o_ngay_gio: phan vi p25–p99 va lon_nhat; so_doan_dat_*: so doan dat tung nguong, ghi o cot lon_nhat) |
| `ket_qua/bang/b14_kiem_tra_ngay_chi_phoi.csv` | tap (toan_bo / bo_ngay_chi_phoi / chi_ngay_chi_phoi), ngay, so_ban_ghi, ty_trong_ban_ghi_pt, cap/loai cham nhat va un tac cao nhat, so_doan_du_mau_diem_nghen, so_diem_nghen, giao_diem_nghen_voi_toan_bo. Chi la kiem tra, khong xoa du lieu |
| `ket_qua/bang/b15_so_sanh_kich_ban_nhom.csv` | theo (street_level / street_type), nhom, so_ban_ghi / trung_vi / ty_le_un_tac / du_mau o kich ban chinh va giu toan bo velocity = 1, chenh_lech_trung_vi_kmh, chenh_lech_ty_le_diem_pt (chinh tru giu toan bo) |
| `ket_qua/bang/b16_do_nhay_diem_nghen.csv` | Moi doan nam trong Top cua it nhat mot kich ban: hang, du_mau, ty le ngay / ban ghi un tac o hai kich ban, trong_top_*, tinh_trang (giu_nguyen_hang / doi_hang / vao_top / ra_ngoai_top / khong_con_du_mau_o_kich_ban_chinh / khong_du_mau_o_kich_ban_giu_toan_bo) |
