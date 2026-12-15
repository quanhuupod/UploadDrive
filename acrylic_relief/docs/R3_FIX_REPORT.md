# R3 — Báo cáo sửa lỗi theo "INDEPENDENT REVIEW ROUND 3"

> **Trạng thái tổng: KHÔNG PHÁT HÀNH.** Mọi dataset đều có cổng FAIL. Chưa có dữ liệu đo vật lý. Không có khẳng định production-ready.
>
> Nguyên tắc vòng này: không tăng dung sai, không nới mục tiêu chính xác, không bỏ test, không tự tạo số liệu.
>
> Baseline: commit `d8e4b6f`, test 211 passed / 4 failed. Bốn test FAIL là `test_no_errors[...]` (gap worst case). Chúng được giữ nguyên.
>
> Rollback: tag `r2-checkpoint` = d8e4b6f. Tag này chỉ có ở máy local vì proxy không cho push tag; commit d8e4b6f vẫn nằm trên branch.

## 0. Quy trình
1. Đối chiếu từng phát hiện với source tại d8e4b6f: file, hàm, dòng.
2. Kết luận theo ba loại: đúng, đúng một phần, sai. Mỗi kết luận có phản ví dụ hoặc chứng minh.
3. Sửa các P0 đã xác nhận.
4. Viết test có oracle độc lập trong `tests/test_r3.py` (31 test).
5. Chạy lại 5 dataset với profile mặc định và profile độ nhạy. Kết quả ở `reports/r3/`.

## 1. Kết luận từng phát hiện

Ký hiệu: ✅ đúng, đã sửa · ⚠ đúng một phần · ❌ sai (có chứng minh).

### #3 Flatness và mô hình Z — ✅
- **Vị trí:** `worstcase.seat_dz_worst` (d8e4b6f).
- **Lỗi:** công thức dùng `2·flatness·span/L`, tức giả định tấm nền cong đều như một cung. Phản ví dụ của reviewer đúng: L = 150, f = ±0,2, nhịp 10 mm cho 0,0267 mm, trong khi hai điểm đỡ thật có thể lệch nhau 0,4 mm.
- **Sửa:**
  - `base_flatness` được định nghĩa rõ là cận ± của mọi điểm quanh mặt phẳng danh nghĩa (đỉnh–đáy 2f).
  - Mỗi điểm tựa được dịch độc lập ±f. Các tổ hợp dấu cho chênh lệch 2f.
  - Chỉ khi có `tolerances.base_local_slope` **đo được** mới dùng min(f, độ dốc·nhịp/2). Mặc định là None, nghĩa là chưa biết.
  - Bỏ số hạng "common-mode" cộng riêng vào cao độ, vì flatness đã nằm trong dz. Giữ nó sẽ thành đếm hai lần.
- **Ghép XY → Z (mới):** trục chốt lệch ngang δ thì cao độ tấm tại điểm tựa lệch q·δ. Với 32 mm × tan 0,3° = 0,1676 mm và độ dốc 25°, lệch là **0,0782 mm**. Plane solver dùng trục danh nghĩa nên số hạng này không bị đếm hai lần. Cánh tay đòn lấy đến **độ cao vai** (điểm tiếp xúc), không đến đỉnh chốt.
- **2³ tổ hợp dấu là chính xác.** Chứng minh nằm trong docstring `tilt_height_error`:
  - d = A⁻¹·(dz⊙s) tuyến tính, nên ảnh của hộp dung sai là một hình hộp xiên.
  - |dh| là hàm lồi.
  - Góc nghiêng có tập mức dưới là phần trong một conic (lồi), tức là hàm quasi-convex.
  - Do đó cực đại của cả hai nằm ở đỉnh.
- **Test:** `test_r3_3_*`, oracle là phản ví dụ hình học, độ dốc cục bộ đo được, ghép XY→Z, và lưới dày 41³ điểm.

