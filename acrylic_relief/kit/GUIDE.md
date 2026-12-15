# Hướng dẫn thử nghiệm vật lý (Physical Validation Kit)

> Mọi bảng trong `measurements/` đều **để trống**. Chỉ điền số đo thật. Phần mềm (`calibrate`) từ chối tạo hồ sơ dung sai từ bảng trống, và ghi rõ số mẫu đứng sau từng con số.
> Kết quả "PASS" của phần mềm **không** phải bằng chứng độ bền vật lý.

Sinh lại kit: `python -m acrylic_relief kit --out kit` (thêm `--config` nếu dùng cấu hình khác).

## Dụng cụ
- Thước cặp điện tử 0,01 mm. Nếu có, thêm panme hoặc pin gauge 3,50–3,80 mm.
- Thước đo góc số hoặc app đo nghiêng (độ phân giải 0,1°) và căn lá.
- Lực kế cầm tay 0–50 N, hoặc cân treo cùng móc.
- Đồng hồ bấm giờ.
- Máy in Snapmaker U1, PETG. Ghi lại: hướng in (đứng, mặt bích xuống bàn), nhiệt độ, layer height.

## Kit A – coupon (mỗi độ dày 2 mm và 3 mm, cắt **3 bản**)

| File | Đo gì | Ghi vào |
|---|---|---|
| `A_coupons/A1A2_kerf_hole_ladder_t*.svg/dxf` | Kích thước ngoài thật so với danh nghĩa (kerf); đường kính lỗ ở mặt trên **và** mặt dưới (độ côn); thử từng chốt `A_pins/pin_head_d*` vào thang lỗ clearance 0,00…0,40 | `A1_kerf.csv`, `A2_hole_fit.csv` |
| `A_coupons/A2b_tilted_holes_t*` | Lỗ "A" chính xác và lỗ elip được cắt cho các tấm nghiêng 0/12/24/25°. Lắp lên đồ gá nghiêng (hoặc dùng kit B) | `A2_hole_fit.csv` |
| `A_coupons/A3_center_distance_t*` | Khoảng cách tâm–tâm thật của các thanh 30/60/90 mm (độ chính xác vị trí lỗ) | `A3_center_distance.csv` |
| `A_coupons/A5_base_plug_ladder_t5` | Độ khít chốt cắm vào tấm nền với độ hở −0,10…+0,15 mm; góc nghiêng chốt sau khi ép | `A5_base_plug.csv` |
| `A_pins/pin_*.stl` | Đo đường kính đầu, đường kính trụ, cao vai và độ vuông góc của **mỗi** chốt in (≥ 10 chốt cho mỗi biến thể) | `A4_pin_dims.csv` |
| `A_pins/pin_rib*.stl` | Lực ép vào, lực kéo ra, có nứt hoặc rạn mica không; lặp lại sau khi treo 24/168 h | `A6_rib_retention.csv` |

## Kit B – tấm đơn 3 chốt do engine dựng (mỗi mẫu **3 bản lặp**)
- Các thư mục `B_plates/B_t{2,3}_tilt{0,12,24,25}_{low,high}/`: file cắt, STL chốt, `design.json`, `report.md`.
- Giới hạn nghiêng được suy ra từ **worst case** (đầu chốt phải vừa chặn được tấm vừa giấu dưới mặt trên, xét đủ dung sai). R3 sửa lại: với mica 3 mm, khoảng **liên tục** từ 0 chỉ tới **19,9°**; giữa 19,9° và 24,8° không đầu chốt nào đạt. Mica 2 mm → 8,2° (đầu 1,2/1,5/1,8). Với đầu mặc định 2,4/3,2/4,0, mica 2 mm **không khả thi ở bất kỳ góc nào**. Xem `reports/r3/sku_tilt_table_*.csv`. Đây là kết luận **dự đoán**, cần kiểm chứng.
- `kit_B_index_t*.json` ghi `expected`: các mẫu có góc mục tiêu vượt giới hạn được đánh dấu `EXPECTED-FAIL`. Engine sẽ kẹp góc lại (ví dụ 2 mm: mục tiêu 12/24/25° → dựng 5,94°). Ghi kết quả thật vào `B7_expected_fail.csv`.
- Cần đo:
  - Góc nghiêng và cao độ mặt trên thật so với `report.md`.
  - Tấm có tựa đủ 3 vai không (dùng căn lá 0,05).
  - Độ trôi ngang khi đẩy nhẹ.
  - Ghi vào `B1_tilt_height.csv`.
