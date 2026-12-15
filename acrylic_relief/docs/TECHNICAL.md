# Core Engine – 3D Acrylic Low‑Poly Art Generator
## Tài liệu kỹ thuật (Module A: 3D Geometry Engine · Module B: Mounting System Generator)

Phiên bản prototype 0.1 – đơn vị **mm** trong toàn hệ thống.
Hệ trục: X sang phải, Y lên trên (theo ảnh), Z hướng về người xem; **z = 0 là mặt trên của tấm nền**.

> **Trạng thái:** mọi kết luận trong tài liệu này đã được **kiểm chứng bằng phần mềm** (107 test tự động + bộ kiểm tra va chạm trên khối đặc).
> **Chưa có kiểm chứng vật lý.** Không tuyên bố sẵn sàng sản xuất hàng loạt. Mục 9 liệt kê chính xác cái gì đã/ chưa kiểm chứng và kế hoạch thử mẫu.

---

> **Cập nhật P0/P1:** các mục §4.3–4.5, §5, §7, §9, §10 dưới đây mô tả v0.1 (tag `baseline-v0.1`).
> Thiết kế hiện hành (chốt single-tier, lỗ A/B/C, engine dung sai, ứng suất, đường lắp, kit thử vật lý)
> và số liệu trước/sau nằm trong [`P0_FIX_REPORT.md`](P0_FIX_REPORT.md) và [`R2_FIX_REPORT.md`](R2_FIX_REPORT.md) (vòng 2: worst case, cổng phát hành, Hertz elip, cân bằng treo tường, poka-yoke); khi khác nhau thì R2 có hiệu lực. Vòng 3 ([`R3_FIX_REPORT.md`](R3_FIX_REPORT.md): mô hình flatness/XY→Z, giới hạn nghiêng liên tục, bảng engagement Ø9, phần dư xoay trong đa diện tư thế, cân bằng 6 phương trình, dụng cụ ép −Z, poka-yoke đủ SKU) thay thế R2 ở những điểm khác nhau. Vòng 4 ([`R4_FIX_REPORT.md`](R4_FIX_REPORT.md): hai ngưỡng engagement/hidden độc lập, cửa sổ nghiêng chính xác và khả năng nghiêng liên tục từ 0, cận xoay Ω độc lập, độ giãn khi đổi mặt phẳng, các trường hợp độ cứng, chồng lấn mỏng chưa phân giải, mô hình lực ép, ngân sách khe khóa theo bán kính, ablation E0–E6) thay thế R3 ở những điểm khác nhau. Vòng 5 ([`R5_FIX_REPORT.md`](R5_FIX_REPORT.md): cận Rodrigues cho độ giãn, điểm bất động được chứng nhận, cận Ω toàn cục, tách art gốc/mục tiêu/thực tế với hợp cửa sổ nghiêng, cơ cấu theo hạng ma trận, phân lớp đường nối, ablation đóng băng và sinh lại có hash) thay thế R4 ở những điểm khác nhau.

## 1. Phân tích video (bằng chứng → suy luận)

Video dài 48,6 s, 1080×1920. Tôi trích khung hình 1 fps và các khung cận cảnh ở giây 7,5 · 9,5 · 11 · 12,5 · 19,5 · 20,5 · 21,5.