### #4 Engagement sau khi tăng vai lên Ø9 — ⚠, tìm thêm một lỗi thật
- Con số **0,035 mm đúng** cho đầu 3,2 mm ở 25°: Rc = 4,3845, hidden = 1,297.
- Tuy vậy engine ở d8e4b6f **chọn đầu 4,0 mm** khi ở 25° (worst case: engagement 0,433, hidden 0,017). Giới hạn 25° cũng đã được tính với vai Ø9 (`worst_head` lấy `lib.seat_radius`). Vì vậy kết luận "dùng max tilt của Ø8 cho Ø9" là sai.
- **Lỗi thật** tìm ra khi xuất bảng SKU (`worstcase.sku_tilt_table`, `reports/r3/sku_tilt_table_*.csv`):
  - Mỗi đầu chốt chỉ đạt trong một **cửa sổ** góc. Với mica 3 mm worst case: A 0–13,4°, B 11,8–19,9°, C 24,8–25,95°.
  - Giữa **19,9° và 24,8° không đầu nào đạt**.
  - `worst_tilt_max` cũ trả 25°, vì nó lấy góc lớn nhất có ít nhất một đầu đạt.
  - Sửa: lấy khoảng **liên tục từ 0** → giới hạn mica 3 mm giảm từ 25° xuống **19,9°**.
- **Mica 2 mm:**
  - Với đầu mặc định 2,4/3,2/4,0: không khả thi ở **bất kỳ góc nào** (test). Điều kiện cần ở 25°: 2·sec25° − 3,6·tan25° − 0,3 = 0,228 < 0,3.
  - Cấu hình `prototype_150_t2` (đầu 1,2/1,5/1,8): khoảng 0–8,2°.
- **Điều kiện cần (h triệt tiêu):** e_dùng_được + hidden = t·secθ − 2rh·tanθ − ch ≥ engage_min (vì hidden ≥ 0). Công thức "≥ 0,6 + chamfer" của reviewer tương ứng với yêu cầu hidden ≥ 0,3, không có trong đặc tả. Tôi giữ đặc tả, không nới cũng không siết.
- **Đơn điệu từng biến** (chứng minh trong `sku_tilt_table`, có test sai phân hữu hạn): ∂e/∂rf ≥ 0, ∂e/∂θ < 0, ∂hidden/∂θ > 0, ∂hidden/∂rf ≤ 0, các biến còn lại tuyến tính. Vì vậy 2⁷ góc dung sai là chính xác.

### #5 Đa diện tư thế (pose polytope) — ⚠
- **Không dùng để chứng minh lắp được.** `pose_polytope` chỉ được gọi trong `piece_envelope` và chỉ để lấy cực đại (độ rơ, closure). Phép kiểm lắp dùng need/bearing trên đường bao thật.
- Phản ví dụ của reviewer chỉ đúng khi đường nối hai tâm nằm **giữa** hai pháp tuyến lấy mẫu, ví dụ lệch 3,75°: mỗi đa giác nhô ra 0,00214 mm > 0,002/2. Theo đúng một pháp tuyến thì hai đa giác chỉ tiếp xúc. Test tái hiện trường hợp lệch 3,75°.
- Support của đĩa và stadium là chính xác; với ellipse thì lấy mẫu biên cộng sai số dây cung. Vì vậy tập half-plane là **tập bao ngoài** (test: mọi điểm của tập thật đều thoả, và cực đại vượt không quá 1/cos(π/48)).
- **Đã sửa:**
  - (a) Phần dư của phép xoay hữu hạn, ω²r/2, giờ nằm **trong** ràng buộc: support được nới thêm ω_max²·rᵢ/2 và lặp điểm bất động. Mọi tư thế phi tuyến thật vì thế nằm trong tập.
  - (b) Lỗi tiềm ẩn: khi `HalfspaceIntersection` ném ngoại lệ, code cũ trả X = 0, tức "không có chuyển động". Giờ nó dùng hộp an toàn và báo lỗi `tolerance-pose-unbounded`.
- Thành phần ngoài mặt phẳng được bao bởi H (dịch đứng, từ dz) và D (độ dày tấm + nghiêng × t). Thành phần trong mặt phẳng là M. Không có thành phần nào bị bỏ hay đếm hai lần.

### #6 Độ xuyên — ⚠
- Ở d8e4b6f, thể tích giao > VOL_EPS **luôn là lỗi**, bất kể bề dày PCA. Bề dày chỉ được dùng để **nâng** các mảnh mỏng thể tích nhỏ thành lỗi, không bao giờ để chấp nhận. Phản ví dụ khối 2 mm trong khối 10 mm: thể tích 8 mm³ → lỗi.
- Tên và tài liệu sai: `penetration_depth` thực chất là **bề dày giao**, không phải MTD (2 so với 6). Đã ghi rõ và có test.
- **Thêm:**
  - `collision.seat_signed_distance`: khoảng cách có dấu **giải tích** giữa xuyến bo vai và nửa không gian đáy tấm, không qua tessellation. Âm thì báo lỗi.
  - **Tinh chỉnh thích nghi cho bearing:** nếu kết quả cách ngưỡng trong khoảng 4× sai số tessellation thì tính lại với 2048 điểm. Giá trị báo cáo là giá trị đã tinh chỉnh.

