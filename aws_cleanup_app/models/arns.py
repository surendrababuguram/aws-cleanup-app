import json
from pathlib import Path
from flask import current_app

def get_aws_arns():
    """Get the list of configured AWS account ARNs"""
    arn_file = current_app.config['ARN_FILE']
    
    if not arn_file.exists():
        # Initialize with default ARN
        default_arns = [current_app.config.get('DEFAULT_ARN', "886436947624")]
        save_aws_arns(default_arns)
        return default_arns
        
    try:
        with open(arn_file, 'r') as f:
            return json.load(f)
    except Exception:
        # If file exists but is corrupted, initialize with default
        default_arns = [current_app.config.get('DEFAULT_ARN', "886436947624")]
        save_aws_arns(default_arns)
        return default_arns

def save_aws_arns(arns):
    """Save the list of AWS account ARNs"""
    arn_file = current_app.config['ARN_FILE']
    with open(arn_file, 'w') as f:
        json.dump(arns, f, indent=2)

def add_arn(arn):
    """Add a new ARN if it doesn't exist"""
    if not arn or not arn.isdigit() or len(arn) != 12:
        return False, "Invalid ARN. Please enter a valid 12-digit AWS account number."
    
    arns = get_aws_arns()
    
    if arn in arns:
        return False, f"ARN {arn} already exists."
    else:
        arns.append(arn)
        save_aws_arns(arns)
        return True, f"ARN {arn} added successfully."

def remove_arn(arn):
    """Remove an ARN from the list"""
    arns = get_aws_arns()
    
    if arn in arns:
        arns.remove(arn)
        save_aws_arns(arns)
        return True, f"ARN {arn} removed successfully."
    else:
        return False, f"ARN {arn} not found."
