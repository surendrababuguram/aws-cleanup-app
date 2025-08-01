import psycopg2
import csv
import os
import logging
from flask import current_app

def get_task_logs(task_id):
    """Get logs for a specific task ID from the PostgreSQL database"""
    db_config = current_app.config.get('DB_CONFIG', {})
    
    try:
        # Log connection attempt
        current_app.logger.info(f"Attempting to connect to database at {db_config.get('host')} for task: {task_id}")
        
        # Connect to PostgreSQL
        conn = psycopg2.connect(
            host=db_config.get('host', '3.92.240.213'),
            database=db_config.get('database', 'warpdb'),
            user=db_config.get('user', 'warpuser'),
            password=db_config.get('password', 'Welcome123$'),
            connect_timeout=10
        )
        
        current_app.logger.info("Database connection successful")
        cur = conn.cursor()

        # Execute the query using parameterized queries
        # Changed ORDER BY to DESC to get newest logs first
        query = """
        SELECT logtime, log 
        FROM wlog 
        WHERE taskid = %s
        ORDER BY logtime DESC;
        """
        current_app.logger.info(f"Executing query for task_id: {task_id}")
        cur.execute(query, (task_id,))

        # Fetch all results
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        
        current_app.logger.info(f"Found {len(rows)} log entries for task_id: {task_id}")
        
        # Format results as list of dicts
        results = []
        for row in rows:
            result = {}
            for i, column in enumerate(columns):
                result[column] = row[i]
            results.append(result)

        # Close the cursor and connection
        cur.close()
        conn.close()
        
        return True, results
    except psycopg2.Error as e:
        current_app.logger.error(f"Database error: {str(e)}")
        return False, f"Database error: {str(e)}"
    except Exception as e:
        current_app.logger.error(f"Error retrieving logs: {str(e)}")
        return False, str(e)

def export_task_logs_to_csv(task_id, output_path=None):
    """Export task logs to a CSV file"""
    if not output_path:
        output_path = os.path.join(current_app.config['BASE_DIR'], f"{task_id}.csv")
    
    success, results = get_task_logs(task_id)
    
    if not success:
        return False, f"Failed to retrieve logs: {results}"
    
    try:
        # Write results to a CSV file
        with open(output_path, mode='w', newline='', encoding='utf-8') as file:
            if not results:
                return False, "No logs found for this task ID"
                
            writer = csv.writer(file)
            
            # Write the header
            writer.writerow(results[0].keys())
            
            # Write the rows
            for row in results:
                writer.writerow(row.values())
                
        return True, output_path
    except Exception as e:
        return False, str(e)
