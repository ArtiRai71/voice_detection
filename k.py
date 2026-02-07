import streamlit as st
import pandas as pd
import speech_recognition as sr
import tempfile
import matplotlib.pyplot as plt
import re

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="TruthLedger Voice Agent", layout="centered")

st.title("🎙️ TruthLedger – Conversational Finance Agent")
st.write("Speak to ADD or QUERY expenses (Hindi + English mix)")

# ---------------- LOAD CSV ----------------
df = pd.read_csv("expenses.csv")
df["date"] = pd.to_datetime(df["date"])
df["category"] = df["category"].str.lower()
df["amount"] = df["amount"].astype(int)
df["vendor"] = df["vendor"].astype(str)

# ---------------- VOICE INPUT ----------------
audio = st.audio_input("Record your query or new expense")

if audio:
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(audio.read())
        audio_path = f.name

    r = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio_data = r.record(source)

    try:
        text = r.recognize_google(audio_data, language="en-IN")
        st.success("🎧 Recognized Voice:")
        st.write(text)
    except:
        st.error("❌ Voice samajh nahi aayi")
        st.stop()

    query = text.lower()

    # =========================================================
    # 🧠 INTENT DETECTION
    # =========================================================
    ADD_KEYWORDS = ["add", "jod", "jodo", "insert", "new expense"]
    QUERY_KEYWORDS = ["dikhao", "batao", "show", "kitna", "list", "kam", "zyada", "tak", "barabar"]

    is_add = any(w in query for w in ADD_KEYWORDS)
    is_query = any(w in query for w in QUERY_KEYWORDS)

    # =========================================================
    # 🟢 ADD NEW EXPENSE
    # =========================================================
    def extract_new_expense(query, df):
        if "server" in query or "sarvar" in query:
            category = "server"
        elif "marketing" in query:
            category = "marketing"
        elif "office" in query:
            category = "office"
        else:
            return None

        nums = re.findall(r"\d+", query)
        if not nums:
            return None
        amount = int(nums[0])

        vendor = "Unknown"
        if "aws" in query:
            vendor = "AWS"
        elif "azure" in query:
            vendor = "Azure"
        elif "gcp" in query:
            vendor = "GCP"
        elif "google" in query:
            vendor = "Google"

        date = pd.Timestamp.today().normalize()
        return [date, category, amount, vendor]

    if is_add and not is_query:
        new_row = extract_new_expense(query, df)
        if new_row:
            df.loc[len(df)] = new_row
            df.to_csv("expenses.csv", index=False)
            st.success("✅ New expense added successfully")
            st.dataframe(df.tail(5))
            st.stop()

    # =========================================================
    # 🔵 QUERY EXPENSES
    # =========================================================

    # -------- CATEGORY --------
    category = None
    if "server" in query or "sarvar" in query:
        category = "server"
    elif "marketing" in query:
        category = "marketing"
    elif "office" in query:
        category = "office"

    # -------- VENDOR (NEW ADDITION) --------
    vendor = None
    if "aws" in query:
        vendor = "AWS"
    elif "azure" in query:
        vendor = "Azure"
    elif "gcp" in query:
        vendor = "GCP"
    elif "google" in query:
        vendor = "Google"

    # -------- AMOUNT --------
    nums = re.findall(r"\d+", query)
    amount = int(nums[0]) if nums else None

    # -------- OPERATOR --------
    amount_op = None
    if "se kam" in query or "kam" in query:
        amount_op = "<"
    elif "se zyada" in query or "zyada" in query or "upar" in query:
        amount_op = ">"
    elif "tak" in query:
        amount_op = "<="
    elif "ya zyada" in query or "kam se kam" in query:
        amount_op = ">="
    elif "barabar" in query or "equal" in query or "sirf" in query:
        amount_op = "=="

    # =========================================================
    # 🔍 FILTER
    # =========================================================
    result = df.copy()

    if category:
        result = result[result["category"] == category]

    if vendor:
        result = result[result["vendor"].str.lower() == vendor.lower()]

    if amount is not None and amount_op:
        if amount_op == "<":
            result = result[result["amount"] < amount]
        elif amount_op == ">":
            result = result[result["amount"] > amount]
        elif amount_op == "<=":
            result = result[result["amount"] <= amount]
        elif amount_op == ">=":
            result = result[result["amount"] >= amount]
        elif amount_op == "==":
            result = result[result["amount"] == amount]

    # =========================================================
    # 📊 OUTPUT
    # =========================================================
    st.subheader("📄 Filtered Result")
    st.dataframe(result)

    if result.empty:
        st.warning("No data found.")
        st.stop()

    # ================= GRAPH =================
    st.subheader("📈 Expense Trend Over Time")

    daily = result.groupby("date")["amount"].sum().reset_index()

    fig1, ax1 = plt.subplots()
    ax1.plot(daily["date"], daily["amount"], marker="o")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Amount")
    ax1.set_title("Expense Trend")
    plt.xticks(rotation=45)
    st.pyplot(fig1)
