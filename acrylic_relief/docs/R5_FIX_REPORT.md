# R5 — Báo cáo sửa lỗi theo "INDEPENDENT REVIEW ROUND 5"

> **Trạng thái tổng: KHÔNG PHÁT HÀNH.**
> - Cả 5 dataset vẫn có cổng FAIL, ở cả profile mặc định lẫn profile độ nhạy.
> - Chưa có dữ liệu đo vật lý.
> - Yêu cầu nghiêng 25° **giữ nguyên**. Test `test_product_tilt_capability_meets_requested_25deg` vẫn **cố ý FAIL**.
>
> Baseline là commit `778b0c1` (R4): 266 passed / 6 failed.
> Sau R5: 286 passed / 5 failed. Đó là 4 test legacy `test_no_errors[...]` cộng test product 25°, đều là fail đã biết và được giữ nguyên.
>
> Nguyên tắc vòng này:
> - Không tăng dung sai, không nới mục tiêu.
> - Không xoá hay làm yếu test.
> - Không tự tạo tham số cơ khí hay số liệu đo.
> - Phát hiện nào đúng thì sửa. Phát hiện nào code đã đúng thì chứng minh bằng dòng code và test, **không sửa code chỉ để chiều reviewer**.
> - Một phát hiện của reviewer (R5-06) cho thấy chính kết luận R4 của tôi sai. Kết luận đó được rút lại.

## 0. Quy trình

1. **Audit trước khi sửa.**
   - Mỗi phát hiện được đối chiếu với source tại `778b0c1`.
   - Số dòng ghi trong báo cáo là số dòng **sau R5**, tại commit chứa báo cáo này.
2. **Test mới ở `tests/test_r5.py`** (19 test):
   - Test giải tích dùng oracle độc lập: phép quay chính xác, Rodrigues, nghiệm đóng 1D, công thức hai lò xo, hạng ma trận.
   - Test tích hợp chạy trên fixture `calibration`.
3. **Mọi thay đổi mô hình đều bật/tắt được qua `worstcase.MODEL`**, để ablation tách được từng phần:
   - `stretch_formula` "r5" / "r4";
   - `stretch_support`, `stretch_vertex`, `stretch_holes`, `stretch_lift_sec`;
   - `remainder` "r5" / "r4";
   - `omega_global`;
   - `fixed_point_certified`.
4. **Chạy lại 5 dataset** (`reports/r5/summary.json`, `build.log`):
   - profile độ nhạy dùng cùng overrides như R3/R4 (`build_sens.log`, `sensitivity_precision.json`);
   - ablation: `reports/r5/ablation.{py,json,log}`, bảng ở `reports/r5/ablation_table.md`;
   - oracle đối kháng: `reports/r5/oracle_adversarial_cat_triangles.{json,log}`;
   - phân loại khe: `reports/r5/seam_classify.{json,log}`.

## 1. Kết luận từng phát hiện

### R5-01 Hình học stretch khi mặt phẳng đổi — **PARTIAL**

**Phần CONFIRMED: công thức R4 hợp lệ nhưng lỏng.**

R4 dùng L·(sinδ·sin(θ+δ) + 1 − cosδ). Cận này luôn lớn hơn cận Rodrigues vì sin(θ+δ) > sinθ, nên nó an toàn nhưng không chặt.

**Chứng minh (Rodrigues).**
- Gọi R là phép quay nhỏ nhất đưa pháp tuyến N về N′. Trục k = N×N′/|N×N′| nằm **trong** mặt phẳng tấm, góc quay δ ≤ dθ.
- Với u là vector đơn vị trong mặt phẳng tấm: (R − I)u = sinδ·(k×u) − (1 − cosδ)·u⊥, trong đó u⊥ = u − k(k·u) và |u⊥| = s ≤ 1.
- Vì k và u cùng nằm trong mặt phẳng, k×u = ±s·N. Mà |XY(N)| = sinθ.
- Suy ra |XY((R − I)·L·u)| ≤ L·s·(sinδ·sinθ + 1 − cosδ) ≤ L·(1 − cos dθ + sin dθ·sinθ). Vế phải tăng theo δ.
- Phép quay trong mặt phẳng (w) và phép tịnh tiến là các biến pose riêng, đã được tính ở chỗ khác, nên không bị bỏ sót.

**Code:** `worstcase.plane_change_stretch`, `acrylic_relief/worstcase.py:93-117`. Công thức R4 vẫn giữ được khi đặt `MODEL["stretch_formula"]="r4"`.

