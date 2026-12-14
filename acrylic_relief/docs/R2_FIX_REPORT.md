# R2 — Báo cáo sửa lỗi theo "INDEPENDENT REVIEW ROUND 2"

> **Trạng thái tổng: KHÔNG PHÁT HÀNH.** Mọi dataset đều có ít nhất một cổng **FAIL** (độ chính xác kích thước với dung sai giả định, cơ học tiếp xúc). Chưa có dữ liệu đo vật lý nào. Không có khẳng định "production-ready".
>
> Nguyên tắc vòng này: không tăng dung sai, không nới mục tiêu chính xác, không sửa hoặc bỏ test cũ để đạt PASS. Bốn test cũ `test_no_errors[...]` hiện **FAIL** vì phép kiểm worst-case mới phát hiện gap quá rộng. Đó là phát hiện đúng, và các test này được giữ nguyên.

## 0. Quy trình
1. **Baseline:** chạy lại 181 test trước khi sửa: 181 passed. Tạo tag rollback `p0-round1-checkpoint` tại 08a0733.
2. **Kiểm chứng:** kiểm tra từng phát hiện bằng toán học. Mỗi kết luận có một test oracle độc lập trong `tests/test_r2.py` (brute force, tích phân số, tính tay). Không test nào chỉ gõ lại cùng công thức của engine.
3. **Sửa:** chỉ sửa những phát hiện đã được xác nhận. Kiến trúc giữ nguyên; module mới duy nhất là `acrylic_relief/worstcase.py`.
4. **Chạy lại 5 dataset:** `reports/r2/summary.json` dùng profile mặc định (giả định); `reports/r2/sensitivity_precision.json` dùng profile chính xác cao, chỉ để biết **ngân sách dung sai cần đạt**, không phải cấu hình mặc định.

## 1. Kết luận từng phát hiện

Chú giải: ✅ xác nhận và đã sửa · ❌ reviewer sai (có chứng minh) · ⚠ xác nhận một phần · 🔬 cần dữ liệu vật lý (UNVALIDATED).

### A. Toán học và dung sai

