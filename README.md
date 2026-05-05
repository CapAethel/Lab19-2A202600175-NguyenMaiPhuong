# LAB DAY 19 : XÂY DỰNG HỆ THỐNG GRAPHRAG VỚI TECH COMPANY CORPUS

## MỤC TIÊU BÀI HỌC:
- Hiểu rõ quy trình trích xuất thực thể (entity extraction) và quan hệ (relation extraction) từ văn bản thô
- làm quen với các thử viện quản lý đồ thị : networkx, neo4j và frameworj mã nguồn mở noderag
- xây dựng hoàn chỉnh 1 pipeline graphrag : từ lập chỉ mục đến truy vấn đa bước
- đánh giá sự khác biệt về độ chính xác giữa flat rag và graph rag

## PHẦN 1 : NGHIÊN CỨU VÀ CHUẨN BỊ
trước khi bắt đầu code , sinh viên cần tìm hiểu các khái niệm và công cụ sau :
### 2.1 quy trình xử lí dữ liệu đồ thị
sinh viên cần trả lời các câu hỏi sau :
- entity extraction : làm sao llm phân biệt đc thực thể và thuộc tính ?
- graph construction : tại sao việc khử trùng lặp lại quan trọng trong đồ thị
- query answering:  sự khác biệt giữa duyệt đồ thị theo chiều rộng  và tìm kiếm vector bình thường là gì
### 2.2 : tìm hiểu công cụ 
- networkx, neo4j, noderag
## environment setup
pip install networkx matplotlib neo4j openai pandas

## hướng dẫn thực hành :
bước 1 : data : cào từ các trang wiki của các công ty tech, ít nhất 10 trang
bước 2: trích xuất thực thể và quan hệ: dùng llm để đọc bộ dữ liệu tech company cỏpus và chuyển đổi thành các bộ ba : thực thể và quan hệ
bước 3: xây dựng đồ thị neo4j
bước 4 thực thi truy vấn : 
- nhận câu hỏi từ người dùng
- trích xuất thực thể chính trong câu hỏi
- tìm node tương ứng và duyệt các node lân cận trong phạm vi 2 hop
- gộp thông tin thành 1 đoạn văn và gửi cho llm
Bước 5 : si sánh và đánh giá: sinh viên chạy thử 5 câu hỏi phức tạp trên cả 2 hệ thôgns
- flat rag : chỉ dùng chromadb / faiss
- graphrag : dùng đồ thị vừa xây dựng
- yêu cầu : ghi lại các trường hợp flat rag bị ảo giác nhưng graphraf trả lời đúng

## đề xuất công cụ :
noderag, neo4j, networkx

## deliverable 
- src : .py / .ipynb
- ảnh chụp màn hình đồ thị tri thức đã xây dựng : neo4j hoặc matplotlib
- bảng so sánh kết quả 20 câu hỏi benchmark giữa flatrag và graphrag
- phân tích ngắn gọn về chi phí (token usage , time) kho xây dựng đồ thị