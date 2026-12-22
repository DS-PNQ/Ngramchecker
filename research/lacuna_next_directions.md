# Hướng tiếp theo: tra cứu Lacuna (2026-12-10)

Yêu cầu: dùng Lacuna cho ba hướng.
1. Hợp nhất kiến trúc (end-to-end integration).
2. Khắc phục điểm yếu của tìm kiếm hướng (C17).
3. Kiểm thử trên dữ liệu VIO thật và địa hình 3D.

> **Cập nhật 2026-12-22.** Từ khi viết ghi chú này: GeoAnchor đã được trích dẫn và so sánh trong paper; hướng thô (C19), sai số pitch/roll (C20), odometry thật từ ảnh (C21) và tự hiệu chuẩn camera (C22) đã chạy; flight 06 và 10 được thử lại ở C26 mà không cần hiệu chuẩn. Xem `lacuna_zero_shot_datasets.md` cho các kết nối và dataset mới.

Ghi chú này chỉ là tra cứu và đề xuất, chưa có thí nghiệm nào chạy. Mọi con số của bài khác lấy từ bản tóm tắt hoặc toàn văn trên Lacuna. Con số của ta lấy từ `paper/data/*.tex`.

---

## 0. Phát hiện quan trọng nhất: một bài rất gần với ta, trên cùng bộ dữ liệu

**Günel, "Knowing When You Do Not Know: Sequential Map-Anchored Visual Localization for GNSS-Denied UAV Flight"**, arXiv 2612.00042 (27/11/2026), mã nguồn GeoAnchor.
<https://lacuna.tiptreesystems.com/work/knowing-when-you-do-not-know-sequential-map>

Bài này dùng UAV-VisLoc, chạy trên 10 chuyến bay, và dùng bộ lọc hạt kết hợp đối sánh bản đồ với odometry thị giác. Ta chưa trích dẫn bài này; phải thêm vào phần liên quan của paper.

| | GeoAnchor | Ta (C15, bộ lọc) |
|---|---|---|
| Flight 03, trung vị | 8.35 m (bảng tự động; 6.20 m ở mục so sánh) | 5.9 m. Flight 03 là chuyến phát triển nên con số lạc quan. |
| Flight 04, trung vị | 15.44 m | 8.9 m (một seed, 99.9% trong 100 m) |
| Flight 01, trung vị | 22.51 m | chưa chạy bộ lọc C15 trên 01 |
| Odometry | **thật**: odometry thị giác giữa hai ảnh liên tiếp | **mô phỏng** từ quỹ đạo thật |
| Hướng (heading) | lấy từ IMU của dataset | yaw trong log (C15/C16); tìm kiếm hướng (C17) |
| Hiệu chuẩn | 20% đầu mỗi chuyến, đánh giá 80% còn lại | 24 ảnh đã biết vị trí, đánh giá mọi ảnh kể cả lúc khởi động lạnh |

Các giao thức khác nhau, nên đây không phải phép so sánh công bằng. Có bốn điểm đáng học từ bài này.

- **Odometry thật trên chính UAV-VisLoc là làm được.** Bài đo được VO đơn thuần trôi 2803 m sau 74 km (3.795%) trên flight 03. Paper của ta đang ghi "UAV-VisLoc has no image sequence dense enough for VIO"; câu này cần sửa hoặc làm rõ.
- **Tự hiệu chuẩn hướng từ phép khớp bản đồ.** Phần quay dư của mỗi phép khớp chính là sai số hướng. Độ lệch đo được là −1.93° và −7.08° trên hai chiều bay, đúng dấu hiệu nhiễu sắt từ cứng (hard-iron) của la bàn. Bù lại thì độ trôi giảm từ 3.795% xuống 0.865%. Điều này liên quan trực tiếp đến C17 (mục 2).
- **"Selectivity beats sensitivity".** RoMa tìm được 341 inlier ở chỗ sai, còn LoFTR tìm được 0. Với RoMa thì không có ngưỡng nào tách được đúng khỏi sai. Kết quả này củng cố cách ta hiệu chuẩn ngưỡng trên null (C15/C16/C18), và cảnh báo trước khi đổi sang matcher "mạnh hơn".
- **Dự báo khả năng triển khai.** Tỉ lệ khớp tại vị trí đúng tách chuyến bay chạy được khỏi chuyến bay hỏng (ρ = −0.764). Flight 06 chạy được (15 m), flight 10 hỏng (tỉ lệ khớp 13%). Ta loại cả 06 và 10 vì không hiệu chuẩn được camera; theo bài này, 06 là mục tiêu khả thi.

