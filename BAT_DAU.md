# Chạy và kiểm tra dự án StackSample

**Muốn xem ngay** — Giải nén, nhấp đúp Mo-Dashboard.cmd hoặc mở dashboard.html. Xem [kịch bản 5 phút](DEMO.md).

**Muốn kiểm tra lại** — Mở PowerShell tại thư mục chứa start.ps1. Cần Python 3.11. Hai lệnh Node dùng Node.js 18 trở lên. Cài ml-matrix từ tệp khóa trước khi chạy test_study.cjs trên máy mới.

~~~powershell
.\start.ps1 -Engine test
.\start.ps1 -Engine verify
.\start.ps1 -Engine review
npm.cmd ci --ignore-scripts
node test_study.cjs
node check_dashboard.cjs
~~~

Bản ZIP đầy đủ kèm kết quả rút gọn để kiểm tra ngoại tuyến. Dấu hiệu đạt gồm 6 kiểm thử Python, hai dòng different_labels 0, 59 và 39 job xác nhận, đủ 42 lượt SVD, 10 dòng mismatches 0. Không cần CSV gốc cho các bước này. Kiểm tra offline không thay thế việc chạy Hadoop thật.

**Muốn demo localhost** — Chạy lệnh sau, mở [dashboard](http://127.0.0.1:8000/dashboard.html) rồi nhấn Ctrl+C khi xong. Nếu cổng bận, đổi cả lệnh và URL sang 8001.

~~~powershell
.\start.ps1 -Engine demo -Port 8000
~~~

Máy chủ chỉ phục vụ dashboard.html qua địa chỉ loopback. Nếu muốn tạo lại HTML từ kết quả đã lưu, dùng `.\start.ps1 -Engine dashboard`.

## Cấu hình khi chuyển máy

Sao chép settings.example.json thành settings.local.json trên máy mới nếu cần. Điền đường dẫn Python, thư mục dữ liệu, Hadoop và JDK bằng dấu / hoặc dấu \\ trong JSON. Bỏ trống các đường dẫn chương trình nếu đã có Python trên PATH và đã đặt HADOOP_HOME, JAVA_HOME. Dùng đường dẫn không chứa khoảng trắng cho Hadoop Streaming. Tệp cấu hình riêng không nằm trong Git hoặc bản ZIP.

Dữ liệu gốc [StackSample](https://www.kaggle.com/datasets/stackoverflow/stacksample) gồm Questions.csv và Tags.csv. Đặt vào data/raw hoặc dùng -Raw. Các lệnh sau tạo lượt demo mới, dùng cùng mẫu ở cả hai môi trường.

~~~powershell
$demo = "runs/demo-$(Get-Date -Format yyyyMMdd-HHmmss)"
.\start.ps1 -Engine local -Out $demo -Size 1000 -K 3 -Iterations 2
.\start.ps1 -Engine yarn -Out $demo -Size 1000 -K 3 -Iterations 2
Import-Csv "$demo/yarn/comparison.csv" | Format-Table
~~~

Lệnh YARN cần cụm đã cấu hình và NodeManager đang RUNNING. Nếu dịch vụ trên Windows đang tắt, mở start-dfs.cmd và start-yarn.cmd trong thư mục sbin của Hadoop. JobHistory dùng mapred.cmd historyserver từ bin trong một terminal riêng. Không format lại NameNode. Hai vòng chỉ dùng để demo đường đi dữ liệu. Các thư mục demo riêng không tự thêm vào dashboard.

## Tìm minh chứng

| Vị trí | Nội dung |
|---|---|
| evidence/01 và 02 | NameNode và thư mục input trên HDFS |
| evidence/03, 04 và 05 | YARN, JobHistory và Counters của job 0064 |
| evidence/06 đến 08 | Tổng quan, bản đồ và số liệu Hadoop trên dashboard |
| runs/analysis/jobs-extended.csv và jobs-k8.csv | 59 và 39 job trong hai bảng đối chiếu |
| runs/analysis/svd-sweep.csv | Kết quả 42 lượt SVD chạy cục bộ |
| runs/extended/yarn và runs/refined/k8/yarn | comparison.csv, hadoop.log, hồ sơ, tâm, nhãn và lịch sử từng nhánh |

YARN hiển thị toàn bộ ứng dụng trên cụm, bao gồm lần chạy thử và lần gián đoạn. Tổng 98 chỉ tính các bước được xác nhận của hai thí nghiệm đầy đủ. Ở B lọc từ, vòng 11 được gửi lại từ checkpoint vòng 10. Bảng thời gian loại khoảng gián đoạn. Mốc HDFS trong tệp văn bản là đường dẫn trên máy gốc.

## Phạm vi bản đóng gói

Gói đầy đủ chứa mã, kết quả và mẫu đã xử lý. Không chứa CSV gốc, môi trường Python, node_modules, hồ sơ trình duyệt, lịch sử Git hoặc tất cả checkpoint trung gian. Không dùng resume.py để chạy tiếp bản đã hoàn tất. Các tệp kết quả và ảnh có thông tin máy, tiêu đề câu hỏi và ID. Xem lại trước khi công bố.

Kho Git có sẵn dashboard, ảnh và kết quả chọn lọc. Tệp counters.log chỉ giữ thông tin cần cho dashboard, không chứa đường dẫn HDFS riêng. Chạy `python download_data.py` khi cần hai CSV gốc. Xem [README](README.md) và [hướng dẫn review](HUONG_DAN_REVIEW.md).
