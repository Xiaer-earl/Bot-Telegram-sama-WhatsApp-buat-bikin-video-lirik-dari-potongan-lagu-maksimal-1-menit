# Lyricscode Bot

Bot Telegram sama WhatsApp buat bikin video lirik dari potongan lagu, maksimal 1 menit. Backend pembuat videonya udah gabung di `bot.py`, jadi gak perlu numpang API orang lain lagi.

- Creator: Xiaer
- Channel: https://whatsapp.com/channel/0029Vb5gxb3BA1ezhqYKon0a

## Fitur

- Satu file, satu proses: API, bot Telegram, sama bot WA jalan bareng
- Lirik berwaktu diambil otomatis dari [lrclib](https://lrclib.net)
- Audio dicari dan diunduh pake `yt-dlp`, terus dipotong sesuai part
- Video vertikal 720x1280, lirik muncul sinkron, dirender pake `ffmpeg`
- Video hasil kehapus otomatis setelah 1 jam
- Command: `.lyricscode` atau `.lyricsdev` di WA, `/lyricscode` atau `/lyricsdev` di Telegram

## Cara kerja

1. Bot nerima command, terus manggil endpoint `/api/lyricsdev`
2. API nyari lirik berwaktu di lrclib
3. Audio lagunya diunduh pake `yt-dlp`
4. `ffmpeg` motong audio sesuai part dan nempelin lirik lewat subtitle ASS
5. Video dikirim balik ke chat

## Yang dibutuhin

- Python 3.10+
- `ffmpeg` (wajib ada `libass`, soalnya lirik dirender pake filter `ass`)
- Token bot Telegram dari [@BotFather](https://t.me/BotFather)
- Domain atau tunnel yang ngarah ke port `8000` (gak wajib kalo cuma tes lokal)

## Instalasi

```bash
git clone https://github.com/<username>/lyricscode-bot.git
cd lyricscode-bot
pip install -r requirements.txt
```

Di Termux:

```bash
pkg install python ffmpeg
pip install -r requirements.txt
```

## Konfigurasi

Set lewat environment variable:

| Variable   | Fungsi                                  | Default                  |
|------------|-----------------------------------------|--------------------------|
| `TG_TOKEN` | Token bot Telegram                      | `ISI_TOKEN_BOT_TELEGRAM` |
| `HOST`     | URL publik server (tanpa `/` di akhir)  | `https://xiaer.ai.id`    |

```bash
export TG_TOKEN="123456:ABC-token-lu"
export HOST="https://xiaer.ai.id"
```

Kalo mau tes lokal tanpa domain:

```bash
export HOST="http://127.0.0.1:8000"
```

## Jalanin

```bash
python bot.py
```

Pas pertama kali jalan, scan QR yang muncul di terminal lewat WhatsApp (Perangkat Tertaut). Sesinya disimpen di `wa_session.sqlite3`, jadi gak perlu scan ulang.

## Cara pake

Format:

```
.lyricscode judul lagu | menit:detik - menit:detik
```

Contoh:

```
.lyricscode rockabye | 00:56 - 01:16
```

Di Telegram tinggal ganti `.` jadi `/`, contoh `/lyricscode rockabye | 00:56 - 01:16`.

Aturan part: format `MM:SS - MM:SS`, detik harus di bawah 60, waktu akhir harus lebih gede dari awal, dan durasi maksimal 1 menit.

## API

```
GET /api/lyricsdev?key=lyricsdev&title=<judul>&part=<00:56 - 01:16>
```

Respons sukses:

```json
{
  "status": true,
  "result": {
    "videoUrl": "https://xiaer.ai.id/v/<id>.mp4",
    "titleSong": "Judul",
    "artistsSong": "Artis",
    "duration": "00:56 - 01:16"
  }
}
```

Respons gagal: `{"status": false, "message": "..."}`

## Pasang di domain

Arahin domain (atau subdomain) ke port `8000` mesin lu lewat reverse proxy (nginx, Caddy) atau tunnel (Cloudflare Tunnel). Abis itu set `HOST` sesuai URL publiknya.

## Kalo error

- **yt-dlp gagal / audio gak ketemu:** YouTube sering nge-block IP server atau VPS. Coba update dulu pake `pip install -U yt-dlp`.
- **`No such filter: 'ass'`:** ffmpeg lu gak punya `libass`. Pasang build ffmpeg yang lengkap.
- **Install `neonize` gagal di Termux:** library ini pake binary native, jadi arsitektur HP atau versi Python bisa jadi penyebabnya.
- **`send_video` / `reply_message` error:** API `neonize` sering berubah antar versi. Cek dokumentasinya sesuai versi yang kepasang.

## Struktur

```
.
├── bot.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Catatan

- Jangan upload `wa_session.sqlite3` sama token bot ke GitHub. `.gitignore` udah ngecualiin file sesi dan `.env`.
- Video dibikin dari audio hasil unduhan YouTube dan lirik dari lrclib, jadi hati-hati soal hak cipta kalo hasilnya disebar atau dipake publik.
