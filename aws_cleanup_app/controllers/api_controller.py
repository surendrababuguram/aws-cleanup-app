import json
import logging
import datetime
import time
import requests
from flask import Blueprint, request, redirect, url_for, jsonify, current_app, Response
from flask_login import login_required

from aws_cleanup_app.models.payloads import get_default_payload, generate_task_id, sanitize_payload_for_display
from aws_cleanup_app.services.cleanup_service import run_api_cleanup
from aws_cleanup_app.models.credentials import get_credential_by_name
from aws_cleanup_app.models.task_history import add_task_to_history

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/payload/<catalog>')
@login_required
def get_catalog_payload(catalog):
    """Return the default payload for the specified catalog"""
    try:
        # Use default ARN instead of getting it from the request
        default_arn = current_app.config.get('DEFAULT_ARN', "886436947624")
        cred = request.args.get('credential')
        
        # Get payload as JSON and ensure it's valid - always sanitize before sending to browser
        payload = get_default_payload(catalog, default_arn, cred, sanitize=True)
        if not payload:
            raise ValueError("Generated payload is empty")
            
        # Return a proper JSON response
        response = jsonify({'payload': payload})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
        
    except Exception as e:
        current_app.logger.error(f"Error in get_catalog_payload: {str(e)}")
        response = jsonify({'error': str(e), 'payload': "{}"})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@api_bp.route('/cleanup', methods=['POST'])
@login_required
def run_api_cleanup_route():
    """Run the AWS cleanup process using the API endpoint"""
    api_endpoint = request.form.get('api_endpoint')
    json_payload = request.form.get('json_payload')
    credential = request.form.get('credential')
    
    try:
        # Parse the payload
        payload_dict = json.loads(json_payload)
        
        # Extract catalog and ARN from the payload
        catalog = payload_dict.get("WarpHeader", {}).get("CatalogName", "aws.Account")
        arn = payload_dict.get("Cloud", {}).get("AccountARN", current_app.config.get('DEFAULT_ARN', "886436947624"))
        
        # Generate a Task ID
        task_id = generate_task_id(catalog, arn)
        
        # Set the Task ID in the payload
        if "WarpHeader" in payload_dict:
            payload_dict["WarpHeader"]["TaskID"] = task_id
            json_payload = json.dumps(payload_dict)
        
        # Run the API cleanup
        success, result = run_api_cleanup(api_endpoint, json_payload, task_id, credential)
        
        # Add task to history
        add_task_to_history(task_id, catalog, arn)
        
        if success:
            return redirect(url_for(
                'main.index',
                result=result,
                result_class="success",
                result_title="API Cleanup Request Sent Successfully",
                task_id=task_id  # Add task_id to the redirect so we can link to logs
            ))
        else:
            return redirect(url_for(
                'main.index',
                result=result,
                result_class="error",
                result_title="API Cleanup Failed",
                task_id=task_id  # Add task_id even for failed requests to check logs
            ))
            
    except json.JSONDecodeError as e:
        return redirect(url_for(
            'main.index',
            result=f"Invalid JSON: {str(e)}",
            result_class="error",
            result_title="JSON Validation Error"
        ))
    except Exception as e:
        return redirect(url_for(
            'main.index',
            result=f"Error: {str(e)}",
            result_class="error",
            result_title="API Request Failed"
        ))

