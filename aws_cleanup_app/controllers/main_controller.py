from flask import Blueprint, render_template, current_app, request
from flask_login import login_required, current_user
from aws_cleanup_app.models.arns import get_aws_arns
from aws_cleanup_app.models.credentials import get_aws_credentials, get_masked_credentials
from aws_cleanup_app.models.payloads import get_default_payload, generate_task_id
from aws_cleanup_app.services.catalog_service import get_aws_catalogs
from aws_cleanup_app.models.task_history import get_task_history

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def index():
    """Display the main web interface"""
    wcliaccount_path = current_app.config['WCLIACCOUNT_PATH']
    catalogs = get_aws_catalogs()
    arns = get_aws_arns()
    
    # Get credentials with masked secrets for UI display
    credentials = get_masked_credentials()
    
    # Get recent task history
    recent_tasks = get_task_history(max_tasks=20)
    
    # Use default ARN for task ID generation
    default_arn = current_app.config.get('DEFAULT_ARN', "886436947624")
    default_task_id = generate_task_id("aws.Account", default_arn)
    
    # Get default credential
    default_cred = next((c for c in credentials if c.get("default", False)), 
                       credentials[0] if credentials else None)
    
    return render_template(
        'index.html', 
        wcliaccount_path=wcliaccount_path,
        catalogs=catalogs,
        arns=arns,
        credentials=credentials,
        default_credential=default_cred,
        default_task_id=default_task_id,
        default_payload=get_default_payload(catalog="aws.Account", arn=default_arn),
        result=request.args.get('result'),
        result_class=request.args.get('result_class'),
        result_title=request.args.get('result_title'),
        api_endpoint=current_app.config.get('DEFAULT_API_ENDPOINT'),
        task_id=request.args.get('task_id'),
        recent_tasks=recent_tasks,
        current_user=current_user
    )
