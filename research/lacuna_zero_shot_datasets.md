# Zero-shot trên nhiều dataset: kết nối tìm bằng Lacuna, dữ liệu và kết quả

Cập nhật 2026-12-22 (bản đầu 2026-12-21). Yêu cầu: (1) kiểm tra lỗi; (2) dùng Lacuna nối với nhiều bài hơn; (3) cải thiện paper bằng cách chạy zero-shot trên nhiều dataset hơn.

## 1. Tóm tắt

<!-- RESULTS -->
Hai vòng thí nghiệm mới đã đăng ký trước và **đang chạy**; chưa chấm điểm vòng nào.

- **C24** ([`prereg_c24.md`](prereg_c24.md)): một ảnh, độ cao và camera; không hướng, không huấn luyện. Dataset thứ hai là AirLock+ (bản đồ 43 km²), cộng với UAV-VisLoc flight 03.
- **C25** ([`prereg_c25.md`](prereg_c25.md)): chỉ một ảnh và một bản đồ, không hướng, không độ cao, không camera. Dataset thứ ba là AerialVL.
- **C26** ([`prereg_c26.md`](prereg_c26.md)), **C27** ([`prereg_c27.md`](prereg_c27.md)): bảy chuyến UAV-VisLoc chưa dùng; lượt thứ hai ở tỉ lệ mà cả chuyến thống nhất.
- **C28** ([`prereg_c28.md`](prereg_c28.md)): C25 và C27 giữ nguyên trên dataset thứ tư, XIAN-VisLoc, nơi đã có kết quả của các phương pháp có huấn luyện.
<!-- /RESULTS -->

## 2. Kết nối đã dùng

Ý chính của vòng này đến từ sinh học: **ảnh lật gương là mồi nhử**. Phổ khối protein không có đáp án thật cho từng phổ, nên người ta tìm thêm trong một cơ sở dữ liệu gồm các chuỗi đảo ngược, vốn sai chắc chắn, rồi đếm xem bao nhiêu chuỗi sai lọt qua. Ảnh lật trái–phải cũng vậy: nó chụp một nơi không tồn tại, nên mọi lần khớp của nó đều sai mà không cần nhãn.