| # | Quan sát trực tiếp | Mức chắc chắn | Hệ quả kỹ thuật |
|---|---|---|---|
| 1 | Tấm nền **mica trong suốt** (~5 mm), khắc laser chữ "SPARK STACK DOOM Limited Edition", "THIS SIDE UP" | Chắc chắn | Tấm nền cắt/khắc laser được; có mặt trên/dưới xác định |
| 2 | Trên tấm nền có **hai rãnh dài nằm ngang** | Chắc chắn thấy; công dụng là suy luận | Có thể là rãnh treo (French cleat / thanh treo) |
| 3 | Chốt **trong mờ, dạng bậc (nhiều tầng đường kính giảm dần lên trên)**, có vân lớp → nhiều khả năng in resin/ép phun | Hình dạng bậc: chắc chắn. Vật liệu: suy luận | Một chốt trục đối xứng, không cần chống xoay |
| 4 | Chốt **cắm thẳng đứng** vào lỗ tròn trên tấm nền, **tất cả chốt cắm trước**, rồi mới lắp mảnh | Chắc chắn (giây 9,5) | Chốt luôn thẳng đứng; góc nghiêng KHÔNG đến từ đầu chốt nghiêng |
| 5 | Chiều dài chốt khác nhau | Chắc chắn | Có nhiều cỡ chiều cao |
| 6 | Mảnh mica **màu đục**, dày ~3 mm, còn giấy bảo vệ, **số thứ tự in trên giấy** ("104", "B3") | Chắc chắn | Nhãn trên giấy film, không cần khắc |
| 7 | Mỗi mảnh có **2–4 lỗ nhỏ** | Chắc chắn | Lỗ định vị trên chốt |
| 8 | Mảnh được thả xuống theo trục chốt, **dừng ở một bậc**; người lắp dùng **ống trong suốt ấn mảnh xuống** | Chắc chắn thấy; cơ chế dừng: suy luận mạnh | Bậc của chốt = gối đỡ; lắp ép nhẹ |
| 9 | Đoạn chốt phía trên mảnh **nhỏ hơn** đoạn phía dưới (giây 21,5) | Chắc chắn | Lỗ đi qua tầng trên, tựa lên vai tầng dưới → **kích thước lỗ chọn độ cao** |
| 10 | Mảnh **chồng lấp** lên nhau thành nhiều lớp, không phải ghép khít phẳng | Chắc chắn | Sản phẩm gốc dùng chồng lớp (shingle), không phải ghép mép |
| 11 | Các mảnh **nghiêng** dù chốt thẳng đứng | Chắc chắn | Nghiêng tạo bởi **chênh độ cao giữa các chốt** của cùng một mảnh |
| 12 | Có đoạn chốt có vẻ đi xuyên qua nhiều mảnh | Không chắc | Có thể dùng chung chốt – không giả định |
| 13 | Tranh treo tường, nhìn nghiêng thấy rõ độ nổi | Chắc chắn | Cần giữ mảnh khi trục chốt nằm ngang |

**Không suy ra được từ video:** dung sai, vật liệu chính xác của chốt, lực ép, có dùng keo hay không, cách giữ mảnh khi treo (ép chặt hay keo).

## 2. Các giả định kỹ thuật sai / rủi ro trong đề bài và cách xử lý

