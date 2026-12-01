import streamlit as st
col1, col2, col3 = st.columns(3)
with col1:
    st.text("This is column 1")
    st.header("Text Elements")
    st.write("1. text()")
    st.write("2. markdown()")
    st.write("3. caption() etc")
with col2:
    st.text("This is column 2")
    st.header("Media Elements")
    st.write("1. image()")
    st.write("2. audio)")
    st.write("3. video()")
with col3:
    st.text("This is column 3")
    st.header("Layouts & Containers")
    st.write("1. columns()")
    st.write("2. tabs()")
    st.write("3. sidebar()")