---

## 1. Hợp nhất kiến trúc (end-to-end integration)

**Hiện trạng của ta.** Các thành phần đang chạy ở các nhánh tách rời:
- Bộ lọc C15 dùng yaw trong log và VIO mô phỏng.
- Ảnh đơn C16 dùng ngưỡng kiểm soát lỗi.
- C17 tìm hướng, nhưng chỉ cho ảnh đơn.
- Cổng C8/C12 và adapter C9/C13 thuộc pipeline thu nhỏ cũ.

Chưa có một hệ thống nào chạy tất cả cùng lúc trên một chuyến bay.

**Tài liệu liên quan (Lacuna).**
- **GeoAnchor** (2612.00042). Bộ lọc hạt có tiêm hạt theo phép đo (measurement-driven injection), tương tự re-anchoring của ta. Khi VO hỏng thì đi theo hướng quán tính. Mỗi khung hình trung bình 1.52 lần gọi matcher.
- **TACO**, Shore và cs., arXiv 2605.03315.
  <https://lacuna.tiptreesystems.com/work/taco-trajectory-aligning-cross-view-optimisation>
  IMU kích hoạt CVGL chỉ khi độ bất định vượt ngưỡng (camera chạy 5–10% thời gian). Có cổng sai lệch yaw so với la bàn và nhiễu dị hướng trong UKF. Bài này dành cho xe mặt đất; tác giả nêu UAV 6-DoF là việc tương lai.
- **ObliqueLoc**, Liu và cs., arXiv 2612.04930.
  <https://lacuna.tiptreesystems.com/work/obliqueloc-continuous-oblique-view-uav-geo-localization>
  EKF lan truyền độ bất định, dùng nó để chọn vùng tìm kiếm trên bản đồ, và có cổng NIS loại phép đo ngoại lai.
- **PiLoT**, Cheng và cs., CVPR 2026.
  <https://lacuna.tiptreesystems.com/work/pilot-neural-pixel-to-3d-registration-for-uav>
  Hai luồng chạy song song: render và định vị. Đạt 28 FPS trên Jetson Orin, nhưng cần lưới 3D.
- **RaLL** (2022) là một ví dụ "end-to-end khả vi": mô hình đo khả vi trong bộ lọc.

**Đề xuất: hợp nhất ở mức hệ thống, không huấn luyện khả vi end-to-end.** Có ba lý do.
1. Đóng góp chính của ta là kiểm soát lỗi: ngưỡng hiệu chuẩn trên null và các đảm bảo đã chứng minh trong Lean. Phần này không khả vi, và gradient sẽ phá vỡ tính hợp lệ của hiệu chuẩn.
2. Mỗi chuyến bay chỉ có vài trăm ảnh.
3. GeoAnchor cho thấy cái quyết định độ chính xác là khả năng từ chối của matcher, không phải độ nhạy.

Kiến trúc hợp nhất đề xuất ("chưa đánh số"; tên C19 nay dùng cho thử nghiệm tiên nghiệm hướng thô, [`prereg_c19.md`](prereg_c19.md)):
- **Trạng thái:** (x, y, b_h, s), trong đó b_h là độ lệch hướng (bias) thay đổi chậm, s là sai số tỉ lệ của odometry.
- **Lan truyền:** dùng odometry thật (mục 3a).
- **Chế độ TRACK:** đăng ký cục bộ quanh ước lượng hiện tại, với ngưỡng C16 của bán kính tương ứng. Góc quay của phép đăng ký cập nhật b_h, theo cách tự hiệu chuẩn của GeoAnchor.
- **Chế độ LOST:** phục hồi có kiểm chứng.
  - Nếu ước lượng b_h còn đáng tin, dùng yaw đã bù.
  - Nếu không, dùng tìm kiếm hướng C17, với ngưỡng C18 và ngân sách lỗi theo ảnh (Bonferroni, `PaperMath.c16_budget`).