**Oracle:**
- `test_r5_01_reviewer_benchmark_numbers`: L=20, θ=20°, δ=5° cho exact 0,668 / Rodrigues 0,672 / R4 0,813. Trùng số của reviewer.
- `test_r5_01_rodrigues_bound_vs_exact_minimal_rotation`: phép quay chính xác với trục ngẫu nhiên. Cận không bao giờ thấp hơn giá trị chính xác, và chặt: tỉ số > 0,97 ở phương xấu nhất.

**Phần REJECTED (đã đúng sẵn): δ là góc giữa hai pháp tuyến.**
- `tilt_height_error` tính góc bằng `acos(n·n0)` ở `worstcase.py:549`.
- `tolerance.py:355` cũng tính như vậy.
- Không chỗ nào dùng hiệu hai góc nghiêng vô hướng.
- Test `test_r5_01_delta_is_angle_between_normals_not_tilt_difference` dùng ví dụ của reviewer: hai mặt cùng nghiêng 20°, lệch phương vị 90°. Góc giữa hai pháp tuyến ≈ 28°, và cận dùng 28° chứ không dùng 0°.

**Trước → sau** (ablation đóng băng, F4 dùng công thức R4, F0 là R5 đầy đủ). M max, mm:

| dataset | F4 (R4) | F0 (R5) |
|---|---|---|
| portrait_voronoi | 1,9306 | 1,6417 |
| cat_triangles | 2,979 | 2,3008 |
| geometric_quads | 2,1437 | 1,7006 |
| slivers | 1,9551 | 1,5299 |
| calibration | 1,2426 | 1,1545 |

### R5-02 Đếm trùng stretch — **PARTIAL** (không đếm trùng; tìm thêm một chỗ đếm thiếu)

**Phân rã độ dời của một điểm vật liệu p.**
- Vị trí thực: O′ + R_min·R_w·(p − o) + (a, b).
- Phần XY gồm hai phần:
  - XY(R_min·pose), tức chuyển động trong mặt phẳng: tịnh tiến và quay w. Phần này đi vào M qua ràng buộc A/B.
  - XY((R_min − I)(p − o)), tức stretch do đổi mặt phẳng.
- H/D là chiều cao Euler, tính riêng bằng `tilt_height_error`, và không chứa XY của phần đổi mặt phẳng. Vì vậy M và H/D cộng lại không bị trùng.

**Các chỗ dùng stretch** (mỗi chỗ có một công tắc riêng):

| chỗ dùng | code | vai trò | trùng không? |
|---|---|---|---|
| Lỗ: slot B và nhu cầu C | `tolerance.hole_allowances`, `tolerance.py:203` (`stretch_holes`) | **Kích thước hình học** của lỗ, để chốt vẫn lọt khi mặt phẳng đổi | Không. Đây là hình học, không phải biên sai số |
| Ràng buộc đỡ A/B | `worstcase.piece_envelope`, `worstcase.py:345` (`stretch_support`) | Nới ràng buộc pose: điểm tiếp xúc của lỗ dời đi khi mặt đổi | Không. Đây là dịch biên ngoài |
| Đỉnh: M | `worstcase.py:450-455` (`stretch_vertex`) | Độ dời XY của từng đỉnh do đổi mặt | Không. Thành phần (R_min − I)(p − o) |
| Closure | `worstcase.closure` (~577) | par + sin(dθ), dùng M/H/D | Không. Chỉ dùng lại kết quả |

**Lỗi tự tìm thêm (R5-N1, CONFIRMED, đếm thiếu).**
- Stretch của đỉnh là độ dời **XY**.
- Muốn đưa nó vào M (đo trong mặt phẳng thực) phải nhân sec(θ+δ).
- R4 cộng thẳng, không nhân.
- Đã sửa ở `worstcase.py:450-455` (`sec_a`). Độ võng do tải cũng được nhân như vậy.
- Ảnh hưởng nhỏ: F3 (không nhân sec) so với F0 là 1,6315 → 1,6417 mm trên portrait_voronoi.

**Ablation đóng băng, từng công tắc, M max:**

| dataset | F0 | F1 không stretch support | F2 không stretch vertex | F3 không sec |
|---|---|---|---|---|
| portrait_voronoi | 1,6417 | 1,2014 | 1,2108 | 1,6315 |
| cat_triangles | 2,3008 | 1,6196 | 1,6389 | 2,2818 |
| geometric_quads | 1,7006 | 1,2255 | 1,2699 | 1,6887 |