| # | Kết luận | Chứng minh / thay đổi | Test |
|---|---|---|---|
| 1 | ✅ | Lỗ đúng là `T = D ⊕ [0, t·n_xy]`. Phép bao lồi (hull) chỉ đúng khi D lồi. Thêm `pins.minkowski_segment` cho trường hợp D không lồi; `hole_from_passage` dựng trong XY → nâng lên mặt trên → đổi sang UV | `test_r2_a1_*` (oracle: x ∈ T ⇔ ∃f∈[0,1]: x − f·v ∈ D) |
| 2 | ❌ | Solver **đã** chỉ dùng tham số hiệu dụng (h−rf, R−rf, t+rf). Oracle brute force theo góc vòng khôi phục đúng mặt phẳng (sai số < 1e-6). Trộn raw với effective cho lệch đúng rf(1+q) = **0,2933 mm** ở rf 0,2 và 25°: con số của reviewer đúng, nhưng code không mắc lỗi này | `test_r2_a2_*` |
| 3 | ✅ | Rc = 3,8845 < mép lỗ 3,95 nghĩa là điểm tựa nằm trên khoảng trống. Thay kiểm bearing danh nghĩa bằng `worstcase.bearing_on_contour` trên **đường bao lỗ thật** (LMC, có cả lỗ khác và mép tấm). Ở dung sai worst case, lỗ C âm, nên trụ vai tăng từ Ø8 lên Ø9 | `test_r2_a3_*` |
| 4 | ✅ | `placement.slope_roots` trả đủ các trường hợp: hai nghiệm, nghiệm kép, một nghiệm, tuyến tính, không nghiệm, vô số nghiệm. Mỗi nghiệm được thử lại bằng phương trình **chưa bình phương** q = \|u+vq\|; vô số nghiệm thì báo lỗi; `return_all` | `test_r2_a4_*` |
| 5 | ✅ | Ăn khớp dùng được = e − chamfer. Ví dụ của reviewer: 0,568 − 0,3 = 0,268 < 0,3 là FAIL. `choose_head` dùng giá trị dùng được | `test_r2_a5_*` |
| 6 | ✅ | `worstcase.worst_head`: liệt kê 2⁷ góc dung sai (h, R, rh, rf, chamfer, θ ± sai số nghiêng, t). Đối chiếu với 20 000 mẫu ngẫu nhiên. Giới hạn nghiêng suy ra lại: mica 3 mm → 25° (với đầu chốt 2,4/3,2/4,0); mica 2 mm → 8,2° | `test_r2_a6_*` |
| 7 | ⚠ | Tiền đề của reviewer sai một phần: gân **nhô** clearance + interference = 0,38 mm; 0,16 là độ dôi **vượt quá** clearance. Worst case: độ dôi 0,005…0,315 mm. Phần đúng: `rib_crush_max` **chưa được chứng minh** → 🔬 (kit A6/A7) | `test_r2_a7_*` |
| 8 | ✅ | Các cổng dùng **worst case** (`stack = "worst"`). RSS và Monte Carlo chỉ là dự đoán thống kê, có ghi phân bố, tương quan, seed và CI | `test_r2_e_*` |
| 9 | ✅ | Audit tư thế vật rắn: bài toán (a, b, ω) trên đa diện giao nửa không gian (48 pháp tuyến mỗi chốt, `HalfspaceIntersection`); \|d\| lớn nhất đạt tại đỉnh. Cánh tay đòn thật tới C: need_C = rA + (rA + rB)·L_AC/L_AB + e_C + hp. A là đầu cạnh dài **gần C** | `test_r2_a9_*` (so với lưới brute force) |
| 10 | ❌ / ✅ | Công thức bearing_LMC cũ **không** đếm trùng (−extra − a_play đúng bằng khe C). Dù vậy nó vẫn được thay bằng kiểm trên đường bao lỗ (#3) | `test_r2_a3_*` |
| 11 | ✅ | Gap danh nghĩa ≥ residual + closure_P + closure_Q, **cộng** chứ không dùng hypot | `test_r2_a11_*`, `test_r2_a12_checker_*` |
| 12 | ✅ | Gồm xoay và dịch Z của toàn khối: d = d_ip + dh·e_z + dN·N. Theo hướng n, closure = M\|n∥\| + H\|n_z\| + D\|n·N\| (tấm lồi, đối số support function). Với tấm không lồi, closure là chặn của \|d\|: √(M² + H² + 2MH·sinθ) + D. Đây là chuẩn Euclid của **một** vectơ có hai thành phần cùng đạt cực đại, không phải RSS. Bản trước bỏ sót thành phần dh·sinθ trong mặt phẳng tấm; đã sửa | `test_r2_a12_*` (vectơ ngẫu nhiên, góc dấu) |
| 13 | ✅ | Nghiêng trục chốt: 32 mm × tan 0,3° = 0,1676 mm, đã đưa vào `pin_pos_error` | `test_r2_a13_*` |
| 14 | ✅ | Mỗi đặc trưng có dung sai riêng: head_d, seat_d, plug_dia, head_len, rib_h, fillet_r, chamfer, plug_slit_w (`ToleranceProfile.tol`) | — |

### B. Cơ học

| # | Kết luận | Thay đổi | Test |
|---|---|---|---|
| 15 | ✅ | Giữ benchmark 0,366 / 0,122 MPa. Thêm tiết diện thật (chân xẻ rãnh), Kt và độ võng cột bậc | `test_r2_b15_*` (I so với tích phân quad) |
| 16 | ✅ | Giải đủ cân bằng lực và mômen (3 phương trình) cho từng cách chia lực cắt. W 0,0559, z 30, nhịp 5 → 0,3354 N | `test_r2_b16_*` |
| 17 | ✅ | Allowable chỉ là ngưỡng **sàng lọc**; nhãn `allowable_status` ghi rõ | — |
| 18 | ✅ | Độ võng do tải được cộng vào envelope va chạm và dung sai | — |
| 19 | ✅ + 🔬 | Hertz elip (Johnson §4.2): E* = 1413, R1 = 0,2, R2 = Rc/sinθ = 9,19. Báo a, b, p0, tải, độ lún. Không so p0 (nén) với ứng suất rạn (kéo); ứng suất kéo ở mép chỉ là ước lượng. **Cổng contact_mechanics = FAIL (phân tích sàng lọc), là blocker chưa giải** | `test_r2_b19_*` (oracle Boussinesq tích phân số, giới hạn cầu) |
| 20 | 🔬 | Mẫu đối chứng: vai cứng (long đền inox), đệm TPU (`A_controls/`), nắp | kit |
| 21 | ✅ | Kiểm bền tấm nền: dầm giữa lỗ (gồm lỗ chốt khoá), keyhole kéo/ép mặt, độ võng | — |

### C. Lắp ráp và va chạm

| # | Kết luận | Thay đổi | Test |
|---|---|---|---|
| 22 | ✅ (đã đúng, thêm chứng minh) | Swept volume `S ∪ (S+Hz) ∪ ⋃ hull(f, f+Hz)` trên các mặt hướng xuống đúng cho **mọi** khối kín, kể cả lõm và có lỗ. Chứng minh nằm trong docstring | `test_r2_c22_*` (oracle khoảng-z theo tia đứng) |
| 23 | ✅ | Chế độ chuyển động **đã chứng minh**: tịnh tiến thẳng đứng, hướng cố định. Nghiêng hoặc móc mép **không** được bao phủ | — |
| 24 | ✅ | Tách lõi cứng / gân / mặt tựa: kiểm riêng phần gân chồng lấn (`rib_manifold`) | — |
| 25 | ✅ | Dụng cụ ép thật: trụ Ø10, dài 40, trục theo pháp tuyến tấm. Kiểm vết tiếp xúc trên mica, va chạm với tấm đã lắp, áp suất | `test_r2_c25_*` |
| 26 | ✅ | Đánh giá theo **độ sâu xuyên** (PCA extent), không chỉ VOL_EPS | `test_r2_e_penetration_*` |

### D. P1

| # | Kết luận | Thay đổi / ghi chú |
|---|---|---|
| 27 | ✅ | Giới hạn chiều cao đỡ từ ngân sách chính xác: 2·dz/tan(1°). dz = 0,1 → **11,46 mm**. Được báo cùng chiều cao đỡ thực tế (`support_height_required_mm`) |
| 28 | ✅ | Số điều kiện được chuẩn hoá (dời về trọng tâm, đơn vị 1); không phụ thuộc toạ độ tuyệt đối |
| 29 | ✅ | Lỗ UV chính xác (P1.3): như #1 |
| 30 | — | P1.4 vẫn chỉ ở mức nghiên cứu, không triển khai |
| 31 | ✅ | Kiểm seam (P1.6) dùng hướng điểm gần nhất cùng limit worst case |
| 32 | ✅ | Poka-yoke: 2 chốt khoá trên mặt bích, góc giữa chúng mã hoá round(seat_z) mod 5. Oracle `peg_fits` cho ma trận 5×5 = đơn vị, nghĩa là chỉ lắp đúng mới vào. Lắp sai 1 mm trên nhịp 15 mm cho ra 3,81° | `test_r2_d32_*` |

### E. Báo cáo
- Các cổng tách riêng: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility, dimensional_accuracy, mechanical_screening, contact_mechanics, retention, physical_validation, production_release.
- `overall` chỉ có thể là **FAIL** hoặc **NOT RELEASED**.
- Bảng "verification status" giờ ghi FAIL theo **đúng loại lỗi** của từng tiêu chí (ví dụ gap-too-large không còn làm FAIL dòng "file cắt").
- Lỗi của bản trước, đã sửa: báo "PASS" dù sai số nghiêng 1,19° > 1°, cao độ 0,66 > 0,3 và trôi 0,89 > 0,2 mm.
- Monte Carlo ghi đủ: số mẫu, seed, phân bố, tương quan, số lỗi, Wilson 95 % CI, phạm vi (per-piece) và tích của cận dưới CI cho cả bức tranh.

## 2. Trước / sau (5 dataset)

| Dataset | Profile | Errors | Software | Overall | Widest gap (mm) | Max tilt (°) | Tilt error worst (°) | Height error worst (mm) | Drift worst (mm) | Main errors |
|---|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | before (R1, reported PASS) | 0 | PASS | PASS (wrong: no gates) | 1.74 | 13.1 | 1.19 | 0.661 | 0.891 | — |
| portrait_voronoi | after R2, default (assumed) | 1 | FAIL | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics | 3.53 | 16.7 | 2.44 | 1.19 | 0.784 | gap-too-large |
| portrait_voronoi | after R2, high precision* | 2 | FAIL | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics | 1.78 | 13.1 | 1.02 | 0.549 | 0.295 | base-edge |
| cat_triangles | before (R1, reported PASS) | 0 | PASS | PASS (wrong: no gates) | 2.24 | 15.8 | 1.72 | 0.957 | 1.12 | — |
| cat_triangles | after R2, default (assumed) | 2 | FAIL | FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics | 3.71 | 14.2 | 2.33 | 1.33 | 1.05 | gap-too-large, tolerance-bearing_contour_ok |
| cat_triangles | after R2, high precision* | 0 | PASS | FAIL: dimensional_accuracy, contact_mechanics | 1.85 | 16.1 | 1.19 | 0.722 | 0.313 | — |
| geometric_quads | before (R1, reported PASS) | 0 | PASS | PASS (wrong: no gates) | 2 | 14.6 | 1.41 | 0.888 | 0.941 | — |
| geometric_quads | after R2, default (assumed) | 1 | FAIL | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics | 3.91 | 13.9 | 2.81 | 1.38 | 0.777 | gap-too-large |
| geometric_quads | after R2, high precision* | 0 | PASS | FAIL: dimensional_accuracy, contact_mechanics | 2.18 | 14.6 | 1.53 | 0.942 | 0.31 | — |
| slivers | before (R1, reported PASS) | 0 | PASS | PASS (wrong: no gates) | 2.25 | 14.7 | 1.62 | 1.06 | 1.24 | — |
| slivers | after R2, default (assumed) | 1 | FAIL | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics | 4.49 | 14.5 | 2.54 | 1.45 | 0.749 | gap-too-large |
| slivers | after R2, high precision* | 2 | FAIL | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics | 2.63 | 14.7 | 1.23 | 0.878 | 0.476 | base-edge, gap-too-large |
| calibration | before (R1, reported PASS) | 0 | PASS | PASS (wrong: no gates) | 8.78 | 24 | 0.632 | 0.687 | 0.834 | — |
| calibration | after R2, default (assumed) | 0 | PASS | FAIL: dimensional_accuracy, contact_mechanics | 8.78 | 17.8 | 1.16 | 1.22 | 0.679 | — |
| calibration | after R2, high precision* | 0 | PASS | FAIL: dimensional_accuracy, contact_mechanics | 8.78 | 24 | 0.698 | 0.738 | 0.258 | — |

\* High-precision profile (SENSITIVITY ONLY, not the default): base_hole_pos 0.02, hole_pos 0.02, plug_play 0.01, perpendicularity 0.15°, shoulder_z 0.05, base_flatness 0.1, acrylic_t 0.1. It shows the tolerance budget needed; even so, dimensional accuracy still FAILS against the 1° / 0.3 / 0.2 mm targets.

Physical targets (unchanged): tilt ≤ 1°, height ≤ 0.3 mm, drift ≤ 0.2 mm. Visible gap limit: 2.5 mm (unchanged).

Ghi chú:
- "Trước" là kết quả vòng 1: báo PASS dù mọi sai số worst case đều vượt mục tiêu. Đây chính là lỗi E mà reviewer chỉ ra.
- Ở profile mặc định, gap rộng hơn vì giờ cộng đủ envelope worst case: xoay, Z, nghiêng trục, độ võng do tải.
- calibration: ở profile mặc định, tấm 03 bị kẹp về 17,75°, do chọn đầu chốt theo worst case với sai số nghiêng dự đoán. Ở profile chính xác cao, tấm này đạt lại 24°.
- `base-edge` (profile chính xác cao: portrait 19.1 và 23.1, slivers): đây là lỗi hình học thật, không phải bug. Ví dụ chốt 19.1 nằm ở góc (6,5; 6,5), lớp khoá có hai chốt cách nhau 180°. Ở góc xoay tốt nhất vẫn chỉ còn 6,5 − 3,6·cos45° − 0,75 = 3,204 mm < 4,0. Giữ FAIL.
- Số liệu đầy đủ: `reports/r2/summary.json`, `reports/r2/sensitivity_precision.json`; số "trước" ở `reports/after/summary.json`.


## 3. Vấn đề còn mở / blocker

1. **Gap nhìn thấy quá rộng (worst case):** 3,5–4,5 mm so với giới hạn 2,5 mm ở 4 dataset. Nguyên nhân: envelope dịch chuyển worst case của mỗi tấm vào khoảng M ≈ 0,6–0,8 mm và Z ≈ 0,8–1,0 mm với dung sai giả định, rồi cộng hai tấm ở mỗi đường nối. Gap lớn nhất nằm ở **điểm giao ba tấm**. Không nới mục tiêu. Hướng xử lý cần dữ liệu thật: đo dung sai (kit A) rồi `calibrate`. Profile chính xác cao (xem bảng) cho thấy ngân sách dung sai cần đạt.
2. **Độ chính xác kích thước** (nghiêng ≤ 1°, cao độ ≤ 0,3, trôi ≤ 0,2): FAIL ở mọi dataset với dung sai giả định, kể cả ở 0°.
3. **cat_triangles, chốt C 03.1:** bearing trên đường bao = 0,2494 < 0,25 mm (worst case). Báo FAIL; không chỉnh ngưỡng.
4. **Cơ học tiếp xúc:** p0 ở vai lớn (khoảng 80 MPa ở 1 N, điểm tiếp xúc elip rất hẹp). Mô hình là đàn hồi tuyến tính; vật liệu thật có chảy dẻo hoặc từ biến. Đây là **blocker chưa giải**, cần mẫu đối chứng B6.
5. **Giữ chốt (retention), crush của gân, từ biến, lão hoá:** UNVALIDATED.
6. **Định tâm bằng gân** (`assume_rib_centering`) là giả định: đúng khi độ dôi worst case ≥ 0 (0,005 mm, biên rất mỏng), nhưng chưa đo.
7. **Chốt khoá gần mép tấm nền:** bước đặt chốt chưa tính tới lỗ chốt khoá. Chốt ở góc, với lớp khoá 180°, vi phạm mép 4 mm (thấy ở profile chính xác cao). Cần thêm ràng buộc vào bước đặt chốt (P0, chưa làm).
8. **Phương án 1–2 chốt:** chưa có (giữ nguyên phạm vi).

## 4. Danh sách UNVALIDATED (cần dữ liệu vật lý)
rib_crush_max, lực giữ và kéo tuột (tấm và chốt cắm, tách riêng), từ biến khi treo 72 h / 7 ngày / 30 ngày, crazing, biến dạng dư ở vai, kerf và độ côn thật, dung sai in FDM giữa các chốt và giữa các lần in, độ phẳng tấm nền, poka-yoke vật lý, đường cong lực–dịch chuyển. Tất cả bảng đo trong `kit/measurements/` **để trống**.

## 5. Kit (mục F)
Xem `kit/GUIDE.md` §"Bổ sung vòng 2":
- Bảng mới: A4b, A7, A8, B4–B10, C2, C3.
- `A_keys/`: coupon chốt khoá và 5 chốt theo lớp.
- `A_controls/`: đệm TPU và hướng dẫn vai cứng.
- Mẫu EXPECTED-FAIL trong `kit_B_index_*.json`.
- `acceptance.json`: ngưỡng chốt trước khi đo.

## 6. Test
- `tests/test_r2.py`: 34 test oracle độc lập, tất cả đạt.
- Toàn bộ suite: **211 passed, 4 failed** (420 s). 4 test FAIL đều là `test_no_errors[portrait_voronoi, cat_triangles, geometric_quads, slivers]`: phát hiện đúng (gap worst case, kèm bearing ở cat). Các test này được giữ nguyên, không sửa và không bỏ.
- `examples/` và `kit/` đã sinh lại bằng code hiện tại. `examples/portrait_voronoi_t2` (mica 2 mm): nghiêng tối đa 7,47° (≤ giới hạn 8,2°), gap 2,94 mm, FAIL.
