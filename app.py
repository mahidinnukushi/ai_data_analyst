import streamlit as st
import pandas as pd
import requests
import io

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="AI Business Intelligence", layout="wide")
st.title("📊 AI Business Intelligence Assistant")

# === STEP 1: Upload Excel ===
st.subheader("1️⃣ Upload your Excel file")
uploaded_file = st.file_uploader("Choose an Excel file", type=["xlsx", "xls"])

if uploaded_file:
    st.success("✅ File uploaded successfully!")
    xls = pd.ExcelFile(uploaded_file)
    st.write("Sheets found:", xls.sheet_names)

    first_sheet = xls.sheet_names[0]
    df = xls.parse(first_sheet)
    st.dataframe(df.head())

    if st.button("Process with AI"):
        with st.spinner("Processing Excel..."):
            files = {"file": uploaded_file.getvalue()}
            response = requests.post(f"{BACKEND_URL}/upload_excel/", files=files)
        if response.status_code == 200:
            file_id = response.json()["file_id"]
            st.session_state["file_id"] = file_id
            st.success(f"✅ File processed! File ID: {file_id}")
        else:
            st.error("❌ Upload failed.")

# === STEP 2: Ask Questions ===
if "file_id" in st.session_state:
    st.subheader("2️⃣ Ask your data a question")
    query = st.text_input("Enter your question:")
    if st.button("Ask AI") and query:
        with st.spinner("Analyzing..."):
            payload = {"query": query, "file_id": st.session_state["file_id"]}
            response = requests.post(f"{BACKEND_URL}/chat/", params=payload)
        if response.status_code == 200:
            data = response.json()
            if "error" in data:
                st.error(f"⚠️ Error: {data['error']}")
            else:
                st.markdown("### 🧠 AI Generated Code:")
                st.code(f"df.{data['generated_code']}")
                st.markdown("### 📊 Result:")
                st.components.v1.html(data["result_html"], height=400, scrolling=True)
        else:
            st.error("❌ Failed to get AI response.")
