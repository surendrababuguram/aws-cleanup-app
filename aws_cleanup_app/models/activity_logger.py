import json
import datetime
from pathlib import Path
from flask import current_app, request
from flask_login import current_user

class AWSActivityLogger:
    def __init__(self):
        self.activity_file = None
        self.max_entries = 1000  # Keep last 1000 activities
        self.activities = []
        self._initialized = False
    
    def _initialize(self):
        """Initialize the logger with app context"""
        if not self._initialized and current_app:
            self.activity_file = current_app.config['BASE_DIR'] / 'aws_activity_log.json'
            self._load_activities()
            self._initialized = True

    def log_activity(self, action, details=None, target_user=None, master_arn=None, cleanup_arn=None, catalog=None, credential_name=None):
        """Log user activity with comprehensive details"""
        
        # Initialize if not already done
        self._initialize()
        
        # Get user location information
        user_ip = self._get_user_ip()
        user_agent = request.headers.get('User-Agent', 'Unknown') if request else 'System'
        
        activity = {
            'id': self._generate_activity_id(),
            'timestamp': datetime.datetime.now().isoformat(),
            'admin_user': current_user.username if current_user and current_user.is_authenticated else 'System',
            'target_user': target_user,
            'action': action,
            'details': details,
            'user_ip': user_ip,
            'user_agent': user_agent,
            'location': self._get_location_from_ip(user_ip),
            
            # AWS-specific activity details
            'aws_details': {
                'master_arn': master_arn,
                'cleanup_arn': cleanup_arn,
                'catalog': catalog,
                'credential_name': credential_name
            } if any([master_arn, cleanup_arn, catalog, credential_name]) else None
        }

        self.activities.append(activity)
        
        # Keep only the last 1000 activities to prevent file from growing too large
        if len(self.activities) > self.max_entries:
            self.activities = self.activities[-self.max_entries:]
        
        self._save_activities()
        return activity['id']

    def log_aws_cleanup_activity(self, catalog, master_arn, cleanup_arn=None, credential_name=None, success=True, error_message=None, task_id=None):
        """Log AWS cleanup specific activity"""
        action = 'aws_cleanup_success' if success else 'aws_cleanup_failed'
        
        details = f"AWS cleanup executed for catalog '{catalog}'"
        if master_arn:
            details += f" using master ARN {master_arn}"
        if cleanup_arn and cleanup_arn != master_arn:
            details += f" targeting cleanup ARN {cleanup_arn}"
        if credential_name:
            details += f" with credentials '{credential_name}'"
        if task_id:
            details += f" (Task ID: {task_id})"
        if not success and error_message:
            details += f" - Error: {error_message}"
            
        return self.log_activity(
            action=action,
            details=details,
            master_arn=master_arn,
            cleanup_arn=cleanup_arn,
            catalog=catalog,
            credential_name=credential_name
        )

    def log_arn_management_activity(self, action, arn, success=True, error_message=None):
        """Log ARN management activities (add/remove ARNs)"""
        if success:
            details = f"ARN {arn} {action} successfully"
        else:
            details = f"Failed to {action} ARN {arn}"
            if error_message:
                details += f" - Error: {error_message}"
                
        return self.log_activity(
            action=f'arn_{action}',
            details=details,
            cleanup_arn=arn
        )

    def log_credential_activity(self, action, credential_name, success=True, error_message=None):
        """Log credential management activities"""
        if success:
            details = f"Credential '{credential_name}' {action} successfully"
        else:
            details = f"Failed to {action} credential '{credential_name}'"
            if error_message:
                details += f" - Error: {error_message}"
                
        return self.log_activity(
            action=f'credential_{action}',
            details=details,
            credential_name=credential_name
        )

    def log_user_login_activity(self, username, success=True, error_message=None):
        """Log user login activities"""
        action = 'user_login_success' if success else 'user_login_failed'
        
        if success:
            details = f"User '{username}' logged in successfully"
        else:
            details = f"Failed login attempt for user '{username}'"
            if error_message:
                details += f" - {error_message}"
                
        return self.log_activity(
            action=action,
            details=details,
            target_user=username
        )

    def get_activities(self, limit=100, filter_user=None, filter_action=None, filter_arn=None):
        """Get recent activities with optional filtering"""
        self._initialize()
        activities = self.activities.copy()
        
        # Apply filters
        if filter_user:
            activities = [a for a in activities if a.get('admin_user') == filter_user or a.get('target_user') == filter_user]
        
        if filter_action:
            activities = [a for a in activities if filter_action in a.get('action', '')]
        
        if filter_arn:
            activities = [a for a in activities if 
                         (a.get('aws_details') and 
                          (a['aws_details'].get('master_arn') == filter_arn or 
                           a['aws_details'].get('cleanup_arn') == filter_arn))]
        
        # Sort by timestamp (most recent first) and limit
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        return activities[:limit]

    def get_aws_cleanup_activities(self, limit=50):
        """Get AWS cleanup specific activities"""
        return self.get_activities(limit=limit, filter_action='aws_cleanup')

    def get_user_aws_activities(self, username, limit=50):
        """Get AWS activities for a specific user"""
        activities = self.get_activities(limit=limit*2, filter_user=username)
        return [a for a in activities if a.get('aws_details')][:limit]

    def get_arn_usage_statistics(self, arn=None):
        """Get usage statistics for ARNs"""
        activities = self.get_activities(limit=1000, filter_action='aws_cleanup')
        
        stats = {}
        
        for activity in activities:
            aws_details = activity.get('aws_details', {})
            master_arn = aws_details.get('master_arn')
            cleanup_arn = aws_details.get('cleanup_arn')
            
            if arn:
                # Get stats for specific ARN
                if master_arn == arn or cleanup_arn == arn:
                    user = activity.get('admin_user')
                    if user not in stats:
                        stats[user] = {'count': 0, 'last_used': None, 'catalogs': set()}
                    stats[user]['count'] += 1
                    stats[user]['last_used'] = activity.get('timestamp')
                    stats[user]['catalogs'].add(aws_details.get('catalog', 'Unknown'))
            else:
                # Get overall ARN usage stats
                for arn_value in [master_arn, cleanup_arn]:
                    if arn_value:
                        if arn_value not in stats:
                            stats[arn_value] = {'count': 0, 'users': set(), 'last_used': None, 'catalogs': set()}
                        stats[arn_value]['count'] += 1
                        stats[arn_value]['users'].add(activity.get('admin_user'))
                        stats[arn_value]['last_used'] = activity.get('timestamp')
                        stats[arn_value]['catalogs'].add(aws_details.get('catalog', 'Unknown'))
        
        # Convert sets to lists for JSON serialization
        for key in stats:
            if isinstance(stats[key], dict):
                if 'users' in stats[key]:
                    stats[key]['users'] = list(stats[key]['users'])
                if 'catalogs' in stats[key]:
                    stats[key]['catalogs'] = list(stats[key]['catalogs'])
        
        return stats

    def _get_user_ip(self):
        """Get user's IP address"""
        if not request:
            return 'localhost'
            
        # Check for forwarded IPs (behind proxy/load balancer)
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr or 'localhost'

    def _get_location_from_ip(self, ip):
        """Get approximate location from IP address"""
        if ip in ['localhost', '127.0.0.1', '0.0.0.0']:
            return 'Local Machine'
        
        try:
            # For production, you might want to use a proper IP geolocation service
            # This is a basic implementation
            import socket
            hostname = socket.gethostbyaddr(ip)[0]
            return f"Host: {hostname}"
        except:
            return f"IP: {ip}"

    def _generate_activity_id(self):
        """Generate a unique activity ID"""
        import uuid
        return str(uuid.uuid4())[:8]

    def _load_activities(self):
        """Load activities from file"""
        if not self.activity_file or not self.activity_file.exists():
            self.activities = []
            return
        
        try:
            with open(self.activity_file, 'r') as f:
                self.activities = json.load(f)
        except Exception:
            self.activities = []

    def _save_activities(self):
        """Save activities to file"""
        if self.activity_file:
            with open(self.activity_file, 'w') as f:
                json.dump(self.activities, f, indent=2)


# Global activity logger instance - lazy initialization
aws_activity_logger = None

def get_activity_logger():
    """Get the global activity logger instance"""
    global aws_activity_logger
    if aws_activity_logger is None:
        aws_activity_logger = AWSActivityLogger()
    return aws_activity_logger
