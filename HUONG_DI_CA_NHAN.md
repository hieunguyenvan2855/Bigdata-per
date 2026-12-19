# Đề cương cá nhân môn Big Data

**Tên chung đã đăng ký**  
Áp dụng mô hình MapReduce vào thuật toán K-means để phân cụm chủ đề các câu hỏi lập trình

**Hướng cá nhân đề xuất**  
Đánh giá ảnh hưởng của phần mô tả câu hỏi đến chất lượng phân cụm chủ đề trên StackSample bằng K-Means và Hadoop MapReduce.

## 1. Chốt phạm vi với nhóm

Ảnh yêu cầu mỗi người nộp một quyển báo cáo và slide, hạn 20/12, có phần tìm hiểu chung và phần áp dụng riêng. Ảnh nhắc Adult, còn tài liệu nhóm ghi StackSample. Cần xác nhận bộ dữ liệu trước khi triển khai. Các yêu cầu chi tiết về Hadoop và 5 chương dưới đây lấy từ tài liệu nhóm.

**Tin nhắn đăng ký có thể gửi nhóm**

Mình đăng ký hướng so sánh phân cụm chỉ dùng tiêu đề với phân cụm dùng thêm mô tả. Mình dùng Hadoop Streaming Python trên HDFS/YARN, K-Means chuẩn với khoảng cách Euclid, TF-IDF unigram chuẩn hóa L2. Dự kiến lấy 10.000 câu hỏi StackSample giai đoạn 2013–2015, phân tầng theo năm, seed 27. Mình sẽ đo chất lượng cụm, thời gian chạy và dùng Tags để hậu kiểm sau phân cụm. Mọi người kiểm tra giúp mình có trùng hướng với ai không nhé.

## 2. Câu hỏi nghiên cứu

Liệu thêm phần mô tả giúp gom các câu hỏi cùng công nghệ tốt hơn, và thời gian xử lý tăng bao nhiêu?

Ví dụ minh họa tự đặt, tiêu đề “How do I fix a connection timeout?” chưa cho biết công nghệ. Mô tả có thể nhắc MySQL và JDBC hoặc Python và requests. Ngược lại, mô tả dài có thể đưa thêm nhiều từ chung chung. Hai khả năng này đều cần kiểm chứng.

TV1 dùng tiêu đề nhân đôi cùng 150 từ mô tả, Spherical K-Means và đối chứng Spark. Điểm riêng của bài này là thay đổi có kiểm soát phần văn bản đầu vào và dùng K-Means Euclid. Có thể dùng chung ngôn ngữ Python nhưng tự viết dự án độc lập. TV2–TV5 chưa điền hướng trong bản tài liệu đã nhận.

## 3. Thiết kế hai lần chạy

| Thành phần | A | B |
|---|---|---|
| Văn bản | Chỉ Title | Title một lần và tối đa 100 từ đầu Body đã làm sạch |
| Câu hỏi | Cùng danh sách Id | Cùng danh sách Id |
| Đặc trưng | TF-IDF unigram, L2 | TF-IDF unigram, L2 |
| K-Means | Euclid, K = 8 | Euclid, K = 8 |

Các con số là lựa chọn ban đầu để kiểm soát khối lượng công việc. K = 8 là mốc so sánh cố định, chưa có căn cứ gọi là tối ưu.

1. Đọc Questions.csv bằng trình đọc CSV hỗ trợ trường nhiều dòng, thử latin1 theo tài liệu nhóm. Chọn năm 2013–2015, câu chưa đóng, Score ≥ 0. Bỏ HTML, URL và khối mã dài, giữ thuật ngữ như c++, c#, .net. Yêu cầu cả tiêu đề và mô tả còn nội dung sau làm sạch.
2. Lấy ngẫu nhiên 3.334, 3.333 và 3.333 câu tương ứng từng năm với seed 27. Lưu danh sách Id và số bản ghi qua từng bước. Nếu thiếu mẫu, giảm quy mô và ghi lại số thực tế.
3. Để cô lập tác động của việc thêm mô tả, học chung từ điển và IDF từ văn bản B, rồi biến đổi A và B bằng cùng bộ trọng số. A chỉ có từ xuất hiện trong tiêu đề nhưng dùng thống kê chung của tập B. Loại đồng thời ở cả hai tập các Id có vector rỗng ở một trong hai nhánh. Ghi số còn lại.
4. Chọn cùng 8 Id khởi tạo có vector phân biệt trong cả hai nhánh. Dùng tâm tương ứng của từng nhánh. Dừng khi dịch chuyển lớn nhất của một tâm dưới 0,0001 hoặc đủ 15 vòng. Nếu còn thời gian, chạy thêm hai bộ tâm khởi tạo giống nhau giữa A và B để xem kết quả có ổn định không.

## 4. Phần MapReduce cần tự cài đặt

