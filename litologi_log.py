import html
import math
import pandas as pd
import streamlit as st

# Master warna, pola SVG, dan proporsi lebar profil tiap litologi
LITHOLOGY_STYLES = {
    "Batulempung": {"color": "#95A5A6", "pattern": "pat_shale", "width_ratio": 0.45},
    "Batulanau": {"color": "#BDC3C7", "pattern": "pat_silt", "width_ratio": 0.58},
    "Batupasir Halus": {"color": "#F9E79F", "pattern": "pat_sand_fine", "width_ratio": 0.72},
    "Batupasir Sedang": {"color": "#F4D03F", "pattern": "pat_sand_med", "width_ratio": 0.82},
    "Batupasir Kasar": {"color": "#EB984E", "pattern": "pat_sand_coarse", "width_ratio": 0.90},
    "Konglomerat": {"color": "#DC7633", "pattern": "pat_cong", "width_ratio": 1.00},
    "Breksi": {"color": "#E67E22", "pattern": "pat_breccia", "width_ratio": 1.00},
    "Batugamping": {"color": "#85C1E9", "pattern": "pat_limestone", "width_ratio": 0.78},
    "Tuf": {"color": "#D7BDE2", "pattern": "pat_tuff", "width_ratio": 0.68},
    "Batubara": {"color": "#34495E", "pattern": "pat_coal", "width_ratio": 0.50},
}

STRUKTUR_OPTIONS = [
    "Masif",
    "Laminasi / Perlapisan Sejajar",
    "Cross-bedding (Silang Siur)",
    "Graded Bedding (Bersusun)",
    "Ripple Mark (Gelembur)",
    "Kekar / Sesar",
]


def _pattern_defs() -> str:
    return """
    <pattern id="pat_shale" width="16" height="8" patternUnits="userSpaceOnUse">
      <line x1="2" y1="4" x2="10" y2="4" stroke="#2C3E50" stroke-width="1"/>
      <line x1="12" y1="8" x2="16" y2="8" stroke="#2C3E50" stroke-width="1"/>
    </pattern>
    <pattern id="pat_silt" width="16" height="8" patternUnits="userSpaceOnUse">
      <line x1="1" y1="4" x2="7" y2="4" stroke="#2C3E50" stroke-width="1"/>
      <circle cx="12" cy="4" r="0.9" fill="#2C3E50"/>
    </pattern>
    <pattern id="pat_sand_fine" width="10" height="10" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="3" r="0.8" fill="#5D4037"/>
      <circle cx="8" cy="7" r="0.8" fill="#5D4037"/>
    </pattern>
    <pattern id="pat_sand_med" width="12" height="12" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="3" r="1.2" fill="#5D4037"/>
      <circle cx="9" cy="6" r="1.2" fill="#5D4037"/>
      <circle cx="5" cy="10" r="1.2" fill="#5D4037"/>
    </pattern>
    <pattern id="pat_sand_coarse" width="14" height="14" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="4" r="1.7" fill="#5D4037"/>
      <circle cx="10" cy="10" r="1.7" fill="#5D4037"/>
    </pattern>
    <pattern id="pat_cong" width="22" height="18" patternUnits="userSpaceOnUse">
      <ellipse cx="6" cy="6" rx="4" ry="2.8" fill="none" stroke="#3E2723" stroke-width="1.1"/>
      <ellipse cx="16" cy="13" rx="3.5" ry="2.5" fill="none" stroke="#3E2723" stroke-width="1.1"/>
      <circle cx="15" cy="4" r="1.1" fill="#3E2723"/>
    </pattern>
    <pattern id="pat_breccia" width="22" height="18" patternUnits="userSpaceOnUse">
      <polygon points="3,10 8,2 12,9" fill="none" stroke="#3E2723" stroke-width="1.1"/>
      <polygon points="13,16 17,9 21,15" fill="none" stroke="#3E2723" stroke-width="1.1"/>
    </pattern>
    <pattern id="pat_limestone" width="20" height="12" patternUnits="userSpaceOnUse">
      <line x1="0" y1="6" x2="20" y2="6" stroke="#1B4F72" stroke-width="1"/>
      <line x1="0" y1="12" x2="20" y2="12" stroke="#1B4F72" stroke-width="1"/>
      <line x1="10" y1="0" x2="10" y2="6" stroke="#1B4F72" stroke-width="1"/>
      <line x1="20" y1="6" x2="20" y2="12" stroke="#1B4F72" stroke-width="1"/>
    </pattern>
    <pattern id="pat_tuff" width="16" height="16" patternUnits="userSpaceOnUse">
      <path d="M4,4 L6,8 L8,4 M10,11 L12,15 L14,11" fill="none" stroke="#4A235A" stroke-width="1"/>
    </pattern>
    <pattern id="pat_coal" width="10" height="10" patternUnits="userSpaceOnUse">
      <line x1="0" y1="10" x2="10" y2="0" stroke="#17202A" stroke-width="1.5"/>
    </pattern>
    """


