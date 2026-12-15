# R4 — Báo cáo sửa lỗi theo "INDEPENDENT REVIEW ROUND 4"

> **Trạng thái tổng: KHÔNG PHÁT HÀNH.**
> - Mọi dataset đều có cổng FAIL.
> - Chưa có dữ liệu đo vật lý.
> - Không có khẳng định production-ready.
>
> Baseline là commit `9441806`: 242 passed / 4 failed. Bốn test fail là `test_no_errors[portrait_voronoi, cat_triangles, geometric_quads, slivers]`. Chúng được giữ nguyên.
>
> Nguyên tắc vòng này:
> - Không tăng dung sai, không nới mục tiêu.
> - Không xoá test để đạt PASS.
> - Không tự tạo số liệu đo.
> - Yêu cầu nghiêng 25° **được giữ nguyên**.
>
> Kết quả của vòng R4 làm sản phẩm **xấu đi về số liệu**: nhiều lỗi hơn, khe lớn hơn, khả năng nghiêng thấp hơn. Lý do là các lỗi toán ở R3 trước đây đã che mất vấn đề thật. Báo cáo này không cố làm đẹp con số.

## 0. Quy trình và cách phân loại test

1. **Audit trước khi sửa.**
   - Mỗi phát hiện được đối chiếu với source tại `9441806`, theo file, hàm và dòng.
   - Kết luận theo các nhãn CONFIRMED, PARTIAL, REJECTED hoặc UNVALIDATED.
   - Mỗi kết luận có phản ví dụ hoặc chứng minh, cùng một oracle độc lập.
2. **Test mới nằm ở `tests/test_r4.py`** (26 test). Chúng gắn ba marker, khai báo trong `pyproject.toml`:
   - `derived`: toán học suy ra, kiểm bằng oracle độc lập.
   - `validator`: bộ kiểm tra phải *từ chối* đúng trường hợp xấu.
   - `product`: năng lực sản phẩm.
   - Test product `test_product_tilt_capability_meets_requested_25deg` **cố ý FAIL**: 13,42° nhỏ hơn 25°. Yêu cầu không bị sửa.
3. **Chạy lại 5 dataset**, cả profile mặc định lẫn profile độ nhạy. Overrides giống R3: `base_hole_pos 0.02, hole_pos 0.02, plug_play 0.01, perpendicularity 0.15°, shoulder_z 0.05, base_flatness 0.1, acrylic_t 0.1`. Kết quả nằm trong `reports/r4/`.
4. **Ablation E0→E6** trên hình học, chốt, SKU, seed và dung sai cố định: `reports/r4/ablation.{py,json,log}`.

## 1. Kết luận từng phát hiện

### R4-01 Engagement / chamfer / hidden — **CONFIRMED** (lỗi của tôi ở R3)

**Vị trí lỗi tại `9441806`:**
- `worstcase.worst_head`, dòng ~467–493: `hidden_ok = hid_min >= 0.0`.
- `tolerance.fit_stack`: cũng kiểm hidden ≥ 0.
- Phần nominal của `sku_tilt_table` cũng vậy.

**Lỗi:** config có `hide_margin = 0.3`, nhưng worst case chỉ đòi hidden ≥ 0. Rebuttal "đếm hai lần" ở R3 là **sai**. Hai ngưỡng này độc lập với nhau:
- engagement đo phần đầu chốt nằm *trong* lỗ (sau khi trừ chamfer);
- hidden đo phần đầu chốt nằm *dưới* mặt trên của tấm.

**Phản ví dụ của reviewer được xác nhận:**
- Với e = hidden = 0,15, tổng bằng 0,3, nên phép kiểm "tổng ≥ 0,3" PASS.
- Nhưng từng ngưỡng riêng (≥ 0,3) đều FAIL.
- Điều kiện cần là: t·secθ − 2·rh·tanθ ≥ engage_min + hide_margin + chamfer = 0,6 + ch.

**Sửa:**
- `worst_head` dùng `cfg.pins.hide_margin` và trả về `_e_min` / `_hid_min`.
- `fit_stack` dùng hai ngưỡng.
- `sku_tilt_table` (worstcase.py:731) viết lại bằng cửa sổ chính xác. Docstring ghi điều kiện cần và phản ví dụ 0,15/0,15.

