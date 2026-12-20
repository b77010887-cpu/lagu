#!/usr/bin/env python3
import os, subprocess, shutil, threading, time, sys
import core

user = None
FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

BANNER = r"""
 __  __  _   _  ____ ___ _  __
|  \/  || | | |/ ___|_ _| |/ /
| |\/| || | | |\___ \| || ' /
| |  | || |_| | ___) | || . \
|_|  |_| \___/ |____/___|_|\_\
"""


def jam_hidup():
    """Perbarui jam di baris pertama setiap detik tanpa mengganggu input."""
    while True:
        sys.stdout.write(f"\x1b7\x1b[1;1H\x1b[2K\x1b[96m🕐 {core.jam()}\x1b[0m\x1b8")
        sys.stdout.flush()
        time.sleep(1)


def animasi(teks, fungsi, *args):
    """Jalankan fungsi di latar belakang sambil menampilkan animasi putar."""
    hasil = {}

    def kerja():
        hasil["msg"] = fungsi(*args)

    t = threading.Thread(target=kerja)
    t.start()
    i = 0
    while t.is_alive():
        print(f"\r{FRAMES[i % len(FRAMES)]} {teks}   ", end="", flush=True)
        i += 1
        time.sleep(0.1)
    print("\r" + " " * 70 + "\r", end="")
    return hasil.get("msg", "Gagal.")


def tampil_menu():
    os.system("clear")
    print("\033[96m" + BANNER + "\033[0m")
    print(f"👤 Login sebagai: {user or '-'}")
    print("═" * 40)
    lagu = core.daftar_lagu()
    if lagu:
        for i, f in enumerate(lagu[:15], start=1):
            print(f"  🎶 {i}. {f}")
    else:
        print("  (belum ada lagu)")
    print("═" * 40)
    if user:
        print("🔍 c <kata>       cari & download lagu")
        print("🎬 dv <kata>      download video")
        print("🎤 doel <judul>   cari Doel Sumbang")
        print("🎤 tenxi <judul>  cari Tenxi")
        print("▶  p <no>         putar lagu")
        print("🌈 g <no>         video pagar penuh (latar belakang)")
        print("⚡ gp <no>        preview video 40 detik")
        print("📺 v <no>         putar video")
        print("🗑  hapus <no>     hapus lagu & videonya")
        print("🗑  hv <no>        hapus video saja")
        print("🗑  hva            hapus SEMUA video")
        print("⏹  s              stop")
        print("🤖 ai <kalimat>   perintah bebas")
        print("⬆  update         perbarui program")
        print("📱 #hp            info HP")
        print("🚪 logout         keluar akun")
    else:
        print("🔑 login          masuk")
        print("🆕 daftar         buat akun baru")
    print("❌ q              keluar aplikasi")


