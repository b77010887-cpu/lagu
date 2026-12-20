#!/usr/bin/env python3
import os, socket
from datetime import timedelta
from flask import (Flask, request, send_file, jsonify, render_template_string,
                   redirect, abort, session)
import core

app = Flask(__name__)
app.secret_key = core.secret_key()
app.permanent_session_lifetime = timedelta(days=30)

PAGE = """
<!doctype html>
<html lang="id"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pemutar Musik</title>
<style>
body{font-family:sans-serif;background:linear-gradient(160deg,#0a0a14,#1b0b2e 60%,#06202a);color:#f0f0f5;max-width:720px;margin:auto;padding:14px;min-height:100vh}
h2,h3{color:#ff2e97;text-shadow:0 0 8px #ff2e9766}
.card{background:rgba(25,20,45,.85);border:1px solid #ff2e9733;border-radius:14px;padding:14px;margin-bottom:14px;box-shadow:0 0 18px #00e5ff22}
input[type=text],input[type=password],select{padding:9px;border-radius:8px;border:1px solid #00e5ff55;background:#0d0d1a;color:#eee;font-size:15px;margin:4px 0}
input[type=text],input[type=password]{width:100%;box-sizing:border-box}
button{padding:9px 14px;border:none;border-radius:8px;background:linear-gradient(90deg,#ff2e97,#00e5ff);color:#000;cursor:pointer;font-weight:bold;margin-top:4px}
button:active{transform:scale(.97)}
button.hapus{background:#ff4d4d;color:#fff}
.lagu{border-bottom:1px solid #ffe60033;padding:10px 0}
audio,video{width:100%;margin:6px 0;border-radius:8px}
pre{white-space:pre-wrap;font-size:14px;color:#9fe8ff}
.jam{font-size:22px;font-weight:bold;color:#ffe600;text-shadow:0 0 10px #ffe60088}
.job{font-size:14px;padding:6px 0;display:flex;align-items:center;gap:8px}
.pesan{color:#ffe600}
a{color:#00e5ff}
.spin{width:16px;height:16px;flex:0 0 16px;border:3px solid #ff2e9744;border-top-color:#ff2e97;border-radius:50%;animation:putar .8s linear infinite}
.bar{height:6px;width:100%;background:#222;border-radius:4px;overflow:hidden;margin-top:4px}
.bar i{display:block;height:100%;width:40%;background:linear-gradient(90deg,#ff2e97,#00e5ff,#ffe600);animation:geser 1.2s ease-in-out infinite}
@keyframes putar{to{transform:rotate(360deg)}}
@keyframes geser{0%{margin-left:-40%}100%{margin-left:100%}}
</style></head><body>
<h2>🎵 Pemutar Musik</h2>

{% if not user %}
<div class="card">
  <h3>Login</h3>
  <form method="post" action="/login">
    <input type="text" name="nama" placeholder="Nama">
    <input type="password" name="pw" placeholder="Password">
    <button>Login</button>
  </form>
</div>
<div class="card">
  <h3>Daftar akun baru</h3>
  <form method="post" action="/daftar">
    <input type="text" name="nama" placeholder="Nama baru">
    <input type="password" name="pw" placeholder="Password (min 4)">
    <button>Daftar</button>
  </form>
</div>
{% if pesan %}<p class="pesan">{{ pesan }}</p>{% endif %}
{% else %}
<div class="card">
  <div class="jam" id="jam">{{ waktu }}</div>
  <pre id="hp">Memuat info HP...</pre>
  <p>Login sebagai: <b>{{ user }}</b></p>
  <form method="post" action="/logout"><button>Logout</button></form>
  {% if pesan %}<p class="pesan">{{ pesan }}</p>{% endif %}
</div>

<div class="card">
  <h3>Perintah AI</h3>
  <form method="post" action="/ai">
    <input type="text" name="perintah" placeholder="misal: unduh video hujan">
    <button>Jalankan</button>
  </form>
  <form method="post" action="/update">
    <button>⬆ Update program</button>
  </form>
</div>

<div class="card">
  <h3>Cari lagu</h3>
  <form method="post" action="/cari">
    <select name="artis">
      {% for a in artis %}<option value="{{ a }}">{{ a }}</option>{% endfor %}
      <option value="">(tanpa artis)</option>
    </select>
    <input type="text" name="judul" placeholder="Judul lagu, misal: Hujan">
    <button>🔍 Cari & download lagu</button>
  </form>
  <form method="post" action="/download">
    <input type="text" name="url" placeholder="Atau tempel link YouTube / TikTok (lagu)">
    <button>Download lagu dari link</button>
  </form>
  <h3>Download video</h3>
  <form method="post" action="/dv">
    <input type="text" name="isi" placeholder="Kata pencarian atau link video">
    <button>🎬 Download video</button>
  </form>
  <div id="jobs"></div>
</div>

<div class="card">
  <h3>Daftar lagu</h3>
  {% for f in lagu %}
  <div class="lagu">
    <div>{{ loop.index }}. {{ f }}</div>
    <audio controls preload="none" src="/file/{{ f|urlencode }}"></audio>
    <form method="post" action="/video">
      <input type="hidden" name="nama" value="{{ f }}">
      <button>🌈 Video penuh (latar belakang)</button>
    </form>
    <form method="post" action="/videop">
      <input type="hidden" name="nama" value="{{ f }}">
      <button>⚡ Preview 40 detik</button>
    </form>
    <form method="post" action="/hapus" onsubmit="return confirm('Hapus lagu ini dan videonya?')">
      <input type="hidden" name="nama" value="{{ f }}">
      <button class="hapus">🗑 Hapus</button>
    </form>
  </div>
  {% else %}
  <p>Belum ada lagu.</p>
  {% endfor %}
</div>

<div class="card">
  <h3>Video</h3>
  {% for v in video %}
  <div style="margin-bottom:12px">
    <a href="/vid/{{ v|urlencode }}">{{ v }}</a>
    <video controls playsinline preload="metadata" src="/vid/{{ v|urlencode }}"></video>
    <form method="post" action="/hapusvid" onsubmit="return confirm('Hapus video ini?')">
      <input type="hidden" name="nama" value="{{ v }}">
      <button class="hapus">🗑 Hapus video</button>
    </form>
  </div>
  {% else %}
  <p>Belum ada video.</p>
  {% endfor %}
  {% if video %}
  <form method="post" action="/hapusvideosemua" onsubmit="return confirm('Hapus SEMUA video pagar? Lagu tidak ikut terhapus.')">
    <button class="hapus">🗑 Hapus semua video</button>
  </form>
  {% endif %}
</div>
{% endif %}

<script>
{% if user %}
async function updateJam(){const d=await (await fetch('/api/jam')).json();document.getElementById('jam').textContent=d.waktu}
async function updateHp(){const d=await (await fetch('/api/hp')).json();document.getElementById('hp').textContent=d.hp}

const statusLama={};
async function updateJobs(){
  const d=await (await fetch('/api/jobs')).json();
  const box=document.getElementById('jobs');
  box.innerHTML='';
  let perluReload=false;
  for(const id in d){
    const j=d[id];
    if(statusLama[id]==='berjalan' && j.status!=='berjalan') perluReload=true;
    statusLama[id]=j.status;
    const div=document.createElement('div');div.className='job';
    if(j.status==='berjalan'){
      const s=document.createElement('span');s.className='spin';div.appendChild(s);
      const wrap=document.createElement('div');wrap.style.flex='1';
      const t=document.createElement('div');t.textContent=j.judul+': sedang diproses...';
      const b=document.createElement('div');b.className='bar';
      b.appendChild(document.createElement('i'));
      wrap.appendChild(t);wrap.appendChild(b);div.appendChild(wrap);
    }else{
      div.textContent=(j.status==='selesai'?'✅ ':'❌ ')+j.judul+': '+j.msg;
    }
    box.appendChild(div);
  }
  if(perluReload) location.reload();
}
setInterval(updateJam,1000);
setInterval(updateJobs,2000);
updateHp();setInterval(updateHp,30000);updateJobs();
{% endif %}
</script>
</body></html>
"""