def _struktur_svg(nama: str, cx: float, cy: float) -> str:
    n = (nama or "").lower()
    if "cross" in n or "silang" in n:
        return (
            f'<g stroke="#1F2937" stroke-width="1.3" fill="none">'
            f'<line x1="{cx-14}" y1="{cy-7}" x2="{cx+14}" y2="{cy-7}"/>'
            f'<line x1="{cx-14}" y1="{cy+7}" x2="{cx+14}" y2="{cy+7}"/>'
            f'<line x1="{cx-10}" y1="{cy-7}" x2="{cx-2}" y2="{cy+7}"/>'
            f'<line x1="{cx-2}" y1="{cy-7}" x2="{cx+6}" y2="{cy+7}"/>'
            f'<line x1="{cx+6}" y1="{cy-7}" x2="{cx+14}" y2="{cy+7}"/>'
            f"</g>"
        )
    if "laminasi" in n or "perlapisan" in n:
        return (
            f'<g stroke="#1F2937" stroke-width="1.2">'
            f'<line x1="{cx-14}" y1="{cy-5}" x2="{cx+14}" y2="{cy-5}"/>'
            f'<line x1="{cx-14}" y1="{cy}" x2="{cx+14}" y2="{cy}"/>'
            f'<line x1="{cx-14}" y1="{cy+5}" x2="{cx+14}" y2="{cy+5}"/>'
            f"</g>"
        )
    if "graded" in n or "bersusun" in n:
        return (
            f'<g fill="#1F2937">'
            f'<circle cx="{cx-8}" cy="{cy+6}" r="2.6"/><circle cx="{cx}" cy="{cy+6}" r="2.6"/><circle cx="{cx+8}" cy="{cy+6}" r="2.6"/>'
            f'<circle cx="{cx-6}" cy="{cy}" r="1.7"/><circle cx="{cx+2}" cy="{cy}" r="1.7"/><circle cx="{cx+9}" cy="{cy}" r="1.7"/>'
            f'<circle cx="{cx-5}" cy="{cy-6}" r="1.0"/><circle cx="{cx+3}" cy="{cy-6}" r="1.0"/><circle cx="{cx+9}" cy="{cy-6}" r="1.0"/>'
            f"</g>"
        )
    if "ripple" in n or "gelembur" in n:
        return f'<path d="M{cx-14},{cy+2} Q{cx-7},{cy-6} {cx},{cy+2} T{cx+14},{cy+2}" fill="none" stroke="#1F2937" stroke-width="1.4"/>'
    if "kekar" in n or "sesar" in n:
        return (
            f'<g stroke="#B91C1C" stroke-width="1.4">'
            f'<line x1="{cx-10}" y1="{cy+8}" x2="{cx+10}" y2="{cy-8}"/>'
            f'<line x1="{cx-4}" y1="{cy+8}" x2="{cx+14}" y2="{cy-6}"/>'
            f"</g>"
        )
    return f'<text x="{cx}" y="{cy+4}" text-anchor="middle" font-size="10" fill="#4B5563">{html.escape(nama[:10])}</text>'