1. **"Chốt có đầu nghiêng để giữ góc"** – không cần và không nên. Mặt phẳng được xác định bởi **3 điểm tựa ở 3 độ cao**. Chốt trục đối xứng ⇒ không cần chống xoay, không cần chủng loại theo góc. Video cũng làm như vậy.
2. **"Lỗ tròn cho chốt thẳng đứng xuyên qua tấm nghiêng"** – sai. Lỗ cắt laser vuông góc với tấm; khi tấm nghiêng θ, lối thông theo phương đứng hẹp lại `t·sinθ` theo hướng dốc. Lỗ tròn đủ rộng sẽ lỏng ngang ±0,9 mm ở 25°. Giải pháp: **lỗ elip** tính chính xác (mục 4.3), cho khe hở bằng nhau theo mọi hướng.
3. **"Mảnh tựa lên vai chốt tại mép lỗ"** – sai. Với tấm nghiêng, mặt dưới chạm **mép ngoài của vai** ở phía dốc xuống. Công thức tựa phải dùng bán kính vai, không phải bán kính lỗ.
4. **"Lấy đa giác ảnh cắt laser"** – sai (đã biết). Đường cắt = trải phẳng chính xác của mặt trên trong hệ toạ độ tấm; kích thước theo hướng dốc lớn hơn 1/cosθ.
5. **"Không va chạm" và "không có khe hở" mâu thuẫn** khi ghép mép các tấm nghiêng: thể tích tấm nghiêng lấn ra ngoài mép trên một đoạn `t·sinθ`. Phải có **đường ron (seam)** 0,5–1,5 mm, hoặc chồng lớp. Prototype dùng ron, kiểm soát `khe nhìn thấy lớn nhất ≤ 2,5 mm`.
6. **"Một đa giác = một mảnh"** – với 3 chốt, mặt bích 8 mm và mép an toàn 2,5 mm, một mảnh cần diện tích tối thiểu ~600–800 mm² trong khổ 150 mm. Tam giác nhỏ phải **gộp** (đôi khi đổi màu nhìn thấy) – xem kết quả `cat_triangles`. Đây là ràng buộc mà module AI sinh low‑poly sau này **phải biết** (kích thước đa giác tối thiểu).
7. **Độ cao liên tục** – chốt tiêu chuẩn chỉ cho độ cao rời rạc (1 mm). Hình học phải được **giải lại** theo vai chốt, không làm tròn rồi hy vọng khớp.
8. **Màu** – mica màu có bảng màu hữu hạn; ảnh low‑poly có hàng trăm sắc. Cần lượng tử hoá về bảng màu mica (module phân màu sau).
9. **Depth Anything** – chỉ checkpoint **Small (Apache‑2.0)** dùng thương mại được; Base/Large/Giant là **CC‑BY‑NC‑4.0** (cấm thương mại).
10. **Treo tường** – khi treo, trục chốt nằm ngang; trọng lực không còn ép mảnh lên vai. Cần cơ chế giữ dọc trục (gân ép / keo). Phần mềm chỉ tính được lực cần, không chứng minh được lực ép thực.

## 3. So sánh kiến trúc

### 3.1 Tạo khối 3D (A1)

| Phương pháp | Ưu | Nhược | Dùng trong prototype |
|---|---|---|---|
| Depth map có sẵn | Đơn giản | Cần nguồn depth | Có (`elevation.method="depth_map"`, nhận PNG) |
| Monocular depth (MiDaS, Depth Anything) | Độ sâu "thật" từ ảnh chân dung | Độ sâu thật của khuôn mặt rất nông/phẳng → hiệu ứng nổi kém; license; cần GPU | Ngoài phạm vi; nạp kết quả qua PNG. Chỉ dùng **DA‑V2 Small** nếu thương mại |
| Surface normal estimation | Cho trực tiếp góc nghiêng từng mặt | Pháp tuyến thực ≠ nghiêng nghệ thuật; mặt cạnh nhau không liên tục | Không (ghi nhận để nghiên cứu) |
| Procedural elevation (vòm + độ sáng + nhiễu) | Kiểm soát nghệ thuật, nhanh, không cần AI | Không "đúng" giải phẫu | **Có, mặc định** |
| **Constrained mesh optimization** | Tối ưu đồng thời nghệ thuật + sản xuất | Phức tạp | **Có – dạng rời rạc**: gán độ cao cho **đỉnh**, fit mặt phẳng cho từng đa giác, rồi giải lại theo vai chốt + kiểm tra va chạm + sửa lặp |

Lý do gán độ cao cho đỉnh: các đa giác chung đỉnh ⇒ bề mặt đa diện liên tục ⇒ hai mảnh cạnh nhau gặp nhau ở cùng độ cao tại cạnh chung (bậc thấy được nhỏ nhất), góc nghiêng thay đổi tự nhiên giữa các mảnh (hiệu ứng "pha lê").

### 3.2 Phối hợp A ↔ B

