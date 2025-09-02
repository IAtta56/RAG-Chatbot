# RAG-Based Chatbot Setup Manual

## Prerequisites
1. Python 3.8 or higher installed on your system
2. Git (optional, for version control)
3. Ollama installed on your system (for the language model)

## Installation Steps

1. **Create and activate a virtual environment** (recommended)
   ```powershell
   # Create a virtual environment
   python -m venv venv

   # Activate the virtual environment
   .\venv\Scripts\activate
   ```

2. **Install Required Packages**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Install and Setup Ollama**
   - Download Ollama from: https://ollama.ai/download
   - Install Ollama following the installation instructions for your operating system
   - Pull the phi3 model (or your preferred model):
     ```powershell
     ollama pull phi3
     ```

4. **Database Setup**
   - The application will automatically create a SQLite database on first run
   - Default admin credentials:
     - Username: admin
     - Password: admin123
   - **Important**: Change the default admin password after first login!

## Configuration Options (Optional)
You can customize the following settings in the Python file:
- `APP_TITLE`: Change the application title
- `COMPANY_NAME`: Set your company or organization name
- `BOT_DESCRIPTION`: Modify the chatbot description
- `OLLAMA_MODEL`: Change to a different model (e.g., "llama2", "mistral")
- `EMBEDDING_MODEL`: Change the embedding model if needed

## Running the Application
1. Ensure your virtual environment is activated
2. Run the application using Streamlit:
   ```powershell
   streamlit run "RAG-Based Chatbot by Atta Ur Rehman.py"
   ```
3. The application will open in your default web browser

## Features
- Document processing support for:
  - PDF files
  - Excel spreadsheets (.xlsx)
  - Text files (.txt)
- Text-to-speech capabilities
- Speech-to-text input
- Secure user authentication
- Admin panel for document management
- RAG (Retrieval Augmented Generation) for accurate responses

## Security Notes
- Change the default admin password immediately after first login
- Keep your database file (chatbot.db) secure
- Regularly backup your database and documents

## Troubleshooting
1. If you encounter GPU-related errors, ensure the code is using CPU:
   - Check the `device` parameter in the HuggingFaceEmbeddings configuration
   - Default is set to "cpu", change to "cuda" only if you have a compatible GPU

2. If text-to-speech doesn't work:
   - Ensure you have the appropriate audio drivers installed
   - Check if pyttsx3 is properly installed

3. For embedding model issues:
   - Ensure you have stable internet connection for online models
   - Consider downloading the model locally for offline use

## Support
For issues and questions, please visit:
https://github.com/IAtta56

## License
This project is available for customization and use in your own projects.
Created by Atta Ur Rehman.