def hitung_koreksi_lapisan(df: pd.DataFrame, deklinasi: float, mode_tebal: str, mode_dip: str) -> pd.DataFrame:
    hasil = []
    akumulasi = 0.0

    for i, row in df.dropna(subset=["Tebal Lapangan (m)"]).iterrows():
        strike_raw = float(row.get("Strike (°)", 0) or 0)
        dip_raw = float(row.get("Dip (°)", 0) or 0)
        az_raw = float(row.get("Azimuth Lintasan (°)", 0) or 0)
        slope = float(row.get("Slope (°)", 0) or 0)
        tebal_lap = float(row.get("Tebal Lapangan (m)", 0) or 0)
        if tebal_lap <= 0:
            continue

        # 1. Koreksi Deklinasi Magnetik (Right-Hand Rule)
        strike_corr = (strike_raw + deklinasi) % 360.0
        az_corr = (az_raw + deklinasi) % 360.0
        dip_dir = (strike_corr + 90.0) % 360.0

        # 2. Koreksi Dip (Apparent Dip -> True Dip jika dipilih)
        if mode_dip == "Apparent Dip (Koreksi ke True Dip)":
            sudut_beta = math.radians(abs(az_corr - strike_corr))
            sin_b = abs(math.sin(sudut_beta))
            if sin_b < 1e-4:
                dip_corr = dip_raw
            else:
                dip_corr = math.degrees(math.atan(math.tan(math.radians(dip_raw)) / sin_b))
        else:
            dip_corr = dip_raw
        dip_corr = max(0.0, min(90.0, dip_corr))

        # 3. Ketebalan Sebenarnya (True Thickness) via metode vektor 3D
        if mode_tebal == "Tebal Langsung (Tegak Lurus Lapisan)":
            true_t = abs(tebal_lap)
        else:
            d_rad = math.radians(dip_corr)
            phi_rad = math.radians(dip_dir)
            az_rad = math.radians(az_corr)
            sl_rad = math.radians(slope)

            nx = math.sin(d_rad) * math.sin(phi_rad)
            ny = math.sin(d_rad) * math.cos(phi_rad)
            nz = math.cos(d_rad)

            vx = tebal_lap * math.cos(sl_rad) * math.sin(az_rad)
            vy = tebal_lap * math.cos(sl_rad) * math.cos(az_rad)
            vz = tebal_lap * math.sin(sl_rad)

            true_t = abs(vx * nx + vy * ny + vz * nz)

        bottom_m = akumulasi
        top_m = akumulasi + true_t
        akumulasi = top_m

        hasil.append({
            "Lapisan": str(row.get("Lapisan") or f"L-{i+1}"),
            "Litologi": str(row.get("Litologi") or "Batupasir Sedang"),
            "Struktur": str(row.get("Struktur") or "Masif"),
            "Tebal Lapangan (m)": round(tebal_lap, 2),
            "Strike Terkoreksi (°)": round(strike_corr, 1),
            "Dip Terkoreksi (°)": round(dip_corr, 1),
            "Dip Direction (°)": round(dip_dir, 1),
            "Azimuth Terkoreksi (°)": round(az_corr, 1),
            "Tebal Sebenarnya (m)": round(true_t, 2),
            "Dari (m)": round(bottom_m, 2),
            "Sampai (m)": round(top_m, 2),
            "Deskripsi": str(row.get("Deskripsi") or ""),
        })

    return pd.DataFrame(hasil)