| Kiến trúc | Đánh giá |
|---|---|
| A rồi B độc lập | Bị cấm trong đề – và thực tế hỏng: mặt phẳng tự do không đặt được lên chốt chuẩn |
| Tối ưu toàn cục (MIQP: độ cao nguyên × va chạm) | Đúng lý thuyết, khó debug, chậm, phụ thuộc solver thương mại |
| **Đồng thiết kế theo vòng lặp (chọn)** | Nghệ thuật đề xuất mặt phẳng → **chốt định nghĩa mặt phẳng** (chọn tổ hợp vai gần nhất thoả ràng buộc, giải chính xác) → offset mép → kiểm tra khối đặc → sửa cục bộ → lặp |

## 4. Module A – mô hình hình học

### 4.1 Mặt phẳng và hệ toạ độ tấm
Mặt trên: `z = zc + gx(x−cx) + gy(y−cy)`; pháp tuyến `n = (−gx,−gy,1)/‖·‖`; góc nghiêng `θ = atan‖g‖`.
Hệ tấm: `U = norm(1,0,gx)`, `N = n`, `V = N×U` (trực chuẩn, thuận tay phải ⇒ file cắt không bị lật gương).
Toạ độ `(u,v) = ((P−P0)·U, (P−P0)·V)` là **phép đẳng cự** của mặt phẳng ⇒ mọi khoảng cách giữa các đỉnh 3D được bảo toàn trong file cắt (test: sai số < 1e‑9 mm; diện tích cắt × cosθ = diện tích hình chiếu).

### 4.2 Đồng phẳng (A2)
Đa giác > 3 đỉnh: fit mặt phẳng bình phương tối thiểu theo độ cao mục tiêu của đỉnh.
- Phần dư ≤ `coplanar_tol` (0,6 mm): giữ nguyên.
- Phần dư ≤ `split_tol` (2,5 mm): **điều chỉnh hình học** – nâng các đỉnh lên mặt phẳng fit (tấm vẫn phẳng tuyệt đối; ghi chú vào báo cáo).
- Lớn hơn: **chia đa giác** theo đường chéo nằm trong cho phần dư nhỏ nhất, đệ quy.
Mảnh sản xuất luôn là tấm phẳng theo cấu trúc dữ liệu (đỉnh 3D được *sinh ra* từ mặt phẳng), test kiểm tra lại.

### 4.3 Lỗ elip và điểm tựa (cốt lõi của A↔B)
Chốt bán kính tầng đi qua `R_pass`, khe hở `c`; `ρ = R_pass + c`; `s = t·sinθ/2`.
Lỗ cắt trong hệ tấm là elip:
```
A = (ρ + s) / cosθ      (theo hướng dốc)
B = sqrt(ρ (ρ + s))     (ngang dốc)
```
Tâm lỗ trên mặt trên lệch khỏi trục chốt `+(t/2)·n_xy` (về phía dốc xuống).
*Chứng minh ngắn:* hình chiếu đứng của lỗ trên mặt trên và mặt dưới là hai elip bán trục `(ρ+s, B)` lệch nhau ±s. Điều kiện chứa đường tròn bán kính ρ: `B² ≥ ρ(1−c)(ρ+s)²/(ρ(1−c)+2s)` với mọi c=cosφ, cực đại tại c=−1 ⇒ `B² = ρ(ρ+s)`. Test kiểm chứng với 24 tổ hợp góc/hướng.

Điểm tựa: mặt dưới chạm **mép ngoài vai tầng j** ở phía dốc xuống:
```
bottom_z( axis + R_seat · d_downhill ) = z_seat
```
Mép lỗ phía dốc xuống nằm cách trục đúng ρ, nên phần vai đỡ còn lại `R_seat − ρ ≥ min_bearing` – điều kiện **độc lập với góc nghiêng**, kiểm tra một lần cho cả thư viện chốt.

