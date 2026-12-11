"""
app.py
Aplikasi Utama GEOLOGIC — Asisten Digital Pemetaan Geologi Lapangan.
Dapat dijalankan di Laptop maupun HP melalui browser menggunakan Streamlit.
"""

# ==============================================================================
# TAHAP 1: IMPORT LIBRARY DAN KONFIGURASI HALAMAN UTAMA
# ==============================================================================
import os
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import folium
from streamlit_folium import st_folium

import database as db
import geology_calc as geo
import image_utils as img_util
from litologi_log import render_litologi_log
from avenza_singkapan import (
    muat_file_peta_ke_session,
    render_foto_langsung_web,
    render_overlay_topografi_avenza,
    render_peta_avenza_dan_plot,
)
# Konfigurasi tampilan responsif agar nyaman di layar Laptop dan HP
st.set_page_config(
    page_title="GEOLOGIC — Pemetaan Geologi Lapangan",
    page_icon="🪨",
    layout="wide",
    initial_sidebar_state="auto",
)

# Tahap 1.1: Styling CSS tambahan (tema geologi modern & kontras tinggi untuk lapangan)
st.markdown(
    """
    <style>
        .geologic-banner {
            background: linear-gradient(135deg, #1e293b 0%, #334155 60%, #78350f 100%);
            padding: 1.1rem 1.4rem;
            border-radius: 12px;
            border-left: 6px solid #f59e0b;
            color: #f8fafc;
            margin-bottom: 1.2rem;
        }
        .geologic-banner h2 {
            margin: 0;
            color: #fbbf24;
            font-size: 1.5rem;
        }
        .geologic-banner p {
            margin: 0.3rem 0 0 0;
            color: #e2e8f0;
            font-size: 0.92rem;
        }
        .result-card {
            background-color: #1e293b;
            color: #f8fafc;
            padding: 1rem 1.2rem;
            border-radius: 10px;
            border-left: 5px solid #10b981;
            margin-top: 0.6rem;
        }
        .result-card h4 {
            margin: 0 0 0.4rem 0;
            color: #34d399;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# TAHAP 2: INISIALISASI DATABASE LOKAL
# ==============================================================================
db.inisialisasi_database()


# ==============================================================================
# TAHAP 3: NAVIGASI SIDEBAR (RESPONSIF LAPTOP & HP)
# ==============================================================================
with st.sidebar:
    st.markdown("## 🪨 GEOLOGIC")
    st.caption("Aplikasi Digital Pemetaan Geologi Lapangan")
    st.divider()

    menu = st.radio(
        "Pilih Modul Lapangan:",
        [
            "🗺️ Peta Singkapan (Map View)",
            "🧭 Kompas & Kalkulator Azimuth",
            "📝 Catat Singkapan & Foto",
            "📐 Catat Struktur Geologi",
            "🔬 Klasifikasi Kekar & Sesar",
            "📊 Litologi Log (Measured Section)",
            "📂 Riwayat Data & Ekspor",
        ],
    )

    st.divider()
    st.info(
        "Tips Lapangan: Di layar HP, ketuk ikon panah di pojok kiri atas "
        "untuk membuka atau menyembunyikan menu ini."
    )

# Header utama halaman
st.markdown(
    """
    <div class="geologic-banner">
        <h2>GEOLOGIC — Field Geology Mapping Companion</h2>
        <p>Pengukuran koordinat, elevasi, kompas/azimuth, pencatatan singkapan, struktur, serta klasifikasi kekar & sesar.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# TAHAP 4: MODUL 1 — PETA SINGKAPAN (MAP VIEW) & RINGKASAN ELEVASI
# ==============================================================================
if menu == "🗺️ Peta Singkapan (Map View)":
    st.subheader("🗺️ Peta Sebaran Stasiun Pengamatan (Map View)")

    df_sta = db.ambil_semua_singkapan()
    df_str = db.ambil_semua_struktur()

    # Tahap 4.1: Tampilkan kartu metrik ringkasan lapangan
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    col_m1.metric("Total Stasiun (STA)", len(df_sta))
    col_m2.metric("Total Data Struktur", len(df_str))
    if not df_sta.empty:
        col_m3.metric("Elevasi Tertinggi", f"{df_sta['elevasi'].max():.1f} mdpl")
        col_m4.metric("Elevasi Terendah", f"{df_sta['elevasi'].min():.1f} mdpl")
    else:
        col_m3.metric("Elevasi Tertinggi", "-")
        col_m4.metric("Elevasi Terendah", "-")

    # Tahap 4.2: Pilihan basemap geologi
    jenis_peta = st.selectbox(
        "Pilih Jenis Peta Dasar (Basemap):",
        ["Topografi (OpenTopoMap)", "Satelit (Esri World Imagery)", "Peta Jalan (OpenStreetMap)"],
    )

    # Tentukan titik tengah peta berdasarkan rata-rata koordinat data
    if not df_sta.empty:
        pusat_lat = float(df_sta["latitude"].mean())
        pusat_lon = float(df_sta["longitude"].mean())
        zoom_awal = 11
    else:
        pusat_lat, pusat_lon, zoom_awal = -6.9175, 107.6191, 10

    # Tahap 4.3: Bangun objek peta Folium
    peta = folium.Map(location=[pusat_lat, pusat_lon], zoom_start=zoom_awal, tiles=None)

    if jenis_peta == "Topografi (OpenTopoMap)":
        folium.TileLayer(
            tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
            attr="Map data: © OpenStreetMap contributors, SRTM | Style: © OpenTopoMap",
            name="OpenTopoMap",
        ).add_to(peta)
    elif jenis_peta == "Satelit (Esri World Imagery)":
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles © Esri",
            name="Esri Satellite",
        ).add_to(peta)
    else:
        folium.TileLayer("OpenStreetMap", name="OpenStreetMap").add_to(peta)

    # Tahap 4.4: Tambahkan marker setiap stasiun pengamatan ke peta
    for _, baris in df_sta.iterrows():
        utm = geo.latlon_ke_utm(baris["latitude"], baris["longitude"])
        popup_html = f"""
        <div style="font-family:sans-serif; width:230px;">
            <h4 style="margin:0 0 4px 0; color:#b45309;">{baris['kode_sta']} — {baris['nama_lokasi']}</h4>
            <b>Litologi:</b> {baris['litologi']}<br/>
            <b>Elevasi:</b> {baris['elevasi']} mdpl<br/>
            <b>Koordinat:</b> {baris['latitude']:.5f}, {baris['longitude']:.5f}<br/>
            <b>UTM ({utm['zona']}):</b> {utm['easting']} E, {utm['northing']} N<br/>
            <b>Catatan:</b> {str(baris['deskripsi'])[:120]}
        </div>
        """
        folium.Marker(
            location=[baris["latitude"], baris["longitude"]],
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{baris['kode_sta']} | {baris['litologi']} ({baris['elevasi']} mdpl)",
            icon=folium.Icon(color="orange", icon="map-marker", prefix="fa"),
        ).add_to(peta)

    # Render peta di Streamlit
    st_folium(peta, use_container_width=True, height=480, returned_objects=[])
    st.divider()
    st.markdown("#### 📄 Overlay Peta PDF / Gambar ke Peta Topografi")

    
    default_lat = pusat_lat
    default_lon = pusat_lon
    delta_lat = 0.025
    delta_lon = 0.025

    col_b1, col_b2, col_b3, col_b4 = st.columns(4)
    with col_b1:
        lat_min_av = st.number_input("Lat Min (Selatan)", value=round(default_lat - delta_lat, 6), format="%.6f", key="av_lat_min")
    with col_b2:
        lat_max_av = st.number_input("Lat Max (Utara)", value=round(default_lat + delta_lat, 6), format="%.6f", key="av_lat_max")
    with col_b3:
        lon_min_av = st.number_input("Lon Min (Barat)", value=round(default_lon - delta_lon, 6), format="%.6f", key="av_lon_min")
    with col_b4:
        lon_max_av = st.number_input("Lon Max (Timur)", value=round(default_lon + delta_lon, 6), format="%.6f", key="av_lon_max")

    cur_lat_av = float(df_sta["latitude"].iloc[-1]) if not df_sta.empty else pusat_lat
    cur_lon_av = float(df_sta["longitude"].iloc[-1]) if not df_sta.empty else pusat_lon

    render_overlay_topografi_avenza(
        lat_min=lat_min_av,
        lat_max=lat_max_av,
        lon_min=lon_min_av,
        lon_max=lon_max_av,
        cur_lat=cur_lat_av,
        cur_lon=cur_lon_av,
    )
    # Tahap 4.5: Tabel ringkas titik koordinat & elevasi di bawah peta
    if not df_sta.empty:
        st.markdown("#### Ringkasan Lokasi & Elevasi Stasiun")
        st.dataframe(
            df_sta[["kode_sta", "nama_lokasi", "litologi", "latitude", "longitude", "elevasi", "tanggal_waktu"]],
            use_container_width=True,
            hide_index=True,
        )


