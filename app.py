import os
import sqlite3
from flask import Flask, render_template, request, redirect, session, url_for, flash, jsonify, g
from werkzeug.utils import secure_filename
from functools import wraps
import paypalrestsdk
from werkzeug.security import generate_password_hash, check_password_hash
from paypalrestsdk import Payment

# Flask app setup
app = Flask(__name__)
app.secret_key = 'your-secret-key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['DATABASE'] = 'database.db'
app.config['PAYPAL_MODE'] = 'sandbox'  # sandbox or live
app.config['PAYPAL_CLIENT_ID'] = 'your-client-id'
app.config['PAYPAL_CLIENT_SECRET'] = 'your-client-secret'

# Configure PayPal SDK
paypalrestsdk.configure({
    "mode": app.config['PAYPAL_MODE'],  # sandbox or live
    "client_id": app.config['PAYPAL_CLIENT_ID'],
    "client_secret": app.config['PAYPAL_CLIENT_SECRET']
})

# Database connection
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# Authentication decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Helper functions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

def get_current_user():
    db = get_db()
    user_id = session.get('user_id')
    if not user_id:  # Nếu không có user_id trong session
        return None
    user = db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)).fetchone()
    if not user:  # Nếu không tìm thấy user trong cơ sở dữ liệu
        return None
    # Gán avatar mặc định nếu avatar_url không tồn tại
    if not user['avatar_url']:
        user['avatar_url'] = 'avatars/avt.jpg'
    return user