**Oracle:**
- `test_r4_01_both_thresholds_independent`.
- `test_r4_01_necessary_condition_sum_06_plus_chamfer`: lưới dày θ × đầu chốt, kiểm điều kiện cần.

**Trước / sau** (t = 3, đầu H2B dài 3,2):

| | R3 (sai) | R4 |
|---|---|---|
| Cửa sổ worst case | [11,8; 19,9]°, hidden_min = **0,0005** | [17,206; 19,950]°, hidden_min = 0,300 |

Bảng đầy đủ: `reports/r4/sku_tilt_table_*.csv`.

### R4-02 Ba đại lượng nghiêng — **CONFIRMED**

**Vị trí:**
- `placement.worst_tilt_max` / `effective_tilt_max` lấy giá trị nghiêng lớn nhất còn khả thi với ngưỡng hidden sai.
- Không có cổng nào báo việc thiếu so với 25°.

**Sửa:**
- `worstcase._e_h_min`, `head_window` (dòng 654) và `tilt_capability` (dòng 695).
- e không tăng và hidden không giảm theo θ (đạo hàm theo θ được chứng minh trong docstring). Vì vậy tập khả thi của mỗi đầu chốt là **một khoảng** [b, a]. Hai mút được tìm bằng **bisection** với sai số 1e-7°, không lấy mẫu thô.
- Kết quả trả về:
  - `requested_max_tilt_deg` = 25 (không đổi);
  - `max_individually_feasible_deg`;
  - `contiguous_from_zero_deg`: thành phần liên thông chứa 0 của hợp các cửa sổ;
  - `gaps_below_requested_deg`;
  - `meets_requested`.
- Cổng phát hành mới `tilt_capability` (`analysis.release_gates`) báo FAIL khi không đạt 25°.
- `placement.worst_tilt_max` giờ trả về min(contiguous, tilt_max).
- `solve_seats` **kẹp** độ dốc art về đúng khả năng đó (giữ nguyên phương vị). Sai số art vẫn đo theo mặt phẳng art gốc.

**Số chính xác.** Profile mặc định, t = 3, sai số nghiêng 0,7°, worst case:

| Đầu chốt | Cửa sổ nominal | Cửa sổ worst |
|---|---|---|
| 2,4 | 0 – 16,37 | **0 – 13,415927** |
| 3,2 | 10,18 – 22,95 | **17,20636 – 19,949997** |
| 4,0 | 22,51 – 28,93 | **không có** |

- Liên tục từ 0: **13,416°** (R3 báo 19,9°).
- Lớn nhất khả thi riêng lẻ: 19,95°.
- Khoảng trống: [13,416; 17,206] và [19,95; 25].
- Nominal liên tục: 28,93°, tức là đạt 25° nếu không có dung sai.

**Kiểm số của reviewer:**
- Đầu 4,0 ở 25°, nominal: e ≈ 0,835, hidden ≈ 0,496. Khớp, xem `test_r4_02_reviewer_nominal_4mm_head_25deg`.
- t = 2, đầu 1,5, θ = 0, nominal: e = 1,2, hidden = 0,5. Nghĩa là 2 mm **không bất khả thi nói chung**.

**Phạm vi của kết luận:**
- t = 2 với *bộ đầu chốt mặc định* thì worst case bất khả thi ở mọi góc.
- t = 2 với config t2 (đầu 1,2/1,5/1,8): liên tục 2,90°. Cửa sổ 1,5 nằm ở 3,19–5,59°; đầu 1,8 không có cửa sổ.
  - Hệ quả: `examples/portrait_voronoi_t2` build ra mọi tấm phẳng (nghiêng max 0,0°, 13 lỗi).
- Mọi kết luận về 2 mm chỉ đúng cho **catalogue và profile dung sai này**.

**Oracle:** `test_r4_02_exact_window_endpoints_independent_oracle` tối thiểu hoá liên tục (L-BFGS-B trên hộp dung sai) và khớp mút cửa sổ trong ±2e-4°. File kết quả: `reports/r4/tilt_capability.json`.