# ==============================================================================
# TAHAP 5: MODUL 2 — KOMPAS DIGITAL, ARAH MATA ANGIN & KALKULATOR AZIMUTH
# ==============================================================================
elif menu == "🧭 Kompas & Kalkulator Azimuth":
    st.subheader("🧭 Penentuan Arah Mata Angin & Perhitungan Azimuth")

    tab_kompas, tab_azimuth = st.tabs(
        ["🎯 Konversi Sudut & Arah Mata Angin", "📏 Kalkulator Azimuth & Jarak (2 Titik)"]
    )

    # Tahap 5.1: Tab konversi sudut ke arah mata angin & visualisasi kompas
    with tab_kompas:
        st.session_state.setdefault("kompas_hp_sudut", 45.0)
        if "kompas_hp_deg" in st.query_params:
            try:
                deg_hp = float(st.query_params["kompas_hp_deg"])
                if 0.0 <= deg_hp <= 360.0:
                    st.session_state["kompas_hp_sudut"] = round(deg_hp, 1)
            except (ValueError, TypeError):
                pass

        components.html(
            """
            <div style="font-family:sans-serif; display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
              <button onclick="bacaKompasHP()" style="background:#0f766e; color:#fff; border:none; padding:7px 13px; border-radius:6px; font-weight:600; cursor:pointer;">
                🧭 Baca Kompas HP
              </button>
              <span id="status-kompas-hp" style="font-size:12px; color:#334155;"></span>
            </div>
            <script>
            function bacaKompasHP() {
              const stEl = document.getElementById("status-kompas-hp");
              function kirimSudut(deg) {
                if (typeof deg !== "number" || Number.isNaN(deg)) return;
                const norm = Number((((deg % 360) + 360) % 360).toFixed(1));
                stEl.innerText = "Terbaca: " + norm + "°";
                const u = new URL(window.parent.location.href);
                u.searchParams.set("kompas_hp_deg", String(norm));
                window.parent.location.href = u.toString();
              }
              function tanganiOrientasi(e) {
                let heading = null;
                if (typeof e.webkitCompassHeading === "number" && !Number.isNaN(e.webkitCompassHeading)) {
                  heading = e.webkitCompassHeading;
                } else if (typeof e.alpha === "number") {
                  heading = (360 - e.alpha) % 360;
                }
                if (heading !== null) {
                  window.removeEventListener("deviceorientationabsolute", tanganiOrientasi);
                  window.removeEventListener("deviceorientation", tanganiOrientasi);
                  kirimSudut(heading);
                }
              }
              if (typeof DeviceOrientationEvent !== "undefined" && typeof DeviceOrientationEvent.requestPermission === "function") {
                DeviceOrientationEvent.requestPermission().then((res) => {
                  if (res === "granted") {
                    window.addEventListener("deviceorientation", tanganiOrientasi, true);
                  } else {
                    stEl.innerText = "Izin sensor kompas ditolak.";
                  }
                }).catch(() => {
                  stEl.innerText = "Gagal meminta izin sensor.";
                });
              } else if ("ondeviceorientationabsolute" in window) {
                window.addEventListener("deviceorientationabsolute", tanganiOrientasi, true);
              } else if ("ondeviceorientation" in window) {
                window.addEventListener("deviceorientation", tanganiOrientasi, true);
              } else {
                stEl.innerText = "Sensor kompas tidak didukung di perangkat ini.";
              }
            }
            </script>
            """,
            height=46,
        )
        col_kiri, col_kanan = st.columns([1.2, 1])
        with col_kiri:
            sudut_input = st.slider(
                "Geser atau masukkan sudut Azimuth (0° - 360°):",
                min_value=0.0,
                max_value=360.0,
                value=float(st.session_state["kompas_hp_sudut"]),
                step=0.5,
            )
            sudut_presisi = st.number_input(
                "Input Sudut Presisi (°):",
                min_value=0.0,
                max_value=360.0,
                value=float(sudut_input),
                step=0.1,
            )
            kode_arah, nama_arah = geo.sudut_ke_arah_mata_angin(sudut_presisi)
            kuadran = geo.azimuth_ke_kuadran(sudut_presisi)
            back_az = geo.hitung_back_azimuth(sudut_presisi)

            st.markdown(
                f"""
                <div class="result-card">
                    <h4>Hasil Pembacaan Arah</h4>
                    <b>Azimuth:</b> {sudut_presisi:.1f}°<br/>
                    <b>Arah Mata Angin:</b> {kode_arah} ({nama_arah})<br/>
                    <b>Format Kuadran (Bearing):</b> {kuadran}<br/>
                    <b>Back Azimuth (Arah Balik):</b> {back_az:.1f}°
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_kanan:
            st.markdown(geo.buat_svg_kompas(sudut_presisi), unsafe_allow_html=True)

    # Tahap 5.2: Tab kalkulator Azimuth & Jarak antar dua koordinat lapangan
    with tab_azimuth:
        st.caption("Hitung arah tembak (Forward Azimuth), Back Azimuth, dan jarak mendatar dari Titik A ke Titik B.")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Titik Awal (A / Stasiun Berdiri)**")
            lat_a = st.number_input("Latitude A", value=-6.834100, format="%.6f")
            lon_a = st.number_input("Longitude A", value=107.663600, format="%.6f")
        with c2:
            st.markdown("**Titik Target (B / Singkapan Tujuan)**")
            lat_b = st.number_input("Latitude B", value=-6.859200, format="%.6f")
            lon_b = st.number_input("Longitude B", value=107.628500, format="%.6f")

        hasil_az = geo.hitung_azimuth_dan_jarak(lat_a, lon_a, lat_b, lon_b)

        col_res1, col_res2 = st.columns([1.3, 1])
        with col_res1:
            st.markdown(
                f"""
                <div class="result-card">
                    <h4>Hasil Perhitungan Azimuth & Jarak</h4>
                    <b>Forward Azimuth (A → B):</b> {hasil_az['forward_azimuth']}° ({hasil_az['kuadran']})<br/>
                    <b>Arah Mata Angin:</b> {hasil_az['kode_arah']} ({hasil_az['nama_arah']})<br/>
                    <b>Back Azimuth (B → A):</b> {hasil_az['back_azimuth']}°<br/>
                    <b>Jarak Horizontal:</b> {hasil_az['jarak_meter']:,.2f} meter ({hasil_az['jarak_km']} km)
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_res2:
            st.markdown(geo.buat_svg_kompas(hasil_az["forward_azimuth"], ukuran=210), unsafe_allow_html=True)


# ==============================================================================
# TAHAP 6: MODUL 3 — PENCATATAN SINGKAPAN & DOKUMENTASI FOTO + TIMESTAMP
# ==============================================================================
elif menu == "📝 Catat Singkapan & Foto":
    st.subheader("📝 Pencatatan Deskripsi Singkapan & Dokumentasi Lapangan")

    # Tahap 6.1: Widget bantuan GPS perangkat (HP / Laptop) untuk membaca koordinat & elevasi
    with st.expander("📡 Ambil Koordinat & Elevasi GPS Otomatis dari Perangkat (Opsional)"):
        st.caption(
            "Klik tombol di bawah untuk membaca GPS dari HP/Laptop (izin lokasi browser diperlukan). "
            "Salin angka yang muncul ke kotak input koordinat di bawah."
        )
        components.html(
            """
            <div style="font-family:sans-serif; padding:6px;">
              <button onclick="ambilGPS()" style="background:#f59e0b; color:#0f172a; border:none; padding:8px 14px; border-radius:6px; font-weight:bold; cursor:pointer;">
                📍 Deteksi Lokasi GPS Sekarang
              </button>
              <div id="hasil-gps" style="margin-top:8px; color:#334155; font-size:13px;"></div>
            </div>
            <script>
              function ambilGPS() {
                const out = document.getElementById("hasil-gps");
                if (!navigator.geolocation) {
                  out.innerHTML = "Browser tidak mendukung GPS.";
                  return;
                }
                out.innerHTML = "Mencari sinyal GPS...";
                navigator.geolocation.getCurrentPosition(
                  (pos) => {
                    const lat = pos.coords.latitude.toFixed(6);
                    const lon = pos.coords.longitude.toFixed(6);
                    const alt = pos.coords.altitude !== null ? pos.coords.altitude.toFixed(1) + " mdpl" : "Tidak tersedia di sensor";
                    const acc = pos.coords.accuracy.toFixed(1);
                    out.innerHTML = `<b>Latitude:</b> ${lat} | <b>Longitude:</b> ${lon} | <b>Elevasi:</b> ${alt} (Akurasi ±${acc} m)`;
                  },
                  (err) => {
                    out.innerHTML = "Gagal mengambil GPS (" + err.message + "). Silakan input manual.";
                  },
                  { enableHighAccuracy: true, timeout: 10000 }
                );
              }
            </script>
            """,
            height=95,
        )

    # Tahap 6.2: Pilih metode dokumentasi foto singkapan (Kamera HP atau Upload Laptop)
    st.markdown("#### 📷 Dokumentasi Foto Singkapan")
    metode_foto = st.radio(
        "Sumber Foto Singkapan:",
        ["Upload Foto dari Galeri / Laptop", "Ambil Foto Langsung (Kamera HP/Webcam)", "Tanpa Foto Dulu"],
        horizontal=True,
    )

    foto_terpilih = None
    waktu_ambil_foto = ""
    if metode_foto == "Ambil Foto Langsung (Kamera HP/Webcam)":
        foto_terpilih = st.camera_input("Arahkan kamera ke singkapan lalu tekan tombol jepret")
        if foto_terpilih:
            waktu_ambil_foto = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")
            st.success(f"Foto terekam pada: {waktu_ambil_foto}")
    elif metode_foto == "Upload Foto dari Galeri / Laptop":
        foto_terpilih = st.file_uploader("Pilih file gambar singkapan (JPG/PNG)", type=["jpg", "jpeg", "png"])
        if foto_terpilih:
            waktu_ambil_foto = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")
            st.image(foto_terpilih, caption=f"Pratinjau foto (akan diberi watermark: {waktu_ambil_foto})", width=360)
    lat_singkapan, lon_singkapan, alt_singkapan = render_peta_avenza_dan_plot()
    daftar_foto_singkapan = render_foto_langsung_web(waktu_ambil_foto)

    # Tahap 6.3: Form pencatatan data singkapan geologi
    with st.form("form_singkapan", clear_on_submit=True):
        st.markdown("#### 📋 Formulir Data Stasiun & Deskripsi Singkapan")
        c1, c2 = st.columns(2)
        with c1:
            kode_sta = st.text_input("Kode Stasiun (STA)*", placeholder="Contoh: STA-04")
            nama_lokasi = st.text_input("Nama Lokasi / Lintasan*", placeholder="Contoh: Sungai Citarum Purba")
            litologi = st.text_input("Jenis Batuan / Litologi*", placeholder="Contoh: Batupasir Kuarsa / Andesit")
            warna_segar = st.text_input("Warna Segar", placeholder="Contoh: Abu-abu cerah")
            warna_lapuk = st.text_input("Warna Lapuk", placeholder="Contoh: Cokelat kekuningan")
        with c2:
            latitude = st.number_input("Latitude (Decimal Degrees)*", value=float(lat_singkapan), format="%.6f")
            longitude = st.number_input("Longitude (Decimal Degrees)*", value=float(lon_singkapan), format="%.6f")
            elevasi = st.number_input("Elevasi / Ketinggian (mdpl)*", value=float(alt_singkapan), step=1.0)
            tekstur = st.text_input("Tekstur / Struktur Batuan", placeholder="Contoh: Sedang, membundar tanggung, laminasi")
            dimensi = st.text_input("Dimensi Singkapan", placeholder="Contoh: Tinggi 4 m x Lebar 10 m")

        deskripsi = st.text_area(
            "Deskripsi & Catatan Lapangan Singkapan",
            placeholder="Catat kondisi pelapukan, kontak batuan, fosil, mineral penyusun, atau indikasi struktur...",
            height=110,
        )

        # Tampilkan konversi UTM secara otomatis
        utm_info = geo.latlon_ke_utm(latitude, longitude)
        st.caption(f"Konversi UTM Otomatis: Zona {utm_info['zona']} | Easting {utm_info['easting']} mE | Northing {utm_info['northing']} mN")

        tombol_simpan = st.form_submit_button("💾 Simpan Data Singkapan", type="primary", use_container_width=True)

        # Tahap 6.4: Proses penyimpanan foto ber-watermark dan simpan ke database
        if tombol_simpan:
            if not kode_sta.strip() or not nama_lokasi.strip() or not litologi.strip():
                st.error("Mohon lengkapi field wajib bertanda bintang (*): Kode STA, Nama Lokasi, dan Litologi.")
            else:
                path_foto_tersimpan = ""
                if foto_terpilih is not None:
                    path_foto_tersimpan = img_util.simpan_foto_dengan_watermark(
                        file_bytes=foto_terpilih.getvalue(),
                        kode_sta=kode_sta.strip().upper(),
                        latitude=latitude,
                        longitude=longitude,
                        elevasi=elevasi,
                        waktu_ambil=waktu_ambil_foto,
                    )

                sukses, pesan = db.tambah_singkapan(
                    kode_sta=kode_sta,
                    nama_lokasi=nama_lokasi,
                    latitude=latitude,
                    longitude=longitude,
                    elevasi=elevasi,
                    litologi=litologi,
                    warna_segar=warna_segar,
                    warna_lapuk=warna_lapuk,
                    tekstur=tekstur,
                    dimensi=dimensi,
                    deskripsi=deskripsi,
                    foto_path=path_foto_tersimpan,
                    waktu_foto=waktu_ambil_foto,
                )
                if sukses:
                    st.success(pesan)
                    if path_foto_tersimpan:
                        st.image(path_foto_tersimpan, caption="Foto berhasil disimpan dengan watermark timestamp & koordinat", width=400)
                else:
                    st.error(pesan)


# ==============================================================================
# TAHAP 7: MODUL 4 — KOLOM PENCATATAN STRUKTUR GEOLOGI LAPANGAN
# ==============================================================================
elif menu == "📐 Catat Struktur Geologi":
    st.subheader("📐 Pencatatan Data Struktur Geologi Lapangan")

    df_sta = db.ambil_semua_singkapan()
    daftar_sta = df_sta["kode_sta"].tolist() if not df_sta.empty else []

    if not daftar_sta:
        st.warning("Belum ada stasiun singkapan. Silakan tambahkan minimal satu STA di menu 'Catat Singkapan & Foto'.")
    else:
        # Tahap 7.1: Form input pengukuran struktur per stasiun
        with st.form("form_struktur", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                sta_pilih = st.selectbox("Pilih Stasiun (STA):", daftar_sta)
                jenis_str = st.selectbox(
                    "Jenis Struktur Geologi:",
                    [
                        "Kekar (Joint)",
                        "Sesar (Fault)",
                        "Perlapisan (Bedding)",
                        "Lipatan (Fold)",
                        "Urat (Vein)",
                        "Foliasi (Foliation)",
                    ],
                )
            with c2:
                strike = st.number_input("Strike (0° - 360°, Right-Hand Rule)", min_value=0.0, max_value=360.0, value=90.0, step=1.0)
                dip = st.number_input("Dip (0° - 90°)", min_value=0.0, max_value=90.0, value=45.0, step=1.0)
            with c3:
                trend = st.number_input("Trend (Opsional, 0° - 360°)", min_value=0.0, max_value=360.0, value=0.0, step=1.0)
                plunge = st.number_input("Plunge (Opsional, 0° - 90°)", min_value=0.0, max_value=90.0, value=0.0, step=1.0)
                pitch = st.number_input("Pitch / Rake Gores-Garis (0° - 90°)", min_value=0.0, max_value=90.0, value=0.0, step=1.0)

            catatan_str = st.text_input(
                "Catatan Kenampakan Struktur Lapangan:",
                placeholder="Contoh: Gores-garis jelas, breksiasi, drag fold, terisi urat kalsit...",
            )

            if st.form_submit_button("➕ Tambahkan Data Struktur", type="primary", use_container_width=True):
                db.tambah_struktur(
                    kode_sta=sta_pilih,
                    jenis_struktur=jenis_str,
                    strike=strike,
                    dip=dip,
                    trend=trend,
                    plunge=plunge,
                    pitch=pitch,
                    catatan=catatan_str,
                )
                st.success(f"Data {jenis_str} (N {strike:.0f}° E / {dip:.0f}°) berhasil ditambahkan pada {sta_pilih}.")

        # Tahap 7.2: Tabel daftar struktur geologi yang sudah tercatat
        st.divider()
        filter_sta = st.selectbox("Filter Tampilan Berdasarkan Stasiun:", ["Semua Stasiun"] + daftar_sta)
        df_str = db.ambil_semua_struktur(filter_sta)

        if df_str.empty:
            st.info("Belum ada data struktur untuk filter yang dipilih.")
        else:
            st.dataframe(df_str, use_container_width=True, hide_index=True)

            # Fitur hapus baris struktur jika terjadi salah input
            with st.expander("🗑️ Hapus Salah Satu Baris Struktur"):
                id_hapus = st.selectbox("Pilih ID Struktur yang ingin dihapus:", df_str["id"].tolist())
                if st.button("Hapus Data Struktur Terpilih"):
                    db.hapus_struktur(id_hapus)
                    st.success(f"Data struktur ID #{id_hapus} telah dihapus.")
                    st.rerun()


# ==============================================================================
# TAHAP 8: MODUL 5 — ANALISIS & KLASIFIKASI KEKAR DAN SESAR
# ==============================================================================
elif menu == "🔬 Klasifikasi Kekar & Sesar":
    st.subheader("🔬 Analisis & Penentuan Jenis Sesar serta Kekar")

    df_str_all = db.ambil_semua_struktur()
    tab_sesar, tab_kekar_sudut, tab_kekar_ciri = st.tabs(
        [
            "⚡ Klasifikasi Sesar (Rickard, 1972)",
            "✂️ Analisis Pasangan Kekar (Strike/Dip)",
            "🔍 Klasifikasi Kekar (Ciri Lapangan)",
        ]
    )

    # Tahap 8.1: Tab Klasifikasi Sesar Rickard (1972)
    with tab_sesar:
        st.markdown("Tentukan jenis sesar secara presisi menggunakan **Klasifikasi Rickard (1972)**.")

        # Opsi ambil data langsung dari catatan struktur bertipe Sesar
        df_sesar_db = df_str_all[df_str_all["jenis_struktur"].str.contains("Sesar", case=False, na=False)] if not df_str_all.empty else df_str_all
        dip_default, pitch_default = 70.0, 20.0

        if not df_sesar_db.empty:
            opsi_db = ["Input Manual"] + [
                f"ID #{r['id']} | {r['kode_sta']} (Dip {r['dip']}°, Pitch {r['pitch']}°)"
                for _, r in df_sesar_db.iterrows()
            ]
            pilihan_db = st.selectbox("Ambil Data dari Catatan Struktur Lapangan (Opsional):", opsi_db)
            if pilihan_db != "Input Manual":
                id_pilih = int(pilihan_db.split("|")[0].replace("ID #", "").strip())
                baris_pilih = df_sesar_db[df_sesar_db["id"] == id_pilih].iloc[0]
                dip_default = float(baris_pilih["dip"])
                pitch_default = float(baris_pilih["pitch"])

        cs1, cs2 = st.columns(2)
        with cs1:
            dip_sesar = st.slider("Sudut Dip Bidang Sesar (0° - 90°):", 0.0, 90.0, dip_default, 1.0)
            pitch_sesar = st.slider("Sudut Pitch / Rake Gores-Garis (0° - 90°):", 0.0, 90.0, pitch_default, 1.0)
        with cs2:
            gerak_v = st.radio("Arah Gerak Vertikal (Hanging Wall):", ["Normal (Turun)", "Reverse (Naik)"])
            gerak_h = st.radio("Arah Gerak Mendatar (Lateral):", ["Sinistral (Mengiri / Left)", "Dextral (Menganan / Right)"])

        hasil_sesar = geo.klasifikasi_sesar_rickard(
            dip=dip_sesar,
            pitch=pitch_sesar,
            gerak_vertikal="Normal" if gerak_v.startswith("Normal") else "Reverse",
            gerak_lateral="Sinistral" if gerak_h.startswith("Sinistral") else "Dextral",
        )

        st.markdown(
            f"""
            <div class="result-card">
                <h4>Hasil Klasifikasi: {hasil_sesar['nama_sesar']}</h4>
                <b>Istilah Indonesia:</b> {hasil_sesar['nama_indonesia']}<br/>
                <b>Kategori Kemiringan Bidang (Dip):</b> {hasil_sesar['kategori_dip']}<br/>
                <b>Mekanisme:</b> {hasil_sesar['mekanisme']}<br/>
                <small style="color:#94a3b8;">Acuan: {hasil_sesar['referensi']}</small>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Tahap 8.2: Tab Analisis Pasangan Kekar (Conjugate Joints 3D)
    with tab_kekar_sudut:
        st.markdown("Masukkan data pasangan **Strike / Dip** dua set kekar lapangan untuk menentukan sudut perpotongan (2θ), jenis kekar, dan estimasi arah tegasan utama (σ₁).")

        ck1, ck2 = st.columns(2)
        with ck1:
            st.markdown("**Set Kekar 1**")
            strike_1 = st.number_input("Strike Set 1 (0° - 360°)", 0.0, 360.0, 35.0, 1.0)
            dip_1 = st.number_input("Dip Set 1 (0° - 90°)", 0.0, 90.0, 78.0, 1.0)
        with ck2:
            st.markdown("**Set Kekar 2**")
            strike_2 = st.number_input("Strike Set 2 (0° - 360°)", 0.0, 360.0, 95.0, 1.0)
            dip_2 = st.number_input("Dip Set 2 (0° - 90°)", 0.0, 90.0, 82.0, 1.0)

        hasil_kekar = geo.analisis_pasangan_kekar(strike_1, dip_1, strike_2, dip_2)

        st.markdown(
            f"""
            <div class="result-card">
                <h4>Hasil Analisis: {hasil_kekar['jenis_kekar']}</h4>
                <b>Sudut Lancip Perpotongan 3D (2θ):</b> {hasil_kekar['sudut_lancip']}°<br/>
                <b>Estimasi Arah Tegasan Utama (σ₁):</b> {hasil_kekar['sigma1_arah']}<br/>
                <b>Interpretasi:</b> {hasil_kekar['penjelasan']}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Tahap 8.3: Tab Klasifikasi Kekar Berdasarkan Ciri Lapangan
    with tab_kekar_ciri:
        st.markdown("Identifikasi jenis kekar berdasarkan kenampakan morfologi & geometri di singkapan.")
        pola_k = st.selectbox(
            "Pola Geometri Kekar:",
            [
                "Berpotongan Membentuk Sudut Lancip (Pola X)",
                "Tegak Lurus Sumbu Lipatan / Sejajar Tegasan Utama",
                "Sejajar Sumbu Lipatan / Tegak Lurus Kompresi",
                "Poligonal / Tiang (Kolom)",
                "Melengkung Mengikuti Topografi / Lembaran",
            ],
        )
        permukaan_k = st.selectbox(
            "Kenampakan Bidang Permukaan Kekar:",
            ["Rata, Licin, dan Tertutup Rapat", "Kasar, Tidak Rata, atau Bergelombang"],
        )
        isian_k = st.selectbox(
            "Kondisi Bukaan / Isian Mineral:",
            ["Tertutup Rapat / Tanpa Isian", "Terbuka / Terisi Urat Mineral (Kalsit/Kuarsa)"],
        )
        batuan_k = st.selectbox(
            "Kelompok Batuan Induk:",
            ["Batuan Sedimen / Metamorf", "Batuan Beku (Vulkanik/Intrusi)"],
        )

        hasil_ciri = geo.klasifikasi_kekar_ciri_lapangan(pola_k, permukaan_k, isian_k, batuan_k)
        st.markdown(
            f"""
            <div class="result-card">
                <h4>Jenis Kekar: {hasil_ciri['jenis_kekar']}</h4>
                <b>Klasifikasi Genetik:</b> {hasil_ciri['genesis']}<br/>
                <b>Penjelasan:</b> {hasil_ciri['penjelasan']}
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# TAHAP 9: MODUL 6 — RIWAYAT DATA, GALERI FOTO & EKSPOR CSV
# ==============================================================================
elif menu == "📊 Litologi Log (Measured Section)":
    render_litologi_log()
    
elif menu == "📂 Riwayat Data & Ekspor":
    st.subheader("📂 Riwayat Data Lapangan & Ekspor CSV")

    df_sta = db.ambil_semua_singkapan()
    df_str = db.ambil_semua_struktur()

    # Tahap 9.1: Tombol ekspor CSV (siap dibuka di Excel / QGIS / Dips)
    ce1, ce2 = st.columns(2)
    with ce1:
        st.download_button(
            label="⬇️ Download Data Singkapan (.CSV)",
            data=df_sta.to_csv(index=False).encode("utf-8"),
            file_name=f"GEOLOGIC_Singkapan_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with ce2:
        st.download_button(
            label="⬇️ Download Data Struktur (.CSV)",
            data=df_str.to_csv(index=False).encode("utf-8"),
            file_name=f"GEOLOGIC_Struktur_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()

    # Tahap 9.2: Pencarian & detail kartu tiap singkapan beserta fotonya
    kata_kunci = st.text_input("🔎 Cari berdasarkan Kode STA, Lokasi, atau Litologi:", placeholder="Ketik kata kunci...")
    if not df_sta.empty and kata_kunci.strip():
        mask = (
            df_sta["kode_sta"].str.contains(kata_kunci, case=False, na=False)
            | df_sta["nama_lokasi"].str.contains(kata_kunci, case=False, na=False)
            | df_sta["litologi"].str.contains(kata_kunci, case=False, na=False)
        )
        df_tampil = df_sta[mask]
    else:
        df_tampil = df_sta

    if df_tampil.empty:
        st.info("Tidak ada data singkapan yang cocok.")
    else:
        for _, row in df_tampil.iterrows():
            with st.expander(f"📍 {row['kode_sta']} — {row['nama_lokasi']} ({row['litologi']} | {row['elevasi']} mdpl)"):
                c_det, c_img = st.columns([1.5, 1])
                with c_det:
                    st.write(f"**Waktu Pencatatan:** {row['tanggal_waktu']}")
                    st.write(f"**Koordinat:** `{row['latitude']:.6f}, {row['longitude']:.6f}` | **Elevasi:** `{row['elevasi']} mdpl`")
                    st.write(f"**Warna Segar / Lapuk:** {row['warna_segar']} / {row['warna_lapuk']}")
                    st.write(f"**Tekstur:** {row['tekstur']} | **Dimensi:** {row['dimensi']}")
                    st.write(f"**Deskripsi:** {row['deskripsi']}")

                    # Tampilkan struktur yang terkait dengan stasiun ini
                    str_sta = df_str[df_str["kode_sta"] == row["kode_sta"]] if not df_str.empty else df_str
                    if not str_sta.empty:
                        st.markdown("**Data Struktur di Stasiun Ini:**")
                        st.dataframe(
                            str_sta[["jenis_struktur", "strike", "dip", "trend", "plunge", "pitch", "catatan"]],
                            use_container_width=True,
                            hide_index=True,
                        )

                    if st.button(f"🗑️ Hapus {row['kode_sta']}", key=f"del_{row['kode_sta']}"):
                        db.hapus_singkapan(row["kode_sta"])
                        st.warning(f"Stasiun {row['kode_sta']} berhasil dihapus.")
                        st.rerun()

                with c_img:
                    if row["foto_path"] and os.path.exists(row["foto_path"]):
                        st.image(
                            row["foto_path"],
                            caption=f"Foto {row['kode_sta']} ({row['waktu_foto']})",
                            use_container_width=True,
                        )
                    else:
                        st.caption("Belum ada foto dokumentasi untuk stasiun ini.")