- **Cổng tiêm hạt:** C12 conformal (`PaperMath.conformal_guarantee`) thay cho C8, dùng các fix đã chấp nhận làm dữ liệu hiệu chuẩn.
- **Adapter C13:** huấn luyện trên chính quỹ đạo của bộ lọc.

Phép thử đăng ký trước: một lần chạy trên 04 và 01, với cùng chỉ số như C15. So với hai mốc: C15 (yaw trong log, VIO mô phỏng) và GeoAnchor (con số họ công bố, có ghi rõ giao thức khác nhau).

---

## 2. Điểm yếu của C17 và cách khắc phục

**Ta đã đo được gì** (paper, mục Exploratory):
- Flight 04, tập cross: lỗi chính là **NotPk** (24 trên 39 ảnh mất): chỗ đúng không nằm trong các đỉnh. Ở tập cross, chỗ đúng có trong danh sách C16 ở 86.5% số ảnh, nhưng chỉ có trong các đỉnh của C17 ở 68.2%.
- Flight 01, tập cross: lỗi chính là **WrongH** (19 trên 42, trong đó 7 ảnh sai ngược hướng). Hướng đứng đầu chỉ nằm trong 15° ở 18–51% số ảnh.
- Có một chấp nhận sai: ảnh 743, với giả thuyết lệch 155°.
- Lấy max của 12 hướng tại mỗi chỗ làm tăng nền nhiễu: hiệu ứng nhìn-chỗ-khác theo chiều hướng.

**Tài liệu liên quan.**
- **GeoAnchor:** sai số hướng không phải ngẫu nhiên đều trên 360°. Nó là một độ lệch có cấu trúc, cỡ vài độ đến khoảng 7°, phụ thuộc vào hướng bay, và ước lượng được từ phép khớp.
- **Steerers**, Bökman và cs., CVPR 2024.
  <https://lacuna.tiptreesystems.com/work/steerers-a-framework-for-rotation-equivariant-keypoint>
  Descriptor keypoint đẳng biến với phép quay nhờ một ánh xạ tuyến tính. Có thử trên AIMS (ảnh phi hành gia so với ảnh vệ tinh). Không phải chạy lại mạng cho mỗi góc.
- **OrbitLoRA**, NeurIPS 2026.
  <https://lacuna.tiptreesystems.com/work/orbitlora-learning-rotation-aware-low-data-adaptation>
  Adapter nhận biết phép quay cho DINOv2 khi ít dữ liệu. Trên EuroSAT với 0.5% dữ liệu: 0.909 so với 0.795 của LoRA.
- **Bearing-UAV** (2603.22153, đã trích dẫn): hồi quy hướng, sai số trung bình 12.9°, trên dữ liệu tổng hợp Google Earth và có giám sát.
- **ObliqueLoc:** hướng trung vị 2.76° nhưng tác giả nói phương pháp "không cải thiện ổn định heading". C17 của ta đạt 2–6° trên các ảnh đặt đúng, nên không kém.
- **TACO:** dùng cổng sai lệch yaw so với la bàn để loại fix sai.

**Đề xuất, xếp theo tỉ lệ lợi ích trên chi phí:**
1. **C17 + tiên nghiệm hướng thô** (rẻ nhất; trực tiếp nhắm vào WrongH, ngược hướng và chấp nhận sai):
   - Không bỏ hẳn la bàn, mà coi nó là nhiễu: yaw trong log cộng sai số mô phỏng.
   - Biên độ sai số chọn trước dựa trên GeoAnchor (độ lệch cỡ 7°, cộng nhiễu gần động cơ và đường dây điện). Ví dụ đều trong ±30°.
   - Chỉ tìm trong cửa sổ ±(biên độ + 15°), tức 3 giả thuyết thay vì 12.
   - Ngưỡng hiệu chuẩn lại theo C16/C18 trên null của chính cửa sổ đó.
   - Kỳ vọng: không còn lỗi ngược hướng, và nền nhiễu giảm 4 lần.
   - Câu hỏi đăng ký trước: thu hồi lại bao nhiêu phần khoảng cách giữa C16 và C17.
