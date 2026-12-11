import base64
import io
import json
import math
import folium
from folium import plugins
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium
from PIL import Image


def dms_to_dd(deg: float, minutes: float, seconds: float, hemi: str) -> float:
    sign = -1.0 if hemi.upper() in ("S", "W") else 1.0
    val = abs(deg) + (abs(minutes) / 60.0) + (abs(seconds) / 3600.0)
    return round(sign * val, 6)


def utm_to_dd(easting: float, northing: float, zone: int, northern: bool = True) -> tuple[float, float]:
    """Konversi UTM (WGS84) ke Latitude, Longitude (Decimal Degrees) tanpa library tambahan."""
    a = 6378137.0
    f = 1 / 298.257223563
    k0 = 0.9996
    e = math.sqrt(f * (2 - f))
    e_sq = e * e
    e_prime_sq = e_sq / (1 - e_sq)

    x = easting - 500000.0
    y = northing if northern else (northing - 10000000.0)

    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)
    m = y / k0
    mu = m / (a * (1 - e_sq / 4 - 3 * (e_sq**2) / 64 - 5 * (e_sq**3) / 256))

    e1 = (1 - math.sqrt(1 - e_sq)) / (1 + math.sqrt(1 - e_sq))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * (e1**3) / 32) * math.sin(2 * mu)
        + (21 * (e1**2) / 16 - 55 * (e1**4) / 32) * math.sin(4 * mu)
        + (151 * (e1**3) / 96) * math.sin(6 * mu)
        + (1097 * (e1**4) / 512) * math.sin(8 * mu)
    )

    sin1 = math.sin(phi1)
    cos1 = math.cos(phi1)
    tan1 = math.tan(phi1)
    n1 = a / math.sqrt(1 - e_sq * sin1 * sin1)
    t1 = tan1 * tan1
    c1 = e_prime_sq * cos1 * cos1
    r1 = a * (1 - e_sq) / ((1 - e_sq * sin1 * sin1) ** 1.5)
    d = x / (n1 * k0)

    lat_rad = phi1 - (n1 * tan1 / r1) * (
        (d**2) / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * (c1**2) - 9 * e_prime_sq) * (d**4) / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * (t1**2) - 252 * e_prime_sq - 3 * (c1**2)) * (d**6) / 720
    )
    lon_rad = lon0_rad + (
        d
        - (1 + 2 * t1 + c1) * (d**3) / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * (c1**2) + 8 * e_prime_sq + 24 * (t1**2)) * (d**5) / 120
    ) / cos1

    return round(math.degrees(lat_rad), 6), round(math.degrees(lon_rad), 6)


def init_singkapan_state():
    st.session_state.setdefault("singkapan_lat", -6.917500)
    st.session_state.setdefault("singkapan_lon", 107.619100)
    st.session_state.setdefault("singkapan_alt", 0.0)
    st.session_state.setdefault("foto_singkapan_list", [])
    st.session_state.setdefault("peta_custom_b64", None)
    st.session_state.setdefault("peta_custom_mime", "image/png")
    st.session_state.setdefault("peta_custom_nama", "")
    st.session_state.setdefault("titik_plot_avenza", [])