- Dùng Python chuẩn bị vector thưa, ghi mỗi câu hỏi trên một dòng gồm Id và các cặp chỉ số từ, trọng số. Đưa dữ liệu sạch, vector và tâm ban đầu lên HDFS, tách thư mục A và B.
- Mapper đọc tâm hiện tại, tìm tâm có bình phương khoảng cách Euclid nhỏ nhất, xuất mã cụm và vector kèm số đếm 1.
- Hadoop gom theo mã cụm. Reducer cộng vector và số đếm, chia tổng vector cho số điểm. Giữ nguyên trung bình này, không chuẩn hóa lại tâm.
- Chương trình điều phối chạy một job YARN mỗi vòng, lưu tâm mới lên HDFS, giữ tâm cũ nếu cụm rỗng và ghi sự kiện đó. Ghi thời gian, độ dịch tâm và số câu từng cụm.
- Sau vòng cuối, chạy lại bước gán với tâm cuối để xuất Id và mã cụm. Kiểm tra mỗi Id xuất hiện đúng một lần, tổng số câu bằng số đầu vào. Chỉ lúc này mới nối Tags.csv.
- Kiểm thử nhỏ trước khi chạy dữ liệu thật. Với bốn điểm một chiều 0, 2, 8, 10 và hai tâm 0, 10, sau một vòng tâm phải là 1 và 9.

## 5. Cách đọc kết quả

| Chỉ số | A | B | Cách hiểu |
|---|---|---|---|
| Silhouette Euclid trên cùng 1.000 Id mẫu | — | — | Cao hơn cho thấy cụm tách rõ hơn trong không gian tương ứng |
| Tỷ lệ câu có thẻ phổ biến nhất cụm, tính trên toàn bộ câu có thẻ | — | — | Cao hơn cho thấy mức đồng nhất theo thẻ cao hơn |
| Tỷ lệ câu trong cụm lớn nhất | — | — | Kiểm tra một cụm có chiếm gần hết dữ liệu hay không |
| Thời gian tạo vector và thời gian chạy K-Means | — | — | Đo riêng từng công đoạn trên cùng máy |
| Số vòng lặp | — | — | Ghi rõ hội tụ hay chạm giới hạn |

Cách hậu kiểm đa nhãn cho mỗi cụm là tìm thẻ xuất hiện ở nhiều Id nhất. Đếm mỗi câu có thẻ đó một lần dù câu có nhiều thẻ. Cộng số câu khớp của tất cả cụm rồi chia cho tổng số câu có thẻ. Báo cáo thêm tỷ lệ Id nối được với Tags. Đây là chỉ số mô tả, không phải độ chính xác dự đoán. Thẻ phổ biến có thể lấn át chủ đề hẹp.

Mỗi cụm trình bày 5 từ có trọng số tâm cao nhất, 5 thẻ phổ biến và 2 tiêu đề gần tâm nhất. Đặt tên chủ đề sau khi đọc. Không mặc định cụm số 1 của A tương ứng cụm số 1 của B. Chọn một vài Id để giải thích khi nào phần mô tả giúp ích hoặc gây nhiễu. Nếu các chỉ số trái chiều, trình bày sự đánh đổi. Không kết luận từ Silhouette đơn lẻ.

## 6. Báo cáo và slide

**Phần tìm hiểu chung**

- Chương 1 giới thiệu bài toán, mục tiêu cá nhân và phạm vi dữ liệu.
- Chương 2 giải thích TF-IDF, K-Means, HDFS, YARN và cách tính tâm bằng MapReduce.

**Phần áp dụng riêng**

- Chương 3 trình bày lọc mẫu, thiết kế A/B, sơ đồ dữ liệu và giả mã.
- Chương 4 đưa cấu hình máy, ảnh NameNode và ResourceManager, log hội tụ, bảng so sánh, hồ sơ cụm và ví dụ câu hỏi. Nếu chạy trên một máy, ghi rõ giới hạn đó.
- Chương 5 trả lời câu hỏi nghiên cứu, nêu hạn chế và hướng mở rộng. Thêm tài liệu tham khảo và phụ lục lệnh chạy.
- Ghi nguồn Stack Overflow / Kaggle StackSample và CC BY-SA 3.0 theo tài liệu nhóm. Chỉ đưa số liệu từ lần chạy của bản thân.

**Gợi ý 8 slide**  
1. Tên đề tài và câu hỏi nghiên cứu
2. Ví dụ tiêu đề mơ hồ
3. Dữ liệu và cách lấy mẫu
4. Sơ đồ một vòng MapReduce
5. Thiết kế A/B
6. Minh chứng chạy YARN và hội tụ
7. Bảng kết quả và ví dụ cụm
8. Kết luận, hạn chế

## 7. Thứ tự ưu tiên đến hạn 20/12

1. Xác nhận dữ liệu, đăng ký hướng, kiểm tra Hadoop và chạy thử một job YARN.
2. Chạy xuyên suốt cả A và B trên 1.000 câu với K = 3 và 2 vòng để kiểm tra chương trình. Đây chỉ là bước thử.
3. Chạy thí nghiệm chính, lưu log, chụp ảnh, xuất bảng và biểu đồ. Nếu máy chậm, giảm mẫu đều cho cả hai nhánh và công bố quy mô thật.
4. Hoàn thiện báo cáo, slide và tập demo một vòng lặp với mẫu nhỏ. Ưu tiên hai lần chạy đầy đủ trước khi mở rộng khảo sát K.
