"""Versi 2: data disimpan ke MySQL. Konfigurasi di .streamlit/secrets.toml."""
import streamlit as st
from dashboard import run
from storage import MySQLStorage

try:
    storage = MySQLStorage(dict(st.secrets["mysql"]))
except Exception as e:
    st.error(f"Tidak bisa terhubung ke MySQL. Periksa server dan secrets.toml. Detail: {e}")
    st.stop()
run(storage)