| Từ đâu | Bài | Nối vào đâu trong hệ của ta | Kiểm tra bằng gì |
|---|---|---|---|
| Phổ khối protein | [Target–decoy, Elias & Gygi 2007](https://pubmed.ncbi.nlm.nih.gov/17327847/); [decoy permutations](https://lacuna.tiptreesystems.com/work/null-free-false-discovery-rate-control-using-decoy) | Ngưỡng inlier từ ảnh lật (C24); mỗi ảnh "thi đấu" với ảnh lật của chính nó (C25) | C24, C25; Lean: `decoy_ratio_le_one` |
| Chuỗi sinh học | [Approximate palindromes](https://lacuna.tiptreesystems.com/work/was-it-a-match-i-saw-approximate-palindromes) | Điểm yếu đã biết của mồi nhử: chuỗi gần đối xứng khớp với chính bản đảo của nó. Với ảnh, đó là đường thẳng và nhà đối xứng | Lean: `mirror_strip`: phần khớp đúng của ảnh lật chỉ nằm trong một dải hẹp hơn 3,6 m |
| Chọn biến | [Knockoffs](https://lacuna.tiptreesystems.com/work/when-knockoffs-fail-diagnosing-and-fixing), Barber & Candès 2015 | Luật chọn của C25 chính là luật của bộ lọc knockoff; bài này chỉ rõ khi nào nó hỏng | Giả định ghi rõ trong bài |
| Chọn biến có thông tin phụ | [Knockoffs with side information, Ren & Candès](https://arxiv.org/pdf/2001.07835); [STAR, Lei, Ramdas & Fithian](https://lacuna.tiptreesystems.com/work/a-general-interactive-framework-for-false-discovery-rate) | Được phép chọn tham số từ chính dữ liệu đang kiểm tra, miễn là người chọn chỉ nhìn qua một "mặt nạ" không lộ đâu là ảnh thật, đâu là mồi nhử. Nhờ vậy một chuyến bay tự thống nhất được tỉ lệ của nó (C27) | C27; Lean: `secondPass_exchange`, `secondPass_law` |
| Phát hiện dữ liệu huấn luyện của LLM | [AKTD, NeurIPS 2026](https://lacuna.tiptreesystems.com/work/aktd-fdr-control-for-llm-training-data-detection) | Cảnh báo ngược chiều: mồi nhử là bản diễn đạt lại thì lệch, có benchmark tỉ lệ sai gấp đôi mức danh nghĩa. Lật ảnh là phép tự nghịch đảo nên dễ bảo vệ hơn, và bài viết rõ các ngoại lệ (chữ, bóng đổ, chiều xe chạy) | C25, Related work |
| Dữ liệu gen có tương quan mạnh | [Beware of counter-intuitive levels of false discoveries, Genome Biology 2025](https://lacuna.tiptreesystems.com/work/beware-of-counter-intuitive-levels-of-false-discoveries) | Ảnh cạnh nhau trong một chuyến bay phụ thuộc nhau. Bài này cho thấy khi dữ liệu tương quan mạnh, lỗi nhận sai hiếm khi đến nhưng đã đến thì có thể đến rất nhiều; họ khuyên chạy thêm trên dữ liệu rỗng tổng hợp. Ảnh lật của cả chuyến chính là dữ liệu như vậy | Lean: `decoy_expect_le` (số nhận sai kỳ vọng không lệch, dù các ảnh phụ thuộc thế nào); đếm lỗi theo khối ảnh liên tiếp (`decoy_blocks.py`) |
| Chọn có kiểm soát lỗi | [Model-agnostic selective labeling](https://lacuna.tiptreesystems.com/work/selective-labeling-with-false-discovery-rate-control) | Đối chứng: conformal selection cũng chặn tỉ lệ sai, nhưng cần mẫu có nhãn; mồi nhử thì không | Related work |
| Mốc khuôn mặt | [Mirror, mirror on the wall…, CVPR 2015](https://lacuna.tiptreesystems.com/work/mirror-mirror-on-the-wall-tell-me) | Lần dùng ảnh gương gần nhất, nhưng ngược hướng: họ xem hai đáp án có khớp nhau không; ta hỏi một cặp chắc chắn sai trông tốt đến đâu | Related work |
| Descriptor đóng băng | [When Position Favors the Wrong Part](https://lacuna.tiptreesystems.com/work/when-position-favors-the-wrong-part-evaluating-left) | DINOv2 phân biệt trái–phải chủ yếu nhờ vị trí. Điều này giải thích vì sao bước tìm kiếm hầu như không nhận ra ảnh bị lật, còn bước registration thì có | Số đo trên C25 |
| Khớp token vi phân | [TokenGeo](https://lacuna.tiptreesystems.com/work/tokengeo-dense-differential-token-matching-for-zero-shot) | Thay bước truy hồi: không cần adapter huấn luyện trên chuyến bay | C24, H2 |
| Bố cục của token | [StructGeo](https://lacuna.tiptreesystems.com/work/structgeo-beyond-element-similarity-via-scene-structure) | Thêm token rời vào descriptor làm truy hồi trên vùng mới *kém đi*; cách các token xếp cạnh nhau mới có ích. C24 giữ nguyên khối token khi trượt nên có bố cục mà không cần huấn luyện | C24 |
| Kiểm toán khớp token | [Before explicit patch-level correspondence, Fang và cs., TMLR 2026](https://lacuna.tiptreesystems.com/work/before-explicit-patch-level-correspondence-a-controlled) | Lời nhắc: chỉ cần lấy trung bình các token đã lấy lại được 6,3 trong 8,6 điểm mà khớp từng token đem lại. Vậy phải so trường token với một descriptor gộp cho công bằng | C29: descriptor gộp gồm cả trung bình token, được cho biết trước kích thước ảnh |
| Độ sâu đơn ảnh từ trên không | [AerialMetric](https://lacuna.tiptreesystems.com/work/aerialmetric-benchmarking-and-adapting-uav-monocular-metric) | Mạng đo độ sâu hỏng khi camera nhìn thẳng xuống, nên không đoán được độ cao từ ảnh. C25 vì thế *tìm* kích thước ảnh trên mặt đất thay vì đoán | C25 |
| Tìm kiếm vét cạn (x, y, hướng) | [OrienterNet](https://lacuna.tiptreesystems.com/work/orienternet-visual-localization-in-2d-public-maps) | Tiền lệ học được của việc chấm điểm mọi vị trí và mọi hướng | C24, C25 |
| Ảnh phi hành gia | [EarthLoc](https://lacuna.tiptreesystems.com/work/earthloc-astronaut-photography-localization-by-indexing-tq84), [EarthMatch](https://lacuna.tiptreesystems.com/work/earthmatch-iterative-coregistration-for-fine-grained) | Bài toán gần C25 nhất: không biết hướng lẫn kích thước ảnh trên mặt đất. Khác biệt: họ dùng descriptor có huấn luyện và bộ lọc tin cậy cần mẫu có nhãn | Related work |
| Vệ tinh nhỏ | [GeoRefiner](https://lacuna.tiptreesystems.com/work/georefiner-ephemeris-and-attitude-free-georeferencing) | Cùng bài toán "chỉ có ảnh và bản đồ": vị trí trên vệ tinh lệch 5,6–35,9 km, và người vận hành vẫn phải nhìn bằng mắt để cắt vùng tham chiếu | Related work |
| Định tuyến dịch vụ cho LLM | [ADAPT](https://lacuna.tiptreesystems.com/work/adapt-adaptive-decision-and-abstention-with-pool-size) | Họ tự tìm lại look-elsewhere effect: ngưỡng phải tăng theo `c0 + c1 ln K`. Đuôi mũ của C8 cho đúng luật đó, và hai hằng số đọc được từ chính khung hình | Lean: `pLoc_bonferroni_threshold` |
| Tìm kiếm trên ảnh vệ tinh | [Lens](https://lacuna.tiptreesystems.com/work/lens-training-free-semantic-search-for-cross-tile) | Token đóng băng còn mang vị trí của ô trong ảnh; Lens chiếu bỏ phần đó. Đã thử trên flight 01 (chuyến phát triển): **không giúp**. Đúng chỗ ở hạng 1 cho 46 trên 69 ảnh, so với 49 khi không chiếu | Thử nghiệm phát triển, không đăng ký trước |
| Xác minh khuôn mặt | [Identities, Not Pairs](https://lacuna.tiptreesystems.com/work/identities-not-pairs-distribution-free-false-accept-control) | Phải đếm theo ảnh, không theo cặp. Nhờ bài này mình tìm ra một **lỗi trong paper** (mục 3) | Đã sửa |
| Phát hiện *a contrario* | [Meaningful Alignments](https://lacuna.tiptreesystems.com/work/meaningful-alignments), [Moisan & Stival](https://www.doi.org/10.1023/B:VISI.0000013094.38752.54) | Tiền lệ của ngưỡng RANSAC có kiểm soát số lần khớp nhầm; mô hình nền của họ là điểm ngẫu nhiên, của ta là số đo thật | Related work |
| Bộ lọc hạt trên UAV-VisLoc | [GeoAnchor](https://lacuna.tiptreesystems.com/work/knowing-when-you-do-not-know-sequential-map) | Kết quả đã công bố trên cùng các chuyến bay, dùng để so sánh trực tiếp; qua bài này biết thêm hai hệ nữa ([Li và cs. 2026](https://link.springer.com/article/10.1186/s43020-026-00232-w) và TRACE-Loc), mới biết gián tiếp nên bài ghi rõ như vậy | Bảng so sánh trong paper |
| Khớp ảnh có huấn luyện | [HIM](https://lacuna.tiptreesystems.com/work/hierarchical-image-matching-for-uav-absolute-visual) | Kết quả đã công bố trên AerialVL: mốc để đo C25 | Bảng so sánh trong paper (mục 1) |
| Lý thuyết dẫn đường | [Localization Is Sufficient](https://lacuna.tiptreesystems.com/work/localization-is-sufficient-for-gps-denied-aerial-navigation) | Chứng minh descriptor zero-shot cộng bộ lọc là đủ để bay, nhưng ảnh drone của họ cắt từ ảnh trực giao. C24–C28 đo điều đó trên ảnh thật | Related work |
| Nhận dạng nơi chốn | [To Match or Not to Match](https://lacuna.tiptreesystems.com/work/to-match-or-not-to-match-revisiting-image) | Số inlier báo được truy hồi sai; phần ta thêm là ngưỡng | Related work |
| Thích nghi không nhãn | [Adapting fine-grained cross-view localization](https://lacuna.tiptreesystems.com/work/adapting-fine-grained-cross-view-localization-to-areas) | Tự chưng cất sang thành phố mới, bỏ mẫu mà teacher và student phụ bất đồng; gần với C9 | Related work |
| Thích nghi tỉ lệ | [SaLPN theo độ cao](https://lacuna.tiptreesystems.com/work/scale-adaptive-uav-geo-localization-via-height-aware) | Họ đọc độ cao từ log; C25 tìm luôn kích thước ảnh trên mặt đất | C25 |
| Tỉ lệ đọc từ xe hơi trong ảnh | [Scale-Aware UAV-to-Satellite (Ye và cs.)](https://lacuna.tiptreesystems.com/paper/scale-aware-uav-to-satellite-cross-view-geo-localization-a-semantic-geometric/art_ca346bbe6fd21cf196a5ad4211d1be0d) | Cùng bài toán "không biết tỉ lệ", cùng dataset UAV-VisLoc. Họ đo tỉ lệ từ xe hơi, làm được trên nửa số ảnh, sai 4,4%; C27 để cả chuyến tự thống nhất | Đối chiếu bề rộng của C27 với độ cao so với mặt đất mà họ dựng lại; tỉ lệ thành công theo từng vùng |
| Đồng thuận của nhiều lần khớp yếu | [Ground-to-Satellite Localization (Daruna và cs.)](https://lacuna.tiptreesystems.com/work/ground-to-satellite-localization-in-unconstrained-image) | Họ đặt cả một bộ ảnh đường phố lên ảnh vệ tinh bằng chỗ mà đa số lần khớp đồng ý; C27 làm vậy với tỉ lệ | Related work |
| Hệ cần được cho vị trí đầu | [AeroMap3D](https://arxiv.org/pdf/2607.14009), [OrthoSLAM](https://lacuna.tiptreesystems.com/work/orthoslam-aerial-localization-and-mapping-without-a-surface) | Hai hệ mới đều bắt đầu từ một vị trí gần đúng do người dùng hay hệ khác đưa vào; bước tìm kiếm của C24 và C25 tìm đúng thứ đó. OrthoSLAM còn chỉ ra rằng trên đất phẳng khó tách độ nghiêng khỏi vị trí khi độ cao cảnh vật cũng chưa biết | Related work; mục Limitations |
| Dataset có phép thử "thành phố chưa thấy" | XIAN-VisLoc (Bi và cs., ISPRS J. 2026), kết quả của năm phương pháp có huấn luyện trong [StructGeo](https://lacuna.tiptreesystems.com/work/structgeo-beyond-element-similarity-via-scene-structure) | Lần đầu đo được khoảng cách giữa tìm kiếm không huấn luyện và phương pháp có huấn luyện, trên cùng các chuyến bay | C28 |

## 3. Lỗi đã tìm và sửa trong đợt này

| Lỗi | Sửa |
|---|---|
| Chặn trên cho tỉ lệ lọt của C16 đếm ba lần registration của một ảnh như thể độc lập | Đếm theo ảnh: 0 trên 80 ảnh chỉ chặn được ở 3,7%, không phải 1,2% |
| Đoạn "Full re-run on GPUs" nói mọi kết luận của C17–C21 đều tái lập | Sai với C18: giả thuyết của C18 đúng ở lần chạy lại, sai ở lần chạy của bài. Đã sửa ở mọi chỗ nhắc tới |
| Bài viết "không có kết quả đã công bố nào khác" trên các chuyến bay này | GeoAnchor có báo cáo flight 03, 04 và 01; đã thêm bảng so sánh theo giao thức của họ |
| Notebook C23 dừng hẳn ở flight 07 vì file CSV thiếu cột pitch/roll | Ghi nhận là lỗi hiệu chuẩn rồi chạy tiếp (Amendment 1 của C23) |
| Kiểm định cặp coi các ảnh là độc lập, bài không nói | Thêm vào mục Limitations |
| Kết luận còn dựa trên các vòng cũ (yaw, odometry, camera) | Viết lại theo C17, C20–C22 |
| Mục "Thresholds are sensitive to numerics" nói ba quyết định bị lật, mục khác nói bốn, và gán cả ba cho C16 | Thống nhất: bốn, và nói rõ của vòng nào |
| Phần C19 viết hướng thô thu hồi "một nửa hoặc ít hơn" trên tập cross-area | Số liệu là 61% ở flight 01 và 30% ở flight 04; câu đã viết lại theo số liệu |
| Bài viết mô hình đuôi của C16 "chưa từng được khớp" (năm chỗ) | Chỉ đúng cho ngưỡng ảnh–bản đồ; ngưỡng ảnh–ảnh có khớp. Đã sửa cả năm |
| Bài viết mọi thí nghiệm đều trên chuyến bay thật | C10 dùng ảnh drone mô phỏng từ ảnh trực giao Thụy Sĩ; đã ghi rõ |
| C16: chữ ghi 5.392 lần registration, bảng cộng lại ra 5.778 | Bảng tính thêm một lần tinh chỉnh cho mỗi ảnh đã xác minh (386 ảnh); đã giải thích |
| "Trên các ảnh cả hai hệ đều định vị được" và một chỗ 57% / 58% không giải thích | Sửa lại đúng tập ảnh được so sánh |
| Paper thiếu hai chi tiết của phương pháp C25; repo thiếu script tải AerialVL | Đã thêm |
| `p=<0.001` ở năm chỗ, dấu gạch nối thay cho dấu trừ, sáu tài liệu tham khảo thiếu số arXiv, hai lỗi dấu câu | Đã sửa |
| Ba tài liệu tham khảo ghi theo tên và nơi đăng cũ: Lajoie & Beltrame, DenseUAV (Dai và cs.), Huang và cs. | Ghi lại theo bản đã xuất bản, sau khi so tên của mọi mục với bản gốc |
| Bảng 1 cao quá giới hạn mặc định của LaTeX nên bị giữ lại đến cuối tài liệu, kéo theo mọi bảng sau nó, không có cảnh báo nào | Đặt lại giới hạn; thêm `figures/check_floats.py`, báo lỗi khi bảng nằm xa chỗ nhắc tới, khi còn tham chiếu trống hay ký hiệu chờ |
| Chặn trên cho tỉ lệ nhận sai của C25 (1,9%) coi các ảnh là độc lập, bài không nói cụ thể | Đếm thêm theo khối năm ảnh liên tiếp: 0 trên 46 khối, chặn trên 6,3% số khối |
| Lỗi vận hành của mình: chạy thêm tiến trình thử nghiệm làm máy hết bộ nhớ, hai lần chạy đối chứng của C24 bị dừng khi chưa ghi gì | Chạy lại từ đầu; ghi trong nhật ký của `prereg_c24.md` |

Ngoài ra đã đối chiếu các câu trích dẫn với bản gốc của 35 bài arXiv trong danh mục tham khảo (tải PDF từ kho công khai của arXiv trên Google Cloud). Hai bài mới quá chưa có ở đó (TokenGeo và Xiao và cs. 2026), nên các câu về hai bài này chỉ dựa trên tóm tắt.

## 4. Dữ liệu tải được từ môi trường này

| Dataset | Nguồn | Có gì | Dùng thế nào |
|---|---|---|---|
| **AirLock+** (WACV 2026, CC BY 4.0) | `zhiyundeng/AirLock-WACV2026` trên Hugging Face | 7 chuyến video nadir 1080p, vị trí, độ cao, thông số camera; bản đồ Mapbox 43 km²; không có hướng | **C24**: bốn chuyến bay cao để kiểm tra, 1007 để thử script; hai chuyến thấp nằm ngoài thiết kế |
| **AerialVL** (RA-L 2024, CC BY 4.0) | `hmf21/AerialVL` trên Hugging Face, 57,8 GB, đọc từng phần | 11 chuỗi ảnh nhìn thẳng xuống, chỉ có vị trí; bản đồ 5,7 × 3,4 km | **C25**: một chuỗi để phát triển, mười chuỗi để kiểm tra |
| **UAV-VisLoc**, 8 chuyến còn lại | Google Drive của tác giả, đọc từng phần | Ảnh, vị trí, độ cao, hướng, bản đồ từng chuyến | **C26**: bảy chuyến, 36 ảnh mỗi chuyến, chỉ dùng ảnh và bản đồ (flight 07 có bản đồ rộng 50 m nên nằm ngoài thiết kế). **C23** (C16 trên mọi chuyến) đã đăng ký trước; notebook đã sẵn, chờ chạy trên Kaggle |
| **XIAN-VisLoc** (ISPRS J. 2026, không ghi giấy phép nên chỉ dùng để đo, không phát lại) | `VERYBC/XIAN_Visloc` trên Hugging Face, đọc từng phần | 21 chuyến, 9.871 ảnh, Tây An và Vị Nam; vị trí và độ cao; không có hướng | **C28**: hai chuyến Vị Nam, 100 ảnh mỗi chuyến, bản đồ 28,8 km² |
| AnyVisLoc (mirror của bên thứ ba) | `haiduonghuynhle/AnyVisLoc` | Ảnh nghiêng khoảng 44°, bản đồ mỗi cảnh chỉ khoảng 230 m | Không hợp: không có gì để tìm kiếm trên bản đồ nhỏ như vậy |
| University-1652, SUES-200, DenseUAV, OffNadir-test | Hugging Face | Truy hồi tile rời, không có bản đồ liên tục | Khác bài toán |
| [MTA-Dataset](https://lacuna.tiptreesystems.com/work/mta-dataset-multiple-tilt-angle-dataset-for-uavsatellite) (Applied Sciences 2026) | chưa tìm chỗ tải | 1.892 ảnh nghiêng từ 0° đến gần 90°, bản đồ 0,3 m, năm điểm mốc mỗi ảnh | Ứng viên đầu tiên khi đã xử lý được ảnh nghiêng (mục 5) |
| UAV-Terra3D (của AeroMap3D) | không có trên Hugging Face | 20 quỹ đạo, tám khu ở Austin, 55 km | — |
| Bản UAV-VisLoc mở rộng ([Zenodo 19603534](https://zenodo.org/records/19603534)) | không tải được từ đây | 14.998 ảnh, 30 quỹ đạo, 21 trong số đó là chuyến bay thật | Đáng thử tiếp trên Kaggle |
| ALTO, VPAIR, OrthoLoC | không tìm thấy bản tải được từ đây | — | — |

## 5. Kết nối chưa dùng, đáng thử tiếp

1. **Xác suất sai cho từng ảnh**, không chỉ cho cả nhóm ([Calibration without labels in multiple testing](https://lacuna.tiptreesystems.com/work/calibration-without-labels-in-multiple-testing)). Bộ lọc cần đúng con số này để trộn một fix với độ tin cậy phù hợp.
2. **Ảnh lật làm mẫu hỏng miễn phí** ([Does VGGT Know What It Does Not Know?](https://lacuna.tiptreesystems.com/work/does-vggt-know-what-it-does-not-know)). Bài này huấn luyện một bộ dò lỗi trên các cặp ảnh có nhãn hỏng; ghép ảnh với bản lật của ảnh kia cho ra cặp hỏng mà không cần nhãn.
3. **Chấm điểm trường token ngay tại các hạt** thay vì trên cả bản đồ ([BEV-Patch-PF](https://lacuna.tiptreesystems.com/work/bev-patch-pf-particle-filtering-with-bev-aerial)). Như vậy bộ lọc chạy được mà không cần yaw. Theo tóm tắt của Lacuna, hệ của họ mất dấu ở bãi trống khi một lần khớp nhầm kéo cả đám hạt đi, đúng lỗi mà bước xác minh của ta nhắm tới.
4. **Độ cao thay đổi trong chuyến bay** ([SWA-PF và dataset MAFS](https://lacuna.tiptreesystems.com/work/swa-pf-semantic-weighted-adaptive-particle-filter), 100–500 m). Đây là phép thử tự nhiên cho bước tìm kích thước của C25, nếu dữ liệu được phát hành.
5. **Ảnh nghiêng.** Warp lại nhiều vòng ([OrthoLoC](https://lacuna.tiptreesystems.com/work/ortholoc-uav-6-dof-localization-and-calibration), EarthMatch) là bước cần có trước khi thử các dataset nghiêng. [PiLoT v2](https://lacuna.tiptreesystems.com/work/pilot-v2-pixel-to-orthogonal-map-alignment) gợi ý cách rẻ hơn: lấy pitch và roll từ cảm biến trọng lực, độ cao từ một điểm đo laser, rồi khớp với ảnh trực giao và bản đồ độ cao. Phần lớn sai số còn lại của C24 chính là pitch không biết.
6. **Cộng bằng chứng của nhiều ảnh trước khi quyết định** ([PadLoc](https://lacuna.tiptreesystems.com/work/padloc-training-free-floor-plan-localization-by-sparse)). PadLoc cộng cả mặt tương quan dọc theo quỹ đạo trên bản vẽ mặt bằng. Trên AerialVL, 32 trong 51 ảnh trượt của C25 trượt ngay ở bước tìm kiếm, nên đây là hướng đáng thử nhất. [Meridian](https://lacuna.tiptreesystems.com/work/meridian-metric-semantic-primitive-matching-for-cross-view-9tv8) (robot mặt đất, cũng không huấn luyện) gặp đúng chỗ nghẽn này. **Đã thử một cách rẻ hơn và bỏ:** các ảnh đã đăng ký được cho biết nhịp bay (79 m mỗi ảnh trên flight 01), nên mỗi ảnh trượt chỉ có thể nằm gần hai ảnh đã đăng ký ở hai bên. Tìm lại trong vùng đó trên chuyến phát triển: 14 ảnh, vị trí thật luôn nằm trong vùng, vùng nhỏ đi từ 20 km² còn 0,6–13 km², nhưng không ảnh nào được cứu. Các ảnh này trượt vì mặt đất dưới chúng không đủ đặc trưng, không phải vì bản đồ quá rộng. Vì vậy ý tưởng này không được đăng ký và không chạy trên dữ liệu kiểm tra nào.
7. **Hướng bay không biết, cho descriptor toàn ảnh** ([SSP-DINO-Net](https://lacuna.tiptreesystems.com/work/ssp-dino-net-spatial-spectral-and-polar-frequency), [OrbitLoRA](https://lacuna.tiptreesystems.com/work/orbitlora-learning-rotation-aware-low-data-adaptation)). Cả hai dạy mô hình chịu được phép xoay thay vì thử từng hướng, nhưng đều cần dữ liệu huấn luyện có nhãn. SSP-DINO-Net tự nêu chỗ hỏng của mình là cảnh lặp lại, và đề nghị thêm bước kiểm chứng hình học, đúng việc mà ngưỡng inlier của ta làm.

Nguồn: các trang Lacuna ở trên. Các bài chỉ nêu trong mục 5 được đọc qua tóm tắt của Lacuna, trừ Lens và PadLoc đã đọc bản gốc.
