# 💬 ChatKu - Aplikasi Chat Real-time

Aplikasi chat real-time yang dibangun dengan Flask dan Socket.IO. Mendukung banyak room, typing indicator, status online, dan lainnya.

## ✨ Fitur

- **Real-time Messaging** — Pesan terkirim dan diterima secara instan tanpa refresh
- **Chat Rooms** — Buat dan bergabung ke berbagai room chat
- **Typing Indicator** — Lihat siapa yang sedang mengetik
- **Status Online/Offline** — Indikator online untuk setiap anggota
- **Edit & Hapus Pesan** — Edit atau hapus pesan yang sudah terkirim
- **Room Private** — Buat room yang hanya bisa diakses melalui undangan
- **Profil Pengguna** — Kustomisasi nama tampilan, bio, dan warna avatar
- **System Messages** — Notifikasi saat anggota bergabung/keluar room
- **Responsive Design** — Tampilan yang baik di desktop dan mobile
- **REST API** — API untuk mengambil pesan dan data anggota

## 🛠️ Teknologi

| Komponen | Teknologi |
|----------|-----------|
| Backend | Python Flask |
| Real-time | Flask-SocketIO + Socket.IO |
| Database | SQLAlchemy + SQLite |
| Frontend | Bootstrap 5 + Font Awesome |
| Async Server | Eventlet |

## 🚀 Instalasi

### 1. Clone Repository

```bash
git clone https://github.com/bramansyah/realtime-chat.git
cd realtime-chat
```

### 2. Buat Virtual Environment

```bash
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Konfigurasi Environment

```bash
cp .env.example .env
# Edit file .env sesuai kebutuhan
```

### 5. Jalankan Aplikasi

```bash
python app.py
```

Buka browser di `http://localhost:5000`

## 📱 Cara Penggunaan

### Registrasi & Login
1. Buka aplikasi dan klik **Daftar Gratis**
2. Isi username, email, dan password
3. Otomatis bergabung ke 3 room default (Umum, Teknologi, Random)

### Chat
1. Pilih room di sidebar kiri
2. Ketik pesan dan tekan Enter atau klik tombol kirim
3. Pesan langsung terkirim secara real-time ke semua anggota

### Buat Room
1. Klik tombol **+** di sidebar
2. Isi nama room dan deskripsi
3. Centang "Private" jika ingin room tertutup

### Profil
1. Klik ikon ⚙️ di sidebar
2. Ubah nama tampilan, bio, dan warna avatar
3. Klik **Simpan**

## 📡 Socket.IO Events

### Client → Server

| Event | Data | Deskripsi |
|-------|------|-----------|
| `join` | `{ room: slug }` | Join ke room |
| `leave` | `{ room: slug }` | Leave dari room |
| `message` | `{ room: slug, content: text }` | Kirim pesan |
| `typing` | `{ room: slug, is_typing: bool }` | Typing indicator |
| `edit_message` | `{ message_id: id, content: text }` | Edit pesan |
| `delete_message` | `{ message_id: id }` | Hapus pesan |

### Server → Client

| Event | Deskripsi |
|-------|-----------|
| `new_message` | Pesan baru diterima |
| `typing_update` | Update typing indicator |
| `user_status` | Update status online/offline |
| `message_edited` | Pesan telah diedit |
| `message_deleted` | Pesan telah dihapus |
| `user_joined` | User bergabung ke room |

## 📡 REST API

### Get Messages

```http
GET /api/messages/<room_slug>?page=1
```

### Get Room Members

```http
GET /api/room/<room_slug>/members
```

## 📂 Struktur Folder

```
realtime-chat/
├── app.py              # Server Flask + Socket.IO
├── config.py           # Konfigurasi aplikasi
├── models.py           # Model database (User, Room, Message)
├── requirements.txt    # Dependencies Python
├── .env.example        # Contoh environment variables
├── .gitignore          # Git ignore rules
├── README.md           # Dokumentasi
└── templates/          # Template HTML
    ├── base.html       # Template dasar
    ├── index.html      # Landing page
    ├── login.html      # Halaman login
    ├── register.html   # Halaman registrasi
    ├── chat.html       # Halaman utama chat (sidebar + messages + members)
    └── profile.html    # Halaman profil pengguna
```

## 🎨 Fitur UI

- **Sidebar** — Daftar room dengan preview pesan terakhir
- **Chat Area** — Area pesan dengan auto-scroll dan lazy loading
- **Members Panel** — Panel anggota room dengan status online
- **Typing Indicator** — Animasi elipsis saat orang mengetik
- **Message Actions** — Hover pesan untuk edit/hapus (hanya pesan sendiri)
- **Create Room Modal** — Dialog untuk membuat room baru
- **Responsive** — Sidebar tersembunyi di mobile, bisa di-toggle

## 📝 Lisensi

MIT License - Silakan gunakan dan modifikasi sesuai kebutuhan.
