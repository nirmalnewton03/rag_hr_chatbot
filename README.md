# RAG HR Chatbot

A chatbot that uses Retrieval-Augmented Generation (RAG) to answer HR policy questions using your organization's HR documentation.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- ngrok account (for public access)
- Groq API key

## Setup Instructions

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd rag_hr_chatbot
   ```

2. **Set Up Virtual Environment**
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate

   # Linux/Mac
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**
   ```bash
   # Copy the example environment file
   cp .env.example .env

   # Edit .env file with your configurations
   # Particularly important:
   # - Set your GROQ_API_KEY
   # - Adjust other settings if needed
   ```

5. **Prepare HR Documentation**
   - Place your HR policy PDF in the `fastapi_folder` directory
   - The application will use this to create embeddings and the FAISS index

## Running the Application

1. **Start the Application**
   ```bash
   python run_all.py
   ```
   This will:
   - Start the FastAPI backend server
   - Create ngrok tunnels for both FastAPI and Streamlit
   - Launch the Streamlit frontend

2. **Access the Application**
   - The script will output two URLs:
     - FastAPI public URL: Used by the application internally
     - Streamlit public URL: Use this to access the chatbot interface

## Usage

1. Open the Streamlit URL in your web browser
2. Type your HR-related question in the input box
3. Click "Submit" to get an answer
4. The response will include:
   - Answer to your question
   - Sources from the HR documentation

## Features

- RAG-based question answering
- Chat history tracking
- Source attribution for answers
- Rate limiting to prevent abuse
- Proper error handling and logging

## Project Structure

```
rag_hr_chatbot/
├── config.py               # Configuration management
├── run_all.py             # Main script to run all services
├── streamlit_app.py       # Frontend UI
├── requirements.txt       # Python dependencies
├── .env                  # Environment variables
└── fastapi_folder/
    ├── app.py            # FastAPI backend
    ├── faiss_index.bin   # FAISS index for embeddings
    └── hr_policy_chunks.json  # Processed HR policy chunks
```

## Troubleshooting

1. **Services Not Starting**
   - Check if ports 8000 and 8501 are available
   - Verify all dependencies are installed
   - Check the log files for errors

2. **ngrok Issues**
   - Ensure ngrok is properly authenticated
   - Check if you have active tunnels using `ngrok list`

3. **API Not Responding**
   - Verify GROQ_API_KEY is set correctly
   - Check the API rate limits
   - Look for errors in the log files

## Logs

The application creates two log files:
- `runner.log`: For the main application process
- `app.log`: For the FastAPI backend

Check these files for debugging if you encounter issues.

## Shutdown

To properly shut down the application:
- Press Ctrl+C in the terminal where run_all.py is running
- The application will automatically:
  - Close ngrok tunnels
  - Terminate all processes
  - Clean up resources

## Security Notes

- Keep your .env file secure and never commit it to version control
- The application uses rate limiting to prevent abuse
- All API requests are logged for monitoring

## License

[Add your license information here]