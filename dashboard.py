"""Tampilan dashboard, dipakai bersama oleh app_local.py dan app_mysql.py."""
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sources import Collector, simulate

WARNA = {"Jalan A": "#2563eb", "Jalan B": "#d97706"}


@st.cache_resource
def wadah():
    """Satu koneksi ESP32 yang bertahan antar-rerun Streamlit."""
    return {"c": None}


def lampu_html(r):
    """Gambar lampu lalu lintas kedua jalan."""
    kolom = ""
    for j in "ab":
        bulat = "".join(
            f'<div style="width:34px;height:34px;border-radius:50%;margin:6px;background:{w};'
            f'opacity:{1 if r[f"{j}_{k}"] else .15}"></div>'
            for k, w in (("r", "#ef4444"), ("y", "#facc15"), ("g", "#22c55e")))
        kolom += (f'<div style="text-align:center"><div style="background:#1f2937;border-radius:14px;'
                  f'padding:4px">{bulat}</div>Jalan {j.upper()}</div>')
    return f'<div style="display:flex;gap:24px;justify-content:center">{kolom}</div>'


def tampilkan(rows, key):
    """Semua visualisasi input & output dari daftar sampel."""
    df, r = pd.DataFrame(rows), rows[-1]
    df["waktu"] = pd.to_datetime(df["waktu"], format="ISO8601")

    def grafik(fig, nama):
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig, key=f"{key}_{nama}")

    # Angka utama
    k = st.columns(4)
    k[0].metric("Jumlah orang", r["cnt_ped_a"] + r["cnt_ped_b"])
    k[1].metric("Jumlah kendaraan", r["cnt_car_a"] + r["cnt_car_b"])
    k[2].metric("Fase aktif", r["phase"].replace("_", " "), f'target {r["target_s"]} dtk', delta_color="off")
    k[3].metric("Penyeberangan", "Aktif" if r["crossing"] else "Tidak aktif")

    # Output LED + durasi merah/hijau (bar)
    a, b = st.columns([1, 2])
    a.markdown(lampu_html(r), unsafe_allow_html=True)
    durasi = pd.DataFrame([(f"Jalan {j.upper()}", n, r[f"{f}_{j}_s"]) for j in "ab"
                           for f, n in (("red", "Merah"), ("green", "Hijau"))],
                          columns=["Jalan", "Lampu", "Detik"])
    with b:
        grafik(px.bar(durasi, x="Jalan", y="Detik", color="Lampu", barmode="group", text="Detik",
                      color_discrete_map={"Merah": "#ef4444", "Hijau": "#22c55e"},
                      title="Lama nyala terakhir (0 = belum selesai)"), "durasi")

    # Jumlah per jalan (bar) + porsi waktu fase (pie)
    a, b = st.columns(2)
    jumlah = pd.DataFrame([(n, f"Jalan {j.upper()}", r[f"cnt_{s}_{j}"]) for j in "ab"
                           for s, n in (("ped", "Orang"), ("car", "Kendaraan"))],
                          columns=["Jenis", "Jalan", "Jumlah"])
    with a:
        grafik(px.bar(jumlah, x="Jenis", y="Jumlah", color="Jalan", barmode="group", text="Jumlah",
                      color_discrete_map=WARNA, title="Jumlah per jalan"), "jumlah")
    with b:
        grafik(px.pie(df, names="phase", hole=.5, title="Porsi waktu tiap fase"), "fase")

    # Kepadatan: gauge (kondisi kini) + garis (tren dan prediksi)
    for col, j in zip(st.columns(2), "ab"):
        with col:
            grafik(go.Figure(go.Indicator(
                mode="gauge+number", value=r[f"dens_{j}"], number={"suffix": "%"},
                title={"text": f"Kepadatan Jalan {j.upper()}"},
                gauge={"axis": {"range": [0, 100]}, "bar": {"color": WARNA[f"Jalan {j.upper()}"]}})), f"g{j}")
    grafik(px.line(df, x="waktu", y=["dens_a", "pred_a", "dens_b", "pred_b"],
                   title="Kepadatan dan prediksi (%)"), "tren")

    # Histogram jarak 4 sensor HC-SR04
    for col, (s, judul, batas) in zip(st.columns(2) + st.columns(2), [
            ("car_a", "Sensor kendaraan A", 1.0), ("car_b", "Sensor kendaraan B", 1.0),
            ("ped_a", "Sensor pejalan A", 0.8), ("ped_b", "Sensor pejalan B", 0.8)]):
        with col:
            fig = px.histogram(df, x=f"dist_{s}", nbins=20, title=f"{judul}: {r[f'dist_{s}']} m")
            fig.add_vline(x=batas, line_dash="dash", annotation_text="batas deteksi")
            grafik(fig, s)

    # Input saklar dan kehadiran pejalan kaki (timeline 0/1)
    s = st.columns(4)
    for col, (label, kunci) in zip(s, [("Saklar A", "sw_a"), ("Saklar B", "sw_b"),
                                       ("Pejalan di A", "occ_a"), ("Pejalan di B", "occ_b")]):
        col.metric(label, "ON" if r[kunci] else "OFF")
    grafik(px.line(df, x="waktu", y=["sw_a", "occ_a", "sw_b", "occ_b"], line_shape="hv",
                   title="Riwayat saklar dan kehadiran pejalan (1 = aktif)"), "digital")


def riwayat(storage, key):
    """Tabel data tersimpan + unduh CSV."""
    with st.expander(f"Data tersimpan ({storage.nama})"):
        if st.button("Muat data", key=f"{key}_muat"):
            df = storage.load()
            st.dataframe(df)
            st.download_button("Unduh CSV", df.to_csv(index=False), "riwayat.csv", key=f"{key}_unduh")


@st.fragment(run_every=1)
def panel_live():
    """Diperbarui tiap detik tanpa memuat ulang seluruh halaman."""
    c = wadah()["c"]
    if c is None:
        st.info("Pilih jenis koneksi, isi alamat ESP32, lalu klik Hubungkan.")
        return
    if c.error:
        st.error(f"Gagal membaca atau menyimpan: {c.error}")
    if not c.data:
        st.warning("Menunggu data. Pastikan firmware sudah diunggah dan alamat benar.")
        return
    jeda = time.time() - c.terakhir
    if jeda > 5:
        st.warning(f"Data terputus {jeda:.0f} detik. Tampilan di bawah adalah data terakhir.")
    tampilkan(list(c.data), "live")


def run(storage):
    st.set_page_config(page_title="Smart Traffic ESP32", layout="wide")
    st.title("Smart traffic dan zebra cross")
    st.caption(f"Penyimpanan: {storage.nama}")
    live, demo = st.tabs(["Real-time", "Demo"])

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
