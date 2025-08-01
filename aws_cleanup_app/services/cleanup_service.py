import json
import subprocess
import requests
from pathlib import Path
from flask import current_app
from aws_cleanup_app.models.credentials import get_credential_by_name, get_aws_credentials
from aws_cleanup_app.models.activity_logger import get_activity_logger

def run_local_cleanup(catalog, arn, credential_name=None):
    """Run AWS cleanup using wcliaccount.py"""
    wcliaccount_path = current_app.config['WCLIACCOUNT_PATH']
    
    if not wcliaccount_path.exists():
        error_msg = f"Error: Could not find wcliaccount.py at {wcliaccount_path}"
        get_activity_logger().log_aws_cleanup_activity(
            catalog=catalog,
            master_arn=arn,
            credential_name=credential_name,
            success=False,
            error_message=error_msg
        )
        return False, error_msg
    
    # Get credentials
    cred = None
    if credential_name:
        cred = get_credential_by_name(credential_name)
    else:
        # Find default credentials
        creds = get_aws_credentials()
        cred = next((c for c in creds if c.get("default", False)), creds[0] if creds else None)
    
    # Create a temporary JSON file with ARN and credential information
    temp_config = {
        "AccountARN": arn,
        "AccessKeyID": cred["access_key"] if cred else current_app.config.get('DEFAULT_ACCESS_KEY'),
        "SecretAccessKey": cred["secret_key"] if cred else current_app.config.get('DEFAULT_SECRET_KEY'),
    }
    
    temp_config_file = current_app.config['BASE_DIR'] / "temp_config.json"
    
    with open(temp_config_file, 'w') as f:
        json.dump(temp_config, f)
    
    try:
        command = [
            "python",
            str(wcliaccount_path),
            "-c", catalog,
            "-a", "Cleanup",
            "-v", "3"
        ]
        
        if arn:  # Add config file parameter if ARN is provided
            command.extend(["-f", str(temp_config_file)])
        
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )
        
        # Clean up temp file
        if temp_config_file.exists():
            temp_config_file.unlink()
        
        # Log successful cleanup activity
        get_activity_logger().log_aws_cleanup_activity(
            catalog=catalog,
            master_arn=arn,
            credential_name=credential_name,
            success=True
        )
        
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        # Clean up temp file
        if temp_config_file.exists():
            temp_config_file.unlink()
            
        error_output = f"Error Code: {e.returncode}\n\nSTDOUT:\n{e.stdout}\n\nSTDERR:\n{e.stderr}"
        
        # Log failed cleanup activity
        get_activity_logger().log_aws_cleanup_activity(
            catalog=catalog,
            master_arn=arn,
            credential_name=credential_name,
            success=False,
            error_message=error_output
        )
        
        return False, error_output

def run_api_cleanup(api_endpoint, json_payload, task_id, credential_name=None):
    """Run AWS cleanup using the API endpoint"""
    try:
        # Validate and update JSON
        payload_dict = json.loads(json_payload)
        
        # Extract ARN and catalog information for logging
        catalog = payload_dict.get("WarpHeader", {}).get("Catalog", "Unknown")
        arn = payload_dict.get("Cloud", {}).get("AccountARN", "Unknown")
        
        # Set Task ID if provided
        if task_id and "WarpHeader" in payload_dict:
            payload_dict["WarpHeader"]["TaskID"] = task_id
        
        # Update credentials if provided
        if credential_name:
            cred = get_credential_by_name(credential_name)
            if cred and "Cloud" in payload_dict:
                payload_dict["Cloud"]["AccessKeyID"] = cred["access_key"]
                payload_dict["Cloud"]["SecretAccessKey"] = cred["secret_key"]
        
        # Convert back to JSON string
        json_payload = json.dumps(payload_dict)
        
        # Send request to API
        headers = {'Content-Type': 'application/json'}
        response = requests.post(api_endpoint, data=json_payload, headers=headers)
        
        # Try to format JSON response if possible
        try:
            formatted_response = json.dumps(response.json(), indent=4)
        except:
            formatted_response = response.text
        
        # Create result message including credential used
        cred_info = f"Credential: {credential_name}" if credential_name else ""
        result_message = f"Status Code: {response.status_code}\nTask ID: {task_id}\n{cred_info}\n\nResponse:\n{formatted_response}"
        
        # Log API cleanup activity
        success = response.status_code >= 200 and response.status_code < 300
        get_activity_logger().log_aws_cleanup_activity(
            catalog=catalog,
            master_arn=arn,
            credential_name=credential_name,
            success=success,
            error_message=None if success else f"HTTP {response.status_code}: {response.text}",
            task_id=task_id
        )
        
        if success:
            return True, result_message
        else:
            return False, result_message
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON: {str(e)}"
        
        # Log failed API cleanup activity
        get_activity_logger().log_aws_cleanup_activity(
            catalog="Unknown",
            master_arn="Unknown",
            credential_name=credential_name,
            success=False,
            error_message=error_msg,
            task_id=task_id
        )
        
        return False, error_msg
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        
        # Log failed API cleanup activity
        get_activity_logger().log_aws_cleanup_activity(
            catalog="Unknown",
            master_arn="Unknown",
            credential_name=credential_name,
            success=False,
            error_message=error_msg,
            task_id=task_id
        )
        
        return False, error_msg