2. **Hướng theo chuỗi (sequence-level heading):**
   - Gyro cho yaw tương đối giữa các ảnh gần nhau khá chính xác. Ẩn số còn lại là một độ lệch chung cho cả đoạn.
   - Gộp bằng chứng của N ảnh liên tiếp để chọn độ lệch, thay vì chọn 12 hướng độc lập cho từng ảnh.
   - Hiệu ứng nhìn-chỗ-khác giảm theo N.
   - Cách này nằm ngoài giao thức ảnh đơn của ContinuLoc, nên chỉ dùng trong bộ lọc, tức là trong kiến trúc hợp nhất ở mục 1.
3. **Matcher đẳng biến (Steerers) cho stage 1:**
   - Một lần đăng ký là đủ, không cần 12 lần cho 12 giả thuyết, và matcher tự đo góc quay.
   - Rủi ro theo bài học RoMa của GeoAnchor: matcher dễ dãi hơn sẽ có nhiều inlier ở chỗ sai.
   - Vì vậy bắt buộc chạy lại null C16 và null hướng sai C18 trước khi đánh giá.
4. **Chuẩn hóa điểm theo hướng tại mỗi chỗ:**
   - Mỗi chỗ có 12 điểm. Dùng z-score so với phân bố 12 hướng của chính chỗ đó, hoặc hiệu chỉnh nhìn-chỗ-khác C8 với số giả thuyết nhân 12.
   - Cách này nhắm vào NotPk trên 04.
   - Chi phí gần như bằng 0, nhưng cần đăng ký trước vì nó đổi bảng xếp hạng.
5. **OrbitLoRA thay cho adapter tuyến tính C9/C13:** đắt nhất (huấn luyện trên GPU); chỉ làm nếu 1–4 không đủ.

---

## 3. Dữ liệu VIO thật và địa hình 3D

### 3a. Odometry thật, ngay trên UAV-VisLoc (khả thi nhất, không cần dữ liệu mới)
GeoAnchor chứng minh odometry thị giác giữa hai ảnh liên tiếp chạy được trên UAV-VisLoc. Ở độ cao 466 m, vùng phủ khoảng 480 m, ảnh cách nhau khoảng 100 m, nên hai ảnh liên tiếp chồng lấn lớn. Ta đã có sẵn SuperPoint + LightGlue + RANSAC similarity.

Đề xuất:
1. Thay VIO mô phỏng bằng phép đăng ký ảnh-với-ảnh liên tiếp. Không dùng GPS; dùng độ cao, tư thế và yaw trong log, hoặc yaw tương đối từ phép đăng ký.
2. Đo độ trôi so với GPS, để so với 3.8% của GeoAnchor và với mô phỏng 2–4% của ta.
3. Chạy lại bộ lọc C15 trên 03, 04 và 01.

Trong paper cần sửa câu "UAV-VisLoc has no image sequence dense enough for VIO". Chính xác hơn là: không có IMU thô hay video, nhưng các ảnh liên tiếp đủ chồng lấn để làm VO.

### 3b. IMU thật: cần bộ dữ liệu khác
- **UAVScenes** (ICCV 2025), xây trên **MARS-LVIG**: camera + LiDAR + IMU + GNSS, có pose 6-DoF.
  <https://lacuna.tiptreesystems.com/work/uavscenes-a-multi-modal-dataset-for-uavs>
  Cho phép chạy VIO thật (VINS hoặc OpenVINS). Bản đồ vệ tinh phải tự lấy (cần kiểm tra giấy phép). Độ cao bay và có hay không có orthophoto đi kèm **chưa kiểm chứng**.
