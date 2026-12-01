"""AI Business Visual Studio — six independent image tools."""
import time

import streamlit as st

from bizanalyzer.images import ImageError, generate, image_provider_status, overlay_text
from bizanalyzer.studio import FEATURES, missing_required

st.title("🎨 AI Business Visual Studio")
st.caption("Picture your business before you spend a rupee. All images are AI concepts.")

status = image_provider_status()
with st.sidebar:
    st.markdown("#### Image settings")
    names = list(status.keys())
    provider = st.selectbox(
        "Image provider", names,
        index=next((i for i, n in enumerate(names) if status[n]), 0),
        format_func=lambda p: f"{p} {'✅' if status[p] else '— no key'}",
    )
if not any(status.values()):
    st.warning("Add OPENAI_API_KEY or GEMINI_API_KEY to your .env file to generate images, then restart.")

tabs = st.tabs([f["title"] for f in FEATURES])
for tab, feat in zip(tabs, FEATURES):
    with tab:
        st.subheader(feat["title"])
        st.caption(feat["blurb"])
        left, right = st.columns([1, 1.1], gap="large")
        with left:
            with st.form(f"form_{feat['id']}"):
                values: dict = {}
                cols = st.columns(2)
                i = 0
                for key, label, kind, extra, req in feat["fields"]:
                    lbl = label + (" *" if req else "")
                    wk = f"{feat['id']}_{key}"
                    if kind == "area":
                        values[key] = st.text_area(lbl, key=wk, height=80)
                    else:
                        with cols[i % 2]:
                            if kind == "select":
                                values[key] = st.selectbox(lbl, extra, key=wk)
                            else:
                                values[key] = st.text_input(lbl, key=wk, placeholder=extra or "")
                        i += 1
                size_label = st.selectbox("Image shape", [s[0] for s in feat["sizes"]], key=f"{feat['id']}_size")
                ref = None
                if feat["reference"]:
                    ref = st.file_uploader("Reference / logo image (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"{feat['id']}_ref")
                submitted = st.form_submit_button("✨ Generate", type="primary", use_container_width=True)

        with right:
            out_key = f"img_{feat['id']}"
            if submitted:
                missing = missing_required(feat, values)
                if missing:
                    st.error("Please fill in: " + ", ".join(missing))
                elif not status.get(provider):
                    st.error(f"No API key for {provider}. Add it to your .env file.")
                else:
                    size = dict(feat["sizes"])[size_label]
                    prompt = feat["prompt"](values)
                    if ref is not None:
                        prompt += " Use the attached image as a visual reference."
                    try:
                        with st.spinner("Creating your image… this can take up to a minute."):
                            png = generate(provider, prompt, size, ref.getvalue() if ref else None)
                            ov = feat.get("overlay", lambda v: None)(values)
                            if ov:
                                png = overlay_text(png, ov[0], ov[1])
                        st.session_state[out_key] = png
                    except ImageError as e:
                        st.error(str(e))
            png = st.session_state.get(out_key)
            if png:
                st.image(png, use_container_width=True)
                st.download_button("⬇ Download PNG", png, f"{feat['id']}-{int(time.time())}.png", "image/png",
                                   key=f"dl_{feat['id']}", use_container_width=True)
            else:
                st.info("Your image will appear here.")
            st.caption(feat["disclaimer"])