**Phần stretch trong lỗ chỉ đo được bằng sinh lại toàn bộ**, vì nó đổi contour lỗ. Theo R5-11, việc này được xếp là regeneration, không phải frozen. Kết quả:

| dataset | G_r5_default lỗi / bearing | G_no_stretch_in_holes | G_no_stretch_any |
|---|---|---|---|
| portrait_voronoi | 18 / 17 | 1 / 0 | 1 / 0 |
| cat_triangles | 15 / 14 | 1 / 0 | 1 / 0 |
| slivers | 18 / 17 | 1 / 0 | 1 / 0 |
| calibration | 3 / 2 | 1 / 0 | 1 / 0 |

Hầu hết lỗi `bearing_contour` đến từ việc lỗ phải nới thêm do stretch. Tôi **không tắt** chỗ này, vì nó là nhu cầu hình học thật. Tắt nó đi là che lỗi.

### R5-03 Euler và Lagrange — **PARTIAL**

**Nhận xét của reviewer là đúng.**
- Ví dụ: mặt z = 0,5x tịnh tiến 0,4 cho h = −0,2 và g·dxy = +0,2. Điểm vật liệu không đổi z.
- `test_r5_03_eulerian_vs_lagrangian_counterexample` tái hiện đúng ví dụ này.

**Code R4 không sai theo hướng nguy hiểm.**
- Code cộng |h| + |g′·Δxy| bằng giá trị tuyệt đối, không bao giờ tính phần triệt tiêu có lợi, nên luôn là cận trên hợp lệ.
- Oracle chính xác (`oracle.PlateOracle`) đã là Lagrange: nó dựng tấm thực bằng phép biến đổi cứng R, t rồi đo đỉnh vật liệu.

**Không thay đổi code**, vì tính phần triệt tiêu sẽ đòi hỏi tương quan dấu giữa các nguồn sai số, và giả định đó chưa được kiểm chứng. Tài liệu đã ghi rõ: H/D là cận Euler bảo thủ, còn oracle là Lagrange.

### R5-04 Điểm bất động lặp từ dưới — **CONFIRMED**, đã sửa

**Lỗi:** `tilt_error_fixed_point` lặp x ← f(x) từ 0 và dừng sau 8 vòng. Nó có thể dừng **dưới** điểm bất động.

**Sửa:** `worstcase.certified_supersolution`, `worstcase.py:120-147`.
- Hàm tìm U sao cho f(U) < U **chặt**.
- Lý do U là cận trên: x(λ) liên tục theo hệ số dung sai λ ∈ [0, 1], với x(0) = 0 < U và x(λ) ≤ f(x(λ)). Nếu có x(λ) = U thì U ≤ f(U), mâu thuẫn. Vậy x(λ) < U với mọi λ.
- Nếu không tìm được U dưới x_max = 89° − θ thì hàm ném `ArithmeticError("... numerical")`. Đây là **lỗi số**, không phải kết luận "không có nghiệm vật lý".
- `tilt_error_fixed_point` (`worstcase.py:150`) trả về U này.

**Oracle:**
- `test_r5_04_certified_supersolution_1d_benchmark`: a=2, L=10, δ=0,5 cho q* = 0,2105263158, và U ≥ q*.
- `test_r5_04_no_supersolution_is_numerical_failure_not_infeasible`.

**Ảnh hưởng:** F7 (không chứng nhận) so với F0 làm tilt error max đổi 5,25 → 5,256° trên portrait_voronoi. Phép lặp R4 thiếu khoảng 0,006°.

### R5-05 Nhánh sin / asin — **CONFIRMED**, đã sửa

**Phản ví dụ:** k = 0,05, w = 179° cho |sin w| ≤ k nhưng |w| > asin k (test `test_r5_05_sine_branch_counterexample_and_global_chord_bound`).

**Sửa:** `worstcase.piece_envelope`, `worstcase.py:371-385`.
- Cận toàn cục: |XY((R_w − I)c)| ≥ cosθ·2L·|sin(w/2)|. Suy ra Ω_global = 2·asin((cᵢ + cⱼ)/(2·L·cosθ)), với c = max_n h(n) trên mọi cặp chốt.
- Nhánh asin theo phương chỉ được dùng khi Ω_global ≤ π/2 (`directional_ok`).
- Output có thêm `omega_global_bound_rad` và `omega_directional_branch_used`.

