from flask import Blueprint, request, redirect, url_for, flash
from flask_login import login_required
from aws_cleanup_app.models.credentials import add_credential, remove_credential, set_default_credential

cred_bp = Blueprint('credentials', __name__, url_prefix='/credentials')

@cred_bp.route('/add', methods=['POST'])
@login_required
def add_credential_route():
    """Add a new credential"""
    name = request.form.get('name', '').strip()
    access_key = request.form.get('access_key', '').strip()
    secret_key = request.form.get('secret_key', '').strip()
    set_default = request.form.get('default') == 'true'
    
    success, message = add_credential(name, access_key, secret_key, set_default)
    
    if success:
        flash(message, "success")
    else:
        flash(message, "error")
    
    return redirect(url_for('main.index'))

@cred_bp.route('/remove')
@login_required
def remove_credential_route():
    """Remove a credential"""
    name = request.args.get('name', '')
    
    success, message = remove_credential(name)
    
    if success:
        flash(message, "success")
    else:
        flash(message, "error")
    
    return redirect(url_for('main.index'))

@cred_bp.route('/set_default')
@login_required
def set_default_credential_route():
    """Set a credential as the default"""
    name = request.args.get('name', '')
    
    success, message = set_default_credential(name)
    
    if success:
        flash(message, "success")
    else:
        flash(message, "error")
    
    return redirect(url_for('main.index'))
