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
- Với mica 2 mm, engine tự giới hạn độ nghiêng khoảng 13,6° (đầu chốt vừa phải chặn được tấm vừa phải giấu dưới mặt trên). Đây là kết luận **dự đoán**, cần kiểm chứng.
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