@app.route("/")
def index():
    user = session.get("user")
    pesan = session.pop("pesan", "")
    return render_template_string(
        PAGE, user=user, pesan=pesan,
        waktu=core.jam(), lagu=core.daftar_lagu(), video=core.daftar_video(),
        artis=core.ARTIS_CEPAT)


def wajib_login():
    return session.get("user") is None


@app.route("/login", methods=["POST"])
def route_login():
    nama = request.form.get("nama", "").strip()
    pw = request.form.get("pw", "")
    ok, msg = core.login_user(nama, pw)
    if ok:
        session["user"] = nama.lower()
        session.permanent = True
    session["pesan"] = msg
    return redirect("/")


@app.route("/daftar", methods=["POST"])
def route_daftar():
    ok, msg = core.daftar_user(request.form.get("nama", ""), request.form.get("pw", ""))
    session["pesan"] = msg
    return redirect("/")


@app.route("/logout", methods=["POST"])
def route_logout():
    session.pop("user", None)
    session["pesan"] = "Sudah logout."
    return redirect("/")


@app.route("/api/jam")
def api_jam():
    return jsonify(waktu=core.jam())


@app.route("/api/hp")
def api_hp():
    return jsonify(hp=core.info_hp())


@app.route("/api/jobs")
def api_jobs():
    return jsonify(core.jobs)


