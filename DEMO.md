# StackSample · Demo 5 phút

Giải nén trước khi mở. Nhấp đúp **Mo-Dashboard.cmd** trên Windows hoặc mở **dashboard.html** bằng Chrome hay Edge. Có thể dùng ngoại tuyến. Chỉ các liên kết đến câu hỏi gốc cần mạng.

1. **0:00–0:40 · Câu hỏi nghiên cứu.** Tại Tổng quan, giữ Gốc · Hadoop YARN · K = 8. So sánh 10.000 câu hỏi dùng riêng tiêu đề (A) và dùng thêm tối đa 100 từ mô tả (B). Hai nhánh dùng cùng ID câu hỏi và cùng ID tâm khởi tạo.
2. **0:40–1:20 · Dữ liệu.** Chỉ vào thống kê ba năm và ví dụ làm sạch. Mẫu cân bằng theo năm. Tags chỉ dùng sau phân cụm.
3. **1:20–2:20 · Hadoop.** Chuyển giữa hai lần chạy YARN. Giải thích Mapper chọn tâm gần nhất, Hadoop gom theo mã cụm, Reducer tính trung bình. Bản lọc từ có 11 + 26 vòng và 2 job chỉ Map để gán nhãn cuối. Tổng cộng 39 job đã xác nhận. Bảng đọc từ log, không cập nhật trực tiếp.
4. **2:20–3:10 · Bản đồ.** Chọn Lọc từ · Hadoop YARN · K = 8, nhánh B. Lọc cụm Android rồi bấm một điểm để xem hồ sơ. Có 354/385 câu mang thẻ Android. Đối chiếu với cụm 2 hỗn hợp có 5.128 câu. Bản đồ chỉ giữ dưới 1% phương sai nên không dùng để chấm điểm.
5. **3:10–4:10 · Thực nghiệm.** Ở bản gốc, tỷ lệ khớp thẻ tăng từ 14,67% lên 18,31% khi thêm mô tả. Bản B lọc từ đạt 21,30% nhưng cụm lớn nhất chiếm 51,28%. Khảo sát SVD 32 chiều gồm 42 lượt chạy cục bộ. K = 20 dẫn đầu trong dải đã thử, chưa khẳng định là tối ưu.
6. **4:10–5:00 · Thử câu hỏi.** Nhập “How to open a new activity in Android?” rồi bấm Gán cụm A và B. Nhấn vào một kết quả để xem cụm. Gán cụm dùng khoảng cách Euclid, tìm tiêu đề tương tự dùng cosine. Tỷ lệ khớp thẻ không phải độ chính xác dự đoán.

Dữ liệu lấy từ [Stack Overflow / Kaggle StackSample](https://www.kaggle.com/datasets/stackoverflow/stacksample), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Tiêu đề và ví dụ liên kết đến câu hỏi gốc. Bản demo chứa dữ liệu đã xử lý và kết quả từ mô hình chạy trên một máy.
