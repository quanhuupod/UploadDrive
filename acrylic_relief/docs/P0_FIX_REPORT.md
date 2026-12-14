# Báo cáo sửa lỗi kỹ thuật P0/P1: core engine 3D acrylic low-poly

**Phạm vi.** Báo cáo này dựng lại engine trên code hiện có. Không có UI, web, AI, nesting hay tính năng thương mại.

**Trạng thái.**
- **Kiểm chứng bằng phần mềm:** có. Gồm hình học, dung sai mô phỏng, đường lắp, ứng suất giải tích.
- **Kiểm chứng vật lý:** CHƯA có. Không có số đo thật nào trong repo.
- **Production-ready:** KHÔNG.

Mọi dung sai và vật liệu dưới đây là **giả định**. Mỗi chỗ đều gắn nhãn `source: "assumed (not measured)"` và phải thay bằng số đo từ `kit/` (xem `kit/GUIDE.md`).

Mốc so sánh là tag `baseline-v0.1`. Số liệu nằm ở `reports/baseline/summary.json`, `reports/after/summary.json` và `reports/after/summary_sens_basehole0.10.json`. Tạo lại bằng:
```
PYTHONPATH=. python reports/run_metrics.py reports/after/summary.json
```

---

## 1. Kiểm chứng từng nhận định của reviewer (trước khi sửa)

Script: `reports/audit/verify_claims_baseline.py`, chạy trên baseline.

| Mục | Nhận định | Kiểm chứng | Kết luận |
|---|---|---|---|
| P0.1 | Tứ giác không phẳng z=9.5+0.05x+0.05y ±0.5 | Mặt phẳng fit = (9.5, 0.05, 0.05); dư ±0.5 | **Đúng một phần.** Hình học sản xuất baseline vốn đã phẳng (đỉnh nâng bằng `plane.lift`, dư 0.0). Cái thiếu là báo cáo sai lệch thẩm mỹ, nay đã thêm `artistic_deviation`. |
| P0.2 | Công thức lỗ elip | So với oracle độc lập "đường thẳng đứng xuyên lỗ" ở 720 phương vị | **Công thức đúng, giữ nguyên.** Lỗ A/B đổi sang lỗ tối thiểu chính xác (xem §2.2). Lý do: elip cho khe hở không đều, khiến gân ép không ăn ở LMC. |
| P0.3 | Khe hở worst-case âm | Mọi tầng: −0.025 mm | **Đúng.** |
| P0.4 | 0.08 nghĩa là gì | Là độ dôi danh nghĩa của gân, không có phân tích MMC/LMC | **Đúng.** Nay có các phương án A/B/C/D và số dôi được tính ở MMC/LMC. |
| P0.5 | Δz = 2.891 > tip 1.8 | Δz = 2.891 | **Kết luận đúng, cơ chế cần chỉnh.** Khi e < 0, mép lỗ vẫn chạm nửa dốc xuống của đầu chốt, nhưng chỉ sau khi tấm trượt khoảng 2.3 mm ở 25°. Quãng trượt này lớn hơn bearing 0.3 mm nên tấm rơi khỏi vai. Test G9 mô phỏng đúng cơ chế trượt đến khi bị chặn. |
| P0.6 | Fillet vai làm giảm bearing | Bearing danh nghĩa 0.3; với fillet 0.15 thì dùng được 0.15 | **Đúng.** |
| P0.7 | Bốn lỗ ±0.4 trên 20 mm → xoay 0.02 rad → lệch 0.5 mm | Monte Carlo (G12) | **Đúng về bậc độ lớn.** Đã chuyển sang A định vị / B khe / C lỏng. |
| P0.8 | σ = 0.122 MPa (3 chốt), 0.366 MPa (1 chốt) | 0.1221 / 0.3662; baseline 0.0132 | **Đúng.** Baseline dùng tiết diện thân Ø6.6 thay vì tiết diện yếu nhất, không xét tải dồn về 1 chốt, không có Kt. |
| P0.9 | FCL bỏ sót khối nằm trong khối | `is_collision=False`, distance 4.0 | **Đúng.** Ngoài ra lỗ dùng đa giác ngoại tiếp nên không bảo thủ. |
| P0.10 | Thiếu đường lắp | Thứ tự lắp v0.1 chỉ là heuristic theo độ cao | **Đúng.** |
| P0.11 | Gộp chung các kiểm tra chạm vai | — | **Đúng.** Nay tách: thể tích xuyên, khoảng cách tựa, vị trí điểm tiếp xúc. |
| P1.1 | Bộ giải lặp điểm bất động | So với nghiệm giải tích (bậc 2) | Lặp hội tụ nhưng không chứng minh được. Nay giải tích, và lặp chỉ còn dùng làm oracle. |
| P1.2 | Snap ±3 quá hẹp | k=3 và k=30 cho cùng tilt 21.04°, vi phạm 0 | **Một phần.** Bước căn lại tâm ở vòng ngoài đã bù phần lớn. Vẫn thêm 3→5→7 và test so với tìm kiếm vét cạn (G19). |