**Test cũ được sửa có oracle:**
- `test_p1::test_tilt_limit_derived_per_thickness` khẳng định "trên giới hạn thì không đầu nào vừa". Điều này sai: có cửa sổ mở lại phía trên khoảng trống. Test giờ kiểm *giữa khoảng trống chính xác*.
- `test_pins::test_seat_solution_exact[24-0]`: art 24° lớn hơn khả năng. Test giờ kỳ vọng tilt ≈ min(art, khả năng) và tilt ≤ khả năng. Violation vẫn phải bằng 0.

### R4-03 Giả định affine / độ dốc thực — **PARTIAL**

- **Đúng:**
  - `seat_dz_worst` tính số hạng XY→Z theo độ dốc *danh nghĩa*.
  - Khi độ dốc thật lớn hơn (sai số nghiêng), số hạng này bị đánh giá thấp. Đó chính là phản ví dụ nhịp 10→9,8 của reviewer.
- **Sửa:**
  - `seat_dz_worst(..., slope=...)` dùng max(slope, độ dốc danh nghĩa).
  - Hàm mới `tilt_error_fixed_point` (worstcase.py:97) lặp tối đa 8 lần với dz đánh giá tại tan(θ + Δθ) cho đến khi hội tụ.
  - Áp dụng cho `plate_tilt_error`, `piece_envelope` và `placement.choose_head_worst`.
  - Ví dụ cat piece 1: 3,169° → 3,329°. Trong ablation, sai số nghiêng tối đa của portrait là 4,83° → 5,25°.
- **Oracle phi tuyến** (`oracle.PlateOracle`), độc lập với engine:
  - Dựng lại tiếp xúc chính xác. Mặt đáy tấm được giải bằng Newton trên hàm support của vai chốt (bán kính R, fillet rf).
  - Phép quay chính xác N→N′, quay trong mặt phẳng w, tịnh tiến (a, b).
  - Lỗ là giao của hai đa giác trên/dưới, co theo LMC.
  - `test_r4_03_nonlinear_reconstruction_inside_engine_bound`: tỉ số oracle/engine lớn nhất **0,859** trên 15 hình học.
  - `reports/r4/oracle_run.py` trên cat_triangles: 8 tấm × 6 realisation (extreme + random), tổng 48 tư thế, chạy trên code cuối.
    - 0 tư thế vô nghiệm.
    - Tỉ số theo hướng lớn nhất **0,792**; tỉ số chuẩn lớn nhất 0,592 (oracle/engine).
    - Log: `reports/r4/oracle_run_cat_triangles.log`.
    - Đầu chốt được định tâm còn bán kính dư 2e-4 mm trong oracle (sai số polylabel).
- **Phần chưa đóng:**
  - Oracle vẫn dùng mô hình tiếp xúc cứng.
  - Biến dạng vai, rão và độ dẻo của gân là **UNVALIDATED**.

**Lỗi của chính oracle, tìm ra và sửa trong vòng này.** Khi gân ép định tâm *cứng* A (về một điểm) và B (về một đoạn thẳng):
- Tư thế được xác định duy nhất tại một giá trị w\*.
- Lưới w rời rạc luôn bỏ lỡ w\*, nên lần chạy đầu báo 10/10 realisation vô nghiệm.
- Sửa: `PlateOracle.exact_pose` tối thiểu hoá vi phạm s(w) = min{s : ∩(P_i ⊕ s·đĩa) ≠ ∅} bằng lưới kết hợp Brent, chấp nhận khi ≤ 2e-5 mm.
- Sau khi sửa: 0/48 vô nghiệm, vi phạm 0,0.
- Đây **không** phải bằng chứng gân định tâm cứng thật ngoài đời. Xem mục 4.

### R4-04 Flatness / common-mode / XY→Z — **PARTIAL**

- **Định nghĩa:** `ToleranceProfile.base_flatness_def = "plus_minus"` (mặc định) hoặc `"zone"`.
  - Với "zone", vùng P-V bằng 2f′ được chia đôi trước khi dùng.
  - Đây là giả định cần đo (kit A, ưu tiên 1). Hai cách đọc cho kết quả khác nhau gấp 2 lần, xem `test_r4_04_flatness_zone_vs_plus_minus`.
