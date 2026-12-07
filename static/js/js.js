// Xóa toàn bộ các hàm và logic liên quan đến CSRF

// Xử lý sự kiện "thả tim"
document.addEventListener('DOMContentLoaded', function () {
    const likeButtons = document.querySelectorAll('.btn-like');
    likeButtons.forEach(button => {
        button.addEventListener('click', function () {
            const photoId = this.getAttribute('data-photo-id');
            fetch(`/like/${photoId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'liked') {
                    this.style.color = 'red';
                } else if (data.status === 'unliked') {
                    this.style.color = 'gray';
                }
                this.querySelector('.like-count').textContent = data.like_count;
            })
            .catch(error => console.error('Error:', error));
        });
    });
});

// JavaScript để điều khiển hiển thị form
const toggleButton = document.getElementById('toggle-upload-form');
const uploadFormContainer = document.getElementById('upload-form-container');

toggleButton.addEventListener('click', () => {
    if (uploadFormContainer.style.display === 'none') {
        uploadFormContainer.style.display = 'block';
    } else {
        uploadFormContainer.style.display = 'none';
    }
});

// Thay thế fetchWithCSRF bằng fetch thông thường
fetch('/logout', {
    method: 'POST',
    body: JSON.stringify({})
});

// Xử lý sự kiện "hiển thị thông tin ảnh"
document.querySelectorAll('.photo-thumbnail, .btn-comment').forEach(element => {
    element.addEventListener('click', () => {
        const photoId = element.getAttribute('data-photo-id');
        fetch(`/photo_details/${photoId}`)
            .then(response => response.json())
            .then(data => {
                const modal = document.getElementById('photo-modal');
                const modalContent = document.getElementById('modal-photo-details');
                modalContent.innerHTML = `
                    <img src="${data.photo_url}" alt="${data.title}">
                    <h2>${data.title}</h2>
                    <p>${data.description}</p>
                    <p><strong>Uploaded by:</strong> ${data.username}</p>
                    <p><strong>Likes:</strong> ${data.like_count}</p>
                    <p><strong>Comments:</strong></p>
                    <ul>
                        ${data.comments.map(comment => `<li>${comment.username}: ${comment.content}</li>`).join('')}
                    </ul>
                `;
                modal.style.display = 'block';
            })
            .catch(error => console.error('Error:', error));
    });
});

// Đóng modal
document.querySelector('.close').addEventListener('click', () => {
    document.getElementById('photo-modal').style.display = 'none';
});

window.addEventListener('click', (event) => {
    const modal = document.getElementById('photo-modal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
});

// Display selected file name
document.getElementById('photo').addEventListener('change', function () {
    const fileName = this.files[0]?.name || 'No file chosen';
    document.getElementById('file-name').textContent = fileName;
});

// Preview image
document.getElementById('photo').addEventListener('change', function (event) {
    const file = event.target.files[0];
    const preview = document.getElementById('preview');
    if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
            preview.src = e.target.result;
            preview.style.display = 'block';
        };
        reader.readAsDataURL(file);
    } else {
        preview.src = '#';
        preview.style.display = 'none';
    }
});

// Xử lý sự kiện "chỉnh sửa ảnh"
document.querySelectorAll('.btn-edit-photo').forEach(button => {
    button.addEventListener('click', function() {
        const photoId = this.getAttribute('data-photo-id');
        window.location.href = `/edit_photo/${photoId}`;
    });
});

