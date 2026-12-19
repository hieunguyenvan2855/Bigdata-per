# Tự review dự án StackSample trong 45 phút

Mục tiêu là tự giải thích được vì sao một câu hỏi vào một cụm, Hadoop thực hiện phần nào và số liệu cho phép kết luận đến đâu. Mở thư mục C:\Bigdata-per trong VS Code. Dùng Ctrl+P để tìm tệp, ví dụ gõ worker.py:22.

## 1. Xem sản phẩm và chạy kiểm tra trong 5 phút

Mở PowerShell tại thư mục dự án.

~~~powershell
Set-Location C:\Bigdata-per
.\start.ps1 -Engine review
.\start.ps1 -Engine test
node test_study.cjs
node check_dashboard.cjs
~~~

- review dùng Python và kết quả đã lưu. Tìm hai dòng Confirmed jobs với 59 và 39, cuối cùng là 42 lượt thử SVD. Mỗi nhánh phải có đủ 10.000 Id với nhãn local và YARN trùng nhau.
- test chạy 6 kiểm thử nhỏ. Silhouette 1 trên dữ liệu giả lập 12 câu chỉ cho biết bài kiểm tra đạt.
- Hai lệnh Node kiểm tra thuật toán và dashboard. Kỳ vọng 10 dòng mismatches 0, mỗi dòng 10.000 câu. Đây là 100.000 lượt kiểm tra trên cùng mẫu, không phải 100.000 câu độc lập.
- Mở [dashboard.html](dashboard.html), chọn Gốc · Hadoop YARN · K = 8. Xem Tổng quan, chọn A rồi B. Để thử câu hỏi mới, vào Thử câu hỏi rồi bấm Gán cụm A và B.

Không cần mở dịch vụ Hadoop cho các thao tác trên. Không chạy lại vào runs/extended hoặc runs/refined/k8 vì đã có kết quả.

## 2. Theo một câu hỏi từ CSV tới vector trong 8 phút

Câu hỏi nghiên cứu chính là liệu thêm mô tả có giúp gom những câu hỏi cùng chủ đề tốt hơn, và thời gian tăng bao nhiêu. Hai nhánh dùng cùng Id, cùng K, cùng bộ IDF, cùng Id khởi tạo. Mỗi nhánh có tọa độ tâm riêng.

~~~text
Questions.csv → prepare.py → clean.jsonl → A.tsv và B.tsv
   → run.py → cluster.py → Hadoop Streaming → worker.py
   → centers và assignments → evaluate.py + Tags.csv → dashboard.py
~~~

1. Đọc [start.ps1](start.ps1) để tìm Python, --raw, --out, --engine. Nếu data/raw trống, script dùng C:/Bigdata/PTDLL/data/raw. Tên tham số PowerShell dùng một dấu gạch, tham số Python dùng hai dấu.
2. Mở [prepare.py](prepare.py) ở sample() dòng 25. CSV có trường nhiều dòng nên đọc bằng csv.DictReader. Chọn 2013–2015, chưa đóng, Score từ 0, còn từ ở cả hai trường. Reservoir sampling giữ một mẫu ngẫu nhiên giới hạn ở mỗi năm mà không nạp toàn bộ CSV vào RAM.
3. Xem [sample.json](runs/extended/input/sample.json). Ba năm có 187.591, 194.545, 204.100 câu đủ điều kiện. Lấy lần lượt 3.334, 3.333, 3.333 câu với seed 27. Đây là mẫu cân bằng theo năm.
4. Đọc words(), body(), vector(). Mô tả bỏ HTML, khối pre và URL, giữ tối đa 100 từ sau lọc. A chỉ có từ thuộc Title. B dùng Title và Body. IDF chung học trên B nên A vẫn dùng thống kê từ toàn tập B. Mỗi trọng số bằng số lần xuất hiện nhân [1 + ln((N+1)/(df+1))], rồi chia vector cho độ dài L2.

~~~powershell
Get-Content runs/extended/input/clean.jsonl -First 1
Get-Content runs/extended/input/A.tsv -First 1
Get-Content runs/extended/input/B.tsv -First 1
.\start.ps1 -Engine review -QuestionId 16372430
~~~

Câu 16372430 hỏi về quản lý bộ nhớ trong JavaScript. Nhánh A gốc có sáu từ clean, memory, browser, javascript, objects, classes. Nhánh B thêm các từ như scene và scripts. Mỗi dòng TSV là Id, dấu tab và vector thưa JSON. Từ không có trong câu được hiểu có trọng số 0.

| Lần chạy | Cụm | Số câu trong cụm | Bình phương khoảng cách tới tâm |
|---|---:|---:|---:|
| Gốc A | 0 | 1.507 | 0,983407 |
| Gốc B | 6 | 3.734 | 0,990990 |
| Lọc từ A | 1 | 853 | 0,976229 |
| Lọc từ B | 2 | 5.128 | 0,991444 |

