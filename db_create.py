import sqlite3
from werkzeug.security import generate_password_hash

def create_tables():
    connection = sqlite3.connect('database.db')
    cursor = connection.cursor()

    # Bảng users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            avatar_url TEXT DEFAULT 'uploads/avatars/avt.jpg',
            bio TEXT,
            social_links TEXT,
            paypal_email TEXT,
            is_verified INTEGER DEFAULT 0, -- 0: chưa xác minh, 1: đã xác minh
            create_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_admin INTEGER DEFAULT 0 -- 0: không phải admin, 1: là admin
        )
    ''')
    cursor.execute('''
    INSERT INTO users (username, email, password, is_admin)
    VALUES (?, ?, ?, ?)
''', ('admin', 'vantruong14012004@gmail.com', generate_password_hash('@Truong'), 1))


    # Bảng photo
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS photos (
            photo_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            owner_id INTEGER DEFAULT NULL,
            title TEXT NOT NULL,
            description TEXT,
            filename TEXT NOT NULL,
            price REAL NOT NULL DEFAULT 0,
            is_public INTEGER DEFAULT 1, -- 1: công khai, 0: riêng tư
            like_count INTEGER DEFAULT 0,
            comment_count INTEGER DEFAULT 0,
            create_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
            FOREIGN KEY (owner_id) REFERENCES users (user_id) ON DELETE SET NULL
        )
    ''')

    # Bảng transactions
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            photo_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            paypal_transaction_id TEXT NOT NULL,
            status TEXT DEFAULT 'pending', -- pending, completed, failed
            create_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (buyer_id) REFERENCES users (user_id),
            FOREIGN KEY (seller_id) REFERENCES users (user_id),
            FOREIGN KEY (photo_id) REFERENCES photo (photo_id)
        )
    ''')

    # Bảng comments
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            photo_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (photo_id) REFERENCES photo(photo_id)
        )
    ''')

    # Bảng like
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS likes (
            like_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            photo_id INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (photo_id) REFERENCES photo(photo_id)
        )
    ''')

    # Bảng notifications
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            type TEXT NOT NULL, -- like, comment, follow_post, purchase
            is_read INTEGER DEFAULT 0, -- 0: chưa đọc, 1: đã đọc
            create_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        )
    ''')

    # Bảng tags
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    ''')

    # Bảng photo_tags
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS photo_tags (
            photo_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            PRIMARY KEY (photo_id, tag_id),
            FOREIGN KEY (photo_id) REFERENCES photo (photo_id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags (tag_id) ON DELETE CASCADE
        )
    ''')

    # Bảng follows
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS follows (
            follow_id INTEGER PRIMARY KEY AUTOINCREMENT,
            follower_id INTEGER NOT NULL,
            followed_id INTEGER NOT NULL,
            create_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (follower_id) REFERENCES users (user_id) ON DELETE CASCADE,
            FOREIGN KEY (followed_id) REFERENCES users (user_id) ON DELETE CASCADE
        )
    ''')

    connection.commit()
    connection.close()

if __name__ == '__main__':
    create_tables()

