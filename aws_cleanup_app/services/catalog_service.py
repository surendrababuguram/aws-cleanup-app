import glob
from pathlib import Path
from flask import current_app

def get_aws_catalogs():
    """Get available AWS catalogs from the Engine/aws directory"""
    aws_dir = current_app.config['BASE_DIR'] / "Engine" / "aws"
    
    if not aws_dir.exists():
        return ["aws.Account"]  # Default if directory not found
    
    # Look for JSON files or directories that might represent catalogs
    catalogs = []
    
    # Check for json files
    for file_path in aws_dir.glob("*.json"):
        catalog_name = file_path.stem
        # Don't duplicate aws. prefix
        if catalog_name.startswith("aws."):
            catalogs.append(catalog_name)
        else:
            catalogs.append(f"aws.{catalog_name}")
    
    # Check for directories
    for dir_path in aws_dir.iterdir():
        if dir_path.is_dir():
            dir_name = dir_path.name
            # Don't duplicate aws. prefix
            if dir_name.startswith("aws."):
                catalogs.append(dir_name)
            else:
                catalogs.append(f"aws.{dir_name}")
    
    # If no catalogs found, return default
    if not catalogs:
        return ["aws.Account"]
        
    return sorted(catalogs)
