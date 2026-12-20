import os, subprocess, shutil, json, datetime, glob, platform, sys, threading, uuid
import hashlib, secrets, re

HOME = os.path.expanduser("~")
BASE = os.path.dirname(os.path.abspath(__file__))
MUSIK = os.path.join(HOME, "musik")
VIDEO = os.path.join(HOME, "video_lagu")
USERS = os.path.join(BASE, "users.json")
os.makedirs(MUSIK, exist_ok=True)
os.makedirs(VIDEO, exist_ok=True)
WIB = datetime.timezone(datetime.timedelta(hours=7))
ARTIS_CEPAT = ["Doel Sumbang", "Tenxi"]
jobs = {}

# Ganti USERNAME dan REPO dengan akun dan repo GitHub kamu
UPDATE_URL = "https://raw.githubusercontent.com/USERNAME/REPO/main"
UPDATE_FILES = ["core.py", "cli.py", "web.py"]


def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""


def jam():
    now = datetime.datetime.now(WIB)
    hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"][now.weekday()]
    return f"{hari}, {now:%d-%m-%Y}  {now:%H:%M:%S} WIB"


def daftar_lagu():
    files = [os.path.basename(f) for f in glob.glob(os.path.join(MUSIK, "*"))]
    return sorted(files, key=lambda f: os.path.getmtime(os.path.join(MUSIK, f)), reverse=True)


def daftar_video():
    files = [os.path.basename(f) for f in glob.glob(os.path.join(VIDEO, "*.mp4"))]
    return sorted(files, reverse=True)


def daftar_video_path():
    return sorted(glob.glob(os.path.join(VIDEO, "*.mp4")),
                  key=os.path.getmtime, reverse=True)


def cari_ytdlp():
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    return [sys.executable, "-m", "yt_dlp"]


def secret_key():
    """Kunci cookie disimpan di file, jadi login tetap valid setelah server restart."""
    path = os.path.join(BASE, "secret.key")
    if not os.path.isfile(path):
        with open(path, "wb") as f:
            f.write(os.urandom(24))
    with open(path, "rb") as f:
        return f.read()


# ---------- LOGIN ----------
def _load_users():
    try:
        with open(USERS) as f:
            return json.load(f)
    except Exception:
        return {}


def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100000).hex()


def daftar_user(nama, pw):
    nama = nama.strip().lower()
    users = _load_users()
    if not nama or len(pw) < 4:
        return False, "Nama kosong atau password kurang dari 4 karakter."
    if nama in users:
        return False, "Nama sudah dipakai."
    salt = secrets.token_hex(8)
    users[nama] = {"salt": salt, "hash": _hash(pw, salt)}
    with open(USERS, "w") as f:
        json.dump(users, f)
    return True, "Akun dibuat. Silakan login."


def login_user(nama, pw):
    u = _load_users().get(nama.strip().lower())
    if u and secrets.compare_digest(u["hash"], _hash(pw, u["salt"])):
        return True, "Login berhasil."
    return False, "Nama atau password salah."


# ---------- INFO HP ----------
def info_hp():
    merk = run("getprop ro.product.brand") or "-"
    model = run("getprop ro.product.model") or "-"
    android = run("getprop ro.build.version.release") or "-"
    chip = run("getprop ro.soc.model") or run("getprop ro.board.platform") or "-"
    ram_total = ram_avail = 0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal:"):
                ram_total = int(line.split()[1]) // 1024
            elif line.startswith("MemAvailable:"):
                ram_avail = int(line.split()[1]) // 1024
    except Exception:
        pass
    try:
        total, used, free = shutil.disk_usage(HOME)
        simpan = f"{used / 2**30:.1f} GB terpakai dari {total / 2**30:.1f} GB (sisa {free / 2**30:.1f} GB)"
    except Exception:
        simpan = "-"
    baterai = "- (pasang Termux:API)"
    bat = run("termux-battery-status")
    if bat:
        try:
            b = json.loads(bat)
            baterai = f"{b.get('percentage')}% ({b.get('status')})"
        except Exception:
            pass
    return (f"Merk        : {merk}\n"
            f"Model       : {model}\n"
            f"Android     : {android}\n"
            f"Chip        : {chip}\n"
            f"Arsitektur  : {platform.machine()}\n"
            f"RAM         : {ram_total - ram_avail} MB terpakai dari {ram_total} MB\n"
            f"Penyimpanan : {simpan}\n"
            f"Baterai     : {baterai}\n"
            f"Waktu       : {jam()}")


