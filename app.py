import streamlit as st
import cv2
import zipfile
import os
import tempfile
import time
from pathlib import Path

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FrameRip · Video Frame Extractor",
    page_icon="🎞️",
    layout="centered",
)

# ── Theme toggle (stored in session state) ────────────────────────────────────
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

def toggle_theme():
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"

is_dark = st.session_state.theme == "dark"

# ── CSS ───────────────────────────────────────────────────────────────────────
DARK = {
    "bg":        "#0d0d0f",
    "surface":   "#16161a",
    "card":      "#1c1c22",
    "border":    "#2a2a35",
    "accent":    "#6c63ff",
    "accent2":   "#ff6584",
    "text":      "#e8e8f0",
    "subtext":   "#7a7a99",
    "success":   "#43d98f",
    "warning":   "#ffb347",
}
LIGHT = {
    "bg":        "#f4f4f8",
    "surface":   "#ffffff",
    "card":      "#eaeaf2",
    "border":    "#d0d0e0",
    "accent":    "#5a52e0",
    "accent2":   "#e0425f",
    "text":      "#1a1a2e",
    "subtext":   "#5a5a78",
    "success":   "#28b976",
    "warning":   "#e08c00",
}

C = DARK if is_dark else LIGHT

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&display=swap');

*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {{
    background: {C['bg']} !important;
    color: {C['text']} !important;
    font-family: 'Syne', sans-serif;
}}

[data-testid="stSidebar"] {{ display: none; }}
[data-testid="stToolbar"] {{ display: none; }}
footer {{ display: none; }}
#MainMenu {{ display: none; }}

[data-testid="stAppViewContainer"] > .main > .block-container {{
    max-width: 720px;
    padding: 2rem 1.5rem 4rem;
}}

/* ── Header ── */
.framerip-header {{
    text-align: center;
    padding: 3rem 0 2rem;
}}
.framerip-logo {{
    font-size: 3.2rem;
    font-weight: 800;
    letter-spacing: -2px;
    background: linear-gradient(135deg, {C['accent']}, {C['accent2']});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1;
}}
.framerip-tagline {{
    color: {C['subtext']};
    font-size: 0.95rem;
    margin-top: 0.5rem;
    letter-spacing: 0.05em;
    font-family: 'DM Mono', monospace;
}}

/* ── Theme toggle ── */
.stButton > button {{
    background: {C['card']} !important;
    color: {C['text']} !important;
    border: 1.5px solid {C['border']} !important;
    border-radius: 999px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.8rem !important;
    padding: 0.35rem 1rem !important;
    cursor: pointer !important;
    transition: all 0.2s !important;
}}
.stButton > button:hover {{
    border-color: {C['accent']} !important;
    color: {C['accent']} !important;
}}

/* ── Cards ── */
.card {{
    background: {C['card']};
    border: 1.5px solid {C['border']};
    border-radius: 16px;
    padding: 1.6rem;
    margin-bottom: 1.2rem;
}}
.card-title {{
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: {C['subtext']};
    font-family: 'DM Mono', monospace;
    margin-bottom: 0.9rem;
}}

/* ── File uploader ── */
[data-testid="stFileUploader"] {{
    background: {C['surface']} !important;
    border: 2px dashed {C['border']} !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    transition: border-color 0.2s !important;
}}
[data-testid="stFileUploader"]:hover {{
    border-color: {C['accent']} !important;
}}
[data-testid="stFileUploader"] label, 
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p {{
    color: {C['subtext']} !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.85rem !important;
}}

/* ── Radio ── */
[data-testid="stRadio"] label {{
    color: {C['text']} !important;
    font-size: 0.9rem !important;
}}
[data-testid="stRadio"] > div {{
    gap: 0.5rem !important;
}}

/* ── Selectbox ── */
[data-testid="stSelectbox"] > div > div {{
    background: {C['surface']} !important;
    border-color: {C['border']} !important;
    color: {C['text']} !important;
    border-radius: 8px !important;
}}

/* ── Progress bar ── */
[data-testid="stProgressBar"] > div > div {{
    background: linear-gradient(90deg, {C['accent']}, {C['accent2']}) !important;
    border-radius: 999px !important;
}}
[data-testid="stProgressBar"] > div {{
    background: {C['border']} !important;
    border-radius: 999px !important;
}}

/* ── Download button ── */
.stDownloadButton > button {{
    background: linear-gradient(135deg, {C['accent']}, {C['accent2']}) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    padding: 0.65rem 2rem !important;
    width: 100% !important;
    letter-spacing: 0.03em !important;
    transition: opacity 0.2s !important;
}}
.stDownloadButton > button:hover {{
    opacity: 0.88 !important;
}}

/* ── Stats row ── */
.stats-row {{
    display: flex;
    gap: 1rem;
    margin-top: 1rem;
}}
.stat-box {{
    flex: 1;
    background: {C['surface']};
    border: 1.5px solid {C['border']};
    border-radius: 10px;
    padding: 0.9rem 1rem;
    text-align: center;
}}
.stat-value {{
    font-size: 1.5rem;
    font-weight: 800;
    color: {C['accent']};
    line-height: 1;
}}
.stat-label {{
    font-size: 0.7rem;
    color: {C['subtext']};
    font-family: 'DM Mono', monospace;
    margin-top: 0.3rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}}

