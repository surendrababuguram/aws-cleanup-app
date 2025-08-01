import json
from flask import Blueprint, request, redirect, url_for, flash, current_app
from flask_login import login_required
from aws_cleanup_app.services.cleanup_service import run_local_cleanup

cleanup_bp = Blueprint('cleanup', __name__, url_prefix='/cleanup')

@cleanup_bp.route('/run', methods=['POST'])
@login_required
def run_cleanup():
    """Run the AWS cleanup process using wcliaccount.py"""
    # Get selected catalog and credential - Use default ARN
    catalog = request.form.get('catalog', 'aws.Account')
    credential = request.form.get('credential', '')
    default_arn = current_app.config.get('DEFAULT_ARN', "886436947624")
    
    success, result = run_local_cleanup(catalog, default_arn, credential)
    
    if success:
        return redirect(url_for(
            'main.index',
            result=result,
            result_class="success",
            result_title=f"Cleanup for {catalog} completed successfully"
        ))
    else:
        return redirect(url_for(
            'main.index',
            result=result,
            result_class="error",
            result_title=f"Cleanup for {catalog} failed"
        ))
