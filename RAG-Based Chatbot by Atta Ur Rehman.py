# RAG-Based Chatbot by Atta Ur Rehman
# GitHub: https://github.com/IAtta56 
# Feel free to customize and use for your own projects!
# 
# SETUP INSTRUCTIONS:
# 1. Install required packages
# 2. Install Ollama and pull your preferred model (e.g., phi3, llama2, etc.), in this case: `ollama pull phi3`
# 3. Run with: streamlit run app.py

import speech_recognition as sr
import streamlit as st
import sqlite3
import os
import tempfile
import hashlib
import pandas as pd
import numpy as np
from openpyxl import load_workbook
import re
import fitz  # PyMuPDF
import pyttsx3
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain.chains import RetrievalQA
import base64

# ============ CONFIGURATION ============
# Change these settings to customize for your use case
APP_TITLE = "Atta's RAG Chatbot"  # Change to your app name
COMPANY_NAME = "Atta Ur Rehman's Solutions"  # Change to your company/name
BOT_DESCRIPTION = "Your intelligent document assistant"  # Change description
OLLAMA_MODEL = "phi3"  # Change to your preferred model (llama2, mistral, etc.)
# For offline embeddings, download model and change path below:
EMBEDDING_MODEL = "sentence-transformers/all-mpnet-base-v2"  # Online model
# EMBEDDING_MODEL = "/path/to/your/downloaded/model"  # Uncomment for offline

