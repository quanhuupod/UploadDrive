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

TABLE_PLACEHOLDER

## 3. Blocker còn mở
BLOCKERS_PLACEHOLDER

## 4. Giả định chưa đo vật lý
- Mọi dung sai trong `ToleranceProfile`, đặc biệt `base_flatness` ±0,2, vì chưa có bản đồ Z.
- `base_local_slope`: chưa biết.
- Độ cứng của chốt (giả định bằng nhau trong cách đóng "đàn hồi").
- Lực ép 20 N.
- Ứng suất chảy PETG 45 MPa; ngưỡng rạn PMMA 15 MPa.
- rib_crush_max; lực giữ; từ biến; lão hoá.
- Độ khít thật của lỗ chốt khoá; vị trí chốt khoá khi in.