---

## 2. Thay đổi thiết kế và công thức

### 2.1 Mặt phẳng và sai lệch thẩm mỹ (P0.1)
- **Mặt sản xuất:** z = zc + gx(x−cx) + gy(y−cy). Mặt dưới = mặt trên − t·n.
- **`art_z`:** độ cao nghệ thuật của từng đỉnh, lưu trong `design.json`.
- **Báo cáo:** sai lệch đỉnh lớn nhất, rms theo từng mảnh, và thống kê cho cả thiết kế.

### 2.2 Lỗ (P0.2, P1.7)

**Elip (giữ nguyên công thức):**
- A = (ρ+s)/cosθ, B = √(ρ(ρ+s)), với s = t·sinθ/2.
- Tâm mặt trên = trục + (t/2)·n_xy.

**Lỗ tối thiểu chính xác, dùng cho A và B:**
- T_xy = hull(D, D + t·n_xy), nâng lên mặt trên rồi chuyển sang UV (`pins.hole_from_passage`).
- Lỗ A: D là đường tròn. Lỗ B: D là khe stadium theo hướng A→B.
- Lối đi thẳng đứng đúng bằng D, nên gân ép thấy khe hở đều quanh chu vi.

**Kerf:** offset theo pháp tuyến bằng `buffer`, không scale. `kerf_mode = software | machine`; chế độ machine thì kerf trong phần mềm = 0 (không bù hai lần).

**Va chạm:** khi kiểm tra solid, lỗ dùng đa giác **nội** tiếp và chốt dùng đa giác **ngoại** tiếp (bảo thủ).

### 2.3 Engine dung sai (P0.3)
- Thêm `ToleranceProfile`. Cộng gộp dung sai theo RSS mặc định; có tuỳ chọn `stack="worst"`.
- Fit ở nominal / MMC / LMC, tính cho:
  - bearing_LMC = Rc_lmc − ρ_lmc − slot_dh − extra − plate_play
  - engagement_min
  - hidden_min
  - độ dôi gân ở MMC/LMC
- Mỗi mảnh có thêm:
  - play, rot_play
  - drift (worst và rss)
  - sai số tilt và độ cao do dung sai
  - Monte Carlo lắp ráp
- Giới hạn va chạm giữa hai mảnh tính cả độ rơ:
  `max(gap_min, gap_touch + play_P + play_Q + hypot(drift_P, drift_Q))`

### 2.4 Phương án giữ (P0.4)
- **A – ribs (mặc định).**
  - 3 gân rộng 0.5 mm, dôi danh nghĩa 0.16 mm.
  - `rib_crush_max = 0.35` là yêu cầu và phải kiểm bằng kit A6.
  - "0.08" trong v0.1 là độ dôi bán kính danh nghĩa; ở LMC nó về 0, nên không giữ được.
- **B – nắp chụp (cap).**
- **C – snap (ngạnh).**
- **D – keo / VHB.** Phần mềm chỉ mô hình hình học cho D.
- Không phương án nào có số đo lực giữ.

### 2.5 Ăn khớp đầu chốt và ẩn đầu chốt (P0.5)
- **Ăn khớp:** e = h − dz − (Rc + rh)·tanθ ≥ `engage_min` (0.3).
- **Ẩn đầu chốt:** hidden = dz + (Rc − rh)·tanθ + t/cosθ − h ≥ `hide_margin`.
- **Chọn đầu:** tự động trong `head_lengths`, mã hoá bằng chữ: A = 2.4, B = 3.2. Mã thành phẩm có dạng `H13A`.
- **Tilt tối đa suy ra từ hai điều kiện trên:**
  - t = 3: 25° (giới hạn config là ràng buộc chặt).
  - t = 2 với đầu [1.2, 1.5, 1.8]: khoảng 13.6–13.8°.
- Engine tự kẹp độ nghiêng theo giới hạn này, không hardcode theo dataset.