# ============ DATABASE INITIALIZATION ============
def init_db():
    conn = sqlite3.connect('chatbot.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password_hash TEXT NOT NULL,
                  is_admin BOOLEAN DEFAULT FALSE)''')
    c.execute('''CREATE TABLE IF NOT EXISTS documents
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  admin_id INTEGER,
                  file_name TEXT NOT NULL,
                  file_path TEXT NOT NULL,
                  upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(admin_id) REFERENCES users(id))''')
    # Create default admin (change password after first login!)
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        hashed_pw = hashlib.sha256("admin123".encode()).hexdigest()  # Change default password
        c.execute("INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, ?)",
                  ("admin", hashed_pw, True))
    conn.commit()
    conn.close()

init_db()

# ============ DATABASE FUNCTIONS ============
def get_db_connection():
    return sqlite3.connect('chatbot.db')

def authenticate_user(username, password):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT password_hash, is_admin FROM users WHERE username=?", (username,))
    result = c.fetchone()
    conn.close()
    if result:
        stored_hash, is_admin = result
        input_hash = hashlib.sha256(password.encode()).hexdigest()
        return input_hash == stored_hash, is_admin
    return False, False

def create_user(username, password):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", 
                 (username, hashed_pw))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# ============ FILE PROCESSING FUNCTIONS ============
def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def process_excel(file):
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            tmp.write(file.getvalue())
            tmp_path = tmp.name
        wb = load_workbook(tmp_path, data_only=True)
        all_data = []
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            if sheet.max_row <= 1 and sheet.max_column <= 1:
                continue
            data = [[clean_text(cell) for cell in row] for row in sheet.iter_rows(values_only=True)]
            df = pd.DataFrame(data)
            df.replace('', np.nan, inplace=True)
            df.dropna(how='all', inplace=True)
            df.dropna(axis=1, how='all', inplace=True)
            df['sheet_name'] = sheet_name
            all_data.append(df)
        os.unlink(tmp_path)
        return pd.concat(all_data, ignore_index=True)
    except Exception as e:
        st.error(f"Error processing Excel: {str(e)}")
        return None

def process_pdf(file):
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(file.getvalue())
            tmp_path = tmp.name
        doc = fitz.open(tmp_path)
        text = "\n".join([page.get_text() for page in doc])
        doc.close()
        os.unlink(tmp_path)
        return [text.strip()]
    except Exception as e:
        st.error(f"PDF processing error: {e}")
        return []

def process_txt(file):
    try:
        text = file.read().decode("utf-8")
        return [text.strip()]
    except Exception as e:
        st.error(f"Text file error: {e}")
        return []

def extract_text_from_dataframe(df):
    text_chunks = []
    for sheet_name, group in df.groupby('sheet_name'):
        sheet_text = f"Sheet: {sheet_name}\n\n"
        for _, row in group.iterrows():
            row_text = " | ".join(str(cell) for cell in row if str(cell) != 'nan' and str(cell) != sheet_name)
            if row_text.strip():
                sheet_text += row_text + "\n"
        if sheet_text.strip():
            text_chunks.append(sheet_text)
    return text_chunks

def create_vector_store(texts):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,  # Adjust chunk size as needed
        chunk_overlap=200  # Adjust overlap as needed
    )
    docs = splitter.create_documents(texts)
    
    # Use online embeddings (recommended) or change to local path
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"}  # Change to "cuda" if you have GPU
    )
    return FAISS.from_documents(docs, embeddings)

# ============ TEXT-TO-SPEECH FUNCTION ============
def speak_text(response_text):
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 180)  # Adjust speech rate as needed
        engine.say(response_text)
        engine.runAndWait()
    except Exception as e:
        st.warning(f"Audio playback failed: {e}")

# ============ STREAMLIT UI CONFIGURATION ============
st.set_page_config(
    page_title=APP_TITLE, 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Customize colors and styling here
st.markdown("""
<style>
    /* Main app styling - Customize colors here */
    .stApp {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        color: #000000;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    
    /* Hide default elements */
    #MainMenu, footer, header {visibility: hidden;}
    
    /* Sidebar styling */
    .css-1d391kg {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-right: 1px solid rgba(0, 51, 102, 0.1);
        padding-top: 2rem;
    }
    
    /* Main content area */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 20px;
    }
    
    /* Card styling */
    .card {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(15px);
        border-radius: 20px;
        padding: 25px;
        margin-bottom: 20px;
        border: 1px solid rgba(0, 51, 102, 0.1);
        box-shadow: 0 8px 32px rgba(0, 51, 102, 0.1);
        transition: all 0.3s ease;
    }
    
    .card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 40px rgba(0, 51, 102, 0.15);
    }
    
    /* Title styling - Change colors here */
    h1 {
        color: #003366;  /* Change primary color */
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 1.5rem;
        text-align: center;
    }
    
    h2 {
        color: #003366;  /* Change primary color */
        font-size: 1.8rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }
    
    h3 {
        color: #003366;  /* Change primary color */
        font-size: 1.4rem;
        font-weight: 600;
        margin-bottom: 0.8rem;
    }
    
    p, div, span, label {
        color: #333333 !important;
    }
    
    /* Button styling - Customize button colors */
    .stButton > button {
        background: linear-gradient(135deg, #003366, #0055a4);  /* Change button gradient */
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.8rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 20px rgba(0, 51, 102, 0.3);
        width: 100%;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #0055a4, #0077cc);  /* Change hover gradient */
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(0, 51, 102, 0.4);
    }
    
    /* Input styling */
    .stTextInput > div > div > input {
        background: rgba(255, 255, 255, 0.9);
        color: #333333;
        border: 2px solid rgba(0, 51, 102, 0.2);
        border-radius: 12px;
        padding: 12px 18px;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #003366;  /* Change focus color */
        box-shadow: 0 0 0 3px rgba(0, 51, 102, 0.2);
    }
    
    /* Chat message styling */
    .chat-message {
        display: flex;
        margin-bottom: 25px;
        animation: fadeInUp 0.6s ease-out;
    }
    
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .avatar {
        width: 50px;
        height: 50px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-right: 18px;
        flex-shrink: 0;
        font-size: 1.3rem;
        font-weight: bold;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }
    
    .user-avatar {
        background: linear-gradient(135deg, #003366, #0055a4);  /* Change user avatar colors */
        color: white;
    }
    
    .bot-avatar {
        background: linear-gradient(135deg, #0055a4, #0077cc);  /* Change bot avatar colors */
        color: white;
    }
    
    .message {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-radius: 18px;
        padding: 18px 24px;
        max-width: 75%;
        position: relative;
        border: 1px solid rgba(0, 51, 102, 0.1);
        color: #333333;
        font-size: 1rem;
        line-height: 1.6;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    }
    
    .user-message {
        background: linear-gradient(135deg, rgba(0, 51, 102, 0.1), rgba(255, 255, 255, 0.9));
        border-bottom-right-radius: 6px;
        margin-left: auto;
        border-left: 3px solid #003366;  /* Change user message accent */
    }
    
    .bot-message {
        background: linear-gradient(135deg, rgba(0, 85, 164, 0.08), rgba(255, 255, 255, 0.95));
        border-bottom-left-radius: 6px;
        border-left: 3px solid #0055a4;  /* Change bot message accent */
    }
    
    /* Audio button styling */
    .audio-btn {
        background: linear-gradient(135deg, #003366, #0055a4);  /* Change audio button colors */
        color: white;
        border: none;
        border-radius: 25px;
        padding: 8px 16px;
        font-size: 0.85rem;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 3px 12px rgba(0, 51, 102, 0.3);
        margin-top: 12px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        text-decoration: none;
        outline: none;
    }
    
    .audio-btn:hover {
        transform: translateY(-2px);
        background: linear-gradient(135deg, #0055a4, #0077cc);
        box-shadow: 0 6px 18px rgba(0, 51, 102, 0.4);
    }
    
    /* Welcome card */
    .welcome-card {
        background: linear-gradient(135deg, rgba(0, 51, 102, 0.05), rgba(255, 255, 255, 0.95));
        backdrop-filter: blur(20px);
        border-radius: 24px;
        padding: 3rem;
        text-align: center;
        border: 1px solid rgba(0, 51, 102, 0.1);
        box-shadow: 0 12px 40px rgba(0, 51, 102, 0.1);
    }
    
    /* File uploader */
    .stFileUploader {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 25px;
        border: 2px dashed rgba(0, 51, 102, 0.3);
        margin-bottom: 20px;
    }
    
    /* Responsive design */
    @media (max-width: 768px) {
        h1 { font-size: 2rem; }
        .message { max-width: 85%; }
        .card { padding: 20px; margin-bottom: 15px; }
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'authenticated' not in st.session_state: 
    st.session_state.authenticated = False
if 'is_admin' not in st.session_state: 
    st.session_state.is_admin = False
if 'username' not in st.session_state: 
    st.session_state.username = None
if 'vectorstore' not in st.session_state: 
    st.session_state.vectorstore = None
if 'messages' not in st.session_state: 
    st.session_state.messages = []

# ============ AUTHENTICATION SCREEN ============
if not st.session_state.authenticated:
    st.markdown(f"""
    <div class="card">
        <h1>{APP_TITLE}</h1>
        <p style="text-align: center; font-size: 1.2rem; margin-bottom: 2rem;">
            {BOT_DESCRIPTION} - Created by Atta Ur Rehman
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Login", "Sign Up"])
    
    with tab1:
        with st.form("login_form"):
            st.markdown("### Welcome Back")
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                login_button = st.form_submit_button("Login")
            
            if login_button:
                authenticated, is_admin = authenticate_user(username, password)
                if authenticated:
                    st.session_state.authenticated = True
                    st.session_state.is_admin = is_admin
                    st.session_state.username = username
                    st.success("✅ Login successful! Redirecting...")
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials. Please try again.")
    
    with tab2:
        with st.form("signup_form"):
            st.markdown("### Create Account")
            new_username = st.text_input("Choose Username", placeholder="Pick a unique username")
            new_password = st.text_input("Choose Password", type="password", placeholder="Create a strong password")
            confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                signup_button = st.form_submit_button("Create Account")
            
            if signup_button:
                if new_password == confirm_password:
                    if create_user(new_username, new_password):
                        st.success("✅ Account created successfully! Please login.")
                    else:
                        st.error("❌ Username already exists. Please choose another.")
                else:
                    st.error("❌ Passwords don't match. Please try again.")
    
    st.stop()

# ============ ADMIN DASHBOARD ============
if st.session_state.is_admin:
    st.sidebar.markdown(f"""
    <div class="card">
        <h2>🔧 Admin Dashboard</h2>
        <p style="margin-bottom: 1rem;">Welcome, <strong>{st.session_state.username}</strong></p>
        <p style="font-size: 0.9rem; color: #666;">Built by Atta Ur Rehman</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.sidebar.button("Logout"):
        st.session_state.authenticated = False
        st.session_state.is_admin = False
        st.session_state.username = None
        st.rerun()
    
    st.markdown("""
    <div class="card">
        <h2>📚 Knowledge Base Management</h2>
        <p>Upload your documents to create the chatbot's knowledge base</p>
    </div>
    """, unsafe_allow_html=True)
    
    # File upload section - Add your documents here
    uploaded_files = st.file_uploader(
        "Upload Your Documents", 
        type=["xlsx", "pdf", "txt"], 
        accept_multiple_files=True,
        help="Supported formats: Excel (.xlsx), PDF (.pdf), Text (.txt)"
    )
    
    if st.button("⚡ Process Files", disabled=not uploaded_files):
        with st.spinner("Processing your files..."):
            try:
                all_texts = []
                progress_text = st.empty()
                
                for i, file in enumerate(uploaded_files):
                    progress_text.text(f"Processing {file.name}...")
                    
                    if file.name.endswith(".xlsx"):
                        df = process_excel(file)
                        if df is not None:
                            all_texts.extend(extract_text_from_dataframe(df))
                    elif file.name.endswith(".pdf"):
                        all_texts.extend(process_pdf(file))
                    elif file.name.endswith(".txt"):
                        all_texts.extend(process_txt(file))
                
                if all_texts:
                    st.session_state.vectorstore = create_vector_store(all_texts)
                    st.success("✅ Files processed successfully! Knowledge base updated.")
                    st.balloons()
                else:
                    st.warning("⚠️ No valid content found in uploaded files.")
                    
            except Exception as e:
                st.error(f"❌ Error processing files: {str(e)}")
    
    if st.session_state.vectorstore:
        st.success("✅ Knowledge base is active and ready!")
    else:
        st.info("ℹ️ No knowledge base loaded. Upload files to get started.")
    
    st.stop()

# ============ USER CHAT INTERFACE ============
st.sidebar.markdown(f"""
<div class="card">
    <h2>👋 Welcome</h2>
    <p style="margin-bottom: 1rem;">Hello, <strong>{st.session_state.username}</strong></p>
    <p style="font-size: 0.8rem; color: #666;">Powered by Atta Ur Rehman's RAG System</p>
</div>
""", unsafe_allow_html=True)

if st.sidebar.button("🚪 Logout"):
    st.session_state.authenticated = False
    st.session_state.username = None
    st.session_state.messages = []
    st.rerun()

st.markdown(f"""
<div class="card">
    <h1>💬 {COMPANY_NAME} Assistant</h1>
    <p style="text-align: center; font-size: 1.1rem;">
        {BOT_DESCRIPTION}
    </p>
</div>
""", unsafe_allow_html=True)

# Chat container
chat_container = st.container()
with chat_container:
    if st.session_state.messages:
        for i, message in enumerate(st.session_state.messages):
            if message["role"] == "user":
                st.markdown(f"""
                <div class="chat-message">
                    <div class="avatar user-avatar">👤</div>
                    <div class="message user-message">{message["content"]}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-message">
                    <div class="avatar bot-avatar">🤖</div>
                    <div>
                        <div class="message bot-message">{message["content"]}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Audio button for each bot response
                if st.button("🔊 Play Audio", key=f"audio_{i}"):
                    speak_text(message["content"])
    else:
        st.markdown("""
        <div class="welcome-card">
            <h3 style="color: #003366; font-size: 1.8rem; margin-bottom: 1rem;">👋 Hello there!</h3>
            <p style="font-size: 1.2rem; margin-bottom: 1.5rem; color: #555555;">
                I'm your intelligent assistant. How can I help you today?
            </p>
            <p style="color: #777777; font-size: 1rem;">
                Ask me anything from the uploaded knowledge base!
            </p>
        </div>
        """, unsafe_allow_html=True)

# Input area
st.markdown("""
<div class="card">
    <h3>💬 Send a Message</h3>
</div>
""", unsafe_allow_html=True)

# Create columns for input and buttons
col1, col2, col3 = st.columns([3, 1, 1])

# Text input
with col1:
    user_input = st.text_input("Type your message here...", key="user_input_text", label_visibility="collapsed")

# Voice button
with col2:
    voice_button = st.button("🎤 Use Voice", key="voice_button")

# Send button
with col3:
    send_button = st.button("Send", key="send_button")

# Process voice input
if voice_button:
    with st.spinner("Listening..."):
        try:
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=1)
                audio = recognizer.listen(source, timeout=5)
                voice_text = recognizer.recognize_google(audio)
                st.success(f"✅ Recorded: {voice_text}")
                
                # Process the voice message
                st.session_state.messages.append({"role": "user", "content": voice_text})
                
                with st.spinner("Thinking..."):
                    if st.session_state.vectorstore:
                        try:
                            llm = Ollama(model=OLLAMA_MODEL)  # Use configured model
                            
                            # Customize this prompt template for your use case
                            template = PromptTemplate.from_template("""
Context: {context}
Question: {question}

You are a helpful assistant. Answer questions using the provided context.
If the question is not covered in the context, politely say:
"I can only help with information from my knowledge base. Please contact support for other queries."

Answer:""")
                            
                            qa = RetrievalQA.from_chain_type(
                                llm,
                                retriever=st.session_state.vectorstore.as_retriever(search_kwargs={"k": 3}),
                                chain_type_kwargs={"prompt": template}
                            )
                            result = qa({"query": voice_text})
                            response = result["result"]
                        except Exception as e:
                            response = f"Error: {str(e)}"
                    else:
                        response = "Please wait for admin to upload documents first."
                
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()
                
        except sr.UnknownValueError:
            st.warning("⚠️ Could not understand audio. Please try again.")
        except sr.RequestError as e:
            st.error(f"❌ Speech recognition error: {e}")
        except Exception as e:
            st.error(f"❌ Microphone error: {e}")

# Process text input
if send_button and user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    with st.spinner("Thinking..."):
        if st.session_state.vectorstore:
            try:
                llm = Ollama(model=OLLAMA_MODEL)  # Use configured model
                
                # Customize this prompt template for your specific use case
                template = PromptTemplate.from_template("""
Context: {context}
Question: {question}

You are a helpful assistant. Answer questions using the provided context.
If the question is not covered in the context, politely say:
"I can only help with information from my knowledge base. Please contact support for other queries."

Answer:""")
                
                qa = RetrievalQA.from_chain_type(
                    llm,
                    retriever=st.session_state.vectorstore.as_retriever(search_kwargs={"k": 3}),
                    chain_type_kwargs={"prompt": template}
                )
                result = qa({"query": user_input})
                response = result["result"]
            except Exception as e:
                response = f"Error: {str(e)}"
        else:
            response = "Please wait for admin to upload documents first."
    
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()

# Footer
st.markdown("""
<div style="text-align: center; padding: 2rem; color: #666;">
    <p>Built with ❤️ by Atta Ur Rehman | Powered by LangChain & Streamlit</p>
    <p style="font-size: 0.8rem;">Feel free to customize this code for your own projects!</p>
</div>
""", unsafe_allow_html=True)