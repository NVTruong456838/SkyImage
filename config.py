# Cấu hình app

class Config:
    SECRET_KEY = 'your-secret-key'  # Đảm bảo đây là một chuỗi bí mật
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = 'app/static/uploads'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 giờ
    PAYPAL_CLIENT_ID = 'AWtCrx3pssTTLs7wHp7WPree7x-y1OsYWZjUaGnO7Y-D7Wo_nMRVdFD6Xdlss4zvYo7S-FOqiaSyfY3L'
    PAYPAL_CLIENT_SECRET = 'EKppeAwtqZ5qtosO11OPnuou0oLuI1dLwAiPkCbzYit_tObTlCkvJ2mBDm40xmFsSEmoXRTkIXTXEcFM'
    PAYPAL_MODE = 'sandbox'  # 'sandbox' hoặc 'live'

    # Email configuration
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'your-email@gmail.com'  # Thay bằng email của bạn
    MAIL_PASSWORD = 'your-email-password'  # Thay bằng mật khẩu ứng dụng
    MAIL_DEFAULT_SENDER = 'your-email@gmail.com'