**Kiểm tra số hạng cos và hệ số khuếch đại:**
- Lấy m vuông góc với dây cung XY: thành phần cos của hai đầu triệt nhau, nên chỉ còn L·sin w.
- Hệ số cosθ đến từ phép chiếu dây cung lên XY.

**Ảnh hưởng số:** F6 = F0 trên mọi dataset. Trong các thiết kế hiện tại, Ω_global < π/2, nên nhánh asin vốn đã hợp lệ. Sửa này là chứng minh, không đổi số.

### R5-06 Phần dư Taylor w²r/2 — **CONFIRMED** (kết luận R4 của tôi SAI)

**Chứng minh:**
- R(w)r − r − w·J·r = ∫₀ʷ (w − s)·R″(s)r ds, với |R″(s)r| = r.
- Suy ra chuẩn ≤ w²r/2 với **mọi** w.

Ở R4 tôi nói w²r/2 "hơi thấp" và nhân thêm sqrt(1 + w²/9). Điều đó không cần thiết. Đã quay về w²r/2 (`worstcase.py:430`, `MODEL["remainder"]="r5"`).

**Oracle:** `test_r5_06_taylor_remainder_is_valid_and_tighter` (quét w ∈ [0, π]).

**Ảnh hưởng:** F5 = F0 tới 4 chữ số, vì w nhỏ (≤ 0,05 rad).

### R5-07 Độ độc lập của oracle — **CONFIRMED**

**Oracle và mô hình cận khác nhau ở:**
- phép quay chính xác thay vì tuyến tính hoá;
- tối ưu pose bằng Brent đa điểm thay vì cận giải tích;
- đỉnh vật liệu Lagrange thay vì Euler.

**Giả định chung (KHÔNG độc lập):**
- cùng mô hình hình học lỗ và chốt;
- cùng giá trị dung sai trong `ToleranceProfile`;
- tấm cứng tuyệt đối;
- tiếp xúc điểm;
- chân chốt vuông góc trong phạm vi `perpendicularity`;
- cùng tâm o.

Một lỗi trong các giả định chung này **sẽ không bị oracle phát hiện**.

**Sửa:**
- `oracle.exact_pose` (`oracle.py:244`) dùng Brent đa điểm từ các cực tiểu lưới cục bộ (n_w = 121, 3 điểm khởi đầu).
- Nếu không tìm được nghiệm chứng, nó trả `None` với status `unknown_no_witness`. Thất bại của bộ tối ưu cục bộ **không** được coi là "bất khả thi".
- `max_displacement` (`oracle.py:276-320`) báo status theo từng lần chạy.

**Kết quả đối kháng** (`reports/r5/oracle_adversarial_cat_triangles.json`): ngẫu nhiên + đột biến tham lam trên 8 mảnh đầu, mỗi mảnh 6 ngẫu nhiên và 24 đột biến.

| mảnh | tilt err ° | tỉ số max ngẫu nhiên | tỉ số max đối kháng (theo phương) | tỉ số chuẩn |
|---|---|---|---|---|
| 1 | 2,927 | 0,348 | 0,618 | 0,422 |
| 2 | 3,498 | 0,390 | 0,791 | 0,632 |
| 3 | 2,120 | 0,541 | 0,767 | 0,545 |
| 4 | 4,643 | 0,397 | 0,403 | 0,337 |
| 5 | 2,948 | 0,401 | 0,434 | 0,339 |
| 6 | 1,712 | 0,492 | 0,770 | 0,575 |
| 7 | 1,851 | 0,640 | 0,732 | 0,498 |
| 8 | 3,856 | 0,612 | 0,684 | 0,522 |

- Tỉ số = độ dời thực tìm được (oracle) / cận.
- Tỉ số max là **0,791 < 1**: không pose nào vượt cận.
- Status: 240 lần đều là `witness`, 0 lần `unknown_no_witness`.
- Đột biến đối kháng nâng tỉ số rõ rệt so với lấy mẫu ngẫu nhiên (0,64 → 0,79). Vì thế lấy mẫu ngẫu nhiên đơn thuần **đánh giá thấp** độ chặt của cận.

48 hay vài trăm pose **không phải là chứng minh**. Cận vẫn dựa trên chứng minh giải tích ở R5-01/04/05/06. Oracle chỉ là bằng chứng hồi quy có thể bác bỏ cận.