@api_bp.route('/prepare_payload', methods=['POST', 'OPTIONS'])
@login_required
def prepare_payload():
    """Prepare a payload with specified credentials and unique Task ID"""
    # Handle preflight OPTIONS request
    if request.method == 'OPTIONS':
        response = Response()
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Methods', 'POST')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        return response
    
    try:
        current_app.logger.info("Received prepare_payload request")
        
        # Check if JSON data was provided
        if not request.is_json:
            current_app.logger.error("Request is not JSON")
            response = jsonify({'error': 'Request must be JSON'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Debug the received payload    
        payload = request.get_json()
        if payload is None:
            current_app.logger.error("Invalid or empty JSON payload")
            response = jsonify({'error': 'Invalid or empty JSON payload'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Log received ARN for debugging
        if "Cloud" in payload and "AccountARN" in payload["Cloud"]:
            arn = payload["Cloud"]["AccountARN"]
            current_app.logger.info(f"Processing ARN: {arn}")
        
        credential_name = request.args.get('credential')
        current_app.logger.info(f"Using credential: {credential_name}")
        
        # Generate a unique Task ID for the ARN in the payload
        if "Cloud" in payload and "AccountARN" in payload["Cloud"]:
            arn = payload["Cloud"]["AccountARN"]
            # Only generate a new Task ID if WarpHeader exists and ARN is available
            if "WarpHeader" in payload and arn:
                # Extract catalog from payload
                catalog = payload["WarpHeader"].get("CatalogName", "aws.Account")
                # Generate a unique Task ID for this ARN
                task_id = generate_task_id(catalog, arn)
                payload["WarpHeader"]["TaskID"] = task_id
                current_app.logger.info(f"Generated Task ID: {task_id}")
        
        # Update credentials if provided
        if credential_name:
            credential = get_credential_by_name(credential_name)
            if credential and "Cloud" in payload:
                payload["Cloud"]["AccessKeyID"] = credential["access_key"]
                payload["Cloud"]["SecretAccessKey"] = credential["secret_key"]
                # Don't log credentials
                current_app.logger.info(f"Applied credentials: {credential_name}")
        
        # Sanitize for response to browser
        sanitized_payload = sanitize_payload_for_display(payload)
        response = jsonify(sanitized_payload)
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
        
    except Exception as e:
        current_app.logger.error(f"Error in prepare_payload: {str(e)}")
        response = jsonify({'error': f'Server error: {str(e)}'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

# Add a new diagnostic route
@api_bp.route('/test')
@login_required
def test_api():
    """Test API endpoint for diagnostics"""
    result = {
        "status": "API is working",
        "time": str(datetime.datetime.now())
    }
    response = jsonify(result)
    response.headers.add('Access-Control-Allow-Origin', '*')
    return response

@api_bp.route('/multi_cleanup', methods=['POST'])
@login_required
def multi_cleanup_route():
    """Process multiple ARNs for cleanup on the server side"""
    try:
        # Get parameters from the request
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'Invalid request data'}), 400
            
        arns = data.get('arns', [])
        api_endpoint = data.get('endpoint')
        base_payload = data.get('payload')
        credential_name = data.get('credential')
        catalog = data.get('catalog', 'aws.Account')
        
        if not arns or not api_endpoint or not base_payload:
            return jsonify({'success': False, 'error': 'Missing required parameters'}), 400
            
        # Get the credential if specified
        credential = None
        if credential_name:
            credential = get_credential_by_name(credential_name)
        
        # Process each ARN and collect results
        results = []
        
        for arn in arns:
            try:
                # Parse the base payload
                payload_dict = json.loads(base_payload) if isinstance(base_payload, str) else base_payload
                
                # Set the ARN
                if "Cloud" in payload_dict:
                    payload_dict["Cloud"]["AccountARN"] = arn
                
                # Generate a Task ID
                task_id = generate_task_id(catalog, arn)
                
                # Set the Task ID
                if "WarpHeader" in payload_dict:
                    payload_dict["WarpHeader"]["TaskID"] = task_id
                
                # Set credentials
                if credential and "Cloud" in payload_dict:
                    payload_dict["Cloud"]["AccessKeyID"] = credential["access_key"]
                    payload_dict["Cloud"]["SecretAccessKey"] = credential["secret_key"]
                
                # Convert to JSON string - use indent=4 for consistent formatting
                json_payload = json.dumps(payload_dict, indent=4)
                
                # Send the API request
                current_app.logger.info(f"Sending cleanup request for ARN {arn}")
                headers = {'Content-Type': 'application/json'}
                response = requests.post(api_endpoint, data=json_payload, headers=headers, timeout=30)
                
                # Record the result
                try:
                    response_data = response.json() if response.text else {}
                except:
                    response_data = response.text if response.text else "(No response data)"
                    
                result = {
                    'arn': arn,
                    'status': response.status_code,
                    'statusText': response.reason,
                    'taskId': task_id,
                    'response': response_data,
                    'success': 200 <= response.status_code < 300
                }
                
                results.append(result)
                
                # Add task to history
                add_task_to_history(task_id, catalog, arn)
                
                # Short delay to avoid overwhelming the API
                time.sleep(1)
                
            except Exception as e:
                current_app.logger.error(f"Error processing ARN {arn}: {str(e)}")
                results.append({
                    'arn': arn,
                    'status': 'Error',
                    'error': str(e),
                    'success': False
                })
        
        return jsonify({
            'success': True, 
            'results': results,
            'completed': len(results),
            'total': len(arns)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error in multi_cleanup: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500
