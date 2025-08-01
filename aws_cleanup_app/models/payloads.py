import json
import time
import datetime
from pathlib import Path
from flask import current_app
from aws_cleanup_app.models.credentials import get_credential_by_name, get_aws_credentials

def generate_task_id(catalog, arn):
    """Generate a default Task ID using catalog and ARN"""
    now = datetime.datetime.now()
    timestamp = now.strftime('%m-%d-%H')
    random_part = str(int(time.time()) % 100000).zfill(5)
    
    # Use exactly "testlab" as the prefix instead of the catalog code
    return f"testlab-{timestamp}-{random_part}-{arn}"

def normalize_catalog_name(catalog):
    """Normalize catalog name to ensure it only has one aws. prefix"""
    # Remove any duplicate aws. prefixes
    if catalog.startswith("aws.aws."):
        return catalog.replace("aws.aws.", "aws.")
    # Ensure catalog has aws. prefix
    elif not catalog.startswith("aws."):
        return f"aws.{catalog}"
    return catalog

def sanitize_payload_for_display(payload_dict):
    """Clean sensitive data from payload before displaying it"""
    if isinstance(payload_dict, dict):
        # Create a deep copy to avoid modifying the original
        sanitized = json.loads(json.dumps(payload_dict))
        
        # Mask AWS credentials in Cloud section
        if "Cloud" in sanitized:
            if "AccessKeyID" in sanitized["Cloud"]:
                key = sanitized["Cloud"]["AccessKeyID"]
                if key and len(key) > 8:
                    sanitized["Cloud"]["AccessKeyID"] = key[:4] + '*' * (len(key) - 8) + key[-4:]
                else:
                    sanitized["Cloud"]["AccessKeyID"] = "********"
            
            if "SecretAccessKey" in sanitized["Cloud"]:
                sanitized["Cloud"]["SecretAccessKey"] = "********************"
        
        return sanitized
    return payload_dict

def get_default_payload(catalog="aws.Account", arn="886436947624", credential_name=None, sanitize=True):
    """Returns the default cleanup payload for the specified catalog and ARN"""
    # Normalize catalog name to prevent duplicated aws. prefix
    catalog = normalize_catalog_name(catalog)
    
    # Generate default Task ID
    task_id = generate_task_id(catalog, arn)
    
    # Get credentials
    cred = None
    if credential_name:
        cred = get_credential_by_name(credential_name)
    else:
        # Find default credentials
        creds = get_aws_credentials()
        cred = next((c for c in creds if c.get("default", False)), creds[0] if creds else None)
    
    # Set access key and secret key
    access_key = cred["access_key"] if cred else current_app.config.get('DEFAULT_ACCESS_KEY')
    secret_key = cred["secret_key"] if cred else current_app.config.get('DEFAULT_SECRET_KEY')
    
    # Generate payload with exact structure matching the required format
    payload = {
        "WarpHeader":{
            "TaskType": "Cleanup", 
            "TaskID": task_id,
            "SchemaVersion": "1.0",
            "AccessID": "09d5a52d-8a90-4c18-a685-753a7f9eea27 ", # Note space after the ID
            "CallbackURL": "https://warp.nuvepro.com/warp/nullpost.cgi",
            "UserName": "labuser@nuvepro.com",
            "UserID": arn,
            "CatalogID": "22B01915-E1C5-4CEB-A8C3-9B03FD8203C6",
            "CatalogName": catalog
        }, 
        "Cloud":{
            "Name": "AMAZON", 
            "AccessKeyID": access_key,
            "SecretAccessKey": secret_key,
            "AccountARN": arn,
            "RoleName": "nl-admin-dont-del",
            "Location": "us-east-1"
        }, 
        "Elements": {
            "AWSAccount": {} # Always use "AWSAccount" as the key regardless of catalog
        }
    }
    
    # For Account catalog, add regions
    if True: # Always add the regions regardless of catalog for consistent format
        regions = [
            "ap-northeast-1", "ap-northeast-2", "ap-south-1", "ap-southeast-1", 
            "ap-southeast-2", "ca-central-1", "eu-central-1", "eu-north-1", 
            "eu-west-1", "eu-west-2", "eu-west-3", "us-west-1", "us-west-2", 
            "us-east-1", "us-east-2"
        ]
        
        for i, region in enumerate(regions):
            id_num = i + 1
            payload["Elements"]["AWSAccount"][f"#ID{id_num}"] = {
                "Name": "DeleteResource",
                "Type": "ALL",
                "Action": "Cleanup",
                "Region": region,
                "IgnoreErrors": "False"
            }
    
    # Use custom JSON formatting to match the example exactly
    payload_dict = payload  # The actual payload dict before serialization
    
    # If sanitize is True, return a sanitized version for display
    if sanitize:
        displayable_payload = sanitize_payload_for_display(payload_dict)
        return json.dumps(displayable_payload, indent=4)
    
    # Return the original payload with real credentials for actual API calls
    return json.dumps(payload_dict, indent=4)
