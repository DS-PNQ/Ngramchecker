# Zero-shot trên nhiều dataset: tra cứu Lacuna và kiểm tra khả năng truy cập (2026-12-21)

Yêu cầu: (1) kiểm tra lỗi; (2) dùng Lacuna tìm thêm bài và kết nối; (3) cải thiện paper bằng cách chạy zero-shot trên nhiều dataset hơn.

Ghi chú này chỉ gồm tra cứu, kiểm tra dữ liệu và đề xuất. **Chưa có thí nghiệm nào chạy trên dataset mới.** Dữ liệu chỉ được mở để xem định dạng: danh sách file trong archive và hai ảnh AerialVL. Mình không tính một số đo nào trên đó.

---

## 1. Lỗi đã tìm và sửa

| Lỗi | Sửa |
|---|---|
| Đoạn "Full re-run on GPUs" (do mình viết lần trước) nói rằng mọi verdict đăng ký trước của C17–C21 đều tái lập. Điều này **sai**. Ở lần chạy lại, C18 không có false accept trên split nào và non-inferior với C17 trên cả bốn split. H của C18 vì vậy **đúng** ở lần chạy lại, trong khi ở lần chạy của bài thì sai. | Đoạn này giờ viết: mọi so sánh từng cặp đều tái lập; các giả thuyết của C17, C19, C20, C21 tái lập; giả thuyết của C18 và H1 của C22 bị lật. Đã sửa tương ứng ở bảng tổng quan (dòng C18), mục giới hạn "Thresholds are sensitive to numerics", bản ghi `notebooks/runs/full_rerun_2026-12-17.md` và nhật ký `prereg_c18.md`. |
| Bài nói "chúng tôi chỉ đánh giá trên UAV-VisLoc" nhưng không thảo luận dataset nào khác. | Thêm đoạn related work "Zero-shot transfer and other benchmarks" và mục giới hạn "One dataset". |
| LaTeX | Build sạch: 0 undefined, 0 overfull, 0 cảnh báo bibtex. 38 trang. |

---

## 2. Bài liên quan mới (Lacuna)