### R5-08 Ba lớp tác phẩm và chiếu lên hợp các cửa sổ SKU — **CONFIRMED**, đã sửa

**Lỗi 1: độ lệch đo sai mốc.** Với mảnh có mục tiêu, `art_z` dùng mặt phẳng **đã kẹp** làm mốc, nên độ lệch bị báo nhỏ hơn thật.

**Sửa:**
- `solver.art_plane` (`solver.py:67`) lưu mặt phẳng gốc chưa kẹp.
- `des.meta["art_planes"]` lưu dạng dict JSON.
- `solver.art_tilt_decomposition` (`solver.py:~471`) ghi vào `seat_fit`:
  - `art_original_tilt_deg`, `art_feasible_target_tilt_deg`, `manufacturing_actual_tilt_deg`;
  - `clamp_deviation`, `solver_deviation`, và `total_deviation_from_original` (rms, max_abs).
- `analysis.art_deviation_summary` có thêm `plane_decomposition`.

**Lỗi 2: chỉ dùng dải liên tục từ 0.** Planner R4 chỉ dùng [0, 13,416°], dù đầu 3,2 khả thi ở [17,206, 19,95°].

**Sửa:**
- `placement.tilt_feasible_intervals` (`placement.py:258`) lấy hợp các cửa sổ worst-case.
- `project_tilt_deg` (`placement.py:290`) chiếu góc mục tiêu vào hợp đó.
- `slope_distance` và `solve_seats` (`placement.py:359`) thử cả mục tiêu đã chiếu lẫn mục tiêu kẹp liên tục.

**Oracle:**
- `test_r5_08_clamp_benchmark_30mm`: 25° so với 13,4159° trên 30 mm cho 6,833 mm, đúng số reviewer.
- `test_r5_08_union_projection`: 18° nằm trong cửa sổ, 15° rơi vào khe.
- `test_r5_08_art_decomposition_measured_from_original`.

**Số liệu calibration:**
- Mảnh 03: gốc 24° → mục tiêu khả thi 19,93° → thực tế 11,31°. Tổng độ lệch max 5,82 mm.
- `art_vertex_dev_max_mm` của calibration tăng 1,46 → 6,05 mm. Đây **không phải** hồi quy. R4 đo từ mặt đã kẹp nên che mất phần lệch.

Test 25° vẫn FAIL. Hợp các cửa sổ không chứa 25°.

### R5-09 SKU cuối cùng có được kiểm bằng sai số nghiêng riêng của mảnh không — **REJECTED** (code đã đúng)

**Bằng chứng:**
- `tolerance.py:408` gọi `worst_head(cfg, lib, seat, des.pin_head(q), tilt, env["tilt_error_deg"], des.t)`. Đây là sai số nghiêng chứng nhận **của từng mảnh**.
- `placement.choose_head_worst` (`placement.py:336`) cũng dùng sai số của mảnh.
- `worst_head` (`worstcase.py:704`) xét các góc tại θ ± dθ.
- Giá trị 0,7° chỉ là mặc định của bảng catalogue (`tilt_feasible_intervals`). Nó dùng để lập kế hoạch, không phải kiểm tra cuối.

**Test:** `test_r5_09_every_final_head_checked_with_piece_tilt_error`. Mỗi đầu chốt cuối cùng hoặc đạt ở sai số nghiêng của mảnh (> 0,7°), hoặc có lỗi được báo.

### R5-10 Các test đã đổi ở R4 — **PARTIAL**

| test | trước (R3) | sau | lý do | oracle |
|---|---|---|---|---|
| `tests/test_pins.py` `seat_solution[24-0]` | yêu cầu planner đạt 24° | **khôi phục nguyên bản R3** | Planner theo hợp cửa sổ lại đạt 24°. Không còn lý do đổi | test pass |
| `tests/test_p1*` `tilt_limit` | `assert not ok(t2 + 0.5)` | kiểm tại điểm giữa khe đầu tiên của cửa sổ chính xác | Với cấu hình t2, đầu 1,5 có cửa sổ 3,19–5,59°. "t2 + 0,5" có thể rơi vào cửa sổ kế tiếp | `head_window` / `tilt_capability` |
| `tests/test_r3_8*` | lực F·sinθ | F·tanθ; `tilt_deg` báo 5 chữ số thay vì 2. **Dung sai test giữ 2e-3** | R4-10 sửa mô hình lực. Làm tròn 2 chữ số gây sai lệch giả | `test_r4_10_press_force_models` |

