import os
import secrets
from pathlib import Path

class Config:
    # Generate a random secret key for session
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(16)
    
    # Base directory for the application
    BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # Path to wcliaccount.py
    WCLIACCOUNT_PATH = BASE_DIR / "Engine" / "wcli" / "wcliaccount.py"
    
    # File to store AWS account ARNs
    ARN_FILE = BASE_DIR / "aws_arns.json"
    
    # File to store AWS credentials
    CREDS_FILE = BASE_DIR / "aws_creds.json"
    
    # API endpoint 
    DEFAULT_API_ENDPOINT = "https://81urti13zk.execute-api.us-east-1.amazonaws.com/production/WarpServer"
    
    # Default AWS credentials (use environment variables)
    DEFAULT_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID", "")
    DEFAULT_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    DEFAULT_ARN = "886436947624"

    # Database configuration for logs
    DB_CONFIG = {
        'host': '3.92.240.213',
        'database': 'warpdb',
        'user': 'warpuser',
        'password': 'Welcome123$'
    }
    
    # File to store recent task IDs
    TASK_HISTORY_FILE = BASE_DIR / "task_history.json"