| Bài | Ý chính | Kết nối với hệ của ta |
|---|---|---|
| **TokenGeo** (Pan et al., arXiv 2612.25006, 15/12/2026) [link](https://lacuna.tiptreesystems.com/work/tokengeo-dense-differential-token-matching-for-zero-shot) | Zero-shot hoàn toàn: dùng DINOv3 đóng băng; so khớp *vi phân* token (DTF) với kiểm tra tương hỗ và đồng thuận dịch chuyển giữa các ô lân cận. Trên UAV-VisLoc: R@1 81,59%, nhưng tile top-1 cách ảnh trung bình 314 m. | (a) Đây là đối chứng zero-shot trực tiếp trên cùng dataset. Giao thức khác ta: họ đo truy hồi tile, ta đo khoảng cách trong 100 m. (b) DTF có thể thay descriptor truy hồi lúc khởi động lạnh, khi adapter C9/C13 chưa có nhãn. Ở dataset mới, đây là chỗ yếu nhất của ta. (c) Sai số 314 m chính là lỗi mà bước xác minh bằng null của ta được thiết kế để bắt. |
| **RotSTHN/RotTTA** (Xiao, Zhang, Bojko, Loianno, arXiv 2612.23820) [link](https://lacuna.tiptreesystems.com/work/rotation-aware-uav-thermal-geo-localization-with-uncertainty) | Dùng mô hình ±45° kèm 4 hướng ứng viên thay cho mô hình ±180°. Cổng bất định + kiểm định χ² theo Kalman + bắt lại track. **Tác giả viết rằng ngưỡng hiệu chuẩn trên một chuyến không chuyển được đồng đều sang chuyến hay cảm biến khác.** | Đây là bằng chứng ngoài cho luận điểm chính của ta: phải hiệu chuẩn ngưỡng ngay trên chuyến bay. Nó cũng gợi ý cho C17: tìm hướng thô với mô hình chịu xoay hẹp, rồi chọn hướng theo độ bất định. Ta đang dùng 12 hướng. |
| **OrthoLoC** (Dhaouadi et al., NeurIPS 2025) [link](https://lacuna.tiptreesystems.com/work/ortholoc-uav-6-dof-localization-and-calibration) | 16.425 ảnh UAV; 6-DoF so với orthophoto + DSM. AdHoP: khớp lần một, warp orthophoto theo pose ước lượng, rồi khớp lại. Có phân tích nhập nhằng tiêu cự ↔ độ cao. | AdHoP là bước tinh chỉnh dễ ghép vào pha registration của ta khi ảnh nghiêng. Nhập nhằng f ↔ t_z cũng chính là lý do C22 chỉ hiệu chuẩn được *footprint*. |
| **AnyVisLoc** (Ye et al., arXiv 2503.10692) [link](https://lacuna.tiptreesystems.com/work/exploring-the-best-way-for-uav-visual-localization) | 18.000 ảnh tầm thấp, nghiêng, 15 thành phố; bản đồ aerial 0,07 m và bản đồ vệ tinh. Trong 5 m: 74,1% với bản đồ aerial, chỉ 18,5% với bản đồ vệ tinh. Re-rank top-N theo số inlier. | Ta đã re-rank theo inlier. Kết quả "vệ tinh khó hơn nhiều" cho thấy dataset này là phép thử khó cho registration. |
| **OffNadirLoc** (Qiao et al., CVPR 2026 Findings) | Góc nghiêng 70–85°; giảm trọng số vùng lặp (mái nhà, đường). | Liên quan tới lỗi lặp cấu trúc trên flight 01. Dữ liệu là ảnh render, không phải ảnh bay thật. |
| **ALTO** (Cisneros et al., 2022), **VPAIR** (Schleiss et al., 2022) | Chuyến bay dài chụp thẳng đứng từ máy bay có người lái; VPAIR có pose 6-DoF. | Gần với giả định nadir của ta, nhưng mình chưa tìm thấy bản nào tải được qua mạng của môi trường này. |
| GeoAnchor (Günel, arXiv 2612.00042) | Đã trích dẫn từ trước. | Mười chuyến UAV-VisLoc, VO thật, hiệu chuẩn la bàn từ phần dư. |
| Bearing-UAV (đã trích dẫn) | Có giới hạn mà chính tác giả nêu: chưa kiểm tra zero-shot sang thành phố mới. | — |

---

## 3. Các dataset tải được từ môi trường này

Huggingface.co nằm trong danh sách host được phép. Archive chia phần được đọc qua HTTP range, không cần tải hết.

| Dataset | Bản HF | Dung lượng | Có gì | Hợp với hệ của ta? |
|---|---|---|---|---|
| **UAV-VisLoc**, 8 chuyến còn lại | Drive của tác giả (đang dùng); mirror `mvidem/UAV-VisLoc` | ~16 GB | Như hiện tại | **Có, và đã đăng ký trước (C23)**. Đây là zero-shot ở mức "chuyến bay chưa từng dùng". Notebook đã sẵn; chỉ còn chạy. |
| **AerialVL** | `hmf21/AerialVL` (CC-BY-4.0) | VAL 57,8 GB, chia 27 phần | 11 chuỗi (6 dài, 5 ngắn; 501–2603 ảnh/chuỗi; 2 Hz). Tên file chỉ có timestamp + kinh độ/vĩ độ. Ảnh PNG 2048×1536, nhìn thẳng xuống (đã xem 2 ảnh). Hai bản đồ GeoTIFF, bản lớn phủ khoảng 5,6 × 3,4 km. **Không có hướng (heading), độ cao hay nội tham số.** | Đây là phép thử zero-shot thật nhất, vì dataset, khu vực và camera đều khác. Nhưng hệ phải chạy *không có yaw* (C17/C19) và *không có độ cao/FOV* (C22) cùng lúc, một tổ hợp chưa từng thử. Lấy một chuỗi ngắn (2–4 GB) qua range-read được, không cần tải 58 GB. |
| **AnyVisLoc** (mirror bên thứ ba, đã định dạng lại) | `haiduonghuynhle/AnyVisLoc` (AGPL-3.0) | 10 scene, 1–9,6 GB | Mỗi ảnh có pose 6-DoF, K, hệ số méo; bản đồ aerial + vệ tinh + DSM. Nhưng **bản đồ mỗi scene rất nhỏ**: Scene_10 có bản đồ vệ tinh 904×918 px ở 0,25 m, tức khoảng 230 m. Ảnh nghiêng khoảng 44° pitch, bay ở khoảng 50 m. | Chỉ kiểm tra được *registration* với ảnh nghiêng, không kiểm tra được tìm kiếm diện rộng. Đây cũng không phải bản phát hành chính thức. Ưu tiên thấp. |
| University-1652, SUES-200, DenseUAV, OffNadir-test | Có trên HF | 5–17 GB | Bài toán truy hồi tile, mỗi ảnh một tile, không có bản đồ liên tục | Khác bài toán của ta (bộ lọc + xác minh trên bản đồ lớn). Chỉ dùng được cho thành phần truy hồi. |
| GTA-UAV (Game4Loc) | `Yux1ang/GTA-UAV-LR/HR` | — | Ảnh tổng hợp từ game | Không phải ảnh bay thật. |
| ALTO, VPAIR, OrthoLoC | Không tìm thấy trên HF | — | — | Cần nguồn khác; host có thể không nằm trong allowlist. |

---

## 4. Đề xuất (theo thứ tự)

1. **Chạy C23 (8 chuyến UAV-VisLoc mới), đã đăng ký trước.** Đây là bằng chứng zero-shot rẻ nhất và sạch nhất. Notebook đã có (`STAGES = part3` rồi `part4`), chỉ cần GPU Kaggle.
2. **C24: AerialVL zero-shot, không metadata.** Cần đăng ký trước *trước khi* mở thêm dữ liệu. Phác thảo:
   - Một chuỗi ngắn để phát triển, ví dụ `2023-03-16-16-58-43` (501 ảnh). Đánh giá trên các chuỗi còn lại, chạy một lần.
   - Bản đồ: GeoTIFF lớn. Lưới tile giống UAV-VisLoc.
   - Không yaw: tìm hướng C17. Không có prior ±30°, vì tạo prior cần GPS.
   - Không độ cao/FOV: tự hiệu chuẩn footprint của C22 trên chuỗi phát triển. C22 chỉ đúng trên các chuyến mà truy hồi tốt, nên đây là rủi ro lớn nhất.
   - Ngưỡng: null tại chỗ sai của chính chuỗi, đúng theo cách C16 làm. Không học gì từ GT.
   - Chỉ số: tỉ lệ trong 100 m, false accept, Median@S; ảnh đơn và bộ lọc. Hướng tương đối giữa hai ảnh liên tiếp lấy từ VO (C21), không dùng GPS.
   - Việc cần xây: loader AerialVL (đọc range từ zip nhiều phần, GeoTIFF → lưới), và chế độ "không yaw + không footprint" cho `p_c16_*`.
   - Ước tính: vài giờ code + kiểm tra thử trên CPU; phần chạy chính cần GPU Kaggle.
3. **(Thăm dò, không đăng ký trước)** Thay descriptor truy hồi lúc khởi động lạnh bằng DTF của TokenGeo, đo top-1 trong 100 m trên flight 03. Chỉ dùng flight phát triển.
4. AnyVisLoc chỉ nên làm nếu muốn thử ảnh nghiêng; cần thêm bước warp kiểu AdHoP.

Kết luận thẳng: hiện **chưa có kết quả zero-shot ngoài 5 chuyến UAV-VisLoc**. Paper giờ nói rõ điều đó.
