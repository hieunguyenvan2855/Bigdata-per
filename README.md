# Phân cụm câu hỏi StackSample bằng Hadoop Streaming

## Mở trên máy khác

Nếu đã clone, chạy `git pull --ff-only` trong thư mục dự án. Nếu tải ZIP, tải bản mới và giải nén vào thư mục riêng. Giữ lại dữ liệu tự chạy nếu có.

Mở **dashboard.html** bằng Chrome hoặc Edge. Kho đã có 8 ảnh trong `evidence/` và kết quả chọn lọc trong `runs/`. Dashboard dùng số liệu đã lưu, không cần tải CSV hoặc bật Hadoop. Xem [kịch bản demo](DEMO.md).

Kiểm tra kết quả với Python 3.11 trong PowerShell

~~~powershell
.\start.ps1 -Engine test
.\start.ps1 -Engine verify
.\start.ps1 -Engine review
~~~

## Tải dữ liệu và chạy thử Hadoop

Để huấn luyện lại, chạy `python download_data.py` từ thư mục dự án. Cần Python 3.11 trở lên, Internet và khoảng 3 GB trống. Script tải riêng Questions.csv và Tags.csv từ Kaggle vào `data/raw/`, kiểm tra SHA-256 và giữ nguyên tệp đã có. Nếu Kaggle yêu cầu đăng nhập, tải [StackSample](https://www.kaggle.com/datasets/stackoverflow/stacksample) bằng trình duyệt rồi giải nén hai CSV vào đó. Chạy lại script để kiểm tra.

Khi HDFS và YARN đã hoạt động, chạy thử cùng 1.000 câu trên hai môi trường. Mỗi lần dùng thư mục mới vì `runs/extended` và `runs/refined` đã có kết quả của báo cáo.

~~~powershell
$demo = "runs/demo-$(Get-Date -Format yyyyMMdd-HHmmss)"
.\start.ps1 -Engine local -Out $demo -Size 1000 -K 3 -Iterations 2
.\start.ps1 -Engine yarn -Out $demo -Size 1000 -K 3 -Iterations 2
~~~

Hai lượt thử này không thay đổi dashboard. Để chạy với quy mô của báo cáo, dùng thư mục mới, `-Size 10000 -K 8 -Iterations 60` cho cả hai lệnh.

## Tái lập từ kho nguồn trống

Chỉ dùng chuỗi lệnh dưới đây khi chưa có các thư mục kết quả. Đặt Questions.csv và Tags.csv trong data/raw hoặc cấu hình settings.local.json theo mẫu. Cần Python 3.11, Node.js và cụm HDFS/YARN sẵn sàng.

~~~powershell
npm.cmd ci --ignore-scripts
.\start.ps1 -Engine local -Out runs/extended -Iterations 60
.\start.ps1 -Engine yarn -Out runs/extended -Iterations 60
.\start.ps1 -Engine refine
.\start.ps1 -Engine yarn -Out runs/refined/k8 -Iterations 60
.\start.ps1 -Engine analytics
.\start.ps1 -Engine review
~~~

Nếu muốn đối chiếu riêng vòng đầu, tạo runs/real qua hai lượt local và yarn với -Iterations 1 rồi dùng -Engine verify. Lệnh `python release.py` dành cho thư mục phát hành đã có đủ kết quả, bao gồm runs/real và 8 ảnh minh chứng trong evidence.

Xem [hướng dẫn tự review trong 45 phút](HUONG_DAN_REVIEW.md) và chạy `.\start.ps1 -Engine review` để kiểm tra kết quả đã lưu.

## Demo ngoại tuyến

Mở dashboard.html bằng Chrome hoặc Edge. Tất cả dữ liệu đã được nhúng vào HTML. Không cần chạy Hadoop hay cài thư viện để mở. Liên kết tới Stack Overflow cần kết nối mạng.

- **Tổng quan** cho phép đổi phiên bản và nhánh A/B. Nhãn gợi ý lấy từ thẻ phổ biến nhất sau phân cụm nếu chiếm ít nhất 15% số câu trong cụm. Ngưỡng 15% là quy ước hiển thị. Số cụm chỉ là mã nội bộ.
- **Bản đồ 2D** dùng TruncatedSVD xấp xỉ trên đúng ma trận đầu vào của mỗi nhánh. Màu lấy từ kết quả K-Means trong không gian gốc. Bấm chú giải để lọc cụm, cuộn để phóng to, bấm điểm để xem hồ sơ. PNG ghi cả phiên bản, tỷ lệ phương sai và bộ lọc.
- **Dữ liệu** cho biết số câu đủ điều kiện và số đã lấy mẫu, tần suất từ, độ dài văn bản sau làm sạch và một ví dụ tiền xử lý.
- **Thực nghiệm** gồm kết quả TF-IDF trước đây và một khảo sát độc lập 32 chiều. Nút CSV xuất đủ 42 lần chạy.
- **Hadoop** đọc nhật ký tĩnh từ từng thư mục yarn, có thể tải CSV. Lượt đọc là số bản ghi cộng dồn qua các job. HDFS đọc/ghi là lưu lượng, không phải dung lượng đang lưu trữ.
- **Thử câu hỏi** nhận tiêu đề tiếng Anh và mô tả văn bản thuần. Bấm Gán cụm rồi chọn kết quả để mở hồ sơ. Khoảng cách d nhỏ hơn nghĩa là gần tâm hơn trong cùng mô hình. Năm tiêu đề gần nhất được xếp theo cosine TF-IDF tiêu đề gốc, độc lập với lựa chọn K.

## Tái lập phân tích mở rộng

Từ thư mục dự án, dùng Python 3.11 và Node.js 18 trở lên. Cần có runs/extended/input, runs/extended/local, runs/extended/yarn và runs/refined/k8/input. Giữ nguyên mẫu và nội dung từ điển giữa các lần chạy.

~~~powershell
npm.cmd ci --ignore-scripts
.\start.ps1 -Engine analytics
.\start.ps1 -Engine test
node test_study.cjs
node check_dashboard.cjs
~~~

Lệnh analytics tạo lại runs/analysis và dashboard.html. Nếu chỉ có thêm log và kết quả mới trên cùng mẫu, dùng `.\start.ps1 -Engine dashboard`. Tệp HTML được tạo từ dashboard.template.html, explore.js và dashboard.py. Chỉnh vào nguồn rồi xuất lại để tránh mất thay đổi.

### Cách đọc khảo sát SVD

analytics.py bổ sung cặp từ liền nhau trong mỗi trường sau lọc, chỉ giữ bigram xuất hiện ở ít nhất 10 câu. A và B dùng chung IDF tính trên tập câu hỏi có mô tả. B tăng trọng số tiêu đề gấp ba. study.cjs dùng phép lặp không gian con ngẫu nhiên và phân rã ma trận đối xứng nhỏ bằng ml-matrix để xấp xỉ TruncatedSVD. Học cơ sở 32 chiều trên B, chiếu A và B rồi chuẩn hóa L2. Bản đồ 2D được tính riêng.

Thử K = 4, 6, 8, 10, 12, 15, 20 với ba seed khởi tạo 27, 41, 83. Các Id khởi tạo trong từng cặp được chọn bằng K-Means++ trên hai vector ghép đôi. Dừng khi nhãn không đổi hoặc hết 150 vòng. Đo Silhouette Euclid trên cùng 1.000 Id. Chỉ nối Tags sau khi hoàn tất toàn bộ lượt chạy. Kết quả thô nằm trong runs/analysis/svd-sweep.csv. Không suy ra nguyên nhân từ một thay đổi riêng lẻ khi nhiều tham số đã thay đổi, không so trực tiếp Inertia giữa các không gian vector.

### Tiếp tục khi Hadoop bị gián đoạn

Chỉ chạy sau khi tiến trình cũ đã dừng, thư mục input còn nguyên và HDFS có dữ liệu gốc. Kiểm tra HADOOP_HOME, JAVA_HOME và trạng thái YARN. Dùng `python resume.py --out runs/refined/k8 --raw C:/Bigdata/PTDLL/data/raw`. Script đọc tâm của vòng cuối đã ghi trong history.csv và chạy từ vòng kế tiếp trong thư mục HDFS mới. hdfs.txt giữ gốc ban đầu, resume-path.txt ghi nơi tiếp tục. Thời gian B cộng dồn các bước đã xác nhận, bỏ qua thời gian gián đoạn. Nhật ký thô vẫn lưu lần lỗi. Bộ đếm trên dashboard chỉ tính các job có đầu ra xác nhận.

## Thử nghiệm bổ sung

Sau khi có runs/extended/input và kết quả runs/extended/yarn, chạy các lệnh sau từ thư mục dự án. Bản hiện tại đã có kết quả nên chỉ chạy experiment.py khi tạo mới. Nếu cần lưu một lần thử riêng hãy thêm --out runs/other. Dashboard mặc định đọc runs/refined.

~~~powershell
python experiment.py --raw C:/Bigdata/PTDLL/data/raw
python dashboard.py
node check_dashboard.cjs
~~~

experiment.py giữ nguyên mẫu, IDF và seed, loại từ nhiễu và từ có tần suất tài liệu dưới 10, giữ tiêu đề ban đầu nếu tập từ trống. B tăng trọng số tiêu đề gấp 3. Hai thay đổi được thử cùng nhau nên không thể kết luận riêng hiệu quả của từng thay đổi. K = 4, 8, 12 được chạy cục bộ với một seed. Sau khi tái tạo mẫu, chạy lại lệnh analytics trước khi xuất HTML.

Để thử trên YARN với cùng vector đã lọc, dùng `.\start.ps1 -Engine yarn -Out runs/refined/k8 -K 8 -Iterations 60` sau khi có runs/refined/k8/input/recipe.json. Sau đó chạy lại python dashboard.py. Chỉ dùng nút chọn phiên bản có ghi Hadoop YARN để xem kết quả chạy Hadoop.

Phần Python 3.11 chỉ dùng thư viện chuẩn. Mở PowerShell ở thư mục dự án. Script ưu tiên -Raw, sau đó data/raw và cấu hình raw trong settings.local.json.

## Chạy thử

~~~powershell
.\start.ps1 -Engine test
.\start.ps1 -Out "runs/demo-$(Get-Date -Format yyyyMMdd-HHmmss)" -Size 1000 -K 3 -Iterations 5
~~~

Mỗi lần chạy mới chọn -Out khác để giữ nguyên kết quả. Đọc toàn bộ Questions.csv một lượt ngay cả khi lấy mẫu nhỏ. Thư mục input được tái sử dụng trong cùng -Out, vì vậy khi đổi nguồn dữ liệu phải đổi -Out. Chạy lại riêng bước hậu kiểm bằng -EvaluateOnly.

## Hadoop trên Windows

Cần cụm đã cấu hình HDFS và YARN, Hadoop Streaming JAR, JAVA_HOME, HADOOP_HOME và Python trên các NodeManager. Nếu dùng nhiều máy, đặt WORKER_PYTHON thành tên lệnh Python có trên tất cả worker. Dùng đường dẫn không chứa khoảng trắng cho Python và dự án. Với Hadoop Windows đã khởi tạo trước đó, nếu dịch vụ chưa chạy, dùng start-dfs.cmd và start-yarn.cmd trong sbin của Hadoop. Không format NameNode hiện có. Kiểm tra NameNode localhost:9870 và ResourceManager localhost:8088 có worker RUNNING.

~~~powershell
.\start.ps1 -Engine yarn -Out runs/check-yarn -Size 1000 -K 3 -Iterations 2
.\start.ps1 -Engine yarn -Out runs/extended -Iterations 60
~~~

Lệnh thứ hai dùng lại cùng input với lần chạy local extended nếu thư mục đã có. Mỗi vòng dùng 1 job, 2 reducer. Job cuối chỉ dùng mapper để gán nhãn. Xem yarn/hdfs.txt để biết thư mục riêng trên HDFS, yarn/hadoop.log để xem log. Nếu job lỗi, kiểm tra log rồi chọn thư mục đầu ra mới. Chế độ local dùng cùng hàm map và reduce, sắp xếp bằng Python và không gửi job lên YARN.

## Mã nguồn và đầu ra

- prepare.py đọc CSV nhiều dòng latin1, lọc năm 2013–2015, chưa đóng, điểm không âm, lấy mẫu reservoir từng năm với seed 27. A chỉ gồm tiêu đề, B thêm tối đa 100 token mô tả sau lọc. Hai nhánh chia sẻ IDF học từ B và cùng các Id khởi tạo.
- run.py điều phối K-Means Euclid, giữ tâm cũ cho cụm rỗng, dừng khi dịch chuyển lớn nhất dưới 0,0001 hoặc đạt giới hạn. worker.py xử lý từng bản ghi, cluster.py gửi job thật.
- evaluate.py chỉ đọc Tags.csv sau khi cả hai mô hình chạy xong. Silhouette tính trên cùng tối đa 1.000 Id. dominant_tag_share là tỷ lệ câu có thẻ phổ biến nhất của cụm trong các câu nối được thẻ. Đây là chỉ số mô tả đa nhãn.
- Trong local/ hoặc yarn/, mở comparison.csv để xem tổng hợp. seconds đo vòng lặp và gán cuối, gồm ghi tâm, không gồm chuẩn bị dữ liệu và hậu kiểm. A/ và B/ chứa history.csv, centers-*.json, assignments.json (Id → [cụm, khoảng cách bình phương]), profiles.json (từ khóa, thẻ, ví dụ) và stats.json.
- Chạy trực tiếp trên nền tảng khác bằng python run.py --raw data/raw --out runs/new --engine local --iterations 60.

Nguồn dữ liệu là các tác giả câu hỏi [Stack Overflow / Kaggle StackSample](https://www.kaggle.com/datasets/stackoverflow/stacksample), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Phần dữ liệu trích xuất, làm sạch và chuyển thành vector trong kho được chia sẻ theo cùng giấy phép. Tra cứu bài gốc và tác giả theo liên kết trên dashboard hoặc https://stackoverflow.com/questions/ID với ID là mã câu hỏi. Hai CSV gốc không nằm trong Git.

## Kiểm tra tính nhất quán

Trong runs/real, local chạy tối đa 15 vòng và yarn chạy thử 1 vòng. Dùng python verify.py runs/real để đối chiếu tâm và nhãn ngay sau vòng đầu tiên. Trong runs/extended, local chạy tối đa 60 vòng. Không so sánh trực tiếp số liệu 1 vòng với số liệu đã hội tụ.