- Phương án giữ:
  - Lắp cùng một tấm với các chốt `A_pins/pin_retA_ribs`, `retB_cap` (thêm `cap_retB_cap.stl`), `retC_snap`, `retD_adhesive` (đầu trơn cộng 1 chấm keo hoặc VHB lên vai).
  - Ghi thời gian lắp, lực kéo ra, có lộ chi tiết không, có tháo lắp lại được không.
  - Ghi vào `B2_retention_options.csv`.
- Treo tường 1 tuần (ghi tại 1 h, 24 h, 168 h): độ trôi, thay đổi góc, chốt gãy hay lỏng, nứt. Ghi vào `B3_wall_hang.csv`.
- Phương án 1 và 2 chốt: **chưa có trong engine** (xem báo cáo, mục còn mở). Kit B chỉ có 3 chốt.

## Bổ sung vòng 2 (R2)

Mọi bảng mới cũng **để trống**. Không điền số ước lượng.

| Thí nghiệm | File / mẫu | Ghi vào |
|---|---|---|
| Biến thiên chốt–chốt và giữa các lần in: in ≥ 3 job, mỗi job ≥ 10 chốt, ghi vị trí trên bàn in. Đo đường kính đầu, đường kính vai, bán kính đỉnh gân, bán kính bo, chiều dài vát, chiều dài đầu, cao vai, đường kính chốt cắm | `A_pins/*.stl` | `A4b_pin_variation.csv` |
| Đường cong lực–dịch chuyển khi ép tấm vào chốt (mica 2 và 3 mm). Ghi sự kiện: chạm, bắt đầu ép gân, vào hẳn, rạn, nứt | `A_pins/pin_rib*.stl` | `A7_force_displacement.csv` |
| Lực kéo tuột **tách riêng**: kéo tấm khỏi chốt, và kéo chốt khỏi tấm nền. Lặp lại sau 72 h, 7 ngày, 30 ngày | kit B | `A8_pullout_split.csv` |
| Độ rơ tịnh tiến (dx, dy, dz) và xoay (rot, tilt) khi đẩy nhẹ với lực đã biết | kit B | `B4_play.csv` |
| Vết tiếp xúc, biến dạng dư (µm), rạn hoặc nứt dưới tải giữ lâu | kit B | `B5_contact_damage.csv` |
| Mẫu đối chứng: vai polymer (chuẩn) / vai cứng (long đền inox) / đệm mềm TPU / nắp chụp. Mô hình Hertz là blocker chưa giải: chỉ có đo so sánh mới phân xử được | `A_controls/` | `B6_controls.csv` |
| Cấu hình dự kiến FAIL (góc vượt giới hạn, mica 2 mm ở 12–25°). Kiểm xem engine dự đoán đúng không | kit B, `expected` | `B7_expected_fail.csv` |
| Hướng dốc so với trọng lực: treo cùng một tấm, xoay nền 0/90/180/270° | kit B | `B8_gravity_direction.csv` |
| Lắp sai chốt (poka-yoke): thử từng chốt `pin_key{k}` vào từng lỗ `K{j}`. Chỉ đường chéo (k = j) được phép vào. Nếu lắp sai được, 1 mm sai cao độ trên nhịp 15 mm cho ra 3,81° | `A_keys/` | `B9_wrong_pin.csv` |
| Lắp/tháo 10–20 chu kỳ: lực ép, lực kéo, độ rơ, hư hại | kit B | `C2_cycles.csv` |
| Treo dài hạn 72 h / 7 ngày / ≥ 30 ngày, có nhiệt độ và độ ẩm; đo lực giữ sau lão hoá | kit B | `B10_hang_long.csv` |
| Treo nguyên một bức tranh (ví dụ `examples/calibration`, sau đó một dataset đầy đủ) | kit C | `C3_artwork_hang.csv` |