Trong A lọc từ, javascript xuất hiện ở 241/853 câu theo thẻ. Trong B lọc từ, câu này vào cụm hỗn hợp rất lớn. Ví dụ cho thấy thêm mô tả có thể làm mờ chủ đề ở từng câu, ngay cả khi chỉ số trung bình tăng. Không dựa vào số hiệu cụm để ghép cụm của hai mô hình. Đổi QuestionId thành Id lấy trong profiles.json để tự thử.

## 3. Giải thích một vòng K-Means trong 10 phút

Đọc theo chuỗi gọi sau.

| Vị trí | Điều cần chỉ được trong mã |
|---|---|
| [run.py](run.py) main(), initialize() | Nạp A/B, kiểm tra Id, chọn 8 Id có vector phân biệt ở cả hai nhánh. K-Means Hadoop dùng khởi tạo ngẫu nhiên. |
| [run.py](run.py) train() dòng 33 | Lặp cập nhật tâm. Local sắp xếp cặp theo khóa bằng Python. YARN gọi remote.job(). |
| [cluster.py](cluster.py) job() dòng 44 | Đưa worker và tâm lên tác vụ bằng -files. Đầu vào ở HDFS. Mỗi vòng dùng hai reducer. |
| [worker.py](worker.py) mapper() dòng 22 | Tính d² = ‖x‖² + ‖c‖² − 2x·c. Chọn tâm có d² nhỏ nhất. Xuất mã cụm và [1, d², vector]. Hàm norm() ở đây trả bình phương chuẩn. |
| Shuffle | Hadoop gom và sắp xếp bản ghi cùng khóa. Hai reducer có thể xử lý tám khóa. Không có combiner riêng. |
| [worker.py](worker.py) reduce_sorted() dòng 34 | Cộng vector và số lượng, chia tổng vector cho số câu. Không chuẩn hóa lại tâm. Cộng d² để theo dõi SSE. |
| [run.py](run.py) train() | Giữ tâm cũ nếu cụm rỗng. Dừng khi dịch chuyển lớn nhất dưới 0,0001 hoặc chạm giới hạn. Job cuối chỉ Map để gán lại với tâm mới nhất. |

**Tự tính bằng tay.** Với điểm 0, 2, 8, 10 và tâm 0, 10, Mapper chia thành [0,2] và [8,10]. Reducer cho tâm 1 và 9. SSE trước cập nhật là 8, sau cập nhật là 4. Vòng sau tâm đứng yên. Mở test_project.py để xem bài kiểm tra Streaming.

~~~powershell
Get-Content runs/refined/k8/yarn/config.json
Import-Csv runs/refined/k8/yarn/B/history.csv | Select-Object -Last 3
Get-Content runs/refined/k8/yarn/B/stats.json
~~~

Ở vòng 25, độ dịch tâm khoảng 0,000511 vẫn trên ngưỡng. Vòng 26 bằng 0 nên dừng. Cột sse_before_update dùng tâm đầu vòng. Inertia cuối dùng tâm sau khi gán lại, có thể khác SSE cuối nếu dừng vì giới hạn vòng.

## 4. Kiểm tra bằng chứng Hadoop trong 7 phút

HDFS lưu đầu vào, tâm và đầu ra. YARN quản lý tài nguyên và tác vụ. Python trên máy điều phối chuẩn bị TF-IDF, gửi từng job, kiểm tra hội tụ và hậu kiểm. Cụm chỉ có một máy nên không kết luận về tốc độ khi tăng số máy.

~~~powershell
Get-Content runs/refined/k8/yarn/hdfs.txt
Get-Content runs/refined/k8/yarn/resume-path.txt
$jobs = Import-Csv runs/analysis/jobs-k8.csv
$jobs | Group-Object mode | Select-Object Name,Count
$jobs | Where-Object stage -eq labels | Format-Table mode,maps,reduces,records
Select-String -Path runs/refined/k8/yarn/hadoop.log -Pattern 'Running job:|completed successfully|Streaming Command Failed' | Select-Object -Last 6
~~~

- Gốc có 15 + 42 vòng và hai job gán nhãn, tổng 59. Lọc từ có 11 + 26 vòng và hai job gán nhãn, tổng 39, gồm A 12 và B 27. Hai job labels có 0 reducer.
- Đọc [jobs.py](jobs.py) để biết cách trích xuất. Một lần gửi job ở B vòng 11 bị gián đoạn khi nhận trạng thái. [resume.py](resume.py) dùng tâm sau vòng 10 và ghi tiếp vào đường dẫn HDFS riêng. Bảng chỉ tính một kết quả xác nhận cho mỗi bước. Không lấy tổng thời gian liên tục để so với lần gốc.
- Nếu dịch vụ đang bật, xem [NameNode](http://localhost:9870) và [ResourceManager](http://localhost:8088). Nếu không, dùng log, CSV và trang Hadoop trên dashboard. Đây là ảnh chụp số liệu theo lần chạy, không cập nhật trực tiếp.

## 5. Đọc kết quả và phản biện trong 8 phút

Đọc [evaluate.py](evaluate.py) từ dòng 44. Tags.csv chỉ được nối sau khi đã gán nhãn. Một câu có thể có nhiều thẻ. Mỗi cụm chọn thẻ phổ biến nhất, cộng số câu có thẻ đó rồi chia cho tổng số câu có thẻ. Ví dụ 30 trong 100 câu mang thẻ phổ biến nhất thì cụm đóng góp 30 câu khớp. Đây không phải độ chính xác phân loại. 100% tag coverage chỉ có nghĩa nối được thẻ cho mọi câu.

| Hadoop K = 8 | Vòng | Silhouette | Khớp thẻ | Cụm lớn nhất |
|---|---:|---:|---:|---:|
| Gốc A | 15 | 0,001744 | 14,67% | 70,73% |
| Gốc B | 42 | 0,002336 | 18,31% | 37,34% |
| Lọc từ A | 11 | 0,003016 | 14,43% | 78,64% |
| Lọc từ B | 26 | 0,005373 | 21,30% | 51,28% |

- So A và B **trong bản gốc** để trả lời câu hỏi nghiên cứu. B tăng 3,64 điểm phần trăm khớp thẻ. Thời gian tăng từ khoảng 380 lên 1.224 giây. Silhouette gần 0 cho thấy độ tách cụm còn yếu trên mẫu 1.000 Id.
- [experiment.py](experiment.py) lọc nhiễu, bỏ từ xuất hiện dưới 10 câu và tăng trọng số tiêu đề ở B gấp ba. B lọc từ khớp thẻ nhiều hơn B gốc, đồng thời cụm lớn nhất tăng lên 51,28%. Không thể quy toàn bộ thay đổi cho một kỹ thuật.
- [analytics.py](analytics.py) và [study.cjs](study.cjs) chạy riêng trên máy cục bộ. Thêm bigram, giảm còn 32 chiều, chuẩn hóa L2, khởi tạo K-Means++ trên cặp A/B. Có 7 K × 3 seed × 2 nhánh. Xem [CSV 42 lượt](runs/analysis/svd-sweep.csv). K = 20 đạt Silhouette trung bình cao nhất trong dải thử, cũng là biên trên. Chưa chứng minh tối ưu toàn cục. Không trình bày SVD 32 chiều như kết quả Hadoop.
- Bản đồ 2D là phép chiếu riêng từ các vector TF-IDF. Chỉ giữ khoảng 0,6–0,9% phương sai. Không dùng hình để kết luận cụm tốt hay xấu.

## 6. Tập demo trong 7 phút

1. **Tổng quan** — Nêu câu hỏi nghiên cứu, mở Gốc K=8, chỉ ra cùng mẫu và hai đầu vào.
2. **Dữ liệu** — Cho xem ví dụ làm sạch. Mở prepare.py để chỉ vị trí tách Title và Body.
3. **Hadoop** — Chọn bản lọc từ. Mở worker.py và giải thích một job có Map, Shuffle, Reduce. Tìm hai dòng labels.
4. **Bản đồ 2D** — Lọc một cụm rồi chọn một điểm để xem từ khóa, thẻ và câu hỏi gần tâm. Nhãn gợi ý dùng thẻ đứng đầu khi đạt ít nhất 15%, còn lại ghi hỗn hợp. Đây là quy ước hiển thị.
5. **Thực nghiệm** — Giải thích hội tụ, bảng khớp thẻ và giới hạn của khảo sát SVD. Mở [dashboard.py](dashboard.py) để chỉ cách ghép dữ liệu vào [dashboard.template.html](dashboard.template.html) và [explore.js](explore.js).
6. **Thử câu hỏi** — Nhập “How to open a new activity in Android?”, bấm Gán cụm A và B. predict() chọn tâm Euclid, còn related() dùng cosine giữa các tiêu đề. Dashboard hiển thị d, tệp assignments.json lưu d². Khoảng cách không phải xác suất dự đoán.

Nếu cần chạy trực tiếp trên dữ liệu thật, dùng thư mục mới. Lệnh dưới đây vẫn đọc toàn bộ Questions.csv để lấy mẫu.

~~~powershell
$demo = "runs/review-$(Get-Date -Format yyyyMMdd-HHmmss)"
.\start.ps1 -Engine local -Out $demo -Size 1000 -K 3 -Iterations 5
~~~

Giới hạn 5 vòng có thể khiến converged bằng False. Muốn chạy đúng mẫu đó trên Hadoop khi dịch vụ sẵn sàng, dùng lại các tham số trên với -Engine yarn và cùng $demo. Các lượt demo riêng không tự thêm vào dashboard.

**Tự kiểm tra trước khi bảo vệ.** Đóng tài liệu và thử giải thích vì sao 8 cụm chỉ cần 2 reducer, 37 vòng lại có 39 job, 100% nối được thẻ vẫn có thể chỉ khớp 21,30%, và vì sao K=20 chưa phải cấu hình Hadoop đã kiểm chứng.
