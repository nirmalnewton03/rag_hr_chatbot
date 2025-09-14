# Local Setup Guide for RAG HR Chatbot

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Groq API key

## Step-by-Step Setup Instructions

1. **Create and activate a virtual environment**

```powershell
# Create a new virtual environment
python -m venv venv

# Activate the virtual environment
.\venv\Scripts\Activate.ps1
```

2. **Install the required packages**

```powershell
# Install all required packages
pip install -r requirements.txt
```

3. **Set up environment variables**
   - Copy the `.env.example` file to `.env`
   - Add your Groq API key to the `.env` file
   ```powershell
   # Copy the example environment file
   copy .env.example .env
   
   # Edit .env and add your GROQ_API_KEY
   ```

4. **Run the application**

```powershell
# Run the main application script
python run_all.py
```

## Accessing the Application

Once running, you can access:
- FastAPI backend at: http://localhost:8000
- Streamlit frontend at: http://localhost:8501

## Usage

1. Open your web browser and navigate to http://localhost:8501
2. Type your HR-related question in the input box
3. Click "Submit" to get an answer
4. The response will include:
   - Answer to your question
   - Sources from the HR documentation

## Troubleshooting

1. **Port Already in Use**
   - If port 8000 or 8501 is already in use, modify the ports in the `.env` file

2. **Python Command Not Found**
   - Ensure Python is installed and added to your system's PATH
   - Try using `python3` instead of `python` if needed

3. **Package Installation Errors**
   - Try updating pip: `python -m pip install --upgrade pip`
   - Install packages one by one if there are conflicts

4. **Virtual Environment Issues**
   - If you can't activate the virtual environment, try:
     ```powershell
     Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
     ```

5. **Application Errors**
   - Check the log files:
     - `runner.log` for application logs
     - `app.log` for API logs

## Shutting Down

To stop the application:
1. Press Ctrl+C in the terminal where run_all.py is running
2. The application will automatically clean up and shut down all processes