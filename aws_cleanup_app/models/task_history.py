import json
import os
from flask import current_app
from datetime import datetime, timedelta

def get_task_history(max_tasks=20):
    """Get the list of recently used task IDs"""
    history_file = current_app.config.get('TASK_HISTORY_FILE')
    
    if not history_file.exists():
        return []
        
    try:
        with open(history_file, 'r') as f:
            tasks = json.load(f)
            return tasks[:max_tasks]  # Return only the most recent tasks
    except Exception as e:
        current_app.logger.error(f"Error loading task history: {e}")
        return []

def add_task_to_history(task_id, catalog="aws.Account", arn="Unknown"):
    """Add a task ID to the history"""
    history_file = current_app.config.get('TASK_HISTORY_FILE')
    
    try:
        tasks = []
        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    tasks = json.load(f)
            except:
                tasks = []
        
        # Check if task already exists (to avoid duplicates)
        if task_id not in [task.get('id') for task in tasks]:
            # Add new task at the beginning
            tasks.insert(0, {
                'id': task_id,
                'catalog': catalog,
                'arn': arn,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
            # Keep only the most recent 50 tasks (more than displayed, for history)
            tasks = tasks[:50]
            
            with open(history_file, 'w') as f:
                json.dump(tasks, f, indent=2)
                
            return True
    except Exception as e:
        current_app.logger.error(f"Error adding task to history: {e}")
        
    return False

def cleanup_old_tasks(hours=24):
    """Delete tasks older than specified hours"""
    history_file = current_app.config.get('TASK_HISTORY_FILE')
    
    if not history_file.exists():
        return 0
    
    try:
        # Read current tasks
        with open(history_file, 'r') as f:
            tasks = json.load(f)
        
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=hours)
        
        # Filter tasks to keep only those newer than the cutoff
        original_count = len(tasks)
        tasks = [task for task in tasks if datetime.strptime(
            task.get('timestamp', '2000-01-01 00:00:00'), 
            '%Y-%m-%d %H:%M:%S'
        ) > cutoff_time]
        
        # Save the filtered tasks
        with open(history_file, 'w') as f:
            json.dump(tasks, f, indent=2)
        
        deleted_count = original_count - len(tasks)
        current_app.logger.info(f"Task history cleanup: removed {deleted_count} tasks older than {hours} hours")
        return deleted_count
    
    except Exception as e:
        current_app.logger.error(f"Error cleaning up task history: {e}")
        return 0