### 2.6 Fillet vai và Hertz (P0.6)
- **Mô hình mặt phẳng offset:** z_seat = bottom_z((R − r_f)·dh) + r_f − r_f/cosθ.
- **Tiếp xúc:**
  - Bán kính tiếp xúc = R − r_f + r_f·sinθ.
  - dz = −r_f(1 − cosθ).
  - Kiểm chứng bằng lấy mẫu mặt xuyến (G8).
- **Hertz:** tiếp xúc xuyến–phẳng.
  - Khi ép 20 N, áp suất đỉnh khoảng 90 MPa, vượt ngưỡng craze 15 MPa (giả định).
  - Engine báo **warning `seat-contact-stress`**. Vấn đề này **chưa giải quyết** (xem §6).

### 2.7 Quá ràng buộc (P0.7)
- Gán vai trò theo cạnh dài nhất:
  - **A:** lỗ tròn chính xác, định vị.
  - **B:** khe dọc A→B, nửa chiều dài = comb(eA, eB, hp, hp).
  - **C:** lỗ lỏng, extra = comb(eC, hp, eA, hp, rot).
- Monte Carlo lắp được ≥ 0.998 trên cả 5 dataset (với dung sai giả định).

### 2.8 Ứng suất (P0.8)
- **Tiết diện kiểm tra:**
  - gốc đầu chốt
  - gốc thân chốt
  - chân cắm xẻ rãnh, Kt = 2, tích phân lưới
- **Giả thiết tải:** một chốt chịu toàn bộ trọng lượng. Lực kéo ra = W·z_com/span.
- **Allowable** = 45 × 0.5 × 0.3 / 2 = 3.375 MPa. Toàn bộ là giả định: PETG, hệ số liên lớp, creep, SF.
- **Benchmark G21:** ra đúng 0.1221 / 0.3662 MPa.
- **Nhãn kết quả:** `analytical`, không phải `measured`.

### 2.9 Containment và tessellation (P0.9)
- Thể tích giao bằng boolean của manifold (VOL_EPS 1e-4), cộng khoảng cách FCL.
- Mỗi cặp được phân loại: xuyên / chạm / tách.
- **G14:** khối lập phương 10³ chứa khối 2³ cho giao 8 mm³.
- **G18:** kiểm chứng tessellation bảo thủ bằng slice cộng `contains_xy`.

### 2.10 Đường lắp (P0.10)
- **Thể tích quét:** S ∪ (S+H) ∪ hull(f, f+H), lấy trên các mặt hướng xuống.
- **Đồ thị cản trở:** dựng từ thể tích giao, sắp xếp topo để ra thứ tự lắp.
- **Phân loại lỗi:**
  - Chu trình → `assembly-cycle`.
  - Chốt cố định cản đường → `assembly-path-pin`. Lỗi này không thể sửa bằng đổi thứ tự (G17).
- **Kiểm tra lối dụng cụ:** ống Ø8 mm.

### 2.11 Tách kiểm tra tiếp xúc vai (P0.11)
- Ba kiểm tra riêng:
  - thể tích xuyên
  - khoảng cách tựa
  - vị trí điểm tiếp xúc
- Với mảnh gần phẳng (< 1°), chấp nhận vành vai r ∈ [rh + rif, R·k + 0.03].
- Có test âm cho từng kiểm tra.

### 2.12 P1
- **P1.1:** bộ giải giải tích (1−|v|²)q² − 2(u·v)q − |u|² = 0, dùng h' = h − r_f, R' = R − r_f, t' = t + r_f.
  - Loại điểm tựa gần thẳng hàng: chiều cao tam giác < 2 mm hoặc cond > 1e6 (`DegenerateSupport`).
  - Kiểm chứng ngẫu nhiên so với lặp điểm bất động.
- **P1.2:** snap 3→5→7, so với tìm kiếm vét cạn (G19).
- **P1.5:** merge ưu tiên theo thứ tự:
  1. phương án 2 chốt phẳng nếu được phép
  2. khoảng cách màu
  3. dư của mặt hợp
  4. chiều dài cạnh chung

  Mỗi merge ghi lại màu và hình đã đổi (G25).
- **P1.6:** khe giữa các mảnh tính theo độ rơ, kèm vòng sửa với lượng đúng.
- **P1.7:** như §2.2.

---

## 3. Trước / sau trên 5 dataset (config mặc định)