def render_peta_avenza_dan_plot():
    """Panel upload peta sendiri (Avenza-style), posisi marker, dan tombol Plot ke Lat/Lon."""
    init_singkapan_state()

    with st.expander("📐 Input Kotak Koordinat Manual", expanded=True):
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            lon_min = st.number_input("Batas Barat (Lon Min)", value=107.550000, format="%.6f", key="manual_lon_min_av")
            lat_min = st.number_input("Batas Selatan (Lat Min)", value=-6.970000, format="%.6f", key="manual_lat_min_av")
        with col_b2:
            lon_max = st.number_input("Batas Timur (Lon Max)", value=107.680000, format="%.6f", key="manual_lon_max_av")
            lat_max = st.number_input("Batas Utara (Lat Max)", value=-6.860000, format="%.6f", key="manual_lat_max_av")


        cur_lat = float(st.session_state.singkapan_lat)
        cur_lon = float(st.session_state.singkapan_lon)
        span_lon = lon_max - lon_min if lon_max != lon_min else 1e-6
        span_lat = lat_max - lat_min if lat_max != lat_min else 1e-6
        pct_x = max(0.0, min(100.0, ((cur_lon - lon_min) / span_lon) * 100.0))
        pct_y = max(0.0, min(100.0, ((lat_max - cur_lat) / span_lat) * 100.0))

        label_titik = st.text_input(
            "Label / Kode Titik di Peta",
            value=f"STA-{len(st.session_state.titik_plot_avenza) + 1}",
            key="label_titik_av",
        )
        t_col1, t_col2 = st.columns(2)
        with t_col1:
            if st.button("➕ Tambah Titik ke Peta", key="btn_tambah_titik_av", use_container_width=True):
                st.session_state.titik_plot_avenza.append(
                    {
                        "label": label_titik.strip() or f"Titik {len(st.session_state.titik_plot_avenza) + 1}",
                        "lat": cur_lat,
                        "lon": cur_lon,
                    }
                )
                st.rerun()
        with t_col2:
            if st.button("🧹 Hapus Semua Titik", key="btn_hapus_titik_av", use_container_width=True):
                st.session_state.titik_plot_avenza = []
                st.rerun()
                
        markers_html = ""
        for idx, t in enumerate(st.session_state.titik_plot_avenza, start=1):
            tx = max(0.0, min(100.0, ((float(t["lon"]) - lon_min) / span_lon) * 100.0))
            ty = max(0.0, min(100.0, ((lat_max - float(t["lat"])) / span_lat) * 100.0))
            lbl = str(t.get("label") or f"STA-{idx}")
            markers_html += (
                f'<div style="position:absolute;left:{tx:.2f}%;top:{ty:.2f}%;'
                f'transform:translate(-50%,-100%);text-align:center;pointer-events:none;">'
                f'<span style="background:#111827;color:#fff;font-size:11px;font-weight:700;'
                f'padding:2px 6px;border-radius:6px;white-space:nowrap;">{lbl}</span><br>'
                f'<span style="font-size:20px;line-height:1;">📍</span></div>'
            )

        if st.session_state.peta_custom_b64:
            img_src = f"data:{st.session_state.peta_custom_mime};base64,{st.session_state.peta_custom_b64}"
            peta_html = f"""
            <div style="position:relative; width:100%; max-height:380px; overflow:hidden; border-radius:8px; border:1px solid #cbd5e1; background:#0f172a;">
              <img src="{img_src}" style="width:100%; max-height:380px; object-fit:contain; display:block; margin:auto;" />
              <div title="Posisi aktif: {cur_lat:.6f}, {cur_lon:.6f}" style="
                position:absolute; left:{pct_x:.2f}%; top:{pct_y:.2f}%;
                transform:translate(-50%, -100%); font-size:26px; filter:drop-shadow(0 2px 3px rgba(0,0,0,0.7));
              ">📍</div>
              <div style="position:relative; width:100%; max-height:380px; overflow:hidden; border-radius:8px; border:1px solid #cbd5e1; background:#0f172a;">
              <img src="{img_src}" style="width:100%; max-height:380px; object-fit:contain; display:block; margin:auto;" />
              <div title="Posisi aktif: {cur_lat:.6f}, {cur_lon:.6f}" style="
                position:absolute; left:{pct_x:.2f}%; top:{pct_y:.2f}%;
                transform:translate(-50%, -100%); font-size:26px; filter:drop-shadow(0 2px 3px rgba(0,0,0,0.7));
              ">📍</div>
              {markers_html}
            </div>
            </div>
            <div style="font-size:12px; color:#475569; margin-top:4px;">
              Peta aktif: <b>{st.session_state.peta_custom_nama}</b> | Marker posisi: <b>{cur_lat:.6f}, {cur_lon:.6f}</b>
            </div>
            """
            components.html(peta_html, height=415)
        else:
            st.info("Upload gambar peta (PNG/JPG) di atas untuk melihat posisi marker kamu langsung di atas peta.")

        # Ambil GPS HP lalu kirim ke query param supaya bisa di-Plot ke form singkapan
        if "avenza_gps" in st.query_params:
            try:
                g = json.loads(st.query_params["avenza_gps"])
                if isinstance(g, dict) and "lat" in g and "lon" in g:
                    st.session_state.gps_terbaca = g
            except (json.JSONDecodeError, TypeError):
                pass

        gps_box, plot_box = st.columns([2, 1])
        with gps_box:
            components.html(
                """
                <div style="font-family:sans-serif;">
                  <button onclick="bacaGPSAvenza()" style="background:#0284c7; color:#fff; border:none; padding:8px 14px; border-radius:6px; font-weight:600; cursor:pointer;">
                    📡 Baca Lokasi HP Sekarang
                  </button>
                  <span id="status-gps-av" style="margin-left:10px; font-size:12px; color:#334155;"></span>
                </div>
                <script>
                function bacaGPSAvenza() {
                  const el = document.getElementById("status-gps-av");
                  if (!navigator.geolocation) {
                    el.innerText = "Browser tidak mendukung GPS.";
                    return;
                  }
                  el.innerText = "Mengambil lokasi...";
                  navigator.geolocation.getCurrentPosition(
                    (p) => {
                      const d = {
                        lat: Number(p.coords.latitude.toFixed(6)),
                        lon: Number(p.coords.longitude.toFixed(6)),
                        alt: p.coords.altitude !== null ? Number(p.coords.altitude.toFixed(1)) : null
                      };
                      el.innerText = "Terbaca: " + d.lat + ", " + d.lon;
                      const u = new URL(window.parent.location.href);
                      u.searchParams.set("avenza_gps", JSON.stringify(d));
                      window.parent.location.href = u.toString();
                    },
                    (e) => { el.innerText = "Gagal: " + e.message; },
                    { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 }
                  );
                }
                </script>
                """,
                height=52,
            )

        with plot_box:
            if st.button("📌 Plot ke Form Singkapan", type="primary", use_container_width=True):
                if st.session_state.get("gps_terbaca"):
                    st.session_state.singkapan_lat = float(st.session_state.gps_terbaca["lat"])
                    st.session_state.singkapan_lon = float(st.session_state.gps_terbaca["lon"])
                    if st.session_state.gps_terbaca.get("alt") is not None:
                        st.session_state.singkapan_alt = float(st.session_state.gps_terbaca["alt"])
                st.rerun()

        # Konverter / Input koordinat DD, DMS, dan UTM
        st.markdown("**🌐 Konversi / Input Koordinat (DD / DMS / UTM)**")
        mode_coord = st.radio(
            "Format Koordinat:",
            ["Decimal Degrees (DD)", "DMS (Derajat Menit Detik)", "UTM"],
            horizontal=True,
            key="mode_coord_singkapan",
        )

        if mode_coord == "DMS (Derajat Menit Detik)":
            c1, c2 = st.columns(2)
            with c1:
                st.caption("Latitude (DMS)")
                d_lat = st.number_input("Deg Lat", min_value=0, max_value=90, value=6, key="dms_d_lat")
                m_lat = st.number_input("Min Lat", min_value=0, max_value=59, value=55, key="dms_m_lat")
                s_lat = st.number_input("Sec Lat", min_value=0.0, max_value=59.999, value=3.0, key="dms_s_lat")
                h_lat = st.selectbox("Arah Lat", ["S", "N"], key="dms_h_lat")
            with c2:
                st.caption("Longitude (DMS)")
                d_lon = st.number_input("Deg Lon", min_value=0, max_value=180, value=107, key="dms_d_lon")
                m_lon = st.number_input("Min Lon", min_value=0, max_value=59, value=37, key="dms_m_lon")
                s_lon = st.number_input("Sec Lon", min_value=0.0, max_value=59.999, value=8.8, key="dms_s_lon")
                h_lon = st.selectbox("Arah Lon", ["E", "W"], key="dms_h_lon")

            if st.button("Terapkan DMS ke Latitude & Longitude", key="btn_apply_dms"):
                st.session_state.singkapan_lat = dms_to_dd(d_lat, m_lat, s_lat, h_lat)
                st.session_state.singkapan_lon = dms_to_dd(d_lon, m_lon, s_lon, h_lon)
                st.rerun()

        elif mode_coord == "UTM":
            u1, u2, u3, u4 = st.columns([1, 1.4, 2, 2])
            with u1:
                zone_utm = st.number_input("Zone", min_value=1, max_value=60, value=48, key="utm_zone")
            with u2:
                hemi_utm = st.selectbox("Belahan", ["Selatan (S)", "Utara (N)"], key="utm_hemi")
            with u3:
                easting_utm = st.number_input("Easting (mE)", value=789500.0, format="%.2f", key="utm_east")
            with u4:
                northing_utm = st.number_input("Northing (mN)", value=9234500.0, format="%.2f", key="utm_north")

            if st.button("Terapkan UTM ke Latitude & Longitude", key="btn_apply_utm"):
                lat_u, lon_u = utm_to_dd(
                    easting_utm,
                    northing_utm,
                    int(zone_utm),
                    northern=(hemi_utm == "Utara (N)"),
                )
                st.session_state.singkapan_lat = lat_u
                st.session_state.singkapan_lon = lon_u
                st.rerun()

        # Kolom Latitude & Longitude utama yang siap dipakai di catatan singkapan
        f1, f2, f3 = st.columns(3)
        lat_final = st.number_input(
            "Latitude (DD)",
            value=float(st.session_state.singkapan_lat),
            format="%.6f",
            key="input_lat_singkapan",
        )
        lon_final = st.number_input(
            "Longitude (DD)",
            value=float(st.session_state.singkapan_lon),
            format="%.6f",
            key="input_lon_singkapan",
        )
        alt_final = st.number_input(
            "Elevasi (mdpl)",
            value=float(st.session_state.singkapan_alt),
            format="%.1f",
            key="input_alt_singkapan",
        )
        st.session_state.singkapan_lat = lat_final
        st.session_state.singkapan_lon = lon_final
        st.session_state.singkapan_alt = alt_final

    return lat_final, lon_final, alt_final