# Routes
@app.route('/')
@login_required
def index():
    db = get_db()
    user = get_current_user()

    # Lấy danh sách ảnh công khai
    photos = db.execute('''
        SELECT photos.*, 
               users.username, 
               COALESCE(users.avatar_url, 'avatars/avt.jpg') AS avatar_url,
               (SELECT 1 FROM likes WHERE likes.photo_id = photos.photo_id AND likes.user_id = ?) AS is_liked
        FROM photos
        JOIN users ON photos.user_id = users.user_id
        WHERE photos.is_public = 1
    ''', (user['user_id'],)).fetchall()

    return render_template('index.html', photos=photos)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])  # Mã hóa mật khẩu
        db = get_db()
        try:
            db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', (username, email, password))
            db.commit()
            flash('Đăng ký thành công!', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email đã được sử dụng.', 'error')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form.get('email')  # Có thể là email hoặc username
        password = request.form.get('password')  # Mật khẩu

        # Debug: In ra giá trị nhận được
        print(f"Identifier: {identifier}, Password: {password}")

        if not identifier or not password:
            flash('Vui lòng nhập đầy đủ thông tin đăng nhập.', 'error')
            return redirect(url_for('login'))
        
        db = get_db()
        user = db.execute('''
            SELECT * FROM users 
            WHERE email = ? OR username = ?
        ''', (identifier, identifier)).fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            flash('Đăng nhập thành công!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Tên đăng nhập, email hoặc mật khẩu không đúng.', 'error')
    return render_template('login.html')

@app.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    session.clear()  # Xóa toàn bộ thông tin trong session
    flash('Bạn đã đăng xuất.', 'success')
    return redirect(url_for('login'))  # Chuyển hướng về trang đăng nhập

@app.route('/uploads', methods=['GET', 'POST'])
@login_required
def upload():
    user = get_current_user()
    db = get_db()

    if request.method == 'POST':
        file = request.files['image']
        title = request.form['title']
        description = request.form['description']
        price = request.form['price']
        is_public = request.form['is_public']

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            db.execute('''
                INSERT INTO photos (user_id, title, description, filename, price, is_public)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user['user_id'], title, description, filename, price, is_public))

            # Tạo thông báo cho những người theo dõi
            followers = db.execute('''
                SELECT follower_id FROM follows WHERE followed_id = ?
            ''', (user['user_id'],)).fetchall()
            for follower in followers:
                db.execute('''
                    INSERT INTO notifications (user_id, content, type)
                    VALUES (?, ?, ?)
                ''', (follower['follower_id'], f'{user["username"]} đã đăng một ảnh mới.', 'follow_post'))
            db.commit()
            flash('Ảnh của bạn đã được tải lên.', 'success')
            return redirect(url_for('index'))

    return render_template('uploads.html')

@app.route('/photo/<int:photo_id>', methods=['GET', 'POST'])
@login_required
def photo_details(photo_id):
    db = get_db()
    user = get_current_user()

    # Lấy thông tin ảnh
 # Lấy thông tin ảnh
    photo = db.execute('''
        SELECT photos.*, users.username, COALESCE(users.avatar_url, 'avatars/default-avatar.png') AS avatar_url
        FROM photos
        JOIN users ON photos.user_id = users.user_id
        WHERE photos.photo_id = ?
    ''', (photo_id,)).fetchone()       

    # Xử lý thêm bình luận
    if request.method == 'POST':
        content = request.form['content']
        db.execute('''
            INSERT INTO comments (user_id, photo_id, content)
            VALUES (?, ?, ?)
        ''', (user['user_id'], photo_id, content))
        db.execute('UPDATE photos SET comment_count = comment_count + 1 WHERE photo_id = ?', (photo_id,))

        # Tạo thông báo
        if photo['user_id'] != user['user_id']:  # Không tạo thông báo nếu người dùng tự bình luận ảnh của mình
            db.execute('''
                INSERT INTO notifications (user_id, content, type)
                VALUES (?, ?, ?)
            ''', (photo['user_id'], f'{user["username"]} đã bình luận về ảnh của bạn.', 'comment'))
        db.commit()
        flash('Bình luận của bạn đã được thêm.', 'success')
        return redirect(url_for('photo_details', photo_id=photo_id))

    # Lấy danh sách bình luận
    comments = db.execute('''
        SELECT comments.*, users.username, users.avatar_url
        FROM comments
        JOIN users ON comments.user_id = users.user_id
        WHERE comments.photo_id = ?
        ORDER BY comments.created_at DESC
    ''', (photo_id,)).fetchall()

    return render_template('photo_details.html', photo=photo, comments=comments)

@app.route('/buy_photo/<int:photo_id>', methods=['GET'])
@login_required
def buy_photo(photo_id):
    db = get_db()
    photo = db.execute('SELECT * FROM photos WHERE photo_id = ?', (photo_id,)).fetchone()
    if not photo:
        flash('Photo not found.', 'error')
        return redirect(url_for('index'))

    user = get_current_user()
    if not user['paypal_email']:
        flash('Bạn cần liên kết tài khoản PayPal trước khi thực hiện giao dịch.', 'error')
        return redirect(url_for('link_paypal'))

    if photo['user_id'] == session['user_id']:
        flash('You cannot buy your own photo.', 'error')
        return redirect(url_for('photo_details', photo_id=photo_id))

    # Create PayPal payment
    payment = Payment({
        "intent": "sale",
        "payer": {
            "payment_method": "paypal"
        },
        "redirect_urls": {
            "return_url": url_for('payment_execute', photo_id=photo_id, _external=True),
            "cancel_url": url_for('photo_details', photo_id=photo_id, _external=True)
        },
        "transactions": [{
            "item_list": {
                "items": [{
                    "name": photo['title'],
                    "sku": str(photo['photo_id']),
                    "price": str(photo['price']),
                    "currency": "USD",
                    "quantity": 1
                }]
            },
            "amount": {
                "total": str(photo['price']),
                "currency": "USD"
            },
            "description": f"Purchase of photo: {photo['title']}"
        }]
    })

    if payment.create():
        for link in payment.links:
            if link.rel == "approval_url":
                return redirect(link.href)
    else:
        flash('An error occurred while creating the payment.', 'error')
        return redirect(url_for('photo_details', photo_id=photo_id))

@app.route('/payment/execute', methods=['GET'])
@login_required
def payment_execute():
    payment_id = request.args.get('paymentId')
    payer_id = request.args.get('PayerID')
    photo_id = request.args.get('photo_id')

    payment = Payment.find(payment_id)
    if payment.execute({"payer_id": payer_id}):
        db = get_db()
        db.execute('INSERT INTO transactions (buyer_id, seller_id, photo_id, amount, paypal_transaction_id, status) VALUES (?, ?, ?, ?, ?, ?)',
                   (session['user_id'], payment.transactions[0].related_resources[0].sale.seller_id, photo_id, payment.transactions[0].amount.total, payment.id, 'completed'))
        db.commit()
        flash('Payment successful!', 'success')
    else:
        flash('Payment failed.', 'error')

    return redirect(url_for('photo_details', photo_id=photo_id))

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))
    query = request.args.get('q', '')  # Lấy từ khóa tìm kiếm từ query string
    db = get_db()
    results = []
    if query:
        results = db.execute('''
            SELECT photos.*, users.username, users.avatar_url
            FROM photos
            JOIN users ON photos.user_id = users.user_id
            WHERE photos.title LIKE ? OR photos.description LIKE ?
        ''', (f'%{query}%', f'%{query}%')).fetchall()
    return render_template('search.html', query=query, results=results)

@app.route('/profile')
@login_required
def profile():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))
    db = get_db()
    
    # Lấy danh sách ảnh đã tải lên của người dùng
    photos = db.execute('''
        SELECT * FROM photos
        WHERE user_id = ?
    ''', (user['user_id'],)).fetchall()
    
    # Thêm các trường bổ sung như bio và social_links nếu cần
    user_data = db.execute('''
        SELECT username, email, avatar_url, bio, social_links
        FROM users
        WHERE user_id = ?
    ''', (user['user_id'],)).fetchone()
    
    return render_template('profile.html', user=user_data, photos=photos)

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        bio = request.form.get('bio')
        social_links = request.form.get('social_links')
        avatar = request.files.get('avatar')

        # Xử lý ảnh đại diện nếu được tải lên
        if avatar and allowed_file(avatar.filename):
            filename = secure_filename(avatar.filename)
            avatar_path = os.path.join(app.config['UPLOAD_FOLDER'], 'avatars', filename)
            avatar.save(avatar_path)
            avatar_url = f'uploads/avatars/{filename}'
        else:
            avatar_url = user['avatar_url']  # Giữ nguyên ảnh đại diện cũ nếu không tải lên ảnh mới

        # Cập nhật thông tin người dùng trong cơ sở dữ liệu
        db.execute('''
            UPDATE users
            SET bio = ?, social_links = ?, avatar_url = ?
            WHERE user_id = ?
        ''', (bio, social_links, avatar_url, user['user_id']))
        db.commit()

        flash('Cập nhật hồ sơ thành công!', 'success')
        return redirect(url_for('profile'))

    return render_template('edit_profile.html', user=user)

@app.route('/notifications')
@login_required
def notifications():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))

    db = get_db()
    notifications = db.execute('''
        SELECT * FROM notifications
        WHERE user_id = ?
    ''', (user['user_id'],)).fetchall()

    return render_template('notifications.html', notifications=notifications)

@app.route('/notifications/mark_as_read', methods=['POST'])
@login_required
def mark_notifications_as_read():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))

    db = get_db()
    db.execute('''
        UPDATE notifications
        SET is_read = 1
        WHERE user_id = ?
    ''', (user['user_id'],))
    db.commit()

    flash('Tất cả thông báo đã được đánh dấu là đã đọc.', 'success')
    return redirect(url_for('notifications'))

@app.route('/more')
@login_required
def more():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))
    return render_template('more.html')

@app.route('/link_paypal', methods=['GET', 'POST'])
@login_required
def link_paypal():
    user = get_current_user()
    if not user:
        flash('Bạn cần đăng nhập để thực hiện thao tác này.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        paypal_email = request.form.get('paypal_email')
        if not paypal_email:
            flash('Vui lòng nhập email PayPal.', 'error')
            return redirect(url_for('link_paypal'))

        # Cập nhật email PayPal trong cơ sở dữ liệu
        try:
            db = get_db()
            db.execute('''
                UPDATE users
                SET paypal_email = ?
                WHERE user_id = ?
            ''', (paypal_email, user['user_id']))
            db.commit()
            flash('Tài khoản PayPal đã được liên kết thành công!', 'success')
        except Exception as e:
            flash(f'Đã xảy ra lỗi: {e}', 'error')
            return redirect(url_for('link_paypal'))

        return redirect(url_for('profile'))

    return render_template('link_paypal.html', user=user)

@app.route('/user/<string:username>')
@login_required
def user_profile(username):
    db = get_db()
    current_user = get_current_user()

    # Lấy thông tin người dùng khác
    user_profile = db.execute('''
        SELECT *, COALESCE(avatar_url, 'avatars/avt.jpg') AS avatar_url
        FROM users WHERE username = ?
    ''', (username,)).fetchone()

    if not user_profile:
        flash('Người dùng không tồn tại.', 'error')
        return redirect(url_for('index'))

    # Kiểm tra xem người dùng hiện tại có đang theo dõi người dùng này không
    is_following = db.execute('''
        SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?
    ''', (current_user['user_id'], user_profile['user_id'])).fetchone() is not None

    # Lấy danh sách ảnh của người dùng khác
    photos = db.execute('''
        SELECT * FROM photos
        WHERE user_id = ? AND is_public = 1
    ''', (user_profile['user_id'],)).fetchall()

    return render_template('user_profile.html', user=user_profile, photos=photos, is_following=is_following)

@app.route('/like/<int:photo_id>', methods=['POST'])
@login_required
def like_photo(photo_id):
    db = get_db()
    user = get_current_user()

    # Kiểm tra xem ảnh có tồn tại không
    photo = db.execute('SELECT * FROM photos WHERE photo_id = ?', (photo_id,)).fetchone()
    if not photo:
        return jsonify({'status': 'error', 'message': 'Ảnh không tồn tại.'})

    # Kiểm tra xem người dùng đã "like" ảnh này chưa
    like = db.execute('SELECT * FROM likes WHERE user_id = ? AND photo_id = ?', (user['user_id'], photo_id)).fetchone()
    if like:
        # Nếu đã "like", thì bỏ "like"
        db.execute('DELETE FROM likes WHERE user_id = ? AND photo_id = ?', (user['user_id'], photo_id))
        db.execute('UPDATE photos SET like_count = like_count - 1 WHERE photo_id = ?', (photo_id,))
        db.commit()
        return jsonify({'status': 'unliked', 'like_count': photo['like_count'] - 1})
    else:
        # Nếu chưa "like", thì thêm "like"
        db.execute('INSERT INTO likes (user_id, photo_id) VALUES (?, ?)', (user['user_id'], photo_id))
        db.execute('UPDATE photos SET like_count = like_count + 1 WHERE photo_id = ?', (photo_id,))

        # Tạo thông báo
        if photo['user_id'] != user['user_id']:  # Không tạo thông báo nếu người dùng tự "like" ảnh của mình
            db.execute('''
                INSERT INTO notifications (user_id, content, type)
                VALUES (?, ?, ?)
            ''', (photo['user_id'], f'{user["username"]} đã thích ảnh của bạn.', 'like'))
        db.commit()
        return jsonify({'status': 'liked', 'like_count': photo['like_count'] + 1})

@app.route('/edit_photo/<int:photo_id>', methods=['GET', 'POST'])
@login_required
def edit_photo(photo_id):
    db = get_db()
    user = get_current_user()

    # Lấy thông tin ảnh
    photo = db.execute('SELECT * FROM photos WHERE photo_id = ? AND user_id = ?', (photo_id, user['user_id'])).fetchone()
    if not photo:
        flash('Bạn không có quyền chỉnh sửa ảnh này.', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        price = request.form['price']
        is_public = request.form.get('is_public', '0')  # Lấy giá trị chế độ công khai (mặc định là 0)

        # Cập nhật thông tin ảnh trong cơ sở dữ liệu
        db.execute('''
            UPDATE photos
            SET title = ?, description = ?, price = ?, is_public = ?
            WHERE photo_id = ? AND user_id = ?
        ''', (title, description, price, is_public, photo_id, user['user_id']))
        db.commit()

        flash('Cập nhật ảnh thành công!', 'success')
        return redirect(url_for('photo_details', photo_id=photo_id))

    return render_template('edit_photo.html', photo=photo)

@app.route('/follow/<int:user_id>/<string:action>', methods=['POST'])
@login_required
def follow_action(user_id, action):
    db = get_db()
    current_user = get_current_user()

    # Kiểm tra xem người dùng có tồn tại không
    user_to_follow = db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)).fetchone()
    if not user_to_follow:
        flash('Người dùng không tồn tại.', 'error')
        return redirect(url_for('index'))

    # Xử lý theo dõi hoặc hủy theo dõi
    if action == 'follow':
        # Kiểm tra xem đã theo dõi chưa
        already_following = db.execute('''
            SELECT * FROM follows WHERE follower_id = ? AND followed_id = ?
        ''', (current_user['user_id'], user_id)).fetchone()

        if already_following:
            flash('Bạn đã theo dõi người dùng này.', 'info')
        else:
            db.execute('''
                INSERT INTO follows (follower_id, followed_id)
                VALUES (?, ?)
            ''', (current_user['user_id'], user_id))

            # Tạo thông báo cho người được theo dõi
            if user_id != current_user['user_id']:  # Không tạo thông báo nếu người dùng tự theo dõi chính mình
                db.execute('''
                    INSERT INTO notifications (user_id, content, type)
                    VALUES (?, ?, ?)
                ''', (user_id, f'{current_user["username"]} đã theo dõi bạn.', 'follow'))

            db.commit()
            flash('Bạn đã theo dõi người dùng.', 'success')

    elif action == 'unfollow':
        # Kiểm tra xem đã theo dõi chưa
        already_following = db.execute('''
            SELECT * FROM follows WHERE follower_id = ? AND followed_id = ?
        ''', (current_user['user_id'], user_id)).fetchone()

        if already_following:
            db.execute('''
                DELETE FROM follows WHERE follower_id = ? AND followed_id = ?
            ''', (current_user['user_id'], user_id))
            db.commit()
            flash('Bạn đã hủy theo dõi người dùng.', 'success')
        else:
            flash('Bạn chưa theo dõi người dùng này.', 'info')

    else:
        flash('Hành động không hợp lệ.', 'error')

    return redirect(url_for('user_profile', username=user_to_follow['username']))

@app.route('/transactions')
@login_required
def transactions():
    db = get_db()
    user = get_current_user()

    # Lấy danh sách giao dịch của người dùng
    transactions = db.execute('''
        SELECT transactions.*, 
               photos.title AS photo_title, 
               users.username AS seller_username
        FROM transactions
        JOIN photos ON transactions.photo_id = photos.photo_id
        JOIN users ON transactions.seller_id = users.user_id
        WHERE transactions.buyer_id = ?
        ORDER BY transactions.create_at DESC
    ''', (user['user_id'],)).fetchall()

    return render_template('transactions.html', transactions=transactions)

@app.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    db = get_db()
    user = get_current_user()

    # Xóa tài khoản người dùng
    db.execute('DELETE FROM users WHERE user_id = ?', (user['user_id'],))
    db.commit()

    # Xóa thông tin phiên và chuyển hướng về trang đăng ký
    session.clear()
    flash('Tài khoản của bạn đã được xóa thành công.', 'success')
    return redirect(url_for('register'))

@app.route('/admin')
@login_required
def admin_dashboard():
    user = get_current_user()
    if not user or user['is_admin'] != 1:  # Kiểm tra quyền admin
        flash('Bạn không có quyền truy cập trang này.', 'error')
        return redirect(url_for('index'))

    db = get_db()

    # Lấy danh sách người dùng
    users = db.execute('SELECT * FROM users').fetchall()

    # Lấy danh sách ảnh
    photos = db.execute('SELECT * FROM photos').fetchall()

    return render_template('admin.html', users=users, photos=photos)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    user = get_current_user()
    if not user or user['is_admin'] != 1:
        flash('Bạn không có quyền thực hiện thao tác này.', 'error')
        return redirect(url_for('index'))

    db = get_db()
    db.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
    db.commit()
    flash('Người dùng đã được xóa.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete_photo/<int:photo_id>', methods=['POST'])
@login_required
def delete_photo(photo_id):
    user = get_current_user()
    if not user or user['is_admin'] != 1:
        flash('Bạn không có quyền thực hiện thao tác này.', 'error')
        return redirect(url_for('index'))

    db = get_db()
    db.execute('DELETE FROM photos WHERE photo_id = ?', (photo_id,))
    db.commit()
    flash('Ảnh đã được xóa.', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    
    app.run(debug=True)