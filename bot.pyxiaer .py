# plugins/maker/lyricscode.js
#
# Nama Plugins: lyricscode
# Creator: Xiaer
# Type: Plugins ESM
# Channel: https://whatsapp.com/channel/0029Vb5gxb3BA1ezhqYKon0a

import asyncio
import glob
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
import requests
from flask import Flask, jsonify, request, send_from_directory
from telegram.ext import ApplicationBuilder, CommandHandler
from neonize.client import NewClient
from neonize.events import MessageEv

TG_TOKEN = os.getenv("TG_TOKEN", "ISI_TOKEN_BOT_TELEGRAM")
PREFIX = "."
HOST = os.getenv("HOST", "https://xiaer.ai.id")
PORT = 8000
KEY = "lyricsdev"
API = HOST + "/api/lyricsdev"
OUT = os.path.abspath("out")
os.makedirs(OUT, exist_ok=True)
BANTUAN = "📦 LYRICSCODE 🎤\n\nFormat: .lyricscode judul lagu | 00:56 - 01:16\nContoh: .lyricscode rockabye | 00:56 - 01:16"

srv = Flask(__name__)


def ass_t(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def cari_lirik(judul):
    r = requests.get("https://lrclib.net/api/search", params={"q": judul}, timeout=30).json()
    for t in r:
        if t.get("syncedLyrics"):
            return t
    return None


def baris(lrc):
    out = []
    for l in lrc.splitlines():
        m = re.match(r"\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)", l)
        if m:
            out.append((int(m[1]) * 60 + float(m[2]), m[3].strip()))
    return out


def buat_ass(lines, s, e):
    h = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        "Style: D,Arial,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,5,50,50,50,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    )
    ev = []
    for i, (t, x) in enumerate(lines):
        n = lines[i + 1][0] if i + 1 < len(lines) else e
        a, b = max(t, s), min(n, e)
        if x and b > a:
            x = x.replace("{", "(").replace("}", ")")
            ev.append(f"Dialogue: 0,{ass_t(a - s)},{ass_t(b - s)},D,,0,0,0,,{x}")
    return h + "\n".join(ev) if ev else None


def bersih():
    for f in glob.glob(os.path.join(OUT, "*.mp4")):
        if time.time() - os.path.getmtime(f) > 3600:
            os.remove(f)


@srv.route("/v/<nama>")
def video(nama):
    return send_from_directory(OUT, nama)


@srv.route("/api/lyricsdev")
def api():
    def gagal(msg, code=400):
        return jsonify(status=False, message=msg), code

    if request.args.get("key") != KEY:
        return gagal("Key salah", 403)
    judul = request.args.get("title", "").strip()
    part = request.args.get("part", "").strip()
    m = re.match(r"^(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})$", part)
    if not judul or not m:
        return gagal("Parameter title/part tidak valid")
    s, e = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
    if int(m[2]) >= 60 or int(m[4]) >= 60 or e <= s or e - s > 60:
        return gagal("Part lagu tidak valid, maksimal 1 menit")
    try:
        bersih()
        t = cari_lirik(judul)
        if not t:
            return gagal("Lirik tersinkron tidak ditemukan", 404)
        sub = buat_ass(baris(t["syncedLyrics"]), s, e)
        if not sub:
            return gagal("Lirik di part itu kosong", 404)
        nama = uuid.uuid4().hex + ".mp4"
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(
                ["yt-dlp", "-f", "bestaudio/best", "--no-playlist", "--max-filesize", "40M",
                 "-o", "a.%(ext)s", f"ytsearch1:{t['artistName']} {t['trackName']} audio"],
                cwd=d, check=True, capture_output=True, timeout=240,
            )
            f = glob.glob(os.path.join(d, "a.*"))
            if not f:
                return gagal("Audio tidak ditemukan", 404)
            Path(d, "l.ass").write_text(sub, encoding="utf-8")
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x14142b:s=720x1280:r=24",
                 "-ss", str(s), "-t", str(e - s), "-i", os.path.basename(f[0]),
                 "-map", "0:v", "-map", "1:a", "-vf", "ass=l.ass", "-t", str(e - s),
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
                 "-c:a", "aac", "-shortest", os.path.join(OUT, nama)],
                cwd=d, check=True, capture_output=True, timeout=300,
            )
        return jsonify(status=True, result={
            "videoUrl": f"{HOST}/v/{nama}",
            "titleSong": t["trackName"],
            "artistsSong": t["artistName"],
            "duration": part,
        })
    except subprocess.CalledProcessError as ex:
        return gagal("Proses gagal: " + ex.stderr.decode(errors="ignore")[-200:], 500)
    except Exception as ex:
        return gagal(str(ex), 500)


def buat(teks):
    p = [x.strip() for x in teks.split("|")]
    if len(p) < 2 or not p[0] or not p[1]:
        return None, "❌ Format salah!\n\n" + BANTUAN
    try:
        r = requests.get(API, params={"key": KEY, "title": p[0], "part": p[1]}, timeout=300).json()
        res = r.get("result") or {}
        if not r.get("status") or not res.get("videoUrl"):
            return None, "❌ " + (r.get("message") or "Gagal membuat lyrics video.")
        v = requests.get(res["videoUrl"], timeout=180)
        v.raise_for_status()
        cap = (
            "🎤 Lyrics Video\n\n"
            f"Title: {res.get('titleSong') or p[0]}\n"
            f"Artist: {res.get('artistsSong') or '-'}\n"
            f"Part: {res.get('duration') or p[1]}"
        )
        return (v.content, cap), None
    except Exception as ex:
        return None, f"❌ Gagal: {ex}"


async def tg_handler(update, ctx):
    teks = " ".join(ctx.args)
    if not teks:
        return await update.message.reply_text(BANTUAN.replace(".lyricscode", "/lyricscode"))
    await update.message.reply_text("⏳ Sedang memproses lyrics video, mohon tunggu~")
    hasil, err = await asyncio.to_thread(buat, teks)
    if err:
        return await update.message.reply_text(err)
    try:
        await update.message.reply_video(video=hasil[0], caption=hasil[1], read_timeout=180, write_timeout=180)
    except Exception as ex:
        await update.message.reply_text(f"❌ Gagal kirim video: {ex}")


wa = NewClient("wa_session.sqlite3")


@wa.event(MessageEv)
def wa_handler(c, m):
    msg = m.Message
    teks = (msg.conversation or msg.extendedTextMessage.text or "").strip()
    p = teks.split(None, 1)
    if not p or p[0].lower() not in (PREFIX + "lyricscode", PREFIX + "lyricsdev"):
        return
    chat = m.Info.MessageSource.Chat
    if len(p) < 2:
        return c.reply_message(BANTUAN, m)
    c.reply_message("⏳ Sedang memproses lyrics video, mohon tunggu~", m)
    hasil, err = buat(p[1])
    if err:
        return c.reply_message(err, m)
    try:
        c.send_video(chat, hasil[0], caption=hasil[1], quoted=m)
    except Exception as ex:
        c.reply_message(f"❌ Gagal kirim video: {ex}", m)


if __name__ == "__main__":
    threading.Thread(target=lambda: srv.run(host="0.0.0.0", port=PORT), daemon=True).start()
    threading.Thread(target=wa.connect, daemon=True).start()
    app = ApplicationBuilder().token(TG_TOKEN).build()
    app.add_handler(CommandHandler(["lyricscode", "lyricsdev"], tg_handler))
    app.run_polling()