### #7 Cơ học tiếp xúc — ⚠
- Engine **đã** dùng vai Ø9: `piece_mechanics` lấy `lib.seat_radius`, cho R2 = 10,375. Con số 9,19 chỉ là ca benchmark Ø8 trong test R2.
- Benchmark được giữ nguyên.
- **Thêm** `mechanics.contact_regime`, phân 5 chế độ:
  - vành phẳng (< 0,5°)
  - chuyển tiếp gần phẳng (a > 0,25·Rc)
  - ngoài phạm vi Hertz (a/R2 hoặc b/R1 > 0,1)
  - tiếp xúc mép lỗ (bearing < b)
  - đàn–dẻo (p0 > 1,6·Y)
- Ở các ca thực tế, phần lớn rơi vào **"ngoài phạm vi Hertz" và "đàn–dẻo"**, nên Hertz đàn hồi không áp dụng được. Trường hợp này phát cảnh báo `seat-contact-regime`, và cổng contact_mechanics vẫn **FAIL**.
- (1−2ν)/3·p0 chỉ là ước lượng.

### #8 Dụng cụ ép và hướng tải — ✅
- Phép kiểm đường lắp đã chứng minh là tịnh tiến −Z, nhưng dụng cụ ở d8e4b6f đặt theo pháp tuyến tấm. Ở 25°, một dụng cụ dài 40 mm nghiêng ra 16,9 mm.
- **Sửa:**
  - Mặc định `tool_axis = "vertical"`: đường lực −Z, đệm tự lựa nằm trên mặt nghiêng, thân trụ đứng. Swept volume của dụng cụ dùng đúng hình học này.
  - Tách lực: lực dọc F·cosθ, lực ngang **F·sinθ** (20 N ở 25° → 8,452 N), tính như tải ngang lên **một** chốt. Không dựa vào ma sát.
  - Kiểm bền chốt với giá trị sàng lọc ngắn hạn. Vượt thì phát cảnh báo `assembly-press-lateral`.
- Chế độ `normal` vẫn chọn được. Kit A13 đo cả hai hướng.

### #9 Poka-yoke — ✅, tìm thêm hai lỗi thiết kế
- Modulo 5 chỉ có 5 lớp. H12 và H17 trùng lớp (test). Đầu chốt (A/B/C) không được mã khoá.
- **Lỗi thêm 1:** với `key_clear` 0,15, chốt **của chính nó** không vào được ở worst case: lỗ nhỏ nhất 0,60 < chốt lớn nhất 0,675. Đặt khe danh nghĩa 0,25 mm (≥ 0,225). Đây là kích thước thiết kế, không phải dung sai.
- **Lỗi thêm 2:** hai lớp cách nhau 10° có thể lắp chéo ở worst case. Điều kiện để không lắp chéo: 2·3,6·sin(Δ/2) > 1,01 → Δ > 16,1°. Chọn bước **20°**, cho **8 lớp**.
- **Sửa:**
  - `pins.sku_key_map` gán lớp **theo từng thiết kế, cho đủ SKU** (cao độ vai **và** đầu chốt).
  - `sku_compat_matrix` tính ma trận lắp chéo ở bán kính worst case.
  - Nhiều hơn 8 SKU thì báo **PARTIAL** kèm danh sách cặp (`poka-yoke-partial`). Chốt không vào được lỗ của chính nó thì báo **lỗi**.
- **Đặt chốt:** bước đặt chốt giờ tính cả lỗ chốt khoá (mọi góc xoay): khoảng cách tới mép ≥ min_edge + key_r + bán kính lỗ khoá. min_edge giữ nguyên.

### #10 Seam / junction (P1) — ⚠
- `analysis.visible_gaps` đo **đường tròn nội tiếp lớn nhất** của vùng hở, nên nó **đã** đo chỗ giao ba mảnh. Test: 3 mảnh lệch nhau 120°, seam 2,2 mm → độ mở 2·2,2/√3 = 2,540 mm.
- Không giả định common-mode nào (test).
- **Chưa làm** trong R3 (ưu tiên P0): tối ưu closure trên miền tư thế chung, phân bổ seam bất đối xứng, tối ưu chỗ giao ba mảnh. Ghi là việc còn mở. Không có tối ưu nào làm giảm biên an toàn.