Ngưỡng chấp nhận được ghi sẵn trong `acceptance.json`, chốt **trước** khi đo và không nới ra sau.

## Bổ sung vòng 3 (R3)

Mọi bảng mới đều **để trống**. Không điền số ước lượng.

| Thí nghiệm | File / mẫu | Ghi vào |
|---|---|---|
| Bản đồ cao độ Z của tấm nền: lúc trần, sau khi cắm chốt, khi treo. Lưới ≤ 10 mm. Đây là dữ liệu để thay giả định flatness ±0,2 mm và để đặt `tolerances.base_local_slope` (hiện là None, tức chưa biết) | tấm nền kit C | `A10_base_zmap.csv` |
| Độ phẳng cục bộ giữa từng cặp chốt (dz, nhịp) | tấm nền kit C | `A11_local_flatness.csv` |
| Độ nghiêng trục chốt sau khi cắm (góc, hướng, chiều cao) | kit C | `A12_pin_axis_tilt.csv` |
| Lực–dịch chuyển khi ép theo **−Z** (dụng cụ thẳng đứng, đệm tự lựa) **và** theo pháp tuyến tấm. Đo độ võng ngang của chốt. Ở 25°, 20 N cho khoảng 8,45 N tải ngang | kit B 12/24/25° | `A13_force_disp_direction.csv` |
| Vết tiếp xúc ở vai (giấy đo áp, mực hoặc kính hiển vi) | kit B | `A14_contact_footprint.csv` |
| Nén lệch của đệm TPU (phía dốc lên so với phía dốc xuống) | `A_controls/` | `A15_tpu_pad_compression.csv` |
| Lắp chéo giữa các lô (lô chốt × lô tấm × lô nền) | kit A/B | `A16_cross_batch_fit.csv` |
| Poka-yoke đủ SKU: thử từng chốt `A_keys/pin_key{k}_*` vào từng ô `K{j}`. Chỉ k = j được vào. Các đầu khác nhau cùng lớp 0 (`pin_key0_*`) **đều** vào K0: đầu chốt **không** được mã khoá | `A_keys/` | `B11_full_sku_pokayoke.csv` |
| Tư thế X/Y/Z và xoay rx/ry/rz của tấm sau khi lắp | kit B | `B12_pose_xyz_rot.csv` |

Lưu ý R3:
- Lỗ chốt khoá giờ có khe 0,25 mm (tối thiểu 0,225 mm để chốt **của chính nó** vào được ở worst case). Có 8 lớp, cách nhau 20°.
- Với thiết kế có nhiều hơn 8 SKU, poka-yoke chỉ là **một phần**. Danh sách cặp SKU dùng chung lớp nằm trong `report.json → poka_yoke`.

## Kit C – bộ lắp nhỏ
- Dùng `examples/calibration/` (3 tấm, 9 chốt).
- Lắp theo `assembly_map.svg`: ép toàn bộ chốt trước, sau đó thả từng tấm theo thứ tự.
- Ghi thời gian từng bước, mọi chỗ phải sửa tay, có lần nào tấm không thả được thẳng xuống không. Ghi vào `C1_assembly.csv`.

## Tiêu chí chấp nhận vật lý (đặt trước khi đo, không chỉnh sau)

| Tiêu chí | Ngưỡng |
|---|---|
| Sai số góc nghiêng | ≤ 1° |
| Sai số cao độ | ≤ 0,3 mm |
| Độ trôi ngang | ≤ 0,2 mm |
| Nứt / rạn mica | không có |
| Chốt gãy hoặc lỏng | không có |
| Sửa tay khi lắp | không cần |
| Lực giữ sau lão hoá | ≥ 80 % lực ban đầu |

