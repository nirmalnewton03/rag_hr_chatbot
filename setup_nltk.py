import nltk
import os

def download_nltk_data():
    """Download required NLTK data"""
    print("Downloading required NLTK data...")
    
    # Create nltk_data directory in the project folder
    project_nltk_data = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nltk_data')
    os.environ['NLTK_DATA'] = project_nltk_data
    
    # Create directory if it doesn't exist
    os.makedirs(project_nltk_data, exist_ok=True)
    
    # Download required NLTK data
    nltk.download('punkt', download_dir=project_nltk_data)
    
    print("NLTK data download complete!")

if __name__ == "__main__":
    download_nltk_data()