/* ── Success alert ── */
.success-bar {{
    background: {C['success']}18;
    border: 1.5px solid {C['success']};
    border-radius: 10px;
    padding: 0.8rem 1.2rem;
    color: {C['success']};
    font-family: 'DM Mono', monospace;
    font-size: 0.85rem;
    margin-bottom: 1rem;
}}

/* ── Info text ── */
[data-testid="stMarkdownContainer"] p {{
    color: {C['subtext']};
    font-size: 0.88rem;
    line-height: 1.6;
}}

/* ── Spinner ── */
[data-testid="stSpinner"] {{
    color: {C['accent']} !important;
}}
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────────────
col_logo, col_toggle = st.columns([5, 1])
with col_logo:
    st.markdown("""
    <div class="framerip-header">
        <div class="framerip-logo">🎞️ FrameRip</div>
        <div class="framerip-tagline">extract every frame · full resolution · zero skips</div>
    </div>
    """, unsafe_allow_html=True)
with col_toggle:
    st.write("")
    st.write("")
    icon = "☀️ Light" if is_dark else "🌙 Dark"
    st.button(icon, on_click=toggle_theme, key="theme_btn")

st.write("")

# ── Upload card ───────────────────────────────────────────────────────────────
st.markdown('<div class="card"><div class="card-title">📁 Upload Video</div>', unsafe_allow_html=True)
uploaded = st.file_uploader(
    "Drop your video here",
    type=["mp4", "mov", "avi", "mkv", "webm", "flv", "m4v"],
    label_visibility="collapsed",
)
st.markdown('</div>', unsafe_allow_html=True)

# ── Settings card ─────────────────────────────────────────────────────────────
st.markdown('<div class="card"><div class="card-title">⚙️ Settings</div>', unsafe_allow_html=True)
col1, col2 = st.columns(2)
with col1:
    img_format = st.radio(
        "Image Format",
        ["PNG (Max Quality)", "JPG (Smaller Size)"],
        index=0,
    )
with col2:
    quality = st.selectbox(
        "JPG Quality (if JPG)",
        [100, 95, 90, 80, 70],
        index=1,
        disabled="PNG" in img_format,
    )
st.markdown('</div>', unsafe_allow_html=True)

# ── Extract ───────────────────────────────────────────────────────────────────
if uploaded:
    fmt = "png" if "PNG" in img_format else "jpg"

    with tempfile.TemporaryDirectory() as tmpdir:
        # Save uploaded file
        vid_path = os.path.join(tmpdir, uploaded.name)
        with open(vid_path, "wb") as f:
            f.write(uploaded.read())

        cap = cv2.VideoCapture(vid_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0
        cap.release()

        # Stats
        st.markdown(f"""
        <div class="stats-row">
            <div class="stat-box">
                <div class="stat-value">{total_frames:,}</div>
                <div class="stat-label">Total Frames</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">{fps:.0f}</div>
                <div class="stat-label">FPS</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">{duration:.1f}s</div>
                <div class="stat-label">Duration</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">{width}×{height}</div>
                <div class="stat-label">Resolution</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.write("")

        if st.button("🚀 Extract All Frames", use_container_width=True):
            frames_dir = os.path.join(tmpdir, "frames")
            os.makedirs(frames_dir, exist_ok=True)

            cap = cv2.VideoCapture(vid_path)
            progress = st.progress(0)
            status = st.empty()
            frame_idx = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                filename = os.path.join(frames_dir, f"frame_{frame_idx:06d}.{fmt}")
                if fmt == "jpg":
                    cv2.imwrite(filename, frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
                else:
                    cv2.imwrite(filename, frame)
                frame_idx += 1
                pct = frame_idx / total_frames
                progress.progress(min(pct, 1.0))
                if frame_idx % 30 == 0 or frame_idx == total_frames:
                    status.markdown(f"<p>Processing frame <b>{frame_idx}</b> of <b>{total_frames}</b>…</p>", unsafe_allow_html=True)

            cap.release()
            status.empty()
            progress.empty()

            # Zip
            zip_path = os.path.join(tmpdir, "frames.zip")
            with st.spinner("📦 Zipping frames…"):
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for fname in sorted(os.listdir(frames_dir)):
                        zf.write(os.path.join(frames_dir, fname), fname)

            with open(zip_path, "rb") as zf:
                zip_bytes = zf.read()

            zip_mb = len(zip_bytes) / (1024 * 1024)

            st.markdown(f'<div class="success-bar">✅ Done! {frame_idx:,} frames extracted · {zip_mb:.1f} MB ZIP ready</div>', unsafe_allow_html=True)

            stem = Path(uploaded.name).stem
            st.download_button(
                label=f"⬇️ Download {frame_idx:,} Frames as ZIP",
                data=zip_bytes,
                file_name=f"{stem}_frames.zip",
                mime="application/zip",
            )

else:
    st.markdown("""
    <div style="text-align:center; padding: 1.5rem 0; opacity: 0.5;">
        <p>Upload a video above to get started.<br>Supports MP4, MOV, AVI, MKV, WebM and more.</p>
    </div>
    """, unsafe_allow_html=True)