### #11 Cân bằng — ✅
- Ở d8e4b6f chỉ có 3 phương trình (ΣN, mômen quanh X, mômen quanh Y). X bị bỏ qua và **thiếu phương trình mômen quanh Z**: Σ(x·S − y·X) = W·x_com.
- **Sửa:** `wall_reactions_full` giải đủ 6 phương trình (bài toán siêu tĩnh), với các cách đóng sau:
  - **đàn hồi:** tấm cứng trên 3 lò xo bằng nhau. Oracle: nghiệm năng lượng nhỏ nhất.
  - **chia lực cắt cho trước:** (X, N) lấy nghiệm chuẩn nhỏ nhất.
- Mỗi đại lượng lấy max trên mọi cách đóng. Không coi trường hợp "một chốt chịu hết" là worst case. Phần dư của các phương trình khoảng 1e-15.

### #12 Kit — ✅
Thêm các bảng A10–A16, B11, B12 (bản đồ Z nền, độ phẳng cục bộ, độ nghiêng trục, lực–dịch chuyển theo −Z và theo pháp tuyến, vết tiếp xúc, nén đệm TPU, lắp chéo giữa các lô, poka-yoke đủ SKU, tư thế XYZ + xoay). Có thêm các chốt khoá theo lớp và các biến thể đầu của lớp 0. Mọi bảng đều trống.

### #13 Test — ✅
`tests/test_r3.py`: 31 test. Mỗi mục trong danh sách của reviewer có ít nhất một test.

## 2. Trước / sau (5 dataset)

### Mặc định (ToleranceProfile gốc)

| Dataset | Lỗi R2→R3 | Loại lỗi R3 | Khe rộng nhất mm R2→R3 | Tilt max ° | Sai số tilt worst ° R2→R3 | Sai số cao độ mm R2→R3 | Dịch chuyển pháp tuyến mm R2→R3 | SKU chốt | σ chốt max MPa R2→R3 |
|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | 1→1 | gap-too-large | 3.529→4.551 | 16.7→10.18 | 2.439→4.833 | 1.185→1.759 | 1.0515→1.9156 | 15→11 | 0.50338→0.56651 |
| cat_triangles | 2→1 | gap-too-large | 3.711→4.276 | 14.2→16.17 | 2.328→5.091 | 1.327→2.138 | 1.1765→2.2149 | 10→12 | 0.82423→0.82476 |
| geometric_quads | 1→1 | gap-too-large | 3.906→4.609 | 13.89→10.49 | 2.813→5.877 | 1.376→1.941 | 1.2797→2.1537 | 12→10 | 0.94873→1.84358 |
| slivers | 1→1 | gap-too-large | 4.492→5.033 | 14.46→16.06 | 2.541→5.067 | 1.445→1.857 | 1.3466→1.9917 | 13→12 | 0.94508→1.90696 |
| calibration | 0→0 | — | 8.776→8.776 | 17.75→17.75 | 1.158→1.985 | 1.222→1.598 | 1.0337→1.6261 | 6→6 | 0.94727→0.96903 |

**Cổng R3 (từng cổng độc lập):**

| Dataset | nominal_geometry | nominal_collision | worst_case_tolerance | assembly_feasibility | dimensional_accuracy | mechanical_screening | contact_mechanics | retention | physical_validation | production_release | overall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| cat_triangles | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| geometric_quads | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| slivers | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| calibration | PASS | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: dimensional_accuracy, contact_mechanics |

Cảnh báo R3: portrait_voronoi: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; cat_triangles: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; geometric_quads: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; slivers: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; calibration: assembly-press-lateral, base-hanging, flat-stability, seat-contact-regime, seat-contact-stress

### Độ nhạy (dung sai chặt, giả định)