def render_foto_langsung_web(waktu_default: str = ""):
    """Masukin foto langsung di web (upload file atau kamera) dan simpan ke daftar sesi."""
    init_singkapan_state()

    st.markdown("#### 🖼️ Tambah Foto Singkapan Langsung di Web")
    foto_web_files = st.file_uploader(
        "Pilih satu atau beberapa foto dari perangkat (JPG / PNG / WEBP)",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
        key="foto_langsung_web_uploader",
    )
    if foto_web_files:
        for f in foto_web_files:
            tag = f"{f.name}_{f.size}"
            if tag not in {item["tag"] for item in st.session_state.foto_singkapan_list}:
                st.session_state.foto_singkapan_list.append(
                    {
                        "tag": tag,
                        "nama": f.name,
                        "bytes": f.getvalue(),
                        "mime": f.type or "image/jpeg",
                        "waktu": waktu_default or "-",
                    }
                )

    if st.session_state.foto_singkapan_list:
        st.caption(f"Total foto terlampir: {len(st.session_state.foto_singkapan_list)}")
        cols = st.columns(min(3, len(st.session_state.foto_singkapan_list)))
        for idx, item in enumerate(st.session_state.foto_singkapan_list):
            with cols[idx % len(cols)]:
                st.image(item["bytes"], caption=f"{item['nama']} ({item['waktu']})", use_container_width=True)
        if st.button("🗑️ Bersihkan Daftar Foto", key="btn_clear_foto_web"):
            st.session_state.foto_singkapan_list = []
            st.rerun()

    return st.session_state.foto_singkapan_list
