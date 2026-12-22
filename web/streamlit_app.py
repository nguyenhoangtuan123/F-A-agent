"""Trợ lý dòng tiền trên Streamlit: hiển thị trang web/index.html, không lưu gì trên máy chủ."""
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Trợ lý dòng tiền", page_icon=":material/bar_chart:", layout="wide")

# Khung trang phủ kín màn hình để thanh mục trên cùng đứng yên khi cuộn.
st.html("""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], .stSkillsNudge { display: none; }
[data-testid="stAppViewContainer"], .stApp { background: #ffd23f; }
iframe { position: fixed !important; inset: 0; width: 100vw !important; height: 100vh !important; height: 100dvh !important; border: 0; z-index: 10; }
</style>""")

trang = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")
# TU_HOST: trang được phép tự tải file Excel, vì không nằm trong khung của claude.ai.
st.iframe(trang.replace("<head>", "<head><script>window.TU_HOST=true</script>", 1), height=900)