**Test hình học thuần 3 điểm:** `test_r5_10_pure_three_point_geometry_keeps_24deg` gọi `analytic_contact_plane`. Nó vẫn giải ra đúng 24°, không dùng mục tiêu đã kẹp.

### R5-11 Tính hợp lệ của ablation — **CONFIRMED**, đã sửa

**`reports/r5/ablation.py` có hai loại thí nghiệm tách biệt:**

- **A. Frozen.**
  - Lưu hash SHA-256 của: polygon đầu vào, mặt phẳng danh định, vị trí chốt, SKU, contour lỗ, hình học đường nối và profile dung sai.
  - Hash được so trước và sau **mọi** bước. Kết quả `hashes_identical_all_steps = True` trên cả 5 dataset.
  - E0–E6: các nhóm sửa R2→R4 cộng dồn, giống R4.
  - F0–F8: R5 đầy đủ, rồi lật một công tắc mỗi lần.
- **B. Regeneration.** Dựng lại thiết kế với công tắc đã lật: `G_r5_default`, `G_no_stretch_in_holes`, `G_no_stretch_any`, `G_rib_centering_0p053`. Hash được kỳ vọng khác.

**Metric:**
- tilt / height error, M / H / D, cận quay, closure;
- g_req theo cặp và lớp đường nối;
- khe hở nhìn thấy;
- với regeneration: lỗi, lỗi bearing, khe rộng nhất.

Bảng đầy đủ: `reports/r5/ablation_table.md`. Tóm tắt các dataset khác (portrait_voronoi và cat_triangles ở R5-01/02):

| dataset | E5 (R4 không stretch) M / g_req | E6 (stretch R4) M / g_req | F0 (R5) M / g_req |
|---|---|---|---|
| geometric_quads | 0,8167 / 3,392 | 2,124 / 5,579 | 1,7006 / 4,723 |
| slivers | — | 1,9338 / 4,892 | 1,5299 / 4,249 |
| calibration | — | 1,2337 / 3,149 | 1,1545 / 3,052 |

### R5-12 g_req chỉ là điều kiện đủ — **CONFIRMED** (R4 của tôi đã nói quá)

Ở R4 tôi gọi các cặp có g_req > 2,5 là "INFEASIBLE". Điều đó sai: g_req là điều kiện **đủ** để không va chạm, không phải điều kiện cần.

**Phân loại mới** (`reports/r5/seam_classify.py`, test `test_r5_12_seam_classes_never_claim_design_infeasible`):
- `CERTIFIED_SAFE`: separation 3D ≥ g_req và khe nhìn thấy ≤ 2,5.
- `CERTIFIABLE`: g_req ≤ 2,5.
- `BOUND_INFEASIBLE`: g_req > 2,5. Chỉ là *cận* hiện tại không chứng nhận được, **không chứng minh** thiết kế bất khả thi.
- `DESIGN_INFEASIBLE`: cần chứng chỉ (một pose thực vi phạm). Chưa có công cụ tính chứng chỉ này, nên lớp này **không bao giờ được cấp**.
- `UNKNOWN`.

Khe 3D (an toàn va chạm) và khe nhìn thấy (thẩm mỹ) được báo riêng.

**Kết quả** (`reports/r5/seam_classify.json`; khe nhìn thấy tính riêng trong file):

| dataset | số cặp | CERTIFIED_SAFE | CERTIFIABLE | BOUND_INFEASIBLE | DESIGN_INFEASIBLE | g_req max / median (mm) |
|---|---|---|---|---|---|---|
| portrait_voronoi | 55 | 2 | 7 | 46 | 0 | 4,396 / 2,885 |
| cat_triangles | 52 | 5 | 22 | 25 | 0 | 4,77 / 2,443 |
| geometric_quads | 65 | 0 | 5 | 60 | 0 | 4,723 / 3,335 |
| slivers | 62 | 3 | 12 | 47 | 0 | 4,249 / 2,884 |
| calibration | 2 | 0 | 1 | 1 | 0 | 3,052 / 2,755 |

Các cặp BOUND_INFEASIBLE nghĩa là cận hiện tại **không chứng nhận được** khe ≤ 2,5 mm. Chúng không chứng minh thiết kế bất khả thi.

### R5-13 Rib định tâm không chính xác — **UNVALIDATED** (đã thêm mô hình sai số)

