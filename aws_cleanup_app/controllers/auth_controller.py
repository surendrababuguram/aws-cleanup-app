"""
Authentication controller for login/logout functionality
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from aws_cleanup_app.models.auth import auth_manager
from aws_cleanup_app.models.activity_logger import get_activity_logger
import logging

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('auth/login.html')
        
        # Authenticate user
        user = auth_manager.authenticate_user(username, password)
        if user:
            login_user(user, remember=remember)
            
            # Log successful login activity
            get_activity_logger().log_user_login_activity(username, success=True)
            
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            else:
                flash(f'Welcome back, {user.username}!', 'success')
                return redirect(url_for('main.index'))
        else:
            # Log failed login activity
            get_activity_logger().log_user_login_activity(username, success=False, error_message="Invalid credentials")
            
            flash('Invalid username or password.', 'error')
            logging.warning(f"Failed login attempt for username: {username}")
    
    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Handle user logout"""
    username = current_user.username if current_user.is_authenticated else 'Unknown'
    
    # Log logout activity
    get_activity_logger().log_activity(
        action='user_logout',
        details=f"User '{username}' logged out",
        target_user=username
    )
    
    logout_user()
    flash(f'You have been logged out. Goodbye, {username}!', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile')
@login_required
def profile():
    """Display user profile"""
    return render_template('auth/profile.html', user=current_user)


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Handle password change"""
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not all([current_password, new_password, confirm_password]):
            flash('All fields are required.', 'error')
            return render_template('auth/change_password.html')
        
        if not current_user.check_password(current_password):
            flash('Current password is incorrect.', 'error')
            return render_template('auth/change_password.html')
        
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            return render_template('auth/change_password.html')
        
        if len(new_password) < 6:
            flash('New password must be at least 6 characters long.', 'error')
            return render_template('auth/change_password.html')
        
        # Update password
        if auth_manager.update_user_password(current_user.username, new_password):
            flash('Password updated successfully.', 'success')
            get_activity_logger().log_activity(
                admin_user=current_user.username,
                action="password_changed",
                target_user=current_user.username,
                details="User changed own password"
            )
            return redirect(url_for('auth.profile'))
        else:
            flash('Failed to update password. Please try again.', 'error')
    
    return render_template('auth/change_password.html')


@auth_bp.route('/users')
@login_required
def list_users():
    """List all users (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    users_dict = auth_manager.list_users()
    users = list(users_dict.values())  # Convert dict to list of user objects
    return render_template('auth/users.html', users=users)


@auth_bp.route('/add-user', methods=['GET', 'POST'])
@login_required
def add_user():
    """Add new user (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        is_admin = bool(request.form.get('is_admin'))
        
        if not username or not password:
            flash('Username and password are required.', 'error')
            return render_template('auth/add_user.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('auth/add_user.html')
        
        if auth_manager.add_user(username, password, is_admin):
            flash(f'User "{username}" created successfully.', 'success')
            get_activity_logger().log_activity(
                admin_user=current_user.username,
                action="user_created",
                target_user=username,
                details=f"User created with {'admin' if is_admin else 'user'} privileges"
            )
            return redirect(url_for('auth.list_users'))
        else:
            flash(f'User "{username}" already exists.', 'error')
    
    return render_template('auth/add_user.html')


@auth_bp.route('/activity-log')
@login_required
def activity_log():
    """View user activity log (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    # Get user management activities
    user_activities = get_activity_logger().get_activities(limit=50)
    
    # Get AWS cleanup activities
    aws_activities = get_activity_logger().get_activities(limit=50)
    
    # Combine and sort activities by timestamp
    all_activities = []
    
    # Add user management activities with type indicator
    for activity in user_activities:
        activity['activity_type'] = 'user_management'
        all_activities.append(activity)
    
    # Add AWS activities with type indicator
    for activity in aws_activities:
        activity['activity_type'] = 'aws_operations'
        all_activities.append(activity)
    
    # Sort by timestamp (most recent first)
    all_activities.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    return render_template('auth/activity_log.html', activities=all_activities[:100])


@auth_bp.route('/aws-activities')
@login_required
def aws_activities():
    """View AWS cleanup activities (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    # Get AWS cleanup activities
    activities = get_activity_logger().get_aws_cleanup_activities(limit=100)
    
    # Get ARN usage statistics
    arn_stats = get_activity_logger().get_arn_usage_statistics()
    
    return render_template('auth/aws_activities.html', activities=activities, arn_stats=arn_stats)


@auth_bp.route('/user-aws-activities/<username>')
@login_required
def user_aws_activities(username):
    """View AWS activities for a specific user (admin only)"""
    if not current_user.is_admin and current_user.username != username:
        flash('Access denied. You can only view your own activities.', 'error')
        return redirect(url_for('auth.profile'))
    
    activities = get_activity_logger().get_user_aws_activities(username, limit=50)
    user = auth_manager.get_user_by_username(username)
    
    return render_template('auth/user_aws_activities.html', activities=activities, user=user)


@auth_bp.route('/generate-password')
@login_required
def generate_password():
    """Generate a random secure password (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    from aws_cleanup_app.models.auth import User
    random_password = User.generate_random_password(12)
    
    return jsonify({
        'password': random_password,
        'length': len(random_password)
    })


@auth_bp.route('/reset-password/<username>', methods=['GET', 'POST'])
@login_required
def reset_user_password(username):
    """Reset password for another user (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    user = auth_manager.get_user_by_username(username)
    if not user:
        flash(f'User "{username}" not found.', 'error')
        return redirect(url_for('auth.list_users'))
    
    if username == current_user.username:
        flash('Use the change password function to update your own password.', 'info')
        return redirect(url_for('auth.change_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not all([new_password, confirm_password]):
            flash('Both password fields are required.', 'error')
            return render_template('auth/reset_password.html', user=user)
        
        if new_password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/reset_password.html', user=user)
        
        if len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('auth/reset_password.html', user=user)
        
        # Update password
        if auth_manager.update_user_password(username, new_password):
            flash(f'Password for user "{username}" has been reset successfully.', 'success')
            get_activity_logger().log_activity(
                admin_user=current_user.username,
                action="password_reset",
                target_user=username,
                details="Password reset by admin"
            )
            logging.info(f"Admin {current_user.username} reset password for user {username}")
            return redirect(url_for('auth.list_users'))
        else:
            flash('Failed to reset password. Please try again.', 'error')
    
    return render_template('auth/reset_password.html', user=user)


@auth_bp.route('/delete-user/<username>')
@login_required
def delete_user(username):
    """Delete user (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
    
    if username == current_user.username:
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('auth.list_users'))
    
    if auth_manager.delete_user(username):
        flash(f'User "{username}" deleted successfully.', 'success')
        get_activity_logger().log_activity(
            admin_user=current_user.username,
            action="user_deleted",
            target_user=username,
            details="User account deleted by admin"
        )
        logging.info(f"Admin {current_user.username} deleted user {username}")
    else:
        flash(f'Failed to delete user "{username}".', 'error')
    
    return redirect(url_for('auth.list_users'))
