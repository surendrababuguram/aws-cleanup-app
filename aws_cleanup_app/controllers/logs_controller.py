import os
import psycopg2
from flask import Blueprint, request, redirect, url_for, flash, render_template, current_app, send_file, jsonify
from flask_login import login_required

from aws_cleanup_app.models.db_utils import get_task_logs, export_task_logs_to_csv
from aws_cleanup_app.models.task_history import cleanup_old_tasks

logs_bp = Blueprint('logs', __name__, url_prefix='/logs')

# Add a function to determine log class based on content
def get_log_class(log_message):
    """Determine CSS class for a log message based on content"""
    log_lower = log_message.lower()
    
    # Error patterns
    if any(pattern in log_lower for pattern in ['error', 'exception', 'fail', 'fatal', 'crashed']):
        return 'log-error'
    
    # Warning patterns
    if any(pattern in log_lower for pattern in ['warn', 'caution', 'attention']):
        return 'log-warning'
    
    # Success patterns
    if any(pattern in log_lower for pattern in ['success', 'completed', 'finished successfully', 'done']):
        return 'log-success'
    
    # Default to info
    return 'log-info'

@logs_bp.route('/view')
@login_required
def view_logs():
    """View logs for a specific task ID"""
    # Automatically clean up old task history when viewing logs
    cleanup_old_tasks(24)
    
    task_id = request.args.get('task_id', '')
    
    if not task_id:
        flash("Please provide a Task ID to view logs.", "error")
        return redirect(url_for('main.index'))
    
    current_app.logger.info(f"Fetching logs for task_id: {task_id}")
    success, logs = get_task_logs(task_id)
    
    if not success:
        flash(f"Failed to retrieve logs: {logs}", "error")
        return redirect(url_for('main.index'))
    
    if not logs:
        flash("No logs found for this Task ID. The task may still be in progress or has no logged output.", "warning")
    
    return render_template(
        'logs.html',
        logs=logs,
        task_id=task_id,
        get_log_class=get_log_class  # Pass the helper function to the template
    )

@logs_bp.route('/export')
@login_required
def export_logs():
    """Export logs for a specific task ID to CSV"""
    task_id = request.args.get('task_id', '')
    
    if not task_id:
        flash("Please provide a Task ID to export logs.", "error")
        return redirect(url_for('main.index'))
    
    # Export to CSV
    success, result = export_task_logs_to_csv(task_id)
    
    if not success:
        flash(f"Failed to export logs: {result}", "error")
        return redirect(url_for('main.index'))
    
    # Send file as attachment
    try:
        return send_file(
            result,
            mimetype='text/csv',
            as_attachment=True,
            download_name=f"{task_id}.csv"
        )
    except Exception as e:
        flash(f"Failed to download CSV: {str(e)}", "error")
        return redirect(url_for('main.index'))

@logs_bp.route('/test_db')
@login_required
def test_db_connection():
    """Test database connectivity"""
    try:
        db_config = current_app.config.get('DB_CONFIG', {})
        
        # Try to connect
        conn = psycopg2.connect(
            host=db_config.get('host', '3.92.240.213'),
            database=db_config.get('database', 'warpdb'),
            user=db_config.get('user', 'warpuser'),
            password=db_config.get('password', 'Welcome123$'),
            connect_timeout=5
        )
        
        # Run a simple query
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Database connection successful',
            'version': version,
            'config': {
                'host': db_config.get('host'),
                'database': db_config.get('database'),
                'user': db_config.get('user')
            }
        })
    except Exception as e:
        current_app.logger.error(f"Database connection test failed: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e),
            'config': {
                'host': db_config.get('host'),
                'database': db_config.get('database'),
                'user': db_config.get('user')
            }
        }), 500

@logs_bp.route('/api/logs/<task_id>')
@login_required
def get_logs_api(task_id):
    """API endpoint to get logs for a specific task ID as JSON"""
    try:
        current_app.logger.info(f"API request for logs - task_id: {task_id}")
        success, logs = get_task_logs(task_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': logs,
                'logs': []
            }), 500
            
        return jsonify({
            'success': True,
            'count': len(logs),
            'logs': logs
        })
    except Exception as e:
        current_app.logger.error(f"Error in get_logs_api: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e),
            'logs': []
        }), 500

@logs_bp.route('/cleanup')
@login_required
def cleanup_logs():
    """Clean up old logs from task history"""
    hours = int(request.args.get('hours', 24))
    deleted_count = cleanup_old_tasks(hours)
    
    if deleted_count > 0:
        flash(f"Successfully removed {deleted_count} task(s) older than {hours} hours.", "success")
    else:
        flash(f"No tasks older than {hours} hours were found to remove.", "info")
    
    return redirect(url_for('main.index'))
