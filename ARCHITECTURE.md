# Kiến trúc Pipeline Dữ liệu

Tài liệu này trình bày các lựa chọn về thiết kế và công nghệ cho dự án.

## 1. Mô hình Dữ liệu

Mô hình dữ liệu được chọn là **Kimball (Bronze-Silver-Gold)**, với lớp Gold được thiết kế dưới dạng **One-Big-Table (OBT)** sẵn sàng cho việc phân tích.

*   **Lý do lựa chọn:**
    *   **Rõ ràng:** Cấu trúc 3 lớp giúp dễ dàng theo dõi dòng chảy và chất lượng dữ liệu ở từng bước.
    *   **Hiệu năng:** Mô hình OBT ở lớp Gold giúp tối ưu tốc độ truy vấn cho team BI, giảm thiểu các phép join phức tạp.
    *   **Dễ bảo trì:** Logic được chia nhỏ thành các model độc lập, giúp việc sửa lỗi và mở rộng trở nên đơn giản.

*   **Giải quyết bài toán Lịch sử KYC (Point-in-time):**
    *   **Vấn đề:** Cần biết `kyc_level` của user tại thời điểm giao dịch, không phải `kyc_level` hiện tại.
    *   **Giải pháp:** Mình đã sử dụng kỹ thuật **Slowly Changing Dimension (SCD) Type 2** thông qua tính năng `dbt snapshot`.
    *   **Cơ chế:** `dbt snapshot` tự động tạo ra một bảng lịch sử (`scd_users_kyc`) với hai cột `dbt_valid_from` và `dbt_valid_to` để ghi lại mỗi phiên bản `kyc_level` của user có hiệu lực trong khoảng thời gian nào. Model cuối cùng sẽ join với bảng này dựa trên `user_id` và `created_at` của giao dịch để tìm ra `kyc_level` chính xác.

## 2. Lựa chọn Data Warehouse

Nếu triển khai thực tế, mình sẽ chọn **Google BigQuery**.

*   **Lý do:**
    *   **Serverless:** Không cần quản lý hạ tầng, hệ thống tự động co giãn theo nhu cầu.
    *   **Chi phí hiệu quả:** Kiến trúc tách biệt giữa lưu trữ (rẻ) và tính toán (chỉ trả tiền khi chạy query).
    *   **Hệ sinh thái mạnh:** Tích hợp liền mạch với các dịch vụ khác của Google Cloud (GCS, Looker,...).
    *   **Linh hoạt:** Xử lý tốt dữ liệu bán cấu trúc (semi-structured) như JSON từ API.

## 3. Chiến lược Materialization trong dbt

*   **Staging Models (`stg_*`) ➞ `view`**
    *   **Lý do:** Luôn phản ánh dữ liệu mới nhất từ nguồn và không tốn chi phí lưu trữ.

*   **Intermediate Models (`int_*`) ➞ `ephemeral`**
    *   **Lý do:** Chỉ là các bước xử lý trung gian, không cần thiết phải lưu lại trong DWH. Giúp kho dữ liệu luôn sạch sẽ.

*   **Marts Models (`fct_*`) ➞ `incremental`**
    *   **Lý do:** Tối ưu hiệu năng cho các bảng fact rất lớn. Thay vì xây dựng lại toàn bộ bảng mỗi ngày, dbt chỉ xử lý và chèn thêm dữ liệu mới, giúp tiết kiệm đáng kể thời gian và chi phí tính toán.

## 4. Orchestration (Lên lịch Pipeline)

Mình sẽ chọn **Airflow** để điều phối pipeline chạy hàng ngày.

*   **Luồng công việc (DAG):**
    1.  `ingest_rates`: Chạy script Python lấy tỷ giá từ Binance.
    2.  `run_dbt_snapshot`: Cập nhật bảng lịch sử thay đổi KYC.
    3.  `run_dbt_models`: Build lại các model dữ liệu.
    4.  `run_dbt_tests`: Kiểm tra chất lượng dữ liệu sau khi build.

*   **Luồng phụ thuộc:**
    ```    ingest_rates >> run_dbt_snapshot >> run_dbt_models >> run_dbt_tests
    ```