# ---------- DOWNLOAD ----------
def _target(masukan):
    if masukan.startswith(("http://", "https://")):
        return masukan
    return "ytsearch1:" + masukan


def _err_terakhir(r):
    baris = r.stderr.strip().splitlines() if r.stderr else []
    return baris[-1] if baris else "error tidak diketahui"


def download(masukan, tampil_progres=False):
    """Unduh lagu (mp3) dari link atau kata pencarian."""
    sebelum = set(daftar_lagu())
    templat = os.path.join(MUSIK, "%(title).80s.%(ext)s")
    cmd = cari_ytdlp() + ["-x", "--audio-format", "mp3", "--no-playlist",
                          "-o", templat, _target(masukan)]
    if tampil_progres:
        r = subprocess.run(cmd)
        err = ""
    else:
        r = subprocess.run(cmd, capture_output=True, text=True)
        err = _err_terakhir(r) if r.returncode != 0 else ""
    if r.returncode != 0:
        return "Gagal download: " + err
    baru = [f for f in daftar_lagu() if f not in sebelum]
    return f"Tersimpan: {baru[0]}" if baru else "Selesai, tapi file baru tidak terdeteksi."


def download_video(masukan, tampil_progres=False):
    """Unduh video MP4 maksimal 480p dari link atau kata pencarian."""
    sebelum = set(daftar_video())
    templat = os.path.join(VIDEO, "%(title).80s.%(ext)s")
    cmd = cari_ytdlp() + ["-f", "best[height<=480]/best",
                          "--merge-output-format", "mp4",
                          "--no-playlist", "-o", templat, _target(masukan)]
    if tampil_progres:
        r = subprocess.run(cmd)
        err = ""
    else:
        r = subprocess.run(cmd, capture_output=True, text=True)
        err = _err_terakhir(r) if r.returncode != 0 else ""
    if r.returncode != 0:
        return "Gagal download video: " + err
    baru = [f for f in daftar_video() if f not in sebelum]
    return f"Video tersimpan: {baru[0]}" if baru else "Selesai, tapi file baru tidak terdeteksi."


