from flask import Blueprint, request, redirect, url_for, flash
from flask_login import login_required
from aws_cleanup_app.models.arns import add_arn, remove_arn
from aws_cleanup_app.models.activity_logger import get_activity_logger

arn_bp = Blueprint('arn', __name__, url_prefix='/arn')

@arn_bp.route('/add', methods=['POST'])
@login_required
def add_arn_route():
    """Add a new ARN to the list"""
    arn = request.form.get('arn', '')
    success, message = add_arn(arn)
    
    # Log ARN management activity
    get_activity_logger().log_arn_management_activity(
        action='added',
        arn=arn,
        success=success,
        error_message=message if not success else None
    )
    
    if success:
        flash(message, "success")
    else:
        flash(message, "error")
    
    return redirect(url_for('main.index'))

@arn_bp.route('/remove')
@login_required
def remove_arn_route():
    """Remove an ARN from the list"""
    arn = request.args.get('arn', '')
    success, message = remove_arn(arn)
    
    # Log ARN management activity
    get_activity_logger().log_arn_management_activity(
        action='removed',
        arn=arn,
        success=success,
        error_message=message if not success else None
    )
    
    if success:
        flash(message, "success")
    else:
        flash(message, "error")
    
    return redirect(url_for('main.index'))
