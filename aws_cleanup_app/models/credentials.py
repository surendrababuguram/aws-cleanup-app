import json
import base64
from pathlib import Path
from flask import current_app

def get_aws_credentials():
    """Get the list of AWS credentials"""
    creds_file = current_app.config.get('CREDS_FILE')
    
    if not creds_file.exists():
        # Initialize with default credentials
        default_creds = [{
            "name": "Default",
            "access_key": current_app.config.get('DEFAULT_ACCESS_KEY'),
            "secret_key": current_app.config.get('DEFAULT_SECRET_KEY'),
            "default": True
        }]
        save_aws_credentials(default_creds)
        return default_creds
        
    try:
        with open(creds_file, 'r') as f:
            creds = json.load(f)
            # Decrypt secret keys if needed
            for cred in creds:
                if cred.get("encrypted", False) and "secret_key" in cred:
                    try:
                        cred["secret_key"] = decrypt_secret(cred["secret_key"])
                        cred["encrypted"] = False
                    except:
                        cred["secret_key"] = "**DECRYPTION_FAILED**"
            return creds
    except Exception:
        # If file exists but is corrupted, initialize with default
        default_creds = [{
            "name": "Default",
            "access_key": current_app.config.get('DEFAULT_ACCESS_KEY'),
            "secret_key": current_app.config.get('DEFAULT_SECRET_KEY'),
            "default": True
        }]
        save_aws_credentials(default_creds)
        return default_creds

def save_aws_credentials(creds):
    """Save AWS credentials"""
    creds_file = current_app.config.get('CREDS_FILE')
    
    # Before saving, encrypt the secret keys
    creds_to_save = []
    
    for cred in creds:
        cred_copy = cred.copy()
        if not cred_copy.get("encrypted", False) and "secret_key" in cred_copy:
            cred_copy["secret_key"] = encrypt_secret(cred_copy["secret_key"])
            cred_copy["encrypted"] = True
        creds_to_save.append(cred_copy)
    
    with open(creds_file, 'w') as f:
        json.dump(creds_to_save, f, indent=2)

def encrypt_secret(secret):
    """Basic encryption (not secure, just for basic obscuring)"""
    # In a real app, use a proper encryption library
    return base64.b64encode(secret.encode()).decode()

def decrypt_secret(encrypted):
    """Basic decryption (not secure, just for basic obscuring)"""
    # In a real app, use a proper encryption library
    return base64.b64decode(encrypted.encode()).decode()

def get_credential_by_name(name):
    """Get a specific credential by name"""
    creds = get_aws_credentials()
    for cred in creds:
        if cred["name"] == name:
            return cred
    return None

def add_credential(name, access_key, secret_key, set_default=False):
    """Add a new credential"""
    if not name or not access_key or not secret_key:
        return False, "All credential fields are required."
    
    creds = get_aws_credentials()
    
    # Check if name already exists
    if any(c["name"] == name for c in creds):
        return False, f"Credential '{name}' already exists."
    
    # If setting as default, unset other defaults
    if set_default:
        for cred in creds:
            cred["default"] = False
    
    # Add new credential
    creds.append({
        "name": name,
        "access_key": access_key,
        "secret_key": secret_key,
        "default": set_default
    })
    
    save_aws_credentials(creds)
    return True, f"Credential '{name}' added successfully."

def remove_credential(name):
    """Delete a credential"""
    creds = get_aws_credentials()
    
    # Find the credential to delete
    for i, cred in enumerate(creds):
        if cred["name"] == name:
            # Check if it's the only credential
            if len(creds) == 1:
                return False, "Cannot delete the only credential."
            
            # If deleting the default, set a new default
            is_default = cred.get("default", False)
            creds.pop(i)
            
            if is_default and creds:
                creds[0]["default"] = True
                
            save_aws_credentials(creds)
            return True, f"Credential '{name}' deleted successfully."
    
    return False, f"Credential '{name}' not found."

def set_default_credential(name):
    """Set a credential as default"""
    creds = get_aws_credentials()
    
    # Find the credential to set as default
    found = False
    for cred in creds:
        if cred["name"] == name:
            cred["default"] = True
            found = True
        else:
            cred["default"] = False
    
    if found:
        save_aws_credentials(creds)
        return True, f"Credential '{name}' set as default."
    else:
        return False, f"Credential '{name}' not found."

def mask_key(key, visible_chars=4):
    """Mask sensitive key data while keeping some parts visible"""
    if not key or len(key) <= visible_chars * 2:
        return "********"
    
    masked_length = len(key) - (visible_chars * 2)
    return key[:visible_chars] + '*' * masked_length + key[-visible_chars:]

def get_masked_credentials():
    """Get credentials with masked sensitive data for UI display"""
    credentials = get_aws_credentials()
    
    # Create a deep copy of credentials with masked sensitive fields
    masked_credentials = []
    for cred in credentials:
        masked_cred = cred.copy()
        if "access_key" in masked_cred:
            masked_cred["access_key"] = mask_key(masked_cred["access_key"])
        if "secret_key" in masked_cred:
            masked_cred["secret_key"] = "********************"
        masked_credentials.append(masked_cred)
        
    return masked_credentials
