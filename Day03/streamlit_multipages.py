import streamlit as st
st.caption('Multipage App')
def main_page():
    st.title('Main Page')
    st.sidebar.title('Side main')
def page2():
    st.title('Page 2')
    st.sidebar.title('Side 2')
def page3():
    st.title('Page 3')
    st.sidebar.title('Side 3')
pages_funcs = { "Main Page": main_page, "Page 2": page2, "Page 3": page3 }
selected_page = st.sidebar.selectbox('Select a page: ', pages_funcs.keys())
pages_funcs[selected_page]()
