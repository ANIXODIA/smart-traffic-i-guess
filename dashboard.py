"""Tampilan dashboard bertema jalan raya, dipakai bersama oleh app_local.py dan app_mysql.py."""
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sources import Collector, simulate

WARNA = {"Jalan A": "#38bdf8", "Jalan B": "#fb923c"}
FASE_WARNA = {"A_HIJAU": "#22c55e", "A_KUNING": "#facc15", "MERAH_KE_B": "#ef4444",
              "B_HIJAU": "#86efac", "B_KUNING": "#f59e0b", "MERAH_KE_A": "#b91c1c"}

# ---------------------------------------------------------------- CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;500;600&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp button, .stApp input {font-family:'Barlow','Segoe UI',sans-serif;}
[data-testid="stIconMaterial"], .material-icons, [class*="material-symbols"] {font-family:'Material Symbols Rounded','Material Icons' !important;}
.stApp {background:linear-gradient(180deg,#0b0f14 0%,#151a21 60%,#0f1318 100%);}
.block-container {padding-top:2rem; max-width:1250px;}
header[data-testid="stHeader"] {background:transparent;}

/* ===== Banner jalan ===== */
.banner {position:relative; overflow:hidden; border-radius:18px; background:linear-gradient(135deg,#1f2937,#111827);
 border:2px solid #facc15; padding:18px 26px 74px; margin-bottom:18px; box-shadow:0 8px 30px rgba(0,0,0,.45);}
.banner .ttl {font-family:'Barlow Condensed',sans-serif; font-weight:700; font-size:2.4rem; letter-spacing:.08em;
 text-transform:uppercase; color:#fff; line-height:1.1;}
.banner .ttl em {color:#facc15; font-style:normal;}
.banner .sub {color:#9ca3af; margin-top:4px;}
.banner .road {position:absolute; left:0; right:0; bottom:0; height:56px; background:#0d0d10; border-top:4px solid #d1d5db;}
.banner .road::before {content:""; position:absolute; left:0; right:0; top:50%; height:4px; margin-top:-2px;
 background:repeating-linear-gradient(90deg,#facc15 0 28px,transparent 28px 56px); animation:dash 1s linear infinite;}
@keyframes dash {to {background-position:56px 0;}}
.banner .rc {position:absolute; font-size:26px; line-height:1;}
.banner .rc.r {bottom:4px; left:-60px; animation:cruiseR 9s linear infinite; transform:scaleX(-1);}
.banner .rc.l {bottom:28px; right:-60px; animation:cruiseL 11s linear infinite;}
@keyframes cruiseR {to {left:105%;}}
@keyframes cruiseL {to {right:105%;}}

/* ===== Papan petunjuk (judul bagian) ===== */
.sign {display:inline-block; background:#166534; color:#fff; border:3px solid #fff; outline:3px solid #166534;
 border-radius:8px; padding:3px 16px; margin:22px 0 10px; font-family:'Barlow Condensed',sans-serif;
 font-weight:600; font-size:1.15rem; letter-spacing:.07em; text-transform:uppercase;}

/* ===== Kartu angka seperti rambu ===== */
[data-testid="stMetric"] {background:#1f2937; border:2px solid #374151; border-left:6px solid #facc15;
 border-radius:12px; padding:12px 16px; transition:transform .2s, border-color .2s, box-shadow .2s;}
[data-testid="stMetric"]:hover {transform:translateY(-3px); border-color:#facc15; box-shadow:0 6px 18px rgba(250,204,21,.18);}
[data-testid="stMetricValue"] {font-family:'Barlow Condensed',sans-serif; font-weight:700; font-size:2rem;}
[data-testid="stMetricLabel"] p {color:#9ca3af; text-transform:uppercase; letter-spacing:.05em; font-size:.78rem;}

/* ===== Tab, tombol, expander ===== */
.stTabs [data-baseweb="tab-list"] {gap:8px; border-bottom:3px dashed #4b5563;}
.stTabs [data-baseweb="tab"] {background:#1f2937; border-radius:10px 10px 0 0; padding:8px 20px;}
.stTabs [data-baseweb="tab"] p {font-weight:600;}
.stTabs [aria-selected="true"] {background:#facc15;}
.stTabs [aria-selected="true"] p {color:#111827;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}
.stButton > button, .stDownloadButton > button {border-radius:10px; font-weight:600; transition:transform .15s;}
.stButton > button:hover {transform:translateY(-2px);}
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {background:#facc15; color:#111827; border:none; font-weight:700;}
[data-testid="stExpander"] {border:2px solid #374151; border-radius:12px; background:#161b22;}
[data-testid="stPlotlyChart"] {background:#161b22; border:1px solid #2b3340; border-radius:14px; padding:4px;}

/* ===== Status koneksi ===== */
.status {display:inline-flex; align-items:center; gap:8px; padding:5px 14px; border-radius:999px; font-weight:600;
 font-size:.85rem; margin-bottom:10px; border:1px solid;}
.status.ok {color:#86efac; border-color:#166534; background:#052e16;}
.status.bad {color:#fca5a5; border-color:#7f1d1d; background:#2a0a0a;}
.status .dot {width:10px; height:10px; border-radius:50%; background:currentColor; animation:pulse 1.2s ease-in-out infinite;}
@keyframes pulse {0%,100% {box-shadow:0 0 0 0 currentColor; opacity:1;} 50% {box-shadow:0 0 0 6px transparent; opacity:.5;}}

/* ===== Adegan persimpangan ===== */
.scene {position:relative; height:260px; overflow:hidden; border-radius:16px; border:2px solid #374151;
 background:#3b4350; box-shadow:0 8px 28px rgba(0,0,0,.45);}
.scene .road {position:absolute; left:0; right:0; top:60px; height:140px; background:#1f2023; box-sizing:border-box;
 border-top:4px solid #d1d5db; border-bottom:4px solid #d1d5db;}
.scene .road::before {content:""; position:absolute; left:0; right:0; top:50%; height:4px; margin-top:-2px;
 background:repeating-linear-gradient(90deg,#facc15 0 30px,transparent 30px 60px);}
.scene .zebra {position:absolute; left:43%; width:14%; top:64px; height:132px;
 background:repeating-linear-gradient(180deg,#f3f4f6 0 12px,transparent 12px 24px); opacity:.9;}
.scene .stop {position:absolute; top:64px; height:132px; width:5px; background:#f3f4f6;}
.scene .deco {position:absolute; font-size:28px; line-height:1;}
.scene .car {position:absolute; font-size:30px; line-height:1; opacity:0; transition:opacity .5s; z-index:3;}
.scene .car.show {opacity:1;}
.scene .car.a {top:146px; left:calc(40% - var(--i) * 7%);}
.scene .car.a span {display:inline-block; transform:scaleX(-1);}
.scene .car.b {top:78px; left:calc(59% + var(--i) * 7%);}
.scene.go-a .car.a {animation:driveA 4s linear infinite; animation-delay:calc(var(--i) * -1s);}
.scene.go-b .car.b {animation:driveB 4s linear infinite; animation-delay:calc(var(--i) * -1s);}
@keyframes driveA {from {left:-8%;} to {left:104%;}}
@keyframes driveB {from {left:104%;} to {left:-8%;}}
.scene .tl {position:absolute; top:12px; display:flex; align-items:center; gap:6px; background:#0b0b0e;
 padding:5px 9px; border-radius:12px; border:2px solid #6b7280; z-index:4;}
.scene .tl b {color:#fff; font:700 13px 'Barlow Condensed',sans-serif; letter-spacing:.05em;}
.scene .tl i {display:block; width:16px; height:16px; border-radius:50%; opacity:.15; transition:opacity .3s, box-shadow .3s;}
.scene .tl i.r {background:#ef4444;} .scene .tl i.y {background:#facc15;} .scene .tl i.g {background:#22c55e;}
.scene .tl i.r.on {opacity:1; box-shadow:0 0 14px 3px #ef4444;}
.scene .tl i.y.on {opacity:1; box-shadow:0 0 14px 3px #facc15;}
.scene .tl i.g.on {opacity:1; box-shadow:0 0 14px 3px #22c55e;}
.scene .tl.a {left:32%;} .scene .tl.b {left:58%;}
.scene .wait {position:absolute; top:24px; font-size:24px; opacity:0; transition:opacity .4s; z-index:3;}
.scene .wait.show {opacity:1; animation:bob 1s ease-in-out infinite;}
@keyframes bob {50% {transform:translateY(-5px);}}
.scene .walk {position:absolute; top:8px; font-size:24px; opacity:0; z-index:3;}
.scene.cross .walk {opacity:1; animation:walk 3s linear infinite; animation-delay:calc(var(--j) * -1s);}
@keyframes walk {from {top:8px;} to {top:212px;}}

/* ===== Baris info di bawah adegan ===== */
.info {display:flex; gap:12px; align-items:stretch; margin-top:12px; flex-wrap:wrap;}
.info .box {flex:1; min-width:200px; background:#1f2937; border:2px solid #374151; border-radius:12px; padding:10px 14px;}
.info .box.mid {flex:2; min-width:280px;}
.info .lbl {color:#9ca3af; font-size:.75rem; text-transform:uppercase; letter-spacing:.06em;}
.info .val {font-family:'Barlow Condensed',sans-serif; font-weight:700; font-size:1.5rem; color:#fff;}
.info .tag {display:inline-block; padding:1px 10px; border-radius:999px; font-size:.8rem; font-weight:700; color:#111827; margin-left:6px;}
.info .bar {height:12px; border-radius:7px; background:#0b0b0e; overflow:hidden; margin-top:8px;}
.info .bar div {height:100%; border-radius:7px; transition:width 1s linear;}

@media (prefers-reduced-motion:reduce) {* {animation:none !important;}}
</style>
"""

BANNER = (
    '<div class="banner"><div class="ttl">🚦 Smart <em>Traffic</em> &amp; Zebra Cross</div>'
    '<div class="sub">Pemantauan persimpangan pintar berbasis ESP32 · penyimpanan: {nama}</div>'
    '<div class="road"><span class="rc r">🚗</span><span class="rc l">🚚</span></div></div>')


def judul(teks):
    st.markdown(f'<div class="sign">{teks}</div>', unsafe_allow_html=True)


@st.cache_resource
def wadah():
    """Satu koneksi ESP32 yang bertahan antar-rerun Streamlit."""
    return {"c": None}


# ---------------------------------------------------------------- adegan
def adegan_html(r):
    """Persimpangan animasi: lampu, antrean mobil, dan pejalan kaki mengikuti data terakhir."""
    na, nb = (min(4, round(r[f"dens_{j}"] / 22)) for j in "ab")
    mobil = ["🚗", "🚙", "🚕", "🚌"]
    ca = "".join(f'<div class="car a{" show" if i < na else ""}" style="--i:{i}"><span>{mobil[i]}</span></div>'
                 for i in range(4))
    cb = "".join(f'<div class="car b{" show" if i < nb else ""}" style="--i:{i}"><span>{mobil[3 - i]}</span></div>'
                 for i in range(4))

    def lampu(j):
        bulat = "".join(f'<i class="{k}{" on" if r[f"{j}_{k}"] else ""}"></i>' for k in "ryg")
        return f'<div class="tl {j}"><b>{j.upper()}</b>{bulat}</div>'

    kelas = "scene"
    kelas += " go-a" if r["a_g"] or r["a_y"] else ""
    kelas += " go-b" if r["b_g"] or r["b_y"] else ""
    kelas += " cross" if r["crossing"] else ""
    menunggu = " show" if (r["occ_a"] or r["occ_b"]) and not r["crossing"] else ""
    walk = "".join(f'<div class="walk" style="left:{x}%;--j:{j}">🚶</div>' for j, x in enumerate((46, 50, 54)))
    deco = ('<div class="deco" style="left:4%;top:14px">🌳</div><div class="deco" style="left:20%;top:12px">🏢</div>'
            '<div class="deco" style="left:78%;top:12px">🏪</div><div class="deco" style="left:92%;top:14px">🌳</div>'
            '<div class="deco" style="left:8%;top:214px">🌳</div><div class="deco" style="left:30%;top:214px">🚏</div>'
            '<div class="deco" style="left:70%;top:214px">🌳</div><div class="deco" style="left:88%;top:214px">🏠</div>')
    return (f'<div class="{kelas}">{deco}<div class="road"></div><div class="zebra"></div>'
            '<div class="stop" style="left:41.5%"></div><div class="stop" style="left:57.5%"></div>'
            f'{lampu("a")}{lampu("b")}{ca}{cb}'
            f'<div class="wait{menunggu}" style="left:47%">🧍</div><div class="wait{menunggu}" style="left:52%">🧍</div>'
            f'{walk}</div>')


def tingkat(d):
    return ("Lancar", "#22c55e") if d < 35 else ("Ramai", "#facc15") if d < 70 else ("Padat", "#ef4444")


def lama_fase(rows):
    """Berapa detik fase terakhir sudah berjalan."""
    r = rows[-1]
    mulai = r["ms"]
    for x in reversed(rows):
        if x["phase"] != r["phase"]:
            break
        mulai = x["ms"]
    return max(r["ms"] - mulai, 0) / 1000


def info_html(r, lama):
    def sisi(j):
        nama, warna = tingkat(r[f"dens_{j}"])
        return (f'<div class="box"><div class="lbl">Jalan {j.upper()}</div><div class="val">{r[f"dens_{j}"]:.0f}%'
                f'<span class="tag" style="background:{warna}">{nama}</span></div>'
                f'<div class="lbl">prediksi {r[f"pred_{j}"]:.0f}%</div></div>')

    warna = FASE_WARNA.get(r["phase"], "#9ca3af")
    target = max(float(r["target_s"]), 0.1)
    persen = min(lama / target, 1) * 100
    tengah = (f'<div class="box mid"><div class="lbl">Fase aktif</div><div class="val">{r["phase"].replace("_", " ")}'
              f' <span style="color:#9ca3af;font-size:1rem">{min(lama, target):.1f} / {target:.1f} dtk</span></div>'
              f'<div class="bar"><div style="width:{persen:.0f}%;background:{warna}"></div></div></div>')
    return f'<div class="info">{sisi("a")}{tengah}{sisi("b")}</div>'


# ---------------------------------------------------------------- grafik
def tema(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,.18)",
                      font=dict(color="#e5e7eb"), legend_title_text="")
    return fig


def tampilkan(rows, key):
    """Semua visualisasi input & output dari daftar sampel."""
    df, r = pd.DataFrame(rows), rows[-1]
    df["waktu"] = pd.to_datetime(df["waktu"], format="ISO8601")

    def grafik(fig, nama):
        tema(fig).update_layout(height=300, margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig, key=f"{key}_{nama}", theme=None)

    # Adegan persimpangan hidup
    judul("🚦 Persimpangan langsung")
    st.markdown(adegan_html(r), unsafe_allow_html=True)
    st.markdown(info_html(r, lama_fase(rows)), unsafe_allow_html=True)

    # Angka utama
    st.write("")
    k = st.columns(4)
    k[0].metric("Jumlah orang", r["cnt_ped_a"] + r["cnt_ped_b"])
    k[1].metric("Jumlah kendaraan", r["cnt_car_a"] + r["cnt_car_b"])
    k[2].metric("Target fase", f'{r["target_s"]} dtk')
    k[3].metric("Penyeberangan", "🚶 Aktif" if r["crossing"] else "Tidak aktif")

    # Durasi lampu + jumlah per jalan
    judul("⏱️ Lampu & lalu lintas")
    a, b = st.columns(2)
    durasi = pd.DataFrame([(f"Jalan {j.upper()}", n, r[f"{f}_{j}_s"]) for j in "ab"
                           for f, n in (("red", "Merah"), ("green", "Hijau"))],
                          columns=["Jalan", "Lampu", "Detik"])
    jumlah = pd.DataFrame([(n, f"Jalan {j.upper()}", r[f"cnt_{s}_{j}"]) for j in "ab"
                           for s, n in (("ped", "Orang"), ("car", "Kendaraan"))],
                          columns=["Jenis", "Jalan", "Jumlah"])
    with a:
        grafik(px.bar(durasi, x="Jalan", y="Detik", color="Lampu", barmode="group", text="Detik",
                      color_discrete_map={"Merah": "#ef4444", "Hijau": "#22c55e"},
                      title="Lama nyala terakhir (0 = belum selesai)"), "durasi")
    with b:
        grafik(px.bar(jumlah, x="Jenis", y="Jumlah", color="Jalan", barmode="group", text="Jumlah",
                      color_discrete_map=WARNA, title="Jumlah per jalan"), "jumlah")

    # Kepadatan: pie fase + gauge + tren
    judul("🚗 Kepadatan")
    a, b, c = st.columns([1.2, 1, 1])
    with a:
        grafik(px.pie(df, names="phase", hole=.55, title="Porsi waktu tiap fase",
                      color="phase", color_discrete_map=FASE_WARNA), "fase")
    for col, j in zip((b, c), "ab"):
        with col:
            grafik(go.Figure(go.Indicator(
                mode="gauge+number", value=r[f"dens_{j}"], number={"suffix": "%"},
                title={"text": f"Kepadatan Jalan {j.upper()}"},
                gauge={"axis": {"range": [0, 100]}, "bar": {"color": WARNA[f"Jalan {j.upper()}"]},
                       "steps": [{"range": [0, 35], "color": "rgba(34,197,94,.25)"},
                                 {"range": [35, 70], "color": "rgba(250,204,21,.25)"},
                                 {"range": [70, 100], "color": "rgba(239,68,68,.30)"}]})), f"g{j}")
    fig = px.line(df, x="waktu", y=["dens_a", "pred_a", "dens_b", "pred_b"], title="Kepadatan dan prediksi (%)",
                  color_discrete_map={"dens_a": WARNA["Jalan A"], "pred_a": WARNA["Jalan A"],
                                      "dens_b": WARNA["Jalan B"], "pred_b": WARNA["Jalan B"]})
    fig.for_each_trace(lambda t: t.update(line_dash="dot") if t.name.startswith("pred") else None)
    grafik(fig, "tren")

    # Histogram jarak 4 sensor HC-SR04
    judul("📡 Sensor jarak")
    for col, (s, nama, batas) in zip(st.columns(2) + st.columns(2), [
            ("car_a", "Sensor kendaraan A", 1.0), ("car_b", "Sensor kendaraan B", 1.0),
            ("ped_a", "Sensor pejalan A", 0.8), ("ped_b", "Sensor pejalan B", 0.8)]):
        with col:
            fig = px.histogram(df, x=f"dist_{s}", nbins=20, title=f"{nama}: {r[f'dist_{s}']} m",
                               color_discrete_sequence=["#facc15"])
            fig.add_vline(x=batas, line_dash="dash", line_color="#ef4444", annotation_text="batas deteksi")
            grafik(fig, s)

    # Input saklar dan kehadiran pejalan kaki
    judul("🔘 Saklar & pejalan kaki")
    cols = st.columns(4)
    for col, (label, kunci) in zip(cols, [("Saklar A", "sw_a"), ("Saklar B", "sw_b"),
                                          ("Pejalan di A", "occ_a"), ("Pejalan di B", "occ_b")]):
        col.metric(label, "🟢 ON" if r[kunci] else "⚫ OFF")
    grafik(px.line(df, x="waktu", y=["sw_a", "occ_a", "sw_b", "occ_b"], line_shape="hv",
                   title="Riwayat saklar dan kehadiran pejalan (1 = aktif)",
                   color_discrete_sequence=["#38bdf8", "#7dd3fc", "#fb923c", "#fdba74"]), "digital")


def riwayat(storage, key):
    """Tabel data tersimpan + unduh CSV."""
    with st.expander(f"📁 Data tersimpan ({storage.nama})"):
        if st.button("Muat data", key=f"{key}_muat"):
            df = storage.load()
            st.dataframe(df)
            st.download_button("Unduh CSV", df.to_csv(index=False), "riwayat.csv", key=f"{key}_unduh")


@st.fragment(run_every=1)
def panel_live():
    """Diperbarui tiap detik tanpa memuat ulang seluruh halaman."""
    c = wadah()["c"]
    if c is None:
        st.markdown('<div class="status bad"><span class="dot"></span>OFFLINE · belum terhubung</div>',
                    unsafe_allow_html=True)
        st.info("Pilih jenis koneksi, isi alamat ESP32, lalu klik Hubungkan.")
        return
    if c.error:
        st.error(f"Gagal membaca atau menyimpan: {c.error}")
    if not c.data:
        st.markdown('<div class="status bad"><span class="dot"></span>MENUNGGU DATA</div>', unsafe_allow_html=True)
        st.warning("Menunggu data. Pastikan firmware sudah diunggah dan alamat benar.")
        return
    jeda = time.time() - c.terakhir
    if jeda > 5:
        st.markdown(f'<div class="status bad"><span class="dot"></span>TERPUTUS · {jeda:.0f} dtk</div>',
                    unsafe_allow_html=True)
        st.warning("Tampilan di bawah adalah data terakhir.")
    else:
        st.markdown('<div class="status ok"><span class="dot"></span>LIVE · data masuk</div>',
                    unsafe_allow_html=True)
    tampilkan(list(c.data), "live")


def run(storage):
    st.set_page_config(page_title="Smart Traffic ESP32", page_icon="🚦", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(BANNER.format(nama=storage.nama), unsafe_allow_html=True)
    live, demo = st.tabs(["🛣️ Real-time", "🎮 Demo"])

    with live:
        w = wadah()
        a, b = st.columns([1, 3])
        mode = a.radio("Koneksi", ["USB Serial", "WiFi"], horizontal=True)
        alamat = b.text_input("Port serial atau IP ESP32",
                              "COM3" if mode == "USB Serial" else "192.168.1.50")
        x, y = st.columns(2)
        if x.button("Hubungkan", type="primary"):
            if w["c"]:
                w["c"].aktif = False
            w["c"] = Collector(mode, alamat.strip(), storage)
        if y.button("Putuskan") and w["c"]:
            w["c"].aktif, w["c"] = False, None
        panel_live()
        riwayat(storage, "live")

    with demo:
        seed = st.number_input("Seed", 0, 999999, 42)
        data = simulate(int(seed))
        posisi = st.slider("Waktu simulasi (sampel ke-, 1 sampel = 0,5 detik)", 2, len(data), 120)
        putar = st.toggle("Putar otomatis")

        @st.fragment(run_every=1 if putar else None)
        def panel_demo():
            if putar:
                st.session_state.pos = (st.session_state.get("pos", posisi) + 2) % len(data)
            else:
                st.session_state.pos = posisi
            tampilkan(data[:max(st.session_state.pos, 2)], "demo")

        panel_demo()
        if st.button("Simpan data demo"):
            try:
                storage.save(data)
                st.success(f"{len(data)} baris disimpan dengan sumber 'demo'.")
            except Exception as e:
                st.error(f"Gagal menyimpan: {e}")
        riwayat(storage, "demo")