### 4.4 Snap độ cao (A ↔ B3)
Với 3 chốt: mỗi chốt lấy 3 vai gần nhất với độ cao yêu cầu (27 tổ hợp). Với mỗi tổ hợp giải **mặt phẳng đi qua đúng 3 điểm tựa** (lặp điểm cố định vì điểm tựa phụ thuộc hướng dốc). Chọn tổ hợp có RMS sai lệch so với mặt nghệ thuật nhỏ nhất, thoả `θ ≤ θmax`, đáy ≥ `h_min`, đỉnh ≤ `h_max`. Kết quả: sai số tựa < 1e‑9 mm; RMS lệch nghệ thuật trung bình ~0,43 mm, tối đa 0,75 mm.

### 4.5 Ron mép và va chạm (A4)
Mỗi cạnh lùi vào `seam/2 + max(0, −t·n_xy·o_e)` (phần thể tích lấn ra do nghiêng), cạnh biên chỉ lùi phần lấn. Sau đó **nới lỏng** từng cạnh về `seam/2` nếu kiểm tra khối đặc cho phép (giảm khe nhìn thấy).

Kiểm tra trên **khối đặc chính xác** (manifold3d + FCL), gồm cả độ dày và lỗ:

| Kiểm tra | Ngưỡng mặc định |
|---|---|
| mảnh–mảnh giao nhau / khe 3D quá nhỏ | < 0,4 mm |
| chốt–mảnh không phải của nó | < 0,3 mm |
| chốt–chốt (mặt bích) | XY ≥ bích + 1 mm; 3D < 0,3 mm |
| chốt–mảnh của nó: hạ chốt 0,01 mm phải **không** giao (lỗ đủ lớn) và cách ≤ 0,06 mm (**thực sự tựa**) | |
| khe nhìn thấy lớn nhất (đường tròn nội tiếp lớn nhất của vùng hở) | > 2,5 mm |
| mảnh bị che (chính diện < 50%, xiên 55° < 15%) | |
| mảnh quá nhỏ để đặt chốt | gộp tự động / báo lỗi |
| mép lỗ–mép mảnh | < 2,5 mm |
| trình tự lắp (DAG thả thẳng đứng, chu trình = không lắp được) | |
| đầu chốt nhô lên mặt nhìn thấy | cảnh báo |
| ổn định khi lắp nằm ngang (trọng tâm trong tam giác tựa) | cảnh báo |

Đa giác hình trụ chốt dùng **đa giác ngoại tiếp** (bảo thủ), lỗ cắt cũng ngoại tiếp. Có test âm (cố ý gây va chạm / thu nhỏ lỗ) để chứng minh bộ kiểm tra phát hiện lỗi.

Sửa tự động: lùi cạnh chung (+0,25 mm/vòng), khoét lỗ thông cho chốt đi xuyên, đặt lại chốt với lề lớn hơn nếu mép lỗ mỏng, gộp mảnh nhỏ (ưu tiên hàng xóm cùng màu, cạnh chung dài nhất).

## 5. Module B – hệ thống chốt

### 5.1 So sánh phương án (1–5, 5 = tốt)

| Phương án | Ổn định | Chính xác | Chống xoay | Giữ góc | Chi phí | Tốc độ lắp | Bền | Tháo lắp | Dùng chung | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| Chốt đầu nghiêng | 3 | 3 | 1 (cần khoá xoay) | 4 | 2 | 2 | 4 | 3 | 1 | SKU = góc × hướng × cao ⇒ bùng nổ |
| Khớp cầu | 2 | 2 | 1 | 2 (phải chỉnh tay) | 1 | 1 | 2 | 3 | 5 | Không lặp lại được |
| Chốt chống xoay (D‑flat, then) | 4 | 4 | 5 | – | 3 | 3 | 4 | 3 | 3 | Chỉ cần khi chốt không đối xứng |
| Snap‑fit | 4 | 3 | – | – | 3 | 5 | 2 (mỏi, nứt mica) | 2 | 4 | Dùng cho chân chốt vào nền |
| Góc cố định (bộ góc chuẩn) | 3 | 4 | 1 | 3 (lượng tử góc) | 2 | 3 | 4 | 3 | 2 | |
| Chỉnh góc được | 2 | 2 | 2 | 2 | 1 | 1 | 2 | 4 | 5 | Không phù hợp DIY |
| Giá đỡ nhiều điểm (theo đơn) | 5 | 5 | 5 | 5 | 1 | 4 | 4 | 3 | 1 | In riêng mỗi đơn, chậm |
| Chốt in 3D theo đơn | 4 | 3 | – | – | 3 | 3 | 3 | 3 | 1 | Hợp cho prototype |
| **Chốt bậc đối xứng trục, 3 điểm tựa, lỗ mã hoá độ cao (chọn)** | 4 | 4 | 5 (2–3 chốt/mảnh) | 4 (bởi chênh cao) | **5** | 4 | 4 | 3 | **5** | Có trong video; ép phun được |