| Dataset | Lỗi R2→R3 | Loại lỗi R3 | Khe rộng nhất mm R2→R3 | Tilt max ° | Sai số tilt worst ° R2→R3 | Sai số cao độ mm R2→R3 | Dịch chuyển pháp tuyến mm R2→R3 | SKU chốt | σ chốt max MPa R2→R3 |
|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | 2→0 | — | 1.78→2.206 | 13.08→13.94 | 1.018→2.249 | 0.549→0.777 | 0.4741→0.8537 | 11→16 | 0.65007→0.6933 |
| cat_triangles | 0→0 | — | 1.851→2.18 | 16.14→15.58 | 1.191→2.174 | 0.722→1.087 | 0.6462→1.1322 | 13→13 | 0.8612→0.86497 |
| geometric_quads | 0→1 | gap-too-large | 2.177→2.508 | 14.56→12.83 | 1.527→2.458 | 0.942→1.006 | 0.9163→1.083 | 13→13 | 0.59783→1.86481 |
| slivers | 2→1 | gap-too-large | 2.627→3.372 | 14.74→15.13 | 1.233→2.159 | 0.878→0.946 | 0.8288→1.0187 | 14→13 | 0.66853→1.87687 |
| calibration | 0→0 | — | 8.776→8.776 | 23.98→18.45 | 0.698→1.035 | 0.738→0.841 | 0.6196→0.852 | 7→7 | 1.06807→1.00087 |

**Cổng R3 (từng cổng độc lập):**

| Dataset | nominal_geometry | nominal_collision | worst_case_tolerance | assembly_feasibility | dimensional_accuracy | mechanical_screening | contact_mechanics | retention | physical_validation | production_release | overall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | PASS | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: dimensional_accuracy, contact_mechanics |
| cat_triangles | PASS | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: dimensional_accuracy, contact_mechanics |
| geometric_quads | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| slivers | FAIL | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |
| calibration | PASS | PASS | PASS | PASS | FAIL | PASS (screening, assumed data) | FAIL (analytical screening) | UNVALIDATED | NOT DONE | NOT RELEASED | FAIL: dimensional_accuracy, contact_mechanics |

Cảnh báo R3: portrait_voronoi: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; cat_triangles: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; geometric_quads: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; slivers: assembly-press-lateral, flat-stability, poka-yoke-partial, seat-contact-regime, seat-contact-stress; calibration: assembly-press-lateral, base-hanging, seat-contact-regime, seat-contact-stress

**Đọc bảng:**
- **Sai số nghiêng và cao độ worst-case tăng khoảng gấp đôi so với R2.** Đây là chủ đích, không phải hồi quy. Mô hình R2 đánh giá thấp flatness (dùng span/L) và bỏ qua ghép XY→Z. Mô hình R3 lấy ±f độc lập cho mỗi tiếp xúc, và cộng thêm q·δ do trục chốt nghiêng.
- Hệ quả: closure lớn hơn → seam lớn hơn → khe hở rộng nhất tăng ở profile mặc định. Ngoài ra, giới hạn nghiêng giảm từ 25° xuống 19,9°, nên bộ chọn mặt phẳng có ít không gian hơn.
- Theo yêu cầu, không có dung sai nào bị nới để kéo khe hở xuống.
- Profile độ nhạy:
  - portrait_voronoi: từ 2 lỗi xuống 0 lỗi. Lỗi base-edge của R2 đã được sửa bằng ràng buộc mép có tính lỗ khoá.
  - geometric_quads và slivers: còn `gap-too-large`, kích thước 2,51 và 3,37 mm, so với giới hạn của profile.
- Lỗi `tolerance-bearing_contour_ok` của cat_triangles ở R2 không còn. Hai thay đổi xảy ra cùng lúc: thiết kế thay đổi (giới hạn nghiêng và mô hình Z mới làm bộ đặt chốt chọn khác), và bearing được tinh chỉnh thích nghi. Vì vậy chưa tách được nguyên nhân nào loại bỏ lỗi. Ngưỡng 0,25 giữ nguyên. Test `test_r3` dùng 4096 điểm làm oracle cho bearing.
- σ chốt của geometric_quads và slivers tăng lên khoảng 1,9 MPa. Nguyên nhân là cân bằng 6 phương trình, có tính lực cắt X và trường hợp dồn cắt lên một chốt. Con số này vẫn là sàng lọc, dữ liệu vật liệu là giả định.
- Calibration: có 0 lỗi nhưng overall vẫn FAIL, vì dimensional_accuracy và contact_mechanics chưa đạt.
- `poka-yoke-partial`: cả 4 dataset nghệ thuật đều dùng hơn 8 SKU, nên khoá chỉ phân biệt được một phần.
- `assembly-press-lateral`: có ở cả 5 dataset. Lực ngang khi ép 20 N vượt giá trị sàng lọc ngắn hạn. Cần quy trình ép nhẹ hơn hoặc có đỡ, và phải đo (kit A13).