- **Common-mode giữ trong cao độ tuyệt đối.** Phản ví dụ "ba điểm cùng +0,2 → nghiêng 0, cao 0,2":
  - Được bao vì góc dấu (+,+,+) của 2³ góc nằm trong dz.
  - Test: `test_r4_04_common_mode_kept_in_absolute_height`.
  - Bước ablation E4 cho thấy bản R2 cộng thêm +f lần nữa, tức đếm hai lần (1,994 → 1,794 mm ở portrait).
- **XY→Z và điểm vật liệu:**
  - Đẳng thức chính xác: d(p) = (Δxy, g′·Δxy) + h·e_z, trong đó h là thay đổi trường cao độ tại XY cố định, còn Δxy là chuyển động ngang của điểm vật liệu.
  - Hai số hạng không trùng nhau, nên không đếm hai lần.
  - Cận dùng tổng trị tuyệt đối và không tính sự triệt tiêu, nên bảo thủ.
  - Test: `test_r4_04_pure_translation_material_point_identity` (tịnh tiến thuần cho d đúng bằng vector tịnh tiến).
- **Chưa có:** waviness và độ dốc cục bộ đo được. `base_local_slope` là None nghĩa là chưa biết, và engine dùng cận xấu nhất.

### R4-05 Cận xoay Ω độc lập — **CONFIRMED** (một phần)

- **Lỗi:**
  - Ở R3, w_max lấy từ chính đa diện tư thế chưa hiệu chỉnh (điểm bất động).
  - Thừa số dư cũng thiếu. Phần dư chính xác là r·√((1−cos w)² + (w − sin w)²) ≤ (w²·r/2)·√(1 + w²/9), trong khi R3 chỉ dùng w²·r/2.
- **Sửa** (`piece_envelope`, worstcase.py:296–345):
  - Với mỗi cặp chốt (i, j): L·|sin w|·|m·p_xy| ≤ h_i(m) + h_j(−m), với m ⟂ dây cung XY. Suy ra Ω = asin(cap / gain).
  - Cận này độc lập với đa diện. Nó lỏng hơn một chút so với 2·asin(c/(2L)) của reviewer (asin x ≥ 2·asin(x/2)), nên vẫn an toàn.
  - Bơm phần dư e(Ω) trước khi dựng đa diện ngoài, rồi kẹp w bằng Ω.
- **Hồi quy tìm ra trong vòng này:**
  - `pose_polytope` coi việc *chạm hộp* là "không bị chặn", kể cả khi cạnh hộp là cận Ω đã chứng minh. Kết quả là mọi tấm bị báo `tolerance-pose-unbounded`.
  - Sửa: tham số `proven=(…)`. Chỉ hộp an toàn tuỳ ý mới cờ unbounded.
  - Test: `test_r4_05_proven_omega_box_is_not_unbounded`.
- **Fallback:** khi `HalfspaceIntersection` lỗi, engine trả về hộp an toàn kèm **cờ lỗi**. Nó không bao giờ được gọi là "an toàn".
- **Oracle:**
  - `test_r4_05_remainder_bound_exact_rotation` dùng sin/cos chính xác.
  - `test_r4_05_independent_rotation_bound_two_discs` kiểm hai đĩa và quay cực trị.
  - Mọi tư thế khả thi của oracle đều nằm trong cận engine (R4-03).
  - Stadium và ellipse: `test_r4_09_bearing_convergence_stadium_ellipse`.

### R4-06 M/H/D và quay ngoài mặt phẳng — **CONFIRMED**, kèm một lỗi tự tìm thêm (R4-N1)

- **Số của reviewer** (quay 5° ngoài mặt phẳng tại r = 25): pháp tuyến 2,179, trong mặt phẳng 0,0951, tổng 2,181. Khớp, xem `test_r4_06_out_of_plane_rotation_numbers_and_bound`.
- **R4-N1, độ giãn khi đổi mặt phẳng (thiếu ở R3):**
  - Chốt thẳng đứng, cố định XY. Khi mặt tấm đổi Δθ, hình chiếu XY của dây cung L đổi tối đa L·(sinΔθ·sin(θ+Δθ) + 1 − cosΔθ). Hàm: `plane_change_stretch`, worstcase.py:83.
  - R3 thiếu số hạng này ở:
    - `slot_half` của lỗ B;
    - "need" của lỗ C;
    - support của A/B trong đa diện tư thế;
    - M của từng đỉnh;
    - hệ số trong mặt phẳng của `closure()`.
  - R4 thêm vào cả năm chỗ (`tolerance.hole_allowances`, `piece_envelope`, `closure`).