| Chỉ số | portrait | cat | geometric | slivers | calibration |
|---|---|---|---|---|---|
| Kết luận phần mềm (trước → sau) | PASS → PASS | PASS → PASS | PASS → PASS | PASS → PASS | PASS → PASS |
| Số mảnh | 23 → 23 | 23 → 21 | 24 → 23 | 24 → 24 | 3 → 3 |
| Số chốt | 69 → 69 | 69 → 63 | 72 → 69 | 72 → 72 | 9 → 9 |
| SKU chốt (base = thành phẩm) | 12 → 11 | 10 → 11 | 10 → 10 | 12 → 12 | 6 → 7 |
| Số merge / merge đổi màu | 2/0 → 2/0 | 9/4 → 11/4 | 1/1 → 2/2 | 5/3 → 5/3 | 0/0 → 0/0 |
| Tilt max (°) | 12.03 → 13.08 | 15.34 → 15.79 | 13.69 → 14.56 | 13.06 → 14.74 | 24.29 → 23.98 |
| Sai lệch thẩm mỹ, đỉnh max (mm) | – → 2.94 | – → 2.00 | – → 2.29 | – → 3.16 | – → 0.70 |
| Seat-fit rms trung bình (mm) | 0.430 → 0.394 | 0.415 → 0.440 | 0.477 → 0.458 | 0.451 → 0.458 | 0.265 → 0.250 |
| Khe hở nhỏ nhất giữa mảnh (mm) | – → 0.61 | – → 0.75 | – → 0.71 | – → 0.69 | – → 4.95 |
| Khe lớn nhất (mm) | 1.34 → 1.74 | 1.38 → 2.24 | 1.44 → 2.01 | 1.50 → 2.25 | 8.78 → 8.78 |
| Diện tích hở | 3.3% → 4.5% | 4.2% → 6.0% | 4.0% → 5.4% | 4.2% → 6.2% | 35% → 35% |
| Web lỗ nhỏ nhất (mm) | 2.72 → 3.28 | 2.62 → 3.01 | 2.74 → 3.28 | 2.53 → 2.81 | 3.50 → 4.17 |
| Đường lắp khả thi / cạnh cản | – → có / 0 | – → có / 0 | – → có / 0 | – → có / 0 | – → có / 0 |
| MC lắp được (dự đoán) | – → 0.998 | – → 0.998 | – → 0.998 | – → 0.998 | – → 1.0 |
| Sai số tilt dự đoán (°) | – → 1.19 | – → 1.72 | – → 1.41 | – → 1.62 | – → 0.63 |
| Sai số độ cao dự đoán (mm) | – → 0.66 | – → 0.96 | – → 0.89 | – → 1.06 | – → 0.69 |
| Drift rss / worst (mm) | – → 0.52/0.89 | – → 0.67/1.12 | – → 0.56/0.94 | – → 0.76/1.24 | – → 0.49/0.83 |
| σ đỉnh, 1 chốt chịu hết (MPa, giải tích) | – → 0.66 | – → 0.85 | – → 1.04 | – → 0.67 | – → 1.06 |
| Lực kéo ra cần (N) | – → 0.032 | – → 0.043 | – → 0.084 | – → 0.052 | – → 0.042 |
| Warnings | 0 → 5 | 5 → 6 | 8 → 14 | 5 → 8 | 0 → 2 |
| Thời gian chạy (s) | 5.1 → 20.6 | 5.7 → 17.6 | 5.2 → 17.3 | 5.3 → 17.8 | 0.5 → 1.4 |

Ghi chú về bảng:
- **"PASS" trước.** v0.1 PASS chỉ vì không có các kiểm tra mới. Cho config v0.1 (`configs/stepped_v01.json`) chạy qua engine mới trên portrait thì ra **FAIL với 98 lỗi**:
  - 69 lỗi `tolerance-bearing_LMC_ok`: ở LMC mọi chốt mất bearing.
  - 28 lỗi `piece-piece`: xuyên khi tính cả độ rơ.
  - 1 lỗi `gap-too-large`.
  - 22 warning `seat-contact-stress`.
- **Warnings sau:** chỉ gồm `flat-stability` và `seat-contact-stress`.
- **Ứng suất:** σ đỉnh nằm dưới allowable 3.375 MPa (giả định). Đây là kết quả **giải tích**, không phải đo.

### 3.1 Độ nhạy: base_hole_pos 0.05 → 0.10 mm
- portrait, geometric, calibration: PASS.
- **cat_triangles và slivers: FAIL (`gap-too-large`).** Khe lớn nhất lên 2.54 / 3.58 mm.
- Nghĩa là thiết kế **nhạy với độ chính xác lỗ tấm nền**. Giá trị 0.05 là giả định, cần đo bằng kit A3.
- Engine không nới `gap_max` để che lỗi.

