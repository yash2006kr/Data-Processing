import streamlit as st
st.title('Streamlit Sidebar')
with st.sidebar:
    st.header('Sidebar')
options = ('Email', 'Phone', 'WhatsApp')
option = st.selectbox('Mode for communication: ', options)
if option == "Email":
    st.sidebar.title("We will send email")
elif option == "Phone":
    st.sidebar.title("We will call you")
else:
    st.sidebar.title("We will WhatsApp you")