- **Hệ quả:** M max tăng khoảng 2,4 lần (ablation E5 → E6: portrait 0,788 → 1,896 mm, cat 1,040 → 2,883 mm). Đây là nguyên nhân chính của các lỗi mới `tolerance-bearing_contour_ok`, xem mục 2.
  - Kiểm tra trên calibration: tắt stretch thì 0 lỗi bearing; bật thì 2 lỗi, cả hai ở chốt vai trò C.
- **Kiểm chứng:**
  - Oracle cho tỉ số theo hướng lớn nhất 0,79 khi có stretch, và 0,85 khi so với cận không có stretch.
  - Vậy cận engine giữ được, nhưng **dữ liệu oracle hiện tại không chứng minh stretch là bắt buộc cho M**. Nó chỉ chứng minh cận vẫn đúng.
  - Stretch ở lỗ B/C là hình học bắt buộc (vị trí lỗ trên tấm so với chốt cố định XY).
  - Phần cộng vào M có thể bảo thủ, nên ghi là **có thể làm chặt**. Không làm chặt trong vòng này, vì sẽ chạm tới các cổng đang FAIL.
- **d(p) = T_actual(p) − T_nominal(p):** oracle tính đúng định nghĩa này cho mọi đỉnh trên và dưới, có quay ngoài mặt phẳng thật.

### R4-07 Phản lực / độ cứng — **CONFIRMED**

- **Lỗi:**
  - Nghiệm min-norm hoặc lò xo bằng nhau không phải trường hợp tải lớn nhất.
  - Oracle: k1 = 10k thì F1 = 10/12·W.
  - k = 3EI/L³, nên chốt 10 mm so với 30 mm chênh độ cứng 27 lần.
- **Sửa:**
  - `mechanics.wall_reactions_stiffness`: tấm cứng 6×6 trên lò xo.
  - `stiffness_cases`: equal, pin_geometry, stiff_/soft_ (×27) và lost_ (mất một chốt).
  - Hai chốt tạo thành cơ cấu (ma trận suy biến). Engine báo cảnh báo `support-loss-mechanism`.
  - Toàn bộ được gắn nhãn **"SCREENING cases"**, không gọi là "worst case".
- **Chưa mô hình:** tiếp xúc một phía, khe hở, preload, ma sát, rão. Tất cả là UNVALIDATED (kit A18, B13).
- **Test:** `test_r4_07_unequal_stiffness_oracle`, `test_r4_07_lost_pin_is_reported_as_mechanism`, `test_r4_07_report_has_stiffness_cases`.

### R4-08 Poka-yoke khoá — **PARTIAL**

- **Công thức của reviewer đúng:** d = 2r·sin(Δ/4). Với T = 0, c\* = 2r·sin(Δ/4) chính xác (Δ = 16,09° → 0,50538; Δ = 20° → 0,62752).
- **c_eff giờ được suy ra rõ ràng, theo bán kính chứ không theo đường kính** (`pins.key_clearance_budget`):
  - c_cross = r_H,max − r_P,min + e_H + e_P = 0,93 − 0,525 + 0,05 + 0,05 = **0,505**;
  - c_own = 0,80 − 0,675 − 0,1 = 0,025;
  - tịnh tiến plug T = 0,03.
- **Oracle chính xác:** `pins.key_fit_exact` xét chứa đĩa, gồm điểm thấp nhất và giao từng cặp đường tròn, quét φ cộng bisection trên c.
  - Lắp chéo: biên nhỏ nhất c\* − c_cross = **+0,0926 mm** (cặp 160→180, c\* = 0,5976). SKU sai **không** lắp được.
  - Lắp đúng SKU: c\* ≈ 0 ≤ 0,025.
- Kết luận "16,1° là đủ" của R3 đúng về số, nhưng thiếu dẫn giải c_eff. Bước 20° hiện tại có biên.
- **Test:** `test_r4_08_symmetric_rotation_formula_exact`, `test_r4_08_current_classes_no_cross_fit_own_fit_worst`.

### R4-09 Va chạm thể tích nhỏ — **CONFIRMED**