### 5.2 Thư viện chốt tiêu chuẩn (mặc định, cấu hình được)
- Tầng: Ø 6,6 / 5,8 / 5,0 / 4,2 / 3,4 / 2,6 mm, bước 2 mm; vai đỡ 0,3 mm sau khe hở 0,1 mm.
- Thân (shank) 0/1/10/11/20/21 mm: hai họ lệch nhau 1 mm ⇒ **độ phân giải độ cao 1 mm, dải 3–32 mm, 30 loại**.
- Mã chốt `Hxx` = vai ở độ cao xx mm trên mặt nền. Mỗi mã thuộc một **SKU gốc** `SP‑S{thân}` (6 SKU); có thể in/đúc SKU gốc đủ tầng có rãnh bẻ.
- Đầu chốt giữ 1,8 mm của tầng đi qua (ẩn dưới mặt mica 2–3 mm), có vát dẫn hướng và **3 gân ép** (dôi 0,08 mm) để giữ khi treo.
- Chân cắm Ø 3,6 mm có xẻ rãnh, mặt bích Ø 8 × 1 mm.
- Một mẫu 23 mảnh dùng 10–12 loại; không cần thiết kế chốt theo đơn hàng.

Lựa chọn "số loại chốt ↔ độ phân giải": bỏ họ lệch 1 mm ⇒ 15 loại, độ phân giải 2 mm (sai lệch nghệ thuật tăng ~2×). Đổi bằng `pins.shank_lengths`.

### 5.3 Tải khi treo đứng (tính bằng phần mềm)
Mảnh nặng nhất 5,7 g; ứng suất uốn chân chốt ≤ 0,01 MPa (cho phép PETG 45/4 = 11 MPa) ⇒ **độ bền không phải vấn đề**. Lực giữ dọc trục cần ước tính ≤ 0,01 N/chốt. Vấn đề thực là **gân ép có giữ được lâu dài không (rão, PLA không nên dùng)** → cần thử vật lý.

### 5.4 Tấm nền (B4)
Mica trong 5 mm, lỗ Ø = chân + 0,05, kiểm tra vách giữa lỗ ≥ 3 mm, mép ≥ 4 mm, 2 lỗ treo dạng keyhole + vùng cấm cho đầu vít (va chạm với chốt/mảnh được kiểm tra). Khắc mã `Hxx` cạnh từng lỗ, tự tránh mặt bích; khắc "TOP". Lỗ tròn giống nhau (chốt trục đối xứng ⇒ không cần chống xoay).

## 6. Output (tất cả sinh từ một đối tượng `Design`)

