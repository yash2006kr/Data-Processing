import streamlit as st
tab_list = ['Text Elements', 'Media Elements', 'Containers & Layouts']
tab1, tab2, tab3 = st.tabs(tab_list)
with tab1:
    st.write("1. text()")
    st.write("2. markdown()")
    st.write("3. caption() etc")
with tab2:
    st.write("1. image()")
    st.write("2. audio)")
    st.write("3. video()")
with tab3:
    st.write("1. columns()")
    st.write("2. tabs()")
    st.write("3. sidebar()")