@app.route("/cari", methods=["POST"])
def route_cari():
    if wajib_login():
        return redirect("/")
    kata = f"{request.form.get('artis', '').strip()} {request.form.get('judul', '').strip()}".strip()
    if kata:
        core.job_baru("Cari lagu", core.download, kata)
    return redirect("/")


@app.route("/download", methods=["POST"])
def route_download():
    if wajib_login():
        return redirect("/")
    url = request.form.get("url", "").strip()
    if url.startswith(("http://", "https://")):
        core.job_baru("Download lagu", core.download, url)
    return redirect("/")


@app.route("/dv", methods=["POST"])
def route_dv():
    if wajib_login():
        return redirect("/")
    isi = request.form.get("isi", "").strip()
    if isi:
        core.job_baru("Download video", core.download_video, isi)
    return redirect("/")


@app.route("/video", methods=["POST"])
def route_video():
    if wajib_login():
        return redirect("/")
    nama = os.path.basename(request.form.get("nama", ""))
    if os.path.isfile(os.path.join(core.MUSIK, nama)):
        core.job_baru("Video penuh", core.ke_video, nama)
    return redirect("/")


@app.route("/videop", methods=["POST"])
def route_videop():
    if wajib_login():
        return redirect("/")
    nama = os.path.basename(request.form.get("nama", ""))
    if os.path.isfile(os.path.join(core.MUSIK, nama)):
        core.job_baru("Preview 40 detik", core.ke_video, nama, 40)
    return redirect("/")


@app.route("/hapus", methods=["POST"])
def route_hapus():
    if wajib_login():
        return redirect("/")
    nama = os.path.basename(request.form.get("nama", ""))
    session["pesan"] = core.hapus_lagu(nama)
    return redirect("/")


@app.route("/hapusvid", methods=["POST"])
def route_hapusvid():
    if wajib_login():
        return redirect("/")
    nama = os.path.basename(request.form.get("nama", ""))
    session["pesan"] = core.hapus_video(nama)
    return redirect("/")


@app.route("/hapusvideosemua", methods=["POST"])
def route_hapusvideosemua():
    if wajib_login():
        return redirect("/")
    session["pesan"] = core.hapus_semua_video()
    return redirect("/")


@app.route("/ai", methods=["POST"])
def route_ai():
    if wajib_login():
        return redirect("/")
    perintah = request.form.get("perintah", "").strip()
    aksi, isi = core.tafsir(perintah)
    if aksi == "tidak_dikenal":
        session["pesan"] = "Aku belum paham. Coba: unduh video hujan"
    elif aksi == "update":
        core.job_baru("Update", core.update_app)
    elif aksi == "dl":
        core.job_baru("Cari lagu", core.download, isi)
    elif aksi == "dl_video":
        core.job_baru("Download video", core.download_video, isi)
    return redirect("/")


@app.route("/update", methods=["POST"])
def route_update():
    if wajib_login():
        return redirect("/")
    core.job_baru("Update", core.update_app)
    return redirect("/")


@app.route("/file/<path:nama>")
def file_lagu(nama):
    if wajib_login():
        abort(403)
    path = os.path.join(core.MUSIK, os.path.basename(nama))
    if not os.path.isfile(path):
        abort(404)
    return send_file(path, conditional=True)


@app.route("/vid/<path:nama>")
def file_video(nama):
    if wajib_login():
        abort(403)
    path = os.path.join(core.VIDEO, os.path.basename(nama))
    if not os.path.isfile(path):
        abort(404)
    return send_file(path, conditional=True)


def ip_lokal():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "IP-HP-kamu"


if __name__ == "__main__":
    print("Buka di HP ini : http://localhost:8080")
    print(f"Buka dari WiFi : http://{ip_lokal()}:8080")
    app.run(host="0.0.0.0", port=8080, threaded=True)