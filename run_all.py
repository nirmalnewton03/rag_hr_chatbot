import os
import subprocess
import time
import signal
import sys
import atexit
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('runner.log'),
        logging.StreamHandler()
    ]
)

# Global variables for process management
processes = []

def cleanup():
    """Cleanup function to properly shut down all processes"""
    logging.info("Cleaning up processes...")
    
    # Terminate processes
    for process in processes:
        try:
            process.terminate()
            process.wait(timeout=5)  # Wait up to 5 seconds for graceful shutdown
        except subprocess.TimeoutExpired:
            process.kill()  # Force kill if graceful shutdown fails
        except Exception as e:
            logging.error(f"Error terminating process: {e}")

def signal_handler(signum, frame):
    """Handle termination signals"""
    logging.info(f"Received signal {signum}")
    cleanup()
    sys.exit(0)

# Register cleanup handlers
atexit.register(cleanup)
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Load configuration
from config import config

# Download NLTK data
try:
    logging.info("Setting up NLTK data...")
    from setup_nltk import download_nltk_data
    download_nltk_data()
except Exception as e:
    logging.error(f"Error downloading NLTK data: {e}")
    sys.exit(1)

# Start FastAPI server
try:
    logging.info("Starting FastAPI server...")
    fastapi_process = subprocess.Popen(
        [
            "python", "-m", "uvicorn",
            "app:app",
            "--host", config["FASTAPI_HOST"],
            "--port", str(config["FASTAPI_PORT"]),
            "--reload" if config["FASTAPI_RELOAD"] else "--no-reload"
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd="fastapi_folder"  # Specify the correct working directory
    )
    processes.append(fastapi_process)
    
    # Wait for FastAPI to start and check if process is still running
    time.sleep(5)
    if fastapi_process.poll() is not None:
        raise Exception("FastAPI server failed to start")
        
    # Set local API URL
    api_url = f"http://{config['FASTAPI_HOST']}:{config['FASTAPI_PORT']}/query"
    logging.info(f"FastAPI local URL: {api_url}")
    
except Exception as e:
    logging.error(f"Error during startup: {e}")
    cleanup()
    sys.exit(1)

# Run Streamlit app as subprocess
try:
    logging.info("Starting Streamlit server...")
    streamlit_process = subprocess.Popen(
        ["python", "-m", "streamlit", "run", "streamlit_app.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "FASTAPI_API_URL": api_url}
    )
    processes.append(streamlit_process)
    
    # Wait for Streamlit to start and check if process is still running
    time.sleep(5)
    if streamlit_process.poll() is not None:
        raise Exception("Streamlit server failed to start")
        
    streamlit_url = f"http://localhost:{config.get('STREAMLIT_PORT', 8501)}"
    logging.info(f"Streamlit local URL: {streamlit_url}")
    
except Exception as e:
    logging.error(f"Error during startup: {e}")
    cleanup()
    sys.exit(1)

# Monitor both processes
try:
    while True:
        if fastapi_process.poll() is not None:
            logging.error("FastAPI process terminated unexpectedly")
            break
        if streamlit_process.poll() is not None:
            logging.error("Streamlit process terminated unexpectedly")
            break
        time.sleep(1)
except KeyboardInterrupt:
    logging.info("Received shutdown signal")
finally:
    cleanup()
