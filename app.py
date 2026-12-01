"""AI-BizAnalyzer — Your AI Business Co-Founder (Streamlit entry point).

Run:  streamlit run app.py
"""
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from bizanalyzer.styles import CSS  # noqa: E402

st.set_page_config(page_title="BizAnalyzer — AI Business Co-Founder", page_icon="📈", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

pages = [
    st.Page("views/analyzer.py", title="Business Analyzer", icon="📈", default=True),
    st.Page("views/visual_studio.py", title="AI Business Visual Studio", icon="🎨"),
    st.Page("views/rental_finder.py", title="AI Location & Rental Finder", icon="📍"),
]
st.navigation(pages).run()