## Hiệu chuẩn
```
python -m acrylic_relief calibrate kit/measurements --out configs/calibrated.json
python -m acrylic_relief build data/portrait_voronoi.json --config configs/calibrated.json --out out/p
```
- `calibrate` lấy ±3σ cộng độ lệch trung bình của (đo − danh nghĩa).
- Trường nào chưa có dữ liệu thì giữ giá trị **giả định**, và trường `source` ghi rõ điều đó.

## Bổ sung R4
- **Thứ tự ưu tiên đo** (theo mức ảnh hưởng tới các cổng):
  1. Độ phẳng cục bộ và cao độ vai sau khi lắp (A10, A11).
  2. Sai số tâm lỗ, độ nghiêng trục chốt, độ rơ plug (A3, A12).
  3. Lực–dịch chuyển và lực rút (A7, A8, A13).
  4. Chiều dài đầu chốt, chamfer, biên dạng lỗ thật (A4, A19).
  5. Độ cứng chốt theo chiều cao và hướng tải (A18).
  6. Từ biến, hư hại tiếp xúc, lực giữ (B5, B10).
- **Bảng mới (để trống, chỉ ghi số đo thật):**
  - A17: cắm lại chốt nhiều lần.
  - A18: độ cứng chốt theo cấu hình.
  - A19: góc ở biên cửa sổ của từng SKU, đo tại các biên `head_window` trong `reports/r4/sku_tilt_table_*.csv`.
  - B13: một chốt mất tiếp xúc. Engine báo đây là cơ cấu (không cân bằng tĩnh), nên khả năng giữ tấm phải được chứng minh bằng thử vật lý.
  - B14: nền nằm ngang so với treo đứng.
  - B15: biến động trong lô và giữa các lô.
- **Hai hướng lực ép:** A13 đo cả ép theo −Z và ép theo pháp tuyến. Mô hình R4 dùng F·tanθ (đệm không ma sát) làm giá trị sàng lọc. Đó không phải cận trên tổng quát, vì ma sát hoặc lực tay đẩy ngang có thể làm lực ngang lớn hơn.
- **Không** dùng min/max hay ±3σ của vài mẫu làm dung sai sản xuất được đảm bảo. Bước `calibrate` chỉ tạo profile giả định có ghi nguồn, không phải chứng nhận năng lực quy trình.


## Bổ sung R5

- **A20_rib_centre_shift**: đo vị trí trục chốt A/B *trước và sau* khi ép gân. Gân đàn hồi không định tâm chính xác. Với hai lò xo đối nhau có độ dôi I: x = I(k2 − k1)/(k1 + k2); ví dụ I = 0,16, k2 = 2k1 cho x ≈ 0,053 mm. Engine dùng `tolerances.rib_centering_error` = 0 (lý tưởng). Mọi giá trị khác 0 là giả định độ nhạy, UNVALIDATED cho tới khi có số đo.
- **B16_single_plate_coupon**: **một** tấm 3 chốt trước bất kỳ tranh hoàn chỉnh nào. Đặt góc 0 / 12 / 13,42 / 18 / 19,95 / 25° (quanh các biên cửa sổ SKU chính xác). Đo chiều cao ghế thực, flatness cục bộ tại 3 điểm tựa, góc giữa pháp tuyến thực và danh nghĩa (không phải hiệu hai góc nghiêng), drift và đầu chốt lộ. Lực theo −Z và theo pháp tuyến.
- Ưu tiên đo: chiều cao vai lắp thực + flatness cục bộ → độ lệch tâm A/B sau khi ép gân → sai số tâm lỗ / trục chốt → chiều dài đầu + chamfer → lực–dịch chuyển + rút → độ cứng chốt → hư hại tiếp xúc + rão.
- Không dùng min/max của vài mẫu làm dung sai bảo đảm.