- **Lỗi:**
  - `collision.classify` xếp 1e-12 < vol ≤ VOL_EPS là "touching" (an toàn).
  - Phản ví dụ: diện tích 0,0004 × sâu 0,2 cho vol = 8e-5 < VOL_EPS, nhưng chồng lấn sâu 0,2 mm.
- **Sửa:**
  - Vol nhỏ thì phân loại "overlap-unresolved".
  - Trong `check_own_pins`: nếu độ dày > DEPTH_EPS thì báo lỗi `own-pin-overlap-small`, ngược lại là cảnh báo.
  - Cổng `nominal_collision` thành UNKNOWN khi còn trường hợp chưa phân giải.
- **Test:**
  - `test_r4_09_tiny_volume_deep_overlap_is_not_safe`.
  - Hội tụ thích nghi cho stadium/ellipse: `test_r4_09_bearing_convergence_stadium_ellipse`.

### R4-10 Lực ép ngang — **CONFIRMED**

Ba mô hình, nằm trong `assembly.press_tool_checks`:

| Mô hình | Giả định | Lực ngang |
|---|---|---|
| A | đệm không ma sát, hành trình đứng | F·tanθ |
| B | dụng cụ vuông góc mặt tấm | F·sinθ |
| C | ma sát đủ | 0 (không giả định) |

- Số ở F = 20 N, θ = 25°: 8,452 / 9,326 / 18,126 (sin / tan / cos). Khớp, xem `test_r4_10_press_force_models`.
- Giá trị screening là max(A, B) = F·tanθ. F·sinθ **không** là cận trên tổng quát.
- `tilt_deg` trong báo cáo được làm tròn 5 chữ số thay vì 2. Làm tròn 2 chữ số gây sai lệch 0,002 N trong `test_r3_8`. Tolerance của test không đổi.

### R4-11 Contact mechanics — giữ **FAIL (analytical screening) / UNVALIDATED**

Không thay đổi kết luận. Chỉ coupon đo mới đóng được cổng này.

### R4-12 Ablation — xong cho E0–E6 (xem mục 3)

### R4-13..16 Seam / triple junction — **phân tích khả thi, KHÔNG triển khai optimiser**

- **Giới hạn suy ra:**
  - Triple junction đối xứng có độ mở 2g/√3 ≤ 2,5, suy ra g ≤ 2,165.
  - Chênh 0,4 mm và 1° cần nhịp ≥ 22,92 mm.
  - Test: `test_r4_13_junction_and_span_limits`.
- **Điều kiện cần cho mọi cách phân bổ seam:** g_req = gap_touch + closure_P(n) + closure_Q(−n) dọc hướng tách. Không RSS, không nới 2,5.
- Script `reports/r4/seam_bound.py` ra `seam_bound.json`. Kết quả (cặp tấm cách nhau ≤ 6 mm):

| dataset | cặp | g_req max | g_req trung vị | > 2,165 | > 2,5 |
|---|---|---|---|---|---|
| portrait_voronoi | 54 | 4,741 | 3,102 | 52 | 48 |
| cat_triangles | 51 | 5,291 | 2,688 | 39 | 33 |
| geometric_quads | 63 | 5,077 | 3,573 | 63 | 61 |
| slivers | 62 | 4,698 | 3,297 | 61 | 54 |
| calibration | 2 | 3,151 | 2,827 | 2 | 2 |

- **Kết luận: INFEASIBLE** với profile dung sai mặc định.
  - Không có cách phân bổ seam bất đối xứng hay lựa chọn hướng tách nào đưa đa số cặp về ≤ 2,5 mm. Đã có g_req trung vị lớn hơn 2,5 ở portrait.
  - Đếm này bảo thủ, vì không lọc các cặp chênh cao (nơi khe không nhìn thấy).
  - Theo yêu cầu, báo infeasible và **không ép PASS**.
  - Đường ra là giảm dung sai thật, tức là phải đo. Profile độ nhạy cho khe max khoảng 3,1–3,8 mm.

## 2. Năm dataset — trước và sau

Profile mặc định (`reports/r3/summary.json` → `reports/r4/summary.json`):