def putar(path):
    if shutil.which("termux-media-player"):
        subprocess.run(["termux-media-player", "stop"], stderr=subprocess.DEVNULL)
        subprocess.Popen(["termux-media-player", "play", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return None
    if shutil.which("mpv"):
        subprocess.Popen(["mpv", "--no-video", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return None
    return "Pasang mpv: pkg install mpv"


def putar_video(path):
    if shutil.which("mpv"):
        subprocess.Popen(["mpv", "--loop", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return None
    if shutil.which("termux-open"):
        subprocess.Popen(["termux-open", "--content-type", "video/mp4", path])
        return None
    return "Pasang mpv: pkg install mpv"


def stop():
    if shutil.which("termux-media-player"):
        subprocess.run(["termux-media-player", "stop"], stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "mpv"], stderr=subprocess.DEVNULL)


def minta_login():
    nama = input("Nama: ").strip()
    pw = input("Password: ").strip()
    return core.login_user(nama, pw), nama


def jalankan_aksi(aksi, isi):
    if aksi == "dl":
        return animasi("Mencari & mengunduh lagu", core.download, isi)
    if aksi == "dl_video":
        return animasi("Mengunduh video", core.download_video, isi)
    if aksi == "update":
        return animasi("Memperbarui program", core.update_app)
    return "❓ Perintah tidak dikenal. Coba: ai unduh video hujan"


def main():
    global user
    pesan = ""
    threading.Thread(target=jam_hidup, daemon=True).start()
    while True:
        tampil_menu()
        if pesan:
            print("\n" + pesan)
            pesan = ""
        perintah = input("\n> ").strip()
        if not perintah:
            continue
        p = perintah.lower()

        if p == "q":
            stop()
            print("Sampai jumpa!")
            break

        if not user:
            if p == "daftar":
                nama = input("Nama baru: ").strip()
                pw = input("Password (min 4): ").strip()
                ok, pesan = core.daftar_user(nama, pw)
            elif p == "login":
                (ok, pesan), nama = minta_login()
                if ok:
                    user = nama.lower()
            else:
                pesan = "Silakan login dulu. Ketik login atau daftar."
            continue

        lagu = core.daftar_lagu()

        if p == "logout":
            stop()
            user = None
            pesan = "Sudah logout."
        elif p.startswith(("http://", "https://")):
            pesan = animasi("Mengunduh dari link", core.download, perintah)
        elif p.startswith("c "):
            pesan = jalankan_aksi("dl", perintah[2:].strip())
        elif p.startswith("dv "):
            pesan = jalankan_aksi("dl_video", perintah[3:].strip())
        elif p.startswith("doel "):
            pesan = jalankan_aksi("dl", "Doel Sumbang " + perintah[5:].strip())
        elif p.startswith("tenxi "):
            pesan = jalankan_aksi("dl", "Tenxi " + perintah[6:].strip())
        elif p.startswith("p "):
            try:
                f = lagu[int(p[2:]) - 1]
                err = putar(os.path.join(core.MUSIK, f))
                pesan = err or f"▶ Memutar: {f}"
            except (ValueError, IndexError):
                pesan = "❌ Nomor lagu tidak valid."
        elif p.startswith("hapus "):
            try:
                f = lagu[int(p[6:]) - 1]
                konfirmasi = input(f"Yakin hapus '{f}'? (y/n): ").strip().lower()
                pesan = core.hapus_lagu(f) if konfirmasi == "y" else "Dibatalkan."
            except (ValueError, IndexError):
                pesan = "❌ Nomor lagu tidak valid. Contoh: hapus 1"
        elif p.startswith("hv "):
            try:
                daftar = core.daftar_video_path()
                f = daftar[int(p[3:]) - 1]
                konfirmasi = input(f"Yakin hapus video '{os.path.basename(f)}'? (y/n): ").strip().lower()
                pesan = core.hapus_video(os.path.basename(f)) if konfirmasi == "y" else "Dibatalkan."
            except (ValueError, IndexError):
                pesan = "❌ Nomor video tidak valid. Contoh: hv 1"
        elif p == "hva":
            jumlah = len(core.daftar_video_path())
            if jumlah == 0:
                pesan = "Tidak ada video untuk dihapus."
            else:
                konfirmasi = input(f"Yakin hapus SEMUA {jumlah} video? (y/n): ").strip().lower()
                pesan = core.hapus_semua_video() if konfirmasi == "y" else "Dibatalkan."
        elif p.startswith("g "):
            try:
                f = lagu[int(p[2:]) - 1]
                threading.Thread(target=core.ke_video, args=(f,), daemon=True).start()
                pesan = f"🌈 Render penuh '{f}' jalan di latar belakang. Cek daftar Video nanti."
            except (ValueError, IndexError):
                pesan = "❌ Nomor lagu tidak valid. Contoh: g 1"
        elif p.startswith("gp "):
            try:
                f = lagu[int(p[3:]) - 1]
                pesan = animasi("Membuat preview 40 detik", core.ke_video, f, 40)
            except (ValueError, IndexError):
                pesan = "❌ Nomor lagu tidak valid. Contoh: gp 1"
        elif p.startswith("v "):
            try:
                daftar = core.daftar_video_path()
                f = daftar[int(p[2:]) - 1]
                err = putar_video(f)
                pesan = err or f"▶ Memutar video: {os.path.basename(f)}"
            except (ValueError, IndexError):
                pesan = "❌ Nomor video tidak valid. Contoh: v 1"
        elif p == "s":
            stop()
            pesan = "⏹ Berhenti."
        elif p.startswith("ai "):
            aksi, isi = core.tafsir(perintah[3:])
            if aksi == "tidak_dikenal":
                pesan = "❓ Aku belum paham. Coba: ai unduh video hujan"
            else:
                pesan = jalankan_aksi(aksi, isi)
        elif p == "update":
            pesan = jalankan_aksi("update", "")
        elif p == "#hp":
            print(core.info_hp())
            input("\nTekan Enter untuk kembali...")
        else:
            pesan = "❓ Perintah tidak dikenal."


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        stop()
        print("\nKeluar.")