from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from models import db, User, Room, Message, room_members
from config import Config
from datetime import datetime
from functools import wraps
import re

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Track online users & typing
online_users = {}  # sid -> user_id
typing_users = {}  # room_slug -> set of usernames


# ============ HELPERS ============

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return text[:60]


def create_default_rooms():
    """Buat room default jika belum ada"""
    defaults = [
        {'name': 'Umum', 'slug': 'umum', 'description': 'Room chat umum untuk semua orang', 'room_color': '#4ECDC4'},
        {'name': 'Teknologi', 'slug': 'teknologi', 'description': 'Diskusi tentang teknologi dan programming', 'room_color': '#45B7D1'},
        {'name': 'Random', 'slug': 'random', 'description': 'Obrolan santai tentang apa saja', 'room_color': '#FF6B6B'},
    ]
    for room_data in defaults:
        if not Room.query.filter_by(slug=room_data['slug']).first():
            room = Room(**room_data)
            db.session.add(room)
    db.session.commit()


# ============ AUTH ROUTES ============

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('chat'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        display_name = request.form.get('display_name', '').strip()

        # Validasi
        if not username or not email or not password:
            flash('Semua field wajib diisi.', 'danger')
            return render_template('register.html')

        if len(username) < 3 or len(username) > 30:
            flash('Username harus 3-30 karakter.', 'danger')
            return render_template('register.html')

        if not re.match(r'^[a-z0-9_]+$', username):
            flash('Username hanya boleh huruf kecil, angka, dan underscore.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password minimal 6 karakter.', 'danger')
            return render_template('register.html')

        if User.query.filter_by(username=username).first():
            flash('Username sudah digunakan.', 'danger')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email sudah terdaftar.', 'danger')
            return render_template('register.html')

        user = User(
            username=username,
            email=email,
            display_name=display_name or username,
            avatar_color=User.random_color()
        )
        user.set_password(password)
        db.session.add(user)

        # Auto join room default
        default_rooms = Room.query.filter(Room.slug.in_(['umum', 'teknologi', 'random'])).all()
        for room in default_rooms:
            room.members.append(user)

        db.session.commit()

        session['user_id'] = user.id
        flash(f'Selamat datang, {user.display_name}! 🎉', 'success')
        return redirect(url_for('chat'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('chat'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            flash(f'Selamat datang kembali, {user.display_name}! 👋', 'success')
            return redirect(url_for('chat'))
        else:
            flash('Username atau password salah.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    user = get_current_user()
    if user:
        user.is_online = False
        user.last_seen = datetime.utcnow()
        db.session.commit()
    session.clear()
    flash('Berhasil logout.', 'info')
    return redirect(url_for('login'))


# ============ MAIN ROUTES ============

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('chat'))
    return render_template('index.html')


@app.route('/chat')
@app.route('/chat/<slug>')
@login_required
def chat(slug=None):
    user = get_current_user()
    my_rooms = user.rooms.order_by(Room.name).all()

    # Room yang sedang aktif
    active_room = None
    messages = []
    members = []

    if slug:
        active_room = Room.query.filter_by(slug=slug).first()
        if active_room:
            # Auto join jika belum member dan room public
            if not active_room.members.filter_by(id=user.id).first():
                if not active_room.is_private:
                    active_room.members.append(user)
                    db.session.commit()
                    my_rooms = user.rooms.order_by(Room.name).all()
                else:
                    flash('Room ini private.', 'warning')
                    return redirect(url_for('chat'))

            messages = active_room.messages.order_by(Message.created_at.desc()) \
                .limit(Config.MESSAGES_PER_PAGE).all()
            messages.reverse()
            members = active_room.members.all()
    elif my_rooms:
        return redirect(url_for('chat', slug=my_rooms[0].slug))

    # Room publik yang belum di-join
    public_rooms = Room.query.filter_by(is_private=False, is_direct=False) \
        .filter(~Room.members.any(id=user.id)).all()

    return render_template('chat.html',
                           user=user,
                           my_rooms=my_rooms,
                           active_room=active_room,
                           messages=messages,
                           members=members,
                           public_rooms=public_rooms)


@app.route('/room/create', methods=['POST'])
@login_required
def create_room():
    user = get_current_user()
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    is_private = request.form.get('is_private') == 'on'

    if not name or len(name) > Config.MAX_ROOM_NAME_LENGTH:
        flash('Nama room wajib diisi (maks 50 karakter).', 'danger')
        return redirect(url_for('chat'))

    slug = slugify(name)
    if Room.query.filter_by(slug=slug).first():
        flash('Room dengan nama serupa sudah ada.', 'danger')
        return redirect(url_for('chat'))

    room = Room(
        name=name,
        slug=slug,
        description=description,
        is_private=is_private,
        owner_id=user.id,
        room_color=User.random_color()
    )
    db.session.add(room)
    room.members.append(user)
    db.session.commit()

    # System message
    sys_msg = Message(
        content=f'{user.display_name or user.username} membuat room ini.',
        message_type='system',
        user_id=user.id,
        room_id=room.id
    )
    db.session.add(sys_msg)
    db.session.commit()

    flash(f'Room "{name}" berhasil dibuat! 🎉', 'success')
    return redirect(url_for('chat', slug=slug))


@app.route('/room/<slug>/leave')
@login_required
def leave_room_route(slug):
    user = get_current_user()
    room = Room.query.filter_by(slug=slug).first_or_404()

    if room.members.filter_by(id=user.id).first():
        room.members.remove(user)

        sys_msg = Message(
            content=f'{user.display_name or user.username} meninggalkan room.',
            message_type='system',
            user_id=user.id,
            room_id=room.id
        )
        db.session.add(sys_msg)
        db.session.commit()
        flash(f'Kamu keluar dari room "{room.name}".', 'info')

    return redirect(url_for('chat'))


@app.route('/room/<slug>/join')
@login_required
def join_room_route(slug):
    user = get_current_user()
    room = Room.query.filter_by(slug=slug).first_or_404()

    if room.is_private:
        flash('Room ini private.', 'warning')
        return redirect(url_for('chat'))

    if not room.members.filter_by(id=user.id).first():
        room.members.append(user)

        sys_msg = Message(
            content=f'{user.display_name or user.username} bergabung ke room.',
            message_type='system',
            user_id=user.id,
            room_id=room.id
        )
        db.session.add(sys_msg)
        db.session.commit()
        flash(f'Berhasil bergabung ke room "{room.name}"! 🎉', 'success')

    return redirect(url_for('chat', slug=slug))


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = get_current_user()

    if request.method == 'POST':
        display_name = request.form.get('display_name', '').strip()
        bio = request.form.get('bio', '').strip()
        avatar_color = request.form.get('avatar_color', user.avatar_color)

        if display_name:
            user.display_name = display_name[:50]
        if len(bio) <= 200:
            user.bio = bio
        if avatar_color.startswith('#') and len(avatar_color) == 7:
            user.avatar_color = avatar_color

        db.session.commit()
        flash('Profil berhasil diperbarui! ✅', 'success')
        return redirect(url_for('profile'))

    return render_template('profile.html', user=user, colors=Config.AVATAR_COLORS)


# ============ API ROUTES ============

@app.route('/api/messages/<slug>')
@login_required
def api_messages(slug):
    room = Room.query.filter_by(slug=slug).first()
    if not room:
        return jsonify({'error': 'Room tidak ditemukan'}), 404

    page = request.args.get('page', 1, type=int)
    messages = room.messages.order_by(Message.created_at.desc()) \
        .paginate(page=page, per_page=Config.MESSAGES_PER_PAGE, error_out=False)

    return jsonify({
        'messages': [m.to_dict() for m in reversed(messages.items)],
        'has_more': messages.has_next,
        'page': page
    })


@app.route('/api/room/<slug>/members')
@login_required
def api_room_members(slug):
    room = Room.query.filter_by(slug=slug).first()
    if not room:
        return jsonify({'error': 'Room tidak ditemukan'}), 404

    members = room.members.all()
    return jsonify({
        'members': [m.to_dict() for m in members],
        'count': len(members)
    })


# ============ SOCKET.IO EVENTS ============

@socketio.on('connect')
def handle_connect():
    user = get_current_user()
    if user:
        online_users[request.sid] = user.id
        user.is_online = True
        user.last_seen = datetime.utcnow()
        db.session.commit()
        emit('user_status', {'user_id': user.id, 'status': 'online'}, broadcast=True)


@socketio.on('disconnect')
def handle_disconnect():
    user_id = online_users.pop(request.sid, None)
    if user_id:
        # Cek apakah user masih punya koneksi lain
        if user_id not in online_users.values():
            user = User.query.get(user_id)
            if user:
                user.is_online = False
                user.last_seen = datetime.utcnow()
                db.session.commit()
                emit('user_status', {'user_id': user.id, 'status': 'offline'}, broadcast=True)


@socketio.on('join')
def handle_join(data):
    room_slug = data.get('room')
    user = get_current_user()
    if user and room_slug:
        join_room(room_slug)
        emit('user_joined', {
            'user': user.to_dict(),
            'room': room_slug
        }, room=room_slug)


@socketio.on('leave')
def handle_leave(data):
    room_slug = data.get('room')
    user = get_current_user()
    if user and room_slug:
        leave_room(room_slug)
        # Remove from typing
        if room_slug in typing_users:
            typing_users[room_slug].discard(user.username)


@socketio.on('message')
def handle_message(data):
    user = get_current_user()
    room_slug = data.get('room')
    content = data.get('content', '').strip()

    if not user or not room_slug or not content:
        return

    if len(content) > Config.MAX_MESSAGE_LENGTH:
        content = content[:Config.MAX_MESSAGE_LENGTH]

    room = Room.query.filter_by(slug=room_slug).first()
    if not room:
        return

    # Simpan pesan
    message = Message(
        content=content,
        user_id=user.id,
        room_id=room.id,
        message_type='text'
    )
    db.session.add(message)
    db.session.commit()

    # Broadcast ke room
    emit('new_message', message.to_dict(), room=room_slug)

    # Hapus dari typing
    if room_slug in typing_users:
        typing_users[room_slug].discard(user.username)
        emit('typing_update', {
            'room': room_slug,
            'users': list(typing_users[room_slug])
        }, room=room_slug)


@socketio.on('typing')
def handle_typing(data):
    user = get_current_user()
    room_slug = data.get('room')
    is_typing = data.get('is_typing', False)

    if not user or not room_slug:
        return

    if room_slug not in typing_users:
        typing_users[room_slug] = set()

    if is_typing:
        typing_users[room_slug].add(user.display_name or user.username)
    else:
        typing_users[room_slug].discard(user.display_name or user.username)

    emit('typing_update', {
        'room': room_slug,
        'users': list(typing_users[room_slug])
    }, room=room_slug, include_self=False)


@socketio.on('edit_message')
def handle_edit_message(data):
    user = get_current_user()
    message_id = data.get('message_id')
    new_content = data.get('content', '').strip()

    if not user or not message_id or not new_content:
        return

    message = Message.query.get(message_id)
    if message and message.user_id == user.id:
        message.content = new_content
        message.is_edited = True
        message.updated_at = datetime.utcnow()
        db.session.commit()

        emit('message_edited', message.to_dict(),
             room=message.room.slug)


@socketio.on('delete_message')
def handle_delete_message(data):
    user = get_current_user()
    message_id = data.get('message_id')

    if not user or not message_id:
        return

    message = Message.query.get(message_id)
    if message and message.user_id == user.id:
        room_slug = message.room.slug
        db.session.delete(message)
        db.session.commit()

        emit('message_deleted', {
            'message_id': message_id,
            'room': room_slug
        }, room=room_slug)


# ============ INIT ============

with app.app_context():
    db.create_all()
    create_default_rooms()

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