# ---------- VIDEO PAGAR ----------
def ke_video(nama, durasi=None):
    """Video pagar. durasi=None berarti sepanjang lagu, durasi=40 berarti preview 40 detik."""
    if not shutil.which("ffmpeg"):
        return "ffmpeg belum terpasang: pkg install ffmpeg"
    src = os.path.join(MUSIK, nama)
    akhiran = f"_{durasi}dtk" if durasi else ""
    out_nama = os.path.splitext(nama)[0] + akhiran + ".mp4"
    out = os.path.join(VIDEO, out_nama)
    filt = ("color=c=0x0a0a14:s=320x180:r=10[bg];"
            "[0:a]showfreqs=s=320x180:mode=bar:fscale=log:ascale=log"
            ":colors=0xff2e97|0x00e5ff|0xffe600,format=rgba[fg];"
            "[bg][fg]overlay=format=auto,format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    if durasi:
        cmd += ["-t", str(durasi)]
    cmd += ["-i", src, "-filter_complex", filt,
            "-map", "[v]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", "-threads", "0",
            "-c:a", "aac", "-b:a", "96k", "-shortest",
            "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        return f"Video tersimpan: {out_nama}"
    return "Gagal membuat video: " + _err_terakhir(r)


def hapus_lagu(nama):
    """Hapus lagu dan video pagar yang namanya sama."""
    base = os.path.splitext(os.path.basename(nama))[0]
    hapus = 0
    for path in [os.path.join(MUSIK, os.path.basename(nama)),
                 os.path.join(VIDEO, base + ".mp4"),
                 os.path.join(VIDEO, base + "_40dtk.mp4")]:
        if os.path.isfile(path):
            os.remove(path)
            hapus += 1
    return f"Dihapus {hapus} file." if hapus else "File tidak ditemukan."


def hapus_video(nama):
    """Hapus hanya file video, lagu di folder musik tetap ada."""
    path = os.path.join(VIDEO, os.path.basename(nama))
    if os.path.isfile(path):
        os.remove(path)
        return f"Video dihapus: {os.path.basename(nama)}"
    return "Video tidak ditemukan."


def hapus_semua_video():
    """Hapus semua file video pagar, lagu di folder musik tetap ada."""
    hapus = 0
    for path in glob.glob(os.path.join(VIDEO, "*.mp4")):
        os.remove(path)
        hapus += 1
    return f"Dihapus {hapus} video." if hapus else "Tidak ada video untuk dihapus."


# ---------- AI SEDERHANA ----------
def tafsir(perintah):
    """Membaca kalimat biasa dan mengubahnya jadi aksi. Berbasis kata kunci."""
    p = perintah.lower().strip()
    if re.search(r"\b(update|perbarui)\b", p):
        return ("update", "")
    if re.search(r"\b(download|unduh)\b", p) and "video" in p:
        isi = re.sub(r"\b(download|unduh|video|tolong|dong|kan)\b", "", p).strip()
        return ("dl_video", isi)
    if re.search(r"\b(download|unduh|cari|carikan)\b", p):
        isi = re.sub(r"\b(download|unduh|cari|carikan|lagu|tolong|dong|kan)\b", "", p).strip()
        return ("dl", isi)
    if "doel" in p:
        return ("dl", "Doel Sumbang " + re.sub(r"doel( sumbang)?", "", p).strip())
    if "tenxi" in p:
        return ("dl", "Tenxi " + re.sub(r"tenxi", "", p).strip())
    return ("tidak_dikenal", "")


# ---------- UPDATE ----------
def update_app():
    if os.path.isdir(os.path.join(BASE, ".git")):
        r = subprocess.run(["git", "-C", BASE, "pull"], capture_output=True, text=True)
        if r.returncode != 0:
            return "Update gagal: " + _err_terakhir(r)
        return r.stdout.strip() or "Sudah versi terbaru."

    if not shutil.which("curl"):
        return "Update gagal: curl belum terpasang (pkg install curl)"
    if "USERNAME" in UPDATE_URL:
        return "Update gagal: atur UPDATE_URL di core.py dulu"

    diperbarui = []
    for nama in UPDATE_FILES:
        tujuan = os.path.join(BASE, nama)
        tmp = tujuan + ".baru"
        r = subprocess.run(["curl", "-fsSL", f"{UPDATE_URL}/{nama}", "-o", tmp],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
            if os.path.isfile(tmp):
                os.remove(tmp)
            return f"Update gagal saat mengambil {nama}. Cek koneksi atau UPDATE_URL."
        os.replace(tmp, tujuan)
        diperbarui.append(nama)
    return "Diperbarui: " + ", ".join(diperbarui) + ". Jalankan ulang program."


# ---------- JOB ----------
def job_baru(judul, fungsi, *args):
    jid = uuid.uuid4().hex[:8]
    jobs[jid] = {"judul": judul, "status": "berjalan", "msg": "Sedang diproses..."}

    def worker():
        try:
            msg = fungsi(*args)
            ok = not msg.lower().startswith(("gagal", "ffmpeg belum", "git belum",
                                             "update gagal"))
            jobs[jid].update(status="selesai" if ok else "gagal", msg=msg)
        except Exception as e:
            jobs[jid].update(status="gagal", msg=str(e))

    threading.Thread(target=worker, daemon=True).start()
    return jid