**Mô hình hai lò xo:** x = I·(k2 − k1)/(k1 + k2). Với I = 0,16 và k2 = 2k1, x = 0,0533 mm (`test_r5_13_two_spring_centring_error`).

**Code:**
- `ToleranceProfile.rib_centering_error` (`config.py:126`), mặc định **0,0**. Đây là baseline lý tưởng; giá trị thật cần đo.
- `tolerance.hole_allowances` (`tolerance.py:191`) cộng thêm sai số này.
- `worstcase.pin_constraint` (`worstcase.py:292`) cũng dùng nó.
- `oracle.py:190` buffer K theo sai số này.

**Độ nhạy** (`G_rib_centering_0p053`, regeneration):
- portrait_voronoi: lỗi 18 → 23;
- cat_triangles: 15 → 19, có thêm 1 lỗi piece-piece;
- slivers: 18 → 19.

Giá trị 0,0533 chỉ là ví dụ của reviewer. **Không** đặt làm mặc định khi chưa đo. Phép đo dịch tâm A/B sau khi lắp rib nằm trong phiếu `kit/measurements/A20_rib_centre_shift.csv`.

### R5-14 Cơ cấu theo hạng ma trận độ cứng — **PARTIAL**

R4 đã dựa trên số điều kiện của ma trận, không phải số chốt. R5 làm rõ thêm:
- `mechanics.wall_reactions_stiffness` (`mechanics.py:282-332`) chuẩn hoá K6 về đường chéo đơn vị, rồi tính eigh, hạng và hình chiếu tải lên không gian null.
- Khi hạng < 6, hàm ném `LinAlgError` mang `.rank`, `.eigenvalues` và `.load_on_null`.
- Mục cơ cấu là dict: case, rank, load_on_null_space, ghi chú mô hình.

**Test** `test_r5_14_stiffness_rank_not_pin_count`: 3 chốt cho hạng 6; 2 chốt hạng 5; 3 chốt thẳng hàng hạng 5.

Mô hình là lò xo điểm. Chốt thật có truyền mô-men hay không là **UNVALIDATED**. Nhãn SCREENING giữ nguyên.

### R5-15 Poka-yoke dạng đóng — **CONFIRMED** (khớp)

d = √((r·cos80° − T)² + (r·(1 − sin80°))²) cho biên ≈ 0,09264, khớp `key_fit_exact` (`test_r5_15_closed_form_cross_fit_margin`).

Hai điều được kiểm riêng như R4: tự lắp vừa, và SKU sai bị loại. Không đổi code.

### R5-16/17 Tải sàng lọc và chồng lấn chưa giải quyết — **PARTIAL**

- F·tanθ là tải **sàng lọc**, giữ nhãn screening.
- **Sửa:** một cổng phần mềm UNKNOWN thì không bao giờ cho kết luận phần mềm PASS.
  - `analysis.software_verdict` (`analysis.py:227-236`) trả "UNKNOWN (...)".
  - `release_gates` (`analysis.py:289-350`) cho overall theo thứ tự "FAIL: …", rồi "UNKNOWN: …", rồi "NOT RELEASED".
  - Chồng lấn dưới ngưỡng chưa giải quyết làm `nominal_collision` thành UNKNOWN (`analysis.py:329`).
- Test: `test_r5_17_unresolved_overlap_never_software_pass`.

## 2. Năm dataset — R4 và R5

**Profile mặc định:**

| dataset | lỗi R4 → R5 | khe max R4 → R5 (mm) | tilt max R4 → R5 (°) | tilt err max | drift worst R4 → R5 | art dev max R4 → R5 |
|---|---|---|---|---|---|---|
| portrait_voronoi | 23 → 18 | 6,064 → 5,567 | 10,18 → 10,18 | 5,25 → 5,256 | 1,896 → 1,642 | 3,99 → 3,99 |
| cat_triangles | 19 → 15 | 6,398 → 5,81 | 10,62 → 11,1 | 5,569 → 5,575 | 2,883 → 2,301 | 2,46 → 2,46 |
| geometric_quads | 23 → 20 | 6,079 → 5,758 | 10,49 → 10,49 | 6,542 → 6,548 | 2,119 → 1,701 | 2,96 → 2,96 |
| slivers | 19 → 18 | 6,006 → 5,968 | 9,96 → 9,96 | 5,525 → 5,531 | 1,921 → 1,530 | 5,45 → 5,45 |
| calibration | 2 → 2 | 8,776 → 8,776 | 10,5 → 11,32 | 1,802 → 1,963 | 1,140 → 1,204 | 1,46 → 6,05 (\*) |

