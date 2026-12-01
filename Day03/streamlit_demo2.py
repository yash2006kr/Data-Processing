import streamlit as st
from datetime import date
# Input Elements
st.caption('Students Data')
rno: float = st.number_input('Roll Number: ')
stud_name: str = st.text_input('Student Name: ')
stud_dob: date = st.date_input('Date of Birth: ')
courses = ('CE', 'ME', 'EEE', 'ECE', 'CSE')
course = st.selectbox('Stream: ', courses)
languages = ('Kannada', 'Hindi', 'Sanskrit', 'Telugu')
language = st.multiselect('Languages: ', languages)
age = st.slider("Age: ", 15, 35)
agree = st.checkbox('All above data are true to the best of my knowledge')
hostel = st.toggle('Hostel')
remarks: str|None = st.chat_input('Remarks: ')
if st.button("Submit"):
    if agree:
        st.write("Thanks for your time")
        if hostel:
            st.write('Your hostel room will be alloted shortly')
    else:
        st.write("Please accept the terms")