- **ObliqueUAV** (trong ObliqueLoc): 139 video, pose RTK/quán tính, kèm bản đồ vệ tinh 0.30 m và DSM. Bay ở 149–255 m với camera nghiêng (pitch −27° đến −41°), nên lệch xa giả định nadir của ta. Việc công bố dữ liệu **chưa kiểm chứng**.
- **UAVD4L-2yr** (trong PiLoT): 8 chuyến bay với bản đồ 3D cũ hai năm. Cần lưới 3D.
- Lacuna không tìm thấy AerialVL, ALTO hay VPAIR. Nếu cần thì tra nguồn khác, và không ghi thông tin về chúng khi chưa kiểm chứng.

### 3c. Địa hình 3D
Hiện ta trực giao hóa theo mặt đất phẳng.

Tài liệu liên quan:
- GeoAnchor: trên một chuyến bay, độ cao ghi (2313 m) không phải độ cao so với mặt đất. Áp hiệu chỉnh với độ cao đó làm sai số tăng từ 27.8 m lên 131.2 m. Họ cũng ghi rằng chênh cao do nhà cửa đặt giới hạn sàn khoảng 6 m.
- **OrthoTrack** (đã trích dẫn) dùng DSM.
- **PiLoT** dùng lưới 3D.
- **ObliqueLoc** không dùng DSM mà tái dựng 3D cục bộ bằng VGGT. Họ báo cáo các phương pháp dựa DSM kém hơn trên dữ liệu thật: AnyVisLoc 9.1 m, OrthoTrack 8.4 m, ObliqueLoc 3.4 m.

Đề xuất:
1. **Thống kê địa hình cho từng chuyến bay** bằng DEM miễn phí (Copernicus GLO-30 hoặc SRTM). Cần thêm host tải DEM vào môi trường, và phải xin duyệt. Mục đích: kiểm tra địa hình có giải thích vì sao 06 và 10 không hiệu chuẩn được hay không.
2. **Trực giao hóa theo DEM:** cắt tia camera với DEM thay cho mặt phẳng z = 0; thay đổi duy nhất là hàm chiếu.
   - Phép thử chính: hiệu chuẩn camera có thành công trên 06 (và 05, 11) hay không.
   - Phép thử phụ: số inlier và sai số trên 03/04 có giữ nguyên không, vì đây là vùng phẳng nên kỳ vọng thay đổi nhỏ.
3. Nếu có ObliqueUAV kèm DSM: thử cả DSM lẫn mặt phẳng, để kiểm tra nhận định của ObliqueLoc rằng DSM thật có thể làm hại.

---

## 4. Thứ tự đề xuất

| # | Việc | Chi phí | Cần gì |
|---|---|---|---|
| 1 | Trích dẫn GeoAnchor, TACO, ObliqueLoc, PiLoT, Steerers trong paper; sửa câu về VIO | thấp | không |
| 2 | Odometry thật từ ảnh liên tiếp trên UAV-VisLoc (3a), chạy lại bộ lọc C15 | trung bình (CPU vài giờ mỗi chuyến) | không |
| 3 | C17 + tiên nghiệm hướng thô (2.1), đăng ký trước: C19, [`prereg_c19.md`](prereg_c19.md) | trung bình | không |
| 4 | Kiến trúc hợp nhất (mục 1, chưa đánh số; C20–C22 đã dùng cho tư thế, VO thật, tự hiệu chuẩn) với bias hướng trong trạng thái | cao | 2 và 3 xong trước |
| 5 | Trực giao hóa theo DEM và thử flight 06 (3c) | trung bình | duyệt host tải DEM |
| 6 | Steerers cho stage 1 (2.3) | cao | chạy lại null |
| 7 | Bộ dữ liệu IMU thật (UAVScenes hoặc ObliqueUAV) | cao | tải dữ liệu, kiểm tra giấy phép |

## 5. Những gì chưa thể kết luận
- So sánh với GeoAnchor chỉ là tham khảo, vì giao thức, tập đánh giá và nguồn odometry khác nhau.
- Chưa kiểm chứng UAVScenes, ObliqueUAV hay UAVD4L-2yr có dùng được (tải về, giấy phép, bản đồ vệ tinh đi kèm) hay không.
- Mọi lợi ích nêu trong mục 2 là giả thuyết. Mỗi mục cần đăng ký trước và một lần đánh giá, như C16–C18.