def muat_file_peta_ke_session(uploaded_file, nomor_halaman: int = 1, prefix_state: str = "peta_custom") -> bool:
    if uploaded_file is None:
        return False

    nama_file = uploaded_file.name
    tipe_file = (uploaded_file.type or "").lower()
    raw_bytes = uploaded_file.getvalue()

    is_pdf = nama_file.lower().endswith(".pdf") or "pdf" in tipe_file

    if not is_pdf:
        mime_out = tipe_file if tipe_file.startswith("image/") else (
            "image/jpeg" if nama_file.lower().endswith((".jpg", ".jpeg")) else "image/png"
        )
        st.session_state[f"{prefix_state}_b64"] = base64.b64encode(raw_bytes).decode("utf-8")
        st.session_state[f"{prefix_state}_mime"] = mime_out
        st.session_state[f"{prefix_state}_nama"] = nama_file
        return True

    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(raw_bytes)
        jml_hal = len(pdf)
        idx_hal = max(0, min(jml_hal - 1, int(nomor_halaman) - 1))
        page = pdf[idx_hal]
        bitmap = page.render(scale=2.0)
        pil_img = bitmap.to_pil()
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        st.session_state[f"{prefix_state}_b64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
        st.session_state[f"{prefix_state}_mime"] = "image/png"
        st.session_state[f"{prefix_state}_nama"] = f"{nama_file} (Hal. {idx_hal + 1}/{jml_hal})"
        return True
    except ImportError:
        st.error(
            "Untuk membaca peta berformat PDF, pasang paket `pypdfium2` dan `pillow` terlebih dahulu "
            "(`pip install pypdfium2 pillow`)."
        )
        return False
    except Exception as exc:
        st.error(f"Gagal mengonversi halaman PDF: {exc}")
        return False

def render_overlay_topografi_avenza(
    lat_min: float,
    lat_max: float,
    lon_min: float,
    lon_max: float,
    cur_lat: float,
    cur_lon: float,
) -> None:
    st.markdown("#### 📍 Peta Koordinat & Titik Singkapan")
    lat_min = st.session_state.get("manual_lat_min_av", lat_min)
    lat_max = st.session_state.get("manual_lat_max_av", lat_max)
    lon_min = st.session_state.get("manual_lon_min_av", lon_min)
    lon_max = st.session_state.get("manual_lon_max_av", lon_max)

    if lat_max <= lat_min or lon_max <= lon_min:
        st.warning("Pastikan Latitude Max > Latitude Min dan Longitude Max > Longitude Min agar area koordinat valid.")
        return

    jenis_topo = st.selectbox(
        "Layer Peta Topografi",
        ["OpenTopoMap (Kontur & Medan)", "Esri World Topo Map"],
        key="select_basemap_topo_av",
    )

    pusat_lat = (float(lat_min) + float(lat_max)) / 2.0
    pusat_lon = (float(lon_min) + float(lon_max)) / 2.0

    if jenis_topo.startswith("OpenTopoMap"):
        peta_topo = folium.Map(
            location=[pusat_lat, pusat_lon],
            zoom_start=13,
            tiles="https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
            attr="OpenTopoMap",
        )
    else:
        peta_topo = folium.Map(
            location=[pusat_lat, pusat_lon],
            zoom_start=13,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Topo Map",
        )

    bounds_area = [[float(lat_min), float(lon_min)], [float(lat_max), float(lon_max)]]

    folium.Rectangle(
        bounds=bounds_area,
        color="#f59e0b",
        weight=2,
        fill=True,
        fill_opacity=0.08,
        tooltip=f"Area Koordinat: {lat_min:.5f}..{lat_max:.5f}, {lon_min:.5f}..{lon_max:.5f}",
    ).add_to(peta_topo)

    folium.Marker(
        location=[float(cur_lat), float(cur_lon)],
        popup=f"Koordinat Aktif: {cur_lat:.6f}, {cur_lon:.6f}",
        tooltip="Koordinat Aktif",
        icon=folium.Icon(color="red", icon="crosshairs", prefix="fa"),
    ).add_to(peta_topo)

    for idx, t in enumerate(st.session_state.get("titik_plot_avenza", []), start=1):
        lbl = str(t.get("label") or f"STA-{idx}")
        t_lat = float(t["lat"])
        t_lon = float(t["lon"])
        folium.Marker(
            location=[t_lat, t_lon],
            popup=f"{lbl} ({t_lat:.6f}, {t_lon:.6f})",
            tooltip=lbl,
            icon=folium.Icon(color="blue", icon="map-pin", prefix="fa"),
        ).add_to(peta_topo)

    peta_topo.fit_bounds(bounds_area)
    st_folium(peta_topo, height=440, use_container_width=True, key="peta_topo_overlay_av")