### 3.2 So với mục tiêu vật lý (tilt 1°, độ cao 0.3 mm, drift 0.2 mm)
- **Không đạt, theo dự đoán, trên cả 5 dataset** với dung sai giả định. Báo cáo `tolerance` ghi rõ việc này.
- Muốn đạt cần dung sai thật nhỏ hơn: chốt ±0.05, vị trí lỗ ±0.02. Hoặc chấp nhận mục tiêu lỏng hơn.
- Đây là kết quả đúng của phân tích, không phải lỗi phần mềm.

---

## 4. Đánh đổi
- **Khe giữa mảnh rộng hơn, diện tích hở tăng khoảng 1.2–2 điểm %.** Đây là giá của va chạm tính theo độ rơ.
- **Thời gian chạy tăng khoảng 3–4 lần**, do boolean thể tích, thể tích quét và Monte Carlo.
- **Mất poka-yoke kiểu bậc chốt.** Chốt nay là single-tier; chỉ phân biệt bằng mã `H{seat}{head}` trên BOM, sơ đồ lắp và mã khắc trên tấm nền. Mã **chưa** được in nổi trên thân chốt (nên bổ sung). Một chốt cắm nhầm cao độ vẫn lắp vừa lỗ.
- **RSS lạc quan hơn worst-case.** Với `stack="worst"`, một số dataset sẽ fail.

## 5. Bộ test
- 107 test cũ giữ nguyên, không sửa và không bỏ. Đã kiểm tra lại toàn bộ suite ngay trước commit.
- Thêm 28 nhóm hồi quy với oracle độc lập: G1–G26, G2b, nhóm seat-contact âm, P1.1, tilt-limit, kerf-twice. Tổng cộng 181 test.
- Số test pass **không phải bằng chứng độ bền vật lý**.

## 6. Vấn đề còn mở
1. **P1.3, đặt chốt chính xác theo UV:** chưa làm. Hiện vẫn đặt theo lưới ứng viên cộng biên an toàn.
2. **P1.4, mảnh nhỏ:** chế độ 1 chốt và chế độ tựa chung chưa có. Mảnh nhỏ hiện chỉ được merge.
3. **P1.6, khe hở:** mới làm một phần. Khe lớn nhất 1.7–2.3 mm có thể thấy được bằng mắt.
4. **P2:** mới có số SKU (base / thành phẩm), chưa tối ưu.
5. **P3, layered mode:** chưa bắt đầu, vì P0/P1 chưa được xác nhận vật lý.
6. **Dung sai:** sai số tilt/độ cao/drift dự đoán vượt mục tiêu (§3.2).
7. **Ứng suất tiếp xúc vai khi ép** khoảng 90 MPa (Hertz, giả định), lớn hơn ngưỡng craze. Cần đo kit A6 và xem xét đệm hoặc vai rộng hơn.
8. **`flat-stability`:** warning trên tấm gần phẳng, cần thử treo tường (kit B3).
9. **Phương án giữ B/C/D:** có hình học, không có số liệu lực.

## 7. Giả định chưa kiểm chứng
- **Toàn bộ `ToleranceProfile`:**
  - pin_d 0.15, hole_d 0.10, hole_taper 0.06
  - hole_pos 0.05, base_hole_pos 0.05
  - plug_play 0.03, shoulder_z 0.10, perpendicularity 0.3°
  - acrylic_t 0.20, base_flatness 0.20
  - rib_crush_max 0.35, kerf 0.03
- **Vật liệu PETG:** E 2000, ν 0.4, yield 45 MPa, hệ số liên lớp 0.5, creep 0.3, SF 2.
- **Vật liệu acrylic:** E 3000, ν 0.37, craze 15 MPa.
- **Lắp ráp:** lực ép 20 N; Kt chân xẻ = 2.
- **Bỏ qua:** ma sát, nhiệt độ, độ ẩm, lão hoá UV.

Thay các giả định bằng số đo:
```
python -m acrylic_relief calibrate kit/measurements --out configs/calibrated.json
```

## 8. Sản phẩm bàn giao
- **`kit/`:**
  - A_coupons (SVG/DXF)
  - A_pins (STL/3MF, các biến thể giữ)
  - B_plates (tấm đơn do engine dựng)
  - measurements (CSV trống)
  - `GUIDE.md`
- **`examples/`:**
  - Bộ đầy đủ cho `portrait_voronoi` và `calibration`: SVG/DXF, STL/3MF, GLB, JSON, BOM, sơ đồ lắp. OBJ tạo lại được bằng `export`.
  - Các dataset còn lại: chỉ báo cáo.
  - `pin_library`.
- **`reports/`:** baseline, after, độ nhạy, audit.