def buat_svg_log(df_hasil: pd.DataFrame, meta: dict) -> str:
    total_t = max(float(df_hasil["Sampai (m)"].max()), 0.1)
    px_per_m = max(38.0, min(95.0, 540.0 / total_t))
    log_h = max(320.0, total_t * px_per_m)

    header_h = 95.0
    col_head_h = 34.0
    top_y = header_h + col_head_h
    bottom_y = top_y + log_h

    used_lithos = list(dict.fromkeys(df_hasil["Litologi"].tolist()))
    legend_rows = math.ceil(len(used_lithos) / 4)
    legend_h = 48.0 + legend_rows * 26.0
    total_w = 880.0
    total_h = bottom_y + legend_h + 20.0

    x_scale, w_scale = 20, 65
    x_litho, w_litho = 85, 170
    x_struct, w_struct = 255, 95
    x_att, w_att = 350, 175
    x_desc, w_desc = 525, 335

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h:.0f}" viewBox="0 0 {total_w} {total_h:.0f}" style="background:#FFFFFF;font-family:Arial,sans-serif;">',
        f"<defs>{_pattern_defs()}</defs>",
        f'<rect x="0" y="0" width="{total_w}" height="{total_h:.0f}" fill="#FFFFFF"/>',
        f'<rect x="20" y="14" width="{total_w-40}" height="70" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>',
        f'<text x="34" y="38" font-size="17" font-weight="bold" fill="#0F172A">LITOLOGI LOG — {html.escape(str(meta["stasiun"]))}</text>',
        f'<text x="34" y="58" font-size="11.5" fill="#334155">Koordinat: X={meta["x"]}, Y={meta["y"]} | Elevasi: {meta["z"]} mdpl | Deklinasi: {meta["deklinasi"]}°</text>',
        f'<text x="34" y="74" font-size="11.5" fill="#334155">Total Tebal Sebenarnya: {total_t:.2f} m | Jumlah Lapisan: {len(df_hasil)}</text>',
    ]

    cols = [
        (x_scale, w_scale, "Tebal (m)"),
        (x_litho, w_litho, "Litologi & Profil"),
        (x_struct, w_struct, "Struktur"),
        (x_att, w_att, "Koreksi Strike/Dip"),
        (x_desc, w_desc, "Deskripsi Lapangan"),
    ]
    for cx, cw, label in cols:
        parts.append(f'<rect x="{cx}" y="{header_h}" width="{cw}" height="{col_head_h}" fill="#1E293B" stroke="#0F172A"/>')
        parts.append(f'<text x="{cx + cw/2}" y="{header_h + 21}" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#FFFFFF">{html.escape(label)}</text>')
        parts.append(f'<rect x="{cx}" y="{top_y}" width="{cw}" height="{log_h:.1f}" fill="none" stroke="#CBD5E1"/>')

    step = 0.5 if total_t <= 5 else (1.0 if total_t <= 15 else (2.0 if total_t <= 35 else 5.0))
    m_val = 0.0
    while m_val <= total_t + 1e-6:
        yy = bottom_y - (m_val / total_t) * log_h
        parts.append(f'<line x1="{x_scale + w_scale - 8}" y1="{yy:.1f}" x2="{x_scale + w_scale}" y2="{yy:.1f}" stroke="#0F172A" stroke-width="1"/>')
        parts.append(f'<text x="{x_scale + w_scale - 12}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" fill="#1E293B">{m_val:.1f}</text>')
        m_val += step

    for _, r in df_hasil.iterrows():
        b_m = float(r["Dari (m)"])
        t_m = float(r["Sampai (m)"])
        y_bot = bottom_y - (b_m / total_t) * log_h
        y_top = bottom_y - (t_m / total_t) * log_h
        h_box = max(y_bot - y_top, 1.0)
        y_mid = (y_bot + y_top) / 2.0

        litho = str(r["Litologi"])
        st_info = LITHOLOGY_STYLES.get(litho, {"color": "#D5D8DC", "pattern": "pat_sand_fine", "width_ratio": 0.75})
        box_w = w_litho * st_info["width_ratio"]

        parts.append(f'<rect x="{x_litho}" y="{y_top:.1f}" width="{box_w:.1f}" height="{h_box:.1f}" fill="{st_info["color"]}" stroke="#0F172A" stroke-width="1"/>')
        parts.append(f'<rect x="{x_litho}" y="{y_top:.1f}" width="{box_w:.1f}" height="{h_box:.1f}" fill="url(#{st_info["pattern"]})" stroke="#0F172A" stroke-width="1"/>')
        parts.append(f'<line x1="{x_struct}" y1="{y_top:.1f}" x2="{x_desc + w_desc}" y2="{y_top:.1f}" stroke="#E2E8F0" stroke-dasharray="3,2"/>')

        if h_box >= 16:
            parts.append(_struktur_svg(str(r["Struktur"]), x_struct + w_struct / 2, y_mid))

        att_1 = f'N {r["Strike Terkoreksi (°)"]:.1f}° E / {r["Dip Terkoreksi (°)"]:.1f}°'
        att_2 = f'Az: {r["Azimuth Terkoreksi (°)"]:.1f}° | T: {r["Tebal Sebenarnya (m)"]:.2f} m'
        if h_box >= 28:
            parts.append(f'<text x="{x_att + 8}" y="{y_mid - 3:.1f}" font-size="10.5" font-weight="bold" fill="#0F172A">{html.escape(att_1)}</text>')
            parts.append(f'<text x="{x_att + 8}" y="{y_mid + 11:.1f}" font-size="9.5" fill="#475569">{html.escape(att_2)}</text>')
        elif h_box >= 13:
            parts.append(f'<text x="{x_att + 8}" y="{y_mid + 3:.1f}" font-size="9.5" fill="#0F172A">{html.escape(att_1)} ({r["Tebal Sebenarnya (m)"]:.2f}m)</text>')

        desc_txt = f'{r["Lapisan"]} - {litho}: {r["Deskripsi"]}'.strip(": ")
        if len(desc_txt) > 54:
            desc_txt = desc_txt[:51] + "..."
        if h_box >= 13:
            parts.append(f'<text x="{x_desc + 8}" y="{y_mid + 4:.1f}" font-size="10.5" fill="#1E293B">{html.escape(desc_txt)}</text>')

    leg_y = bottom_y + 18.0
    parts.append(f'<text x="20" y="{leg_y}" font-size="12" font-weight="bold" fill="#0F172A">LEGENDA LITOLOGI</text>')
    for i, litho in enumerate(used_lithos):
        lx = 20 + (i % 4) * 210
        ly = leg_y + 12 + (i // 4) * 26
        st_info = LITHOLOGY_STYLES.get(litho, {"color": "#D5D8DC", "pattern": "pat_sand_fine"})
        parts.append(f'<rect x="{lx}" y="{ly}" width="26" height="16" fill="{st_info["color"]}" stroke="#0F172A" stroke-width="0.9"/>')
        parts.append(f'<rect x="{lx}" y="{ly}" width="26" height="16" fill="url(#{st_info["pattern"]})" stroke="#0F172A" stroke-width="0.9"/>')
        parts.append(f'<text x="{lx + 34}" y="{ly + 12}" font-size="11" fill="#1E293B">{html.escape(litho)}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


def render_litologi_log():
    st.header("Pembuatan Litologi Log (Measured Section)")

    # 1. Input Lokasi, Koordinat, Elevasi & Parameter Koreksi
    st.subheader("1. Data Stasiun & Pengaturan Koreksi")
    c1, c2, c3, c4 = st.columns(4)
    stasiun = c1.text_input("Nama / ID Stasiun", value="STA-01")
    coord_x = c2.number_input("Koordinat X (Easting / Lon)", value=107.619100, format="%.6f")
    coord_y = c3.number_input("Koordinat Y (Northing / Lat)", value=-6.917500, format="%.6f")
    elevasi = c4.number_input("Elevasi (mdpl)", value=750.0, format="%.2f")

    p1, p2, p3 = st.columns(3)
    deklinasi = p1.number_input("Deklinasi Magnetik (°)", value=0.8, step=0.1, help="Nilai koreksi utara magnetik terhadap utara sebenarnya")
    mode_tebal = p2.selectbox(
        "Metode Perhitungan Tebal",
        ["Hitung dari Lintasan (Azimuth & Slope)", "Tebal Langsung (Tegak Lurus Lapisan)"],
    )
    mode_dip = p3.selectbox(
        "Jenis Input Dip",
        ["True Dip (Langsung)", "Apparent Dip (Koreksi ke True Dip)"],
    )

    # 2. Tabel Input Lapisan Singkapan (dari bawah/tua ke atas/muda)
    st.subheader("2. Input Data Singkapan per Lapisan (Bawah ke Atas)")
    if "litologi_df" not in st.session_state:
        st.session_state.litologi_df = pd.DataFrame([
            {"Lapisan": "L-1", "Tebal Lapangan (m)": 3.2, "Azimuth Lintasan (°)": 120.0, "Slope (°)": 5.0, "Strike (°)": 30.0, "Dip (°)": 28.0, "Litologi": "Batulempung", "Struktur": "Laminasi / Perlapisan Sejajar", "Deskripsi": "Abu-abu gelap, getas"},
            {"Lapisan": "L-2", "Tebal Lapangan (m)": 4.5, "Azimuth Lintasan (°)": 120.0, "Slope (°)": 10.0, "Strike (°)": 32.0, "Dip (°)": 30.0, "Litologi": "Batupasir Sedang", "Struktur": "Cross-bedding (Silang Siur)", "Deskripsi": "Kuning kecoklatan, kuarsa dominan"},
            {"Lapisan": "L-3", "Tebal Lapangan (m)": 2.4, "Azimuth Lintasan (°)": 120.0, "Slope (°)": 8.0, "Strike (°)": 30.0, "Dip (°)": 29.0, "Litologi": "Batugamping", "Struktur": "Masif", "Deskripsi": "Putih kekuningan, kompak"},
        ])

    edited_df = st.data_editor(
        st.session_state.litologi_df,
        num_rows="dynamic",
        width="stretch",
        column_config={
            "Litologi": st.column_config.SelectboxColumn("Litologi", options=list(LITHOLOGY_STYLES.keys()), required=True),
            "Struktur": st.column_config.SelectboxColumn("Struktur", options=STRUKTUR_OPTIONS, required=True),
            "Tebal Lapangan (m)": st.column_config.NumberColumn("Tebal Lapangan (m)", min_value=0.05, step=0.1),
            "Strike (°)": st.column_config.NumberColumn("Strike (°)", min_value=0.0, max_value=360.0, step=1.0),
            "Dip (°)": st.column_config.NumberColumn("Dip (°)", min_value=0.0, max_value=90.0, step=1.0),
            "Azimuth Lintasan (°)": st.column_config.NumberColumn("Azimuth Lintasan (°)", min_value=0.0, max_value=360.0, step=1.0),
            "Slope (°)": st.column_config.NumberColumn("Slope (°)", min_value=-90.0, max_value=90.0, step=1.0),
        },
    )
    st.session_state.litologi_df = edited_df

    # 3. Proses Perhitungan & Render Log
    if st.button("Hitung Koreksi & Buat Litologi Log", type="primary"):
        df_hasil = hitung_koreksi_lapisan(edited_df, deklinasi, mode_tebal, mode_dip)

        if df_hasil.empty:
            st.warning("Isi minimal satu lapisan dengan tebal lebih dari 0 m.")
            return

        st.subheader("3. Hasil Perhitungan Koreksi")
        st.dataframe(df_hasil, width="stretch", hide_index=True)

        st.subheader("4. Visualisasi Litologi Log")
        meta = {"stasiun": stasiun, "x": coord_x, "y": coord_y, "z": elevasi, "deklinasi": deklinasi}
        svg_log = buat_svg_log(df_hasil, meta)
        st.image(svg_log, width="stretch")

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "Download Litologi Log (.SVG)",
            data=svg_log.encode("utf-8"),
            file_name=f"litologi_log_{stasiun}.svg",
            mime="image/svg+xml",
            width="stretch",
        )
        dl2.download_button(
            "Download Tabel Koreksi (.CSV)",
            data=df_hasil.to_csv(index=False).encode("utf-8"),
            file_name=f"koreksi_litologi_{stasiun}.csv",
            mime="text/csv",
            width="stretch",
        )