| File | Nội dung |
|---|---|
| `pieces/NN.svg|dxf` | Đường cắt từng mảnh theo kích thước thật. Layer `CUT` (đã bù kerf: viền ngoài +k/2, lỗ −k/2), `CUT_NOMINAL` (biên thật, chỉ tham chiếu), `MARK_FILM` (số mảnh in lên giấy film) |
| `sheets/<màu>_n.svg|dxf` | Xếp mảnh theo màu trên tấm 300×200 (xếp kệ đơn giản; nesting thật để sau) |
| `base_plate.svg|dxf` | Tấm nền: lỗ, keyhole, khắc mã |
| `pins/Hxx.stl`, `pins/MASTER_SP-S*.stl`, `pins/print_plate.3mf` | Chốt (kín nước, kiểm tra trong test) |
| `assembly.glb` (+ `.obj` khi build) , `viewer.html` | Mô hình lắp ráp hoàn chỉnh |
| `design.json` | Dữ liệu gốc (độ chính xác đầy đủ) + dữ liệu dẫn xuất + báo cáo. Mỗi mảnh: id, đa giác 2D gốc, đỉnh 3D trên/dưới, vị trí (trọng tâm), góc Euler XYZ, pháp tuyến, độ dày, đường cắt, kích thước, lỗ, điểm gắn |
| `pieces.csv`, `pins.csv`, `bom.csv` | Danh sách mảnh, loại chốt, số lượng, kích thước |
| `assembly_map.svg` | Sơ đồ đánh số: mảnh, bước lắp, mã chốt tại từng vị trí |
| `report.md`, `preview.png` | Báo cáo kiểm chứng, ảnh xem nhanh |

`python -m acrylic_relief export design.json --out X` sinh lại **toàn bộ**; test xác nhận SVG giống từng byte, DXF giống từng toạ độ, phần dẫn xuất JSON giống hệt.

## 7. Kết quả trên bộ dữ liệu thử (150×150 mm, mica 3 mm)

| Bộ dữ liệu | Đa giác vào | Mảnh | Chốt | Loại chốt | Lỗi | Cảnh báo | Nghiêng max/TB (°) | Khe lớn nhất (mm) | Vách lỗ min (mm) | Gộp (đổi màu) | Không đồng phẳng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| portrait_voronoi | 24 | 23 | 69 | 12 | 0 | 0 | 12,0 / 6,9 | 1,34 | 2,72 | 2 (0) | 22 (điều chỉnh) |
| cat_triangles | 32 | 23 | 69 | 10 | 0 | 5 | 15,3 / 6,0 | 1,38 | 2,62 | 9 (4) | 0 |
| geometric_quads | 25 | 24 | 72 | 10 | 0 | 8 | 13,7 / 7,6 | 1,44 | 2,74 | 1 (1) | 15 |
| slivers (stress) | 27 | 24 | 72 | 12 | 0 | 5 | 13,1 / 6,7 | 1,50 | 2,53 | 5 (3) | 17 |
| calibration | 3 | 3 | 9 | 6 | 0 | 0 | 24,3 / 12,0 | (cố ý) | 3,50 | 0 | 0 |
| portrait mica 2 mm | 24 | 23 | 69 | 12 | 0 | 0 | 13,4 | 1,08 | – | – | – |

Cảnh báo duy nhất là "trọng tâm nằm ngoài tam giác tựa khi lắp nằm ngang" – mảnh vẫn đúng vị trí nhờ gân ép, nhưng cần kiểm tra tay.
Độ nổi mặc định khiêm tốn (nghiêng TB ~7°, cao 9–24 mm); tăng bằng `elevation.top_max`, `elevation.jitter`, `tilt_max_deg`.

## 8. Thư viện mã nguồn mở & giấy phép

| Thư viện | Dùng cho | Giấy phép | Thương mại |
|---|---|---|---|
| NumPy, SciPy | Đại số, Voronoi/Delaunay, bao lồi | BSD‑3 | OK |
| Shapely 2 | Đa giác 2D, offset, khe hở | BSD‑3 | OK |
| manifold3d | Khối đặc, boolean, đùn | Apache‑2.0 | OK |
| python‑fcl / FCL | Va chạm & khoảng cách lưới | BSD‑3 | OK |
| trimesh | GLB/OBJ/STL/3MF | MIT | OK |
| ezdxf | DXF | MIT | OK |
| NetworkX | Đồ thị trình tự lắp | BSD‑3 | OK |
| Matplotlib | Ảnh xem nhanh, chữ → đường | PSF‑style (Matplotlib License) | OK |
| (đề xuất) CadQuery | STEP cho ép phun chốt | Apache‑2.0 | OK |
| (đề xuất) Open3D | – không cần ở giai đoạn này | MIT | OK |
| Depth Anything V2 Small | depth map ngoài | Apache‑2.0 | OK |
| Depth Anything V2 Base/Large/Giant | – | CC‑BY‑NC‑4.0 | **Không** |

Không dùng thư viện bản quyền "copyleft" mạnh. Các thuật toán đặc thù (lỗ elip, giải tựa vai, snap độ cao, ron mép) được viết mới vì không tìm thấy thư viện nào giải đúng bài toán tấm phẳng tựa trên chốt bậc.

## 9. Trạng thái kiểm chứng

| Tiêu chí nghiệm thu | Phần mềm | Vật lý |
|---|---|---|
| Mảnh phẳng, cắt laser được | ✅ test | ⏳ |
| Kích thước file cắt = mô hình 3D | ✅ (đẳng cự 1e‑9; đọc lại DXF so cạnh) | ⏳ đo thước kẹp |
| Không va chạm | ✅ khối đặc FCL + test âm | ⏳ |
| Chốt giữ đúng vị trí & góc | ✅ tựa hình học (≤ 0,01 mm) | ⏳ phụ thuộc độ chính xác in |
| Lỗ tấm nền khớp chốt | ✅ cùng nguồn toạ độ | ⏳ độ chặt lắp ép |
| Trình tự lắp hợp lý | ✅ DAG | ⏳ không gian ngón tay chưa mô hình |
| Treo thẳng đứng | ✅ ứng suất, lực cần | ⏳ **lực giữ gân ép / rão** |
| Tạo lại từ JSON | ✅ byte‑identical | – |
| Không thiết kế chốt thủ công | ✅ 30 loại cố định | – |
| Test tự động, ≥ 3 bộ dữ liệu | ✅ 107 test, 5 bộ | – |

### Kế hoạch thử vật lý (trước khi làm tranh đầy đủ)
1. `examples/calibration`: in 9 chốt (Snapmaker U1, PETG, lớp 0,1 mm, đứng trên chân, có brim) + cắt 3 tấm nghiêng 0°/12°/24°.
2. Đo: Ø từng tầng (±0,05), độ cao vai (thước đo cao), lỗ cắt thực (đo kerf thực tế → cập nhật `kerf`).
3. Lắp, đo độ cao 4 góc mỗi tấm, so với `design.json` (`vertices_3d_top`). Chấp nhận ±0,3 mm.
4. Treo đứng 72 h, rung nhẹ, đo trôi. Nếu tuột: tăng `rib_interference` hoặc thêm giọt keo.
5. Cập nhật `hole_clearance`, `rib_interference`, `hole_fit` vào config → chạy lại test → mới cắt `portrait_voronoi`.
Khuyến nghị cho sản xuất: chốt resin SLA hoặc ép phun PC/PMMA (như video); FDM khó đạt vai đỡ 0,3 mm sắc cạnh.

## 10. Giới hạn hiện tại và bước tiếp theo
- Chỉ chế độ ghép mép có ron; chế độ chồng lớp (như video, che khe hở) là bước tiếp theo – bộ kiểm tra va chạm/trình tự lắp đã hỗ trợ chồng lớp.
- Chưa dùng chung một chốt cho nhiều mảnh (giảm số chốt khi mảnh nhỏ).
- Gộp mảnh có thể đổi màu nhìn thấy → module sinh low‑poly cần ràng buộc diện tích tối thiểu.
- Xếp tấm là xếp kệ đơn giản; nesting thật sau.
- Không mô hình hoá không gian ngón tay khi lắp và biến dạng đàn hồi.
