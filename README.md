# SkyImage

SkyImage là ứng dụng web chia sẻ và mua bán ảnh, được xây dựng bằng Python, Flask và SQLite. Người dùng có thể đăng ảnh, tương tác với cộng đồng và mua ảnh thông qua PayPal.

## Tính năng

- Đăng ký, đăng nhập và quản lý hồ sơ người dùng.
- Tải ảnh lên, chỉnh sửa thông tin ảnh và chọn chế độ công khai hoặc riêng tư.
- Tìm kiếm ảnh; thích ảnh, bình luận và theo dõi người dùng khác.
- Nhận thông báo về hoạt động liên quan đến ảnh và tài khoản.
- Liên kết PayPal, mua ảnh và xem lịch sử giao dịch.
- Trang quản trị để xem và xóa người dùng hoặc ảnh.

## Yêu cầu

- Python 3.10 trở lên.
- pip.

## Cài đặt và chạy

Mở PowerShell tại thư mục dự án và chạy:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Khởi tạo cơ sở dữ liệu khi chạy lần đầu:

```powershell
python db_create.py
```

Lệnh này tạo `database.db` và các bảng cần thiết. Không chạy lại trên cơ sở dữ liệu đã có dữ liệu; hãy sao lưu cơ sở dữ liệu trước khi thay đổi hoặc khởi tạo lại.

Khởi động ứng dụng:

```powershell
python app.py
```

Mở <http://127.0.0.1:5000> trong trình duyệt. Máy chủ tích hợp của Flask chỉ phù hợp cho phát triển cục bộ.

## Cấu hình

Ứng dụng hiện đọc khóa phiên và thông tin PayPal trực tiếp trong `app.py`; `config.py` chưa được ứng dụng nạp. Hãy cấu hình các giá trị phù hợp trước khi thử chức năng thanh toán. PayPal đang đặt ở chế độ sandbox trong mã nguồn.

Không đưa khóa bí mật, thông tin thanh toán, cơ sở dữ liệu chứa dữ liệu cá nhân hoặc ảnh tải lên vào kho mã nguồn. Tài khoản quản trị được tạo bởi tập lệnh khởi tạo cơ sở dữ liệu cần được bảo vệ và đổi thông tin xác thực trước khi sử dụng chung. Không triển khai ứng dụng với chế độ debug bật.

## Cấu trúc dự án

```text
.
├── app.py              # Ứng dụng Flask và các tuyến xử lý
├── config.py           # Tệp cấu hình riêng (hiện chưa được app.py nạp)
├── db_create.py        # Khởi tạo cơ sở dữ liệu SQLite
├── requirements.txt    # Các gói Python
├── static/             # CSS, JavaScript và tài nguyên tĩnh
└── templates/          # Giao diện HTML của Flask
```

## Ghi chú

- Cơ sở dữ liệu SQLite mặc định có tên `database.db`.
- Ảnh tải lên được lưu trong `static/uploads/`.
- Danh sách thư viện cài đặt nằm trong [`requirements.txt`](requirements.txt).