(\*) Do R5-08: độ lệch giờ đo từ mặt phẳng gốc 24°, không còn từ mặt đã kẹp.

Tilt error tăng ~0,006° vì điểm bất động được chứng nhận (R5-04). Drift giảm vì cận Rodrigues chặt hơn (R5-01).

Mọi dataset vẫn **software FAIL / overall FAIL**. Cổng FAIL: nominal_geometry (trừ calibration), worst_case_tolerance, dimensional_accuracy, contact_mechanics và tilt_capability.

**Profile độ nhạy** (overrides R3/R4):

| dataset | lỗi R4 → R5 | khe max | tilt max |
|---|---|---|---|
| portrait_voronoi | 1 → 1 | 3,187 → 3,081 | 12,02 → 12,02 |
| cat_triangles | 1 → 1 | 3,131 → 3,162 | 11,95 → 18,59 |
| geometric_quads | 1 → 1 | 3,254 → 3,11 | 11,92 → 11,92 |
| slivers | 2 → 2 | 3,837 → 3,708 | 11,48 → 11,48 |
| calibration | 0 → 0 (software PASS) | 8,776 | 11,7 → 18,45 |

Tilt max lên 18,6° vì planner dùng cửa sổ [17,2; 19,95] của đầu 3,2. Overall vẫn FAIL: dimensional_accuracy, contact_mechanics, tilt_capability.

## 3. Giả định UNVALIDATED và blocker vật lý

1. **Coupon tấm đơn 3 chốt** (phiếu `kit/measurements/B16_single_plate_coupon.csv`):
   - nghiêng 0, 12, 13,42, 18, 19,95 và 25°;
   - đo góc nghiêng thực, chiều cao, độ ăn khớp, độ che giấu và lực ép.
   - Ở 25°, kết quả kỳ vọng là **thất bại**. Ghi lại cách thất bại.
2. **Dịch tâm A/B sau khi lắp rib** (phiếu `kit/measurements/A20_rib_centre_shift.csv`). Dùng để thay `rib_centering_error = 0`.
3. Mẫu nhỏ (n < 30): min/max **không** được dùng làm dung sai bảo đảm. Phải dùng cận thống kê có khoảng tin cậy.
4. Tiếp xúc, ứng suất và retention vẫn là sàng lọc giải tích (contact_mechanics FAIL, retention UNVALIDATED).
5. Mô hình tấm cứng, tiếp xúc điểm và mô-men tại chốt: UNVALIDATED.

**Không có tham số cơ khí nào được bịa thêm trong R5.**

## 4. Kết quả test

`reports/r5/pytest.log`: **286 passed / 5 failed** (R4: 266 / 6).

| test fail | loại | lý do |
|---|---|---|
| `test_pipeline.py::test_no_errors[portrait_voronoi, cat_triangles, geometric_quads, slivers]` | legacy | Còn lỗi bearing_contour / gap-too-large thật (mục 2). Giữ nguyên |
| `test_r4.py::test_product_tilt_capability_meets_requested_25deg` | product | Hợp cửa sổ là [0; 13,42] ∪ [17,21; 19,95], không chứa 25°. Yêu cầu không đổi |

Test mới: `tests/test_r5.py`, 19/19 pass.

Các thay đổi so với R4:
- `test_independent_collision_recheck[cat_triangles]` giờ **pass**. Thiết kế cat_triangles đổi do planner theo hợp cửa sổ (tilt max 10,62 → 11,1), và chồng lấn worst-case cũ không còn. Test không bị sửa.
- 5 lỗi setup gặp trong lần chạy đầu (`TypeError: Plane is not JSON serializable`, do `meta["art_planes"]` mới thêm) đã được sửa bằng cách lưu dict.

## 5. Việc tiếp theo (theo thứ tự ưu tiên)

1. **P0:**
   - Lỗi `bearing_contour_ok` do lỗ phải nới thêm vì stretch. Cần chọn lại vị trí hoặc phần đế chốt (không nới dung sai).
   - `gap-too-large`.
2. **Đo coupon vật lý** (mục 3) trước mọi tuyên bố.
3. **Cận dưới hoặc chứng chỉ thật cho DESIGN_INFEASIBLE.** Một pose thực vi phạm, tìm bằng oracle Lagrange.
4. **P1 hình học** chỉ khi P0 xong.
