"""Simple Streamlit test to verify installation."""
import streamlit as st

st.title("Streamlit Test")
st.write("✅ Streamlit is working!")

name = st.text_input("Your name")
if name:
    st.success(f"Hello, {name}!")
