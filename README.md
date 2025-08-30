Author: Atta Ur Rehman

GitHub: IAtta56

A fully functional Retrieval-Augmented Generation (RAG) chatbot built with Streamlit and LangChain.
This chatbot allows you to upload documents (Excel, PDF, TXT), build a knowledge base, and chat with it using advanced AI models such as OpenAI GPT, Anthropic Claude, and Groq Llama.

It is designed to be open-source and customizable, so you can deploy it for your own business or customers.

✨ Features

Bring your own API keys (OpenAI, Anthropic, Groq)

Upload and process Excel, PDF, and TXT files

Build a FAISS-based knowledge base with HuggingFace embeddings

Modern Streamlit chat UI

Admin dashboard to upload docs & manage API keys

User authentication system (admin & signup/login)

Voice input support (speech recognition)

AI text-to-speech replies

Deployable on local machine, Colab, or cloud servers

📦 Installation

Clone the Repository
git clone https://github.com/IAtta56/RAG-Chatbot.git

cd RAG-Chatbot

Alternatively, paste keys in the Admin Dashboard after login.

Run the App
streamlit run app.py

If running on Colab or remote, expose it with cloudflared:
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
 -O /usr/local/bin/cloudflared
!chmod +x /usr/local/bin/cloudflared
!cloudflared tunnel --url http://localhost:8501

⚡ Usage

Login as admin:

Username: admin

Password: admin123 (change after first login)

Upload documents (Excel, PDF, TXT).

Configure your API keys in the Admin Dashboard.

Select your preferred provider and model (e.g., GPT-4o, Claude Sonnet, Llama-3.1-70B).

Start chatting — The bot will answer using your uploaded documents.

🛡️ Security Notes

API keys are not hardcoded in this repo — you must provide your own.

Do not commit .env or chatbot.db to GitHub (already in .gitignore).

If you previously stored keys in the DB, rotate them.

For production:

Use a stronger DB (Postgres/MySQL)

Store secrets in environment variables or a secret manager

Run with HTTPS

📂 Project Structure

RAG-Chatbot/
│── app.py # Main Streamlit app
│── requirements.txt # Dependencies
│── .env.example # Example env file
│── .gitignore # Ignore DB & secrets
│── README.md # Documentation

🚀 Roadmap

Add Dockerfile for easy deployment

Add multi-tenant mode for SaaS use

Add analytics (chat logs, usage stats)

REST API endpoints for chatbot responses

👨‍💻 Author

Built with ❤️ by Atta Ur Rehman

GitHub: IAtta56

LinkedIn: iamatta

📜 License

This project is open-source and available under the MIT License.
Feel free to fork, customize, and use it for your own projects.