| dataset | lỗi R3→R4 | khe rộng nhất | nghiêng max | sai số nghiêng max (°) | sai số cao max (mm) | drift worst (mm) | loại lỗi R4 |
|---|---|---|---|---|---|---|---|
| portrait_voronoi | 1 → 23 | 4,551 → 6,064 | 10,18 → 10,18 | 4,833 → 5,25 | 1,759 → 1,794 | 0,805 → 1,896 | gap-too-large, bearing_contour |
| cat_triangles | 1 → 19 | 4,276 → 6,398 | 16,17 → 10,62 | 5,091 → 5,569 | 2,138 → 2,335 | 1,078 → 2,883 | gap, piece-piece, bearing_contour |
| geometric_quads | 1 → 23 | 4,609 → 6,079 | 10,49 → 10,49 | 5,877 → 6,542 | 1,941 → 1,987 | 0,815 → 2,119 | gap, bearing_contour |
| slivers | 1 → 19 | 5,033 → 6,006 | 16,06 → 9,96 | 5,067 → 5,525 | 1,857 → 1,813 | 0,761 → 1,921 | gap, bearing_contour |
| calibration | 0 → 2 | 8,776 → 8,776 | 17,75 → 10,5 | 1,985 → 1,802 | 1,598 → 1,412 | 0,652 → 1,140 | bearing_contour |

Profile độ nhạy (`reports/r4/sensitivity_precision.json`):

| dataset | lỗi R3→R4 | khe rộng nhất | worst_case_tolerance |
|---|---|---|---|
| portrait_voronoi | 0 → 1 | 2,206 → 3,187 | PASS |
| cat_triangles | 0 → 1 | 2,180 → 3,131 | PASS |
| geometric_quads | 1 → 1 | 2,508 → 3,254 | PASS |
| slivers | 1 → 2 | 3,372 → 3,837 | FAIL (1 bearing) |
| calibration | 0 → 0 | 8,776 → 8,776 | PASS |

**Giải thích:**
1. `tolerance-bearing_contour_ok` (mới) đến từ R4-N1. Lỗ C phải lớn hơn để chứa độ giãn, nên vòng tựa của vai rơi vào phần rỗng.
   - Độ giãn tỉ lệ với sai số đổi mặt phẳng, tới 5–6,5°.
   - Sai số đó chủ yếu do flatness nền ±0,2 *tại mỗi điểm tựa*. Đây là giả định chưa đo, và là ưu tiên đo số 1.
2. Khe rộng hơn: worst-case closure lớn hơn nên solver đẩy các tấm xa nhau hơn. Nghiêng max thấp hơn: giới hạn liên tục 13,4° cộng với chọn đầu chốt theo sai số nghiêng từng tấm.
3. `piece-piece` (cat 8–12) là chồng lấn worst case thật. Phép kiểm độc lập `test_independent_collision_recheck[cat_triangles]` cũng FAIL vì lý do này. Kết quả **nhất quán** với solver, và test được giữ nguyên.

**Cổng phát hành** (mọi dataset, profile mặc định):
- nominal_collision PASS.
- worst_case_tolerance FAIL.
- tilt_capability FAIL.
- dimensional_accuracy FAIL.
- contact_mechanics FAIL (screening).
- mechanical_screening PASS (screening, dữ liệu giả định).
- retention UNVALIDATED; physical_validation NOT DONE; production_release **NOT RELEASED**.

## 3. Ablation E0→E6

Hình học, chốt, SKU, lỗ và seed cố định cho mỗi dataset. Chỉ công tắc `worstcase.MODEL` thay đổi, cộng dồn từng bước. Bảng ghi giá trị max:

| bước | portrait: nghiêng° / cao / M / closure_any | cat_triangles: nghiêng° / cao / M / closure_any |
|---|---|---|
| E0 mô hình R2 | 2,419 / 1,194 / 0,788 / 1,493 | 2,622 / 1,496 / 1,095 / 1,725 |
| E1 flatness ±f mỗi tiếp xúc | 4,758 / 1,859 / 0,788 / 2,132 | 4,944 / 2,327 / 1,095 / 2,543 |
| E2 XY→Z (+ fixed-point độ dốc) | 5,250 / 1,994 / 0,788 / 2,270 | 5,569 / 2,535 / 1,095 / 2,758 |
| E3 phần dư xoay (R3) | 5,250 / 1,994 / 0,797 / 2,275 | 5,569 / 2,535 / 1,111 / 2,761 |
| E4 bỏ common-mode cộng lại (R3 đủ) | 5,250 / 1,794 / 0,797 / 2,275 | 5,569 / 2,335 / 1,111 / 2,761 |
| E5 Ω độc lập (R4) | 5,250 / 1,794 / 0,788 / 2,256 | 5,569 / 2,335 / 1,040 / 2,761 |
| E6 stretch đổi mặt phẳng (R4 đủ) | 5,250 / 1,794 / **1,896** / **3,045** | 5,569 / 2,335 / **2,883** / **3,963** |
| E6 không có độ võng tải | không đổi (≤ 1e-4) | không đổi |