## 2b. Kết quả test
- Chạy đầy đủ sau khi sửa R3 (`reports/r3/pytest.log`): **241 passed, 5 failed**.
  - 4 test FAIL là 4 test cũ dự kiến FAIL: `test_no_errors[portrait_voronoi, cat_triangles, geometric_quads, slivers]`, do gap-too-large. Giữ nguyên.
  - Test FAIL thứ 5 là `test_p1.py::test_tilt_limit_derived_per_thickness`. Test này của R2 khẳng định giới hạn nghiêng cho mica 3 mm là 25,0°, tức là mã hoá chính lỗi #4. Ở 22° không có đầu chốt nào đạt worst case.
  - Kỳ vọng của test được sửa thành khoảng liên tục từ 0 (19,9°). Kèm theo là phép kiểm độc lập bằng liệt kê góc dung sai: có đầu đạt ở t3 − 0,05°, và không đầu nào đạt ở 22°. Không có ngưỡng nào bị nới.
- Sau khi sửa: 242 passed, còn 4 test cũ FAIL.
- Một test R2 (`test_r2.py`, test dụng cụ ép) được chỉnh: dụng cụ trục pháp tuyến giờ được gọi tường minh `axis="normal"`, vì mặc định đã chuyển sang −Z.

## 3. Blocker còn mở
1. **Khe hở (nominal_geometry):** 4/5 dataset FAIL `gap-too-large` ở profile mặc định. Ở profile độ nhạy còn 2/5 dataset FAIL. Seam là hệ quả trực tiếp của closure worst-case. Chưa làm phần P1 #10 (tối ưu hướng tách trên miền tư thế chung, seam bất đối xứng, tối ưu giao ba mảnh), nên khoảng giảm seam có thể đạt mà không mất biên an toàn vẫn chưa biết.
2. **Độ chính xác kích thước:** sai số nghiêng worst-case khoảng 5° ở profile mặc định. Con số này chủ yếu do dung sai lỗ nền, độ nghiêng trục, flatness ±0,2 và ghép XY→Z. Cần đo thật: kit A10, A11, A12.
3. **Cơ học tiếp xúc:** Hertz không áp dụng được ở phần lớn trường hợp (ngoài phạm vi hoặc đàn–dẻo). Cần coupon vai Ø9 cứng, đệm TPU, nắp (kit A14, A15).
4. **Lực ngang khi ép:** vượt giá trị sàng lọc ở cả 5 dataset. Cần đo lực–dịch chuyển theo −Z và theo pháp tuyến (A13), và đánh giá dụng cụ tự lựa.
5. **Poka-yoke một phần:** nhiều hơn 8 SKU thì các lớp phải dùng chung. Đầu chốt không được mã khoá riêng khi hai SKU chung lớp. Cần thêm một chiều mã hoá (ví dụ hai chốt khoá) hoặc giới hạn số SKU trên mỗi thiết kế. Chưa làm.
6. **Mica 2 mm:** với đầu mặc định thì không khả thi ở bất kỳ góc nào. Với đầu ngắn thì chỉ đạt 0–8,2°.
7. **Bảng SKU dùng engage_min 0,3 và hidden ≥ 0 theo đặc tả.** Nếu muốn dùng điều kiện "0,6 + chamfer" của reviewer, cần quyết định thiết kế; giới hạn nghiêng khi đó sẽ thấp hơn nữa.
8. **4 test cũ `test_no_errors[...]`** vẫn FAIL vì gap-too-large. Giữ nguyên theo yêu cầu.

## 4. Giả định chưa đo vật lý
- Mọi dung sai trong `ToleranceProfile`, đặc biệt `base_flatness` ±0,2, vì chưa có bản đồ Z.
- `base_local_slope`: chưa biết.
- Độ cứng của chốt (giả định bằng nhau trong cách đóng "đàn hồi").
- Lực ép 20 N.
- Ứng suất chảy PETG 45 MPa; ngưỡng rạn PMMA 15 MPa.
- rib_crush_max; lực giữ; từ biến; lão hoá.
- Độ khít thật của lỗ chốt khoá; vị trí chốt khoá khi in.