Ba dataset còn lại có cùng xu hướng, xem `reports/r4/ablation.json`.

**Ánh xạ sang E0–E7 của reviewer:**
- "E4 common-mode" là bước E4 ở đây.
- "E5 deflection/contact" là dòng cuối (độ võng tải không đáng kể, ≤ 1e-4 mm). Tiếp xúc một phía chưa có mô hình.
- "E6 full R3" tương ứng bước E4.
- "E7 full optimizer" là build đầy đủ trong mục 2. Ablation giữ hình học cố định, nên ảnh hưởng của optimiser chỉ thấy qua so sánh R3 → R4 ở mục 2.

**Bất biến:**
- E3 → E6 không đổi sai số nghiêng và cao độ: các công tắc này chỉ chạm vào phần trong mặt phẳng.
- E4 chỉ đổi cao độ, đúng 0,2 = f.

## 4. Giả định UNVALIDATED và blocker vật lý

Đây là các blocker. Theo yêu cầu, tôi **dừng việc tự chỉnh các giả định chưa đo**.

1. **Flatness nền**: ±0,2 tại mỗi điểm, và định nghĩa zone hay ±. Đây là nguồn lớn nhất của sai số nghiêng, và qua đó của stretch, lỗi bearing và khe. Đo bằng kit A.
2. **Gân ép định tâm A/B cứng** (`assume_rib_centering = True`). Engine *và* oracle đều dựa vào nó. Nếu gân không định tâm, lỗ A/B trở thành lỗ có khe hở, và M tăng rất nhiều. Đo bằng kit A6/A17 (lắp lại).
3. Vị trí lỗ nền, độ vuông góc, chiều cao vai, fillet, chiều dài đầu, chamfer.
4. Độ cứng chốt thật, rão, độ bền giữ, tiếp xúc một phía, mất một chốt: kit A18, B13, B14, B15.
5. Contact mechanics, áp lực vai lên acrylic: coupon.

Kit đã bổ sung các sheet A17–A19, B13–B15. `kit/GUIDE.md` ghi rõ: **không dùng min/max hay ±3σ của vài mẫu làm dung sai bảo đảm**.

## 5. Kết quả test

`reports/r4/pytest.log`: **266 passed, 6 failed**. Sáu test fail:

| Test | Lý do |
|---|---|
| `test_no_errors[portrait_voronoi, cat_triangles, geometric_quads, slivers]` | 4 test cũ, giữ nguyên |
| `test_independent_collision_recheck[cat_triangles]` | chồng lấn worst case thật (mục 2.3) |
| `test_product_tilt_capability_meets_requested_25deg` | cố ý: 13,42° < 25° |

Test cũ được sửa, mỗi chỗ đều có oracle:
- `test_r3_8`: F·tanθ (R4-10) và độ chính xác báo cáo.
- `test_p1::test_tilt_limit_derived_per_thickness`: khoảng trống chính xác.
- `test_pins::test_seat_solution_exact`: kẹp theo khả năng.

Không test nào bị xoá. Không tolerance nào bị nới.

## 6. Việc tiếp theo

Không mở tính năng mới. Thứ tự đề xuất:
1. Đo theo thứ tự ưu tiên: flatness/chiều cao ghế → lỗ/trục/plug → lực–dịch chuyển/rút → đầu chốt/chamfer/biên → độ cứng → rão.
2. Sau khi có số đo, chạy lại `reports/r4/*.py` với profile đo được.
3. Chỉ sau đó mới xét làm chặt phần stretch trong M (mục R4-06) và tối ưu seam.
