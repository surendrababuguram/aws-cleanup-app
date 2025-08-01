#!/usr/bin/env python3

import os
import sys
import json
import subprocess
import requests
import glob
import time
import datetime
from pathlib import Path
from flask import Flask, render_template_string, request, redirect, url_for, flash, jsonify

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Required for flash messages

# File to store AWS account ARNs
ARN_FILE = Path(os.path.dirname(os.path.abspath(__file__))) / "aws_arns.json"

# HTML template for the web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AWS Account Cleanup Utility</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            line-height: 1.6;
        }
        h1 {
            text-align: center;
            background-color: #232f3e;
            color: white;
            padding: 20px;
            border-radius: 5px;
        }
        .container {
            border: 1px solid #ddd;
            padding: 20px;
            border-radius: 5px;
            margin-top: 20px;
        }
        .command {
            background-color: #f5f5f5;
            padding: 10px;
            border-radius: 5px;
            font-family: monospace;
            margin: 10px 0;
        }
        .params {
            margin-left: 20px;
        }
        .button {
            background-color: #ff9900;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin-top: 20px;
        }
        .button:hover {
            background-color: #e88b00;
        }
        .result {
            margin-top: 20px;
            padding: 15px;
            border-radius: 5px;
        }
        .success {
            background-color: #d4edda;
            color: #155724;
        }
        .error {
            background-color: #f8d7da;
            color: #721c24;
        }
        pre {
            white-space: pre-wrap;
            background-color: #f5f5f5;
            padding: 10px;
            border-radius: 5px;
        }
        textarea {
            width: 100%;
            height: 300px;
            font-family: monospace;
            padding: 10px;
            border-radius: 5px;
            border: 1px solid #ccc;
            margin-top: 10px;
        }
        .tab {
            overflow: hidden;
            border: 1px solid #ccc;
            background-color: #f1f1f1;
            border-radius: 5px 5px 0 0;
        }
        .tab button {
            background-color: inherit;
            float: left;
            border: none;
            outline: none;
            cursor: pointer;
            padding: 14px 16px;
            transition: 0.3s;
            font-size: 16px;
        }
        .tab button:hover {
            background-color: #ddd;
        }
        .tab button.active {
            background-color: #ccc;
        }
        .tabcontent {
            display: none;
            padding: 20px;
            border: 1px solid #ccc;
            border-top: none;
            border-radius: 0 0 5px 5px;
        }
        .show {
            display: block;
        }
        select {
            width: 100%;
            padding: 8px;
            border-radius: 5px;
            border: 1px solid #ccc;
            margin-bottom: 15px;
            font-size: 16px;
        }
        .loader {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 2s linear infinite;
            display: none;
            margin-left: 10px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .inline {
            display: inline-block;
            vertical-align: middle;
        }
        .arn-container {
            margin-top: 15px;
            margin-bottom: 15px;
        }
        .arn-list {
            list-style-type: none;
            padding: 0;
            margin-top: 10px;
        }
        .arn-item {
            background-color: #f5f5f5;
            padding: 8px 12px;
            margin-bottom: 5px;
            border-radius: 5px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .arn-item span {
            font-family: monospace;
        }
        .arn-item button {
            background-color: #dc3545;
            color: white;
            border: none;
            border-radius: 3px;
            padding: 3px 8px;
            cursor: pointer;
        }
        .arn-item button:hover {
            background-color: #bd2130;
        }
        .arn-input-group {
            display: flex;
            margin-top: 10px;
        }
        .arn-input-group input {
            flex-grow: 1;
            padding: 8px;
            border: 1px solid #ccc;
            border-radius: 5px 0 0 5px;
        }
        .arn-input-group button {
            background-color: #28a745;
            color: white;
            border: none;
            border-radius: 0 5px 5px 0;
            padding: 8px 12px;
            cursor: pointer;
        }
        .arn-input-group button:hover {
            background-color: #218838;
        }
        .arn-textbox {
            width: 100%;
            padding: 8px;
            border-radius: 5px;
            border: 1px solid #ccc;
            margin-top: 5px;
            margin-bottom: 10px;
            font-family: monospace;
        }
        .arn-save-btn {
            background-color: #28a745;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 5px 10px;
            cursor: pointer;
            margin-top: 5px;
        }
        .arn-save-btn:hover {
            background-color: #218838;
        }
        .subsection {
            margin-top: 20px;
            padding-top: 15px;
            border-top: 1px solid #ddd;
        }
        .multi-result {
            margin-top: 15px;
            padding: 10px;
            background-color: #f8f9fa;
            border-radius: 5px;
        }
        .multi-result-heading {
            font-weight: bold;
            margin-bottom: 5px;
        }
    </style>
</head>
<body>
    <h1>AWS Account Cleanup Utility</h1>
    
    <div class="container">
        <p>This utility helps you clean up resources in your AWS account.</p>
        
        <div class="tab">
            <button class="tablinks active" onclick="openTab(event, 'simpleTab')">Simple Mode</button>
            <button class="tablinks" onclick="openTab(event, 'apiTab')">API Mode</button>
            <button class="tablinks" onclick="openTab(event, 'arnTab')">Manage ARNs</button>
        </div>
        
        <!-- Simple Mode Tab -->
        <div id="simpleTab" class="tabcontent show">
            <h3>Select AWS Catalog:</h3>
            <select id="catalog-select" onchange="updateCatalog()">
                {% for catalog in catalogs %}
                <option value="{{ catalog }}" {% if catalog == 'aws.Account' %}selected{% endif %}>{{ catalog }}</option>
                {% endfor %}
            </select>
            
            <h3>Select AWS Account:</h3>
            <select id="arn-select" onchange="updateSelectedArn('simple')">
                {% for arn in arns %}
                <option value="{{ arn }}">{{ arn }}</option>
                {% endfor %}
            </select>
            
            <h3>Command to execute:</h3>
            <div class="command">
                python {{ wcliaccount_path }} -c <span id="selected-catalog">aws.Account</span> -a Cleanup -v 3
            </div>
            
            <h3>Explanation of parameters:</h3>
            <div class="params">
                <p><strong>-c <span id="catalog-param">aws.Account</span></strong>: Target AWS catalog</p>
                <p><strong>-a Cleanup</strong>: Cleanup action</p>
                <p><strong>-v 3</strong>: Verbosity level 3</p>
                <p><strong>Account ARN</strong>: <span id="selected-arn-display">{{ arns[0] if arns else "No ARN selected" }}</span></p>
            </div>
            
            <form action="/run_cleanup" method="post">
                <input type="hidden" id="catalog-input" name="catalog" value="aws.Account">
                <input type="hidden" id="arn-input" name="arn" value="{{ arns[0] if arns else '' }}">
                <input type="submit" class="button" value="Run AWS Cleanup" onclick="return confirm('Are you sure you want to run the AWS cleanup process?');">
            </form>
        </div>
        
        <!-- API Mode Tab -->
        <div id="apiTab" class="tabcontent">
            <h3>API-based Cleanup</h3>
            <p>This mode sends a JSON payload to the AWS cleanup API endpoint.</p>
            
            <label for="api-catalog-select">Select AWS Catalog:</label>
            <div>
                <select id="api-catalog-select" class="inline" onchange="updateApiCatalog()">
                    {% for catalog in catalogs %}
                    <option value="{{ catalog }}" {% if catalog == 'aws.Account' %}selected{% endif %}>{{ catalog }}</option>
                    {% endfor %}
                </select>
                <div class="loader inline" id="loader"></div>
            </div>
            
            <div class="subsection">
                <label for="api-arn-select">Select AWS Account:</label>
                <select id="api-arn-select" onchange="updateSelectedArn('api')">
                    {% for arn in arns %}
                    <option value="{{ arn }}">{{ arn }}</option>
                    {% endfor %}
                </select>
                
                <label for="task-id">Task ID:</label>
                <div style="display: flex; margin-bottom: 15px;">
                    <input type="text" id="task-id" class="arn-textbox" style="margin-bottom: 0; flex-grow: 1;" 
                           placeholder="Enter Task ID or leave empty for auto-generated ID"
                           value="{{ default_task_id }}">
                    <button type="button" onclick="regenerateTaskId()" class="arn-save-btn" style="margin-left: 8px;">
                        Generate New
                    </button>
                </div>
                
                <div style="margin-top: 15px;">
                    <label for="bulk-arns">Run Cleanup for Multiple ARNs (comma-separated):</label>
                    <input type="text" id="bulk-arns" class="arn-textbox" 
                           placeholder="Enter AWS Account ARNs separated by commas (e.g., 123456789012,098765432109)" 
                           value="{{ ','.join(arns) }}">
                    <button type="button" onclick="runMultipleArnCleanup()" class="arn-save-btn">Run for Multiple ARNs</button>
                </div>
            </div>
            
            <form action="/run_api_cleanup" method="post">
                <label for="api_endpoint">API Endpoint:</label><br>
                <input type="text" id="api_endpoint" name="api_endpoint" value="https://81urti13zk.execute-api.us-east-1.amazonaws.com/production/WarpServer" style="width: 100%; padding: 8px; margin-bottom: 10px;"><br>
                
                <input type="hidden" id="task-id-input" name="task_id" value="{{ default_task_id }}">
                
                <label for="json_payload">JSON Payload:</label><br>
                <textarea id="json_payload" name="json_payload">{{ default_payload }}</textarea><br>
                
                <input type="submit" class="button" value="Run API Cleanup" onclick="return updateTaskIdAndConfirm()">
            </form>

            <div id="multi-results-container" style="display: none;">
                <h3>Multiple ARN Cleanup Results</h3>
                <div id="multi-results"></div>
            </div>
        </div>
        
        <!-- Manage ARNs Tab -->
        <div id="arnTab" class="tabcontent">
            <h3>Manage AWS Account ARNs</h3>
            <p>Add, remove, or modify the list of AWS account ARNs available for cleanup operations.</p>
            
            <div class="arn-container">
                <h4>Current ARNs:</h4>
                <ul class="arn-list" id="arn-list">
                    {% for arn in arns %}
                    <li class="arn-item">
                        <span>{{ arn }}</span>
                        <button onclick="removeArn('{{ arn }}')">Remove</button>
                    </li>
                    {% endfor %}
                    {% if not arns %}
                    <li>No ARNs configured</li>
                    {% endif %}
                </ul>
                
                <form action="/add_arn" method="post" class="arn-input-group">
                    <input type="text" id="new-arn" name="arn" placeholder="Enter AWS Account ARN (12-digit number)" pattern="[0-9]{12}" required>
                    <button type="submit">Add ARN</button>
                </form>
            </div>
        </div>
        
        {% if result %}
        <div class="result {{ result_class }}">
            <h3>{{ result_title }}</h3>
            <pre>{{ result }}</pre>
        </div>
        {% endif %}
        
        {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        {% for category, message in messages %}
        <div class="result {{ category }}">
            <p>{{ message }}</p>
        </div>
        {% endfor %}
        {% endif %}
        {% endwith %}
    </div>
    
    <script>
        function openTab(evt, tabName) {
            var i, tabcontent, tablinks;
            tabcontent = document.getElementsByClassName("tabcontent");
            for (i = 0; i < tabcontent.length; i++) {
                tabcontent[i].style.display = "none";
            }
            tablinks = document.getElementsByClassName("tablinks");
            for (i = 0; i < tablinks.length; i++) {
                tablinks[i].className = tablinks[i].className.replace(" active", "");
            }
            document.getElementById(tabName).style.display = "block";
            evt.currentTarget.className += " active";
        }
        
        function updateCatalog() {
            const catalogSelect = document.getElementById('catalog-select');
            const selectedCatalog = catalogSelect.value;
            
            // Update UI elements
            document.getElementById('selected-catalog').textContent = selectedCatalog;
            document.getElementById('catalog-param').textContent = selectedCatalog;
            document.getElementById('catalog-input').value = selectedCatalog;
        }
        
        function updateApiCatalog() {
            const catalogSelect = document.getElementById('api-catalog-select');
            const selectedCatalog = catalogSelect.value;
            const loader = document.getElementById('loader');
            
            // Show loading indicator
            loader.style.display = 'inline-block';
            
            // Fetch updated payload for the selected catalog
            fetch(`/get_catalog_payload/${selectedCatalog}`)
                .then(response => response.json())
                .then(data => {
                    document.getElementById('json_payload').value = data.payload;
                    loader.style.display = 'none';
                })
                .catch(error => {
                    console.error('Error fetching catalog payload:', error);
                    loader.style.display = 'none';
                    alert('Failed to load catalog data. See console for details.');
                });
        }
        
        function updateSelectedArn(mode) {
            const selectId = mode === 'simple' ? 'arn-select' : 'api-arn-select';
            const selectedArn = document.getElementById(selectId).value;
            
            if (mode === 'simple') {
                document.getElementById('selected-arn-display').textContent = selectedArn;
                document.getElementById('arn-input').value = selectedArn;
            } else if (mode === 'api') {
                // Update the ARN in the JSON payload
                updateArnInPayload(selectedArn);
            }
        }
        
        function updateArnInPayload(arn) {
            try {
                const textarea = document.getElementById('json_payload');
                const payload = JSON.parse(textarea.value);
                
                if (payload && payload.Cloud) {
                    payload.Cloud.AccountARN = arn;
                    textarea.value = JSON.stringify(payload, null, 4);
                }
            } catch (error) {
                console.error('Error updating ARN in payload:', error);
            }
        }
        
        function updateTaskIdInPayload() {
            try {
                const taskId = document.getElementById('task-id').value;
                document.getElementById('task-id-input').value = taskId;
                
                const textarea = document.getElementById('json_payload');
                const payload = JSON.parse(textarea.value);
                
                if (payload && payload.WarpHeader) {
                    payload.WarpHeader.TaskID = taskId;
                    textarea.value = JSON.stringify(payload, null, 4);
                }
                
                return true;
            } catch (error) {
                console.error('Error updating Task ID in payload:', error);
                return false;
            }
        }
        
        function updateTaskIdAndConfirm() {
            updateTaskIdInPayload();
            return confirm('Are you sure you want to run the AWS cleanup process using the API?');
        }
        
        function regenerateTaskId() {
            const date = new Date();
            const timestamp = date.toISOString().replace(/[:\-T]/g, '').slice(0, 14);
            const arn = document.getElementById('api-arn-select').value;
            const catalog = document.getElementById('api-catalog-select').value.replace(/\./g, '');
            const randomPart = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
            
            const taskId = `TCS${catalog}-${timestamp}-${randomPart}-${arn}`;
            document.getElementById('task-id').value = taskId;
            updateTaskIdInPayload();
        }
        
        function removeArn(arn) {
            if (confirm('Are you sure you want to remove this ARN?')) {
                window.location.href = `/remove_arn?arn=${arn}`;
            }
        }
        
        function runMultipleArnCleanup() {
            const bulkArnsInput = document.getElementById('bulk-arns').value;
            const arnsArray = bulkArnsInput.split(',')
                .map(arn => arn.trim())
                .filter(arn => arn.length === 12 && /^\d+$/.test(arn));
                
            if (arnsArray.length === 0) {
                alert('Please enter at least one valid 12-digit AWS account ARN.');
                return;
            }
            
            if (!confirm(`Are you sure you want to run cleanup for ${arnsArray.length} ARNs?`)) {
                return;
            }
            
            const apiEndpoint = document.getElementById('api_endpoint').value;
            const jsonPayload = document.getElementById('json_payload').value;
            
            try {
                const basePayload = JSON.parse(jsonPayload);
                const resultsContainer = document.getElementById('multi-results-container');
                const resultsDiv = document.getElementById('multi-results');
                
                // Show the results container
                resultsContainer.style.display = 'block';
                resultsDiv.innerHTML = '<p>Processing multiple ARNs... Please wait.</p>';
                
                // Process each ARN
                let completedRequests = 0;
                const results = [];
                
                arnsArray.forEach(arn => {
                    // Clone the payload and replace the ARN
                    const payload = JSON.parse(JSON.stringify(basePayload));
                    if (payload.Cloud) {
                        payload.Cloud.AccountARN = arn;
                    }
                    
                    // Generate a unique Task ID for this ARN
                    if (payload.WarpHeader) {
                        const date = new Date();
                        const timestamp = date.toISOString().replace(/[:\-T]/g, '').slice(0, 14);
                        const catalog = document.getElementById('api-catalog-select').value.replace(/\./g, '');
                        const randomPart = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
                        
                        payload.WarpHeader.TaskID = `TCS${catalog}-${timestamp}-${randomPart}-${arn}`;
                    }
                    
                    // Send the request for this ARN
                    fetch(apiEndpoint, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify(payload),
                    })
                    .then(response => {
                        const result = {
                            arn: arn,
                            status: response.status,
                            statusText: response.statusText,
                            taskId: payload.WarpHeader ? payload.WarpHeader.TaskID : 'N/A'
                        };
                        
                        return response.text().then(text => {
                            try {
                                result.response = JSON.parse(text);
                            } catch {
                                result.response = text;
                            }
                            return result;
                        });
                    })
                    .then(result => {
                        results.push(result);
                        completedRequests++;
                        
                        // Update results display
                        updateMultiResults(results, completedRequests, arnsArray.length);
                    })
                    .catch(error => {
                        results.push({
                            arn: arn, 
                            status: 'Error', 
                            error: error.message
                        });
                        completedRequests++;
                        
                        // Update results display
                        updateMultiResults(results, completedRequests, arnsArray.length);
                    });
                });
            } catch (error) {
                alert('Error parsing JSON payload: ' + error.message);
            }
        }
        
        function updateMultiResults(results, completed, total) {
            const resultsDiv = document.getElementById('multi-results');
            let html = `<p>Completed ${completed} of ${total} requests</p>`;
            
            results.forEach(result => {
                const isSuccess = result.status >= 200 && result.status < 300;
                const statusClass = isSuccess ? 'success' : 'error';
                
                html += `<div class="multi-result ${statusClass}">`;
                html += `<div class="multi-result-heading">ARN: ${result.arn}</div>`;
                
                if (result.taskId) {
                    html += `<div>Task ID: ${result.taskId}</div>`;
                }
                
                if (result.status) {
                    html += `<div>Status: ${result.status} ${result.statusText || ''}</div>`;
                }
                
                if (result.error) {
                    html += `<div>Error: ${result.error}</div>`;
                } else if (typeof result.response === 'object') {
                    html += `<pre>${JSON.stringify(result.response, null, 2)}</pre>`;
                } else if (result.response) {
                    html += `<pre>${result.response}</pre>`;
                }
                
                html += `</div>`;
            });
            
            resultsDiv.innerHTML = html;
        }
    </script>
</body>
</html>
"""

def get_wcliaccount_path():
    """Get the path to wcliaccount.py"""
    return Path(os.path.dirname(os.path.abspath(__file__))) / "Engine" / "wcli" / "wcliaccount.py"

def get_aws_catalogs():
    """Get available AWS catalogs from the Engine/aws directory"""
    aws_dir = Path(os.path.dirname(os.path.abspath(__file__))) / "Engine" / "aws"
    
    if not aws_dir.exists():
        return ["aws.Account"]  # Default if directory not found
    
    # Look for JSON files or directories that might represent catalogs
    catalogs = []
    
    # Check for json files
    for file_path in aws_dir.glob("*.json"):
        catalog_name = file_path.stem
        catalogs.append(f"aws.{catalog_name}")
    
    # Check for directories
    for dir_path in aws_dir.iterdir():
        if dir_path.is_dir():
            catalogs.append(f"aws.{dir_path.name}")
    
    # If no catalogs found, return default
    if not catalogs:
        return ["aws.Account"]
        
    return sorted(catalogs)

def get_aws_arns():
    """Get the list of configured AWS account ARNs"""
    if not ARN_FILE.exists():
        # Initialize with default ARN
        default_arns = ["886436947624"]
        save_aws_arns(default_arns)
        return default_arns
        
    try:
        with open(ARN_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        # If file exists but is corrupted, initialize with default
        default_arns = ["886436947624"]
        save_aws_arns(default_arns)
        return default_arns

def save_aws_arns(arns):
    """Save the list of AWS account ARNs"""
    with open(ARN_FILE, 'w') as f:
        json.dump(arns, f, indent=2)

def generate_task_id(catalog, arn):
    """Generate a default Task ID using catalog and ARN"""
    now = datetime.datetime.now()
    timestamp = now.strftime('%m-%d-%H')
    random_part = str(int(time.time()) % 100000).zfill(5)
    catalog_code = catalog.replace('.', '')
    
    # Format similar to example: TCStestlab-03-02-18-886436947624
    return f"TCS{catalog_code}-{timestamp}-{random_part}-{arn}"

def get_default_payload(catalog="aws.Account", arn="886436947624"):
    """Returns the default cleanup payload for the specified catalog and ARN"""
    # Generate default Task ID
    task_id = generate_task_id(catalog, arn)
    
    # Try to find catalog-specific defaults in wcli directory
    wcli_dir = Path(os.path.dirname(os.path.abspath(__file__))) / "Engine" / "wcli"
    catalog_defaults_file = wcli_dir / f"{catalog.replace('.', '_')}_defaults.json"
    
    if catalog_defaults_file.exists():
        try:
            with open(catalog_defaults_file, 'r') as f:
                default_content = f.read()
                # Try to update ARN and Task ID in the default content if it's valid JSON
                try:
                    default_json = json.loads(default_content)
                    if "Cloud" in default_json and "AccountARN" in default_json["Cloud"]:
                        default_json["Cloud"]["AccountARN"] = arn
                    
                    if "WarpHeader" in default_json:
                        default_json["WarpHeader"]["TaskID"] = task_id
                        
                        # Fix duplicate aws. prefix if present
                        if "CatalogName" in default_json["WarpHeader"]:
                            catalog_name = default_json["WarpHeader"]["CatalogName"]
                            if catalog_name.startswith("aws.aws."):
                                default_json["WarpHeader"]["CatalogName"] = catalog_name.replace("aws.aws.", "aws.")
                    
                        return json.dumps(default_json, indent=4)
                except:
                    pass
                return default_content
        except Exception:
            pass  # Fall back to generated default
    
    # Generate default payload
    default_payload = {
        "WarpHeader":{
            "TaskType": "Cleanup", 
            "TaskID": task_id,  # Use the generated Task ID
            "SchemaVersion": "1.0",
            "AccessID": "09d5a52d-8a90-4c18-a685-753a7f9eea27", 
            "CallbackURL": "https://warp.nuvepro.com/warp/nullpost.cgi",
            "UserName": "labuser@nuvepro.com",
            "UserID": arn,
            "CatalogID": "22B01915-E1C5-4CEB-A8C3-9B03FD8203C6",
            "CatalogName": catalog
        }, 
        "Cloud":{
            "Name": "AMAZON", 
            "AccessKeyID": os.getenv("AWS_ACCESS_KEY_ID", ""),
            "SecretAccessKey": os.getenv("AWS_SECRET_ACCESS_KEY", ""),
            "AccountARN": arn,
            "RoleName": "nl-admin-dont-del",
            "Location": "us-east-1"
        }, 
        "Elements": {
            catalog.replace(".", ""): {}
        }
    }
    
    # Add default cleanup actions based on catalog
    element_key = catalog.replace(".", "")
    
    # For Account catalog, add regions
    if catalog == "aws.Account":
        regions = [
            "ap-northeast-1", "ap-northeast-2", "ap-south-1", "ap-southeast-1", 
            "ap-southeast-2", "ca-central-1", "eu-central-1", "eu-north-1", 
            "eu-west-1", "eu-west-2", "eu-west-3", "us-west-1", "us-west-2", 
            "us-east-1", "us-east-2"
        ]
        
        for i, region in enumerate(regions):
            id_num = i + 1
            default_payload["Elements"][element_key][f"#ID{id_num}"] = {
                "Name": "DeleteResource",
                "Type": "ALL",
                "Action": "Cleanup",
                "Region": region,
                "IgnoreErrors": "False"
            }
    else:
        # Generic cleanup action for other catalogs
        default_payload["Elements"][element_key]["#ID1"] = {
            "Name": "DeleteResource",
            "Type": "ALL",
            "Action": "Cleanup",
            "Region": "us-east-1",
            "IgnoreErrors": "False"
        }
    
    return json.dumps(default_payload, indent=4)

@app.route('/')
def index():
    """Display the main web interface"""
    wcliaccount_path = get_wcliaccount_path()
    catalogs = get_aws_catalogs()
    arns = get_aws_arns()
    selected_arn = arns[0] if arns else ""
    
    # Generate a default Task ID for the interface
    default_task_id = generate_task_id("aws.Account", selected_arn)
    
    return render_template_string(
        HTML_TEMPLATE, 
        wcliaccount_path=wcliaccount_path,
        catalogs=catalogs,
        arns=arns,
        default_task_id=default_task_id,
        default_payload=get_default_payload(catalog="aws.Account", arn=selected_arn),
        result=request.args.get('result'),
        result_class=request.args.get('result_class'),
        result_title=request.args.get('result_title')
    )

@app.route('/get_catalog_payload/<catalog>')
def get_catalog_payload(catalog):
    """Return the default payload for the specified catalog"""
    try:
        arns = get_aws_arns()
        selected_arn = arns[0] if arns else "886436947624"
        payload = get_default_payload(catalog, selected_arn)
        return jsonify({'payload': payload})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/add_arn', methods=['POST'])
def add_arn():
    """Add a new ARN to the list"""
    arn = request.form.get('arn', '')
    
    if not arn or not arn.isdigit() or len(arn) != 12:
        flash("Invalid ARN. Please enter a valid 12-digit AWS account number.", "error")
        return redirect(url_for('index'))
    
    arns = get_aws_arns()
    
    if arn in arns:
        flash(f"ARN {arn} already exists.", "error")
    else:
        arns.append(arn)
        save_aws_arns(arns)
        flash(f"ARN {arn} added successfully.", "success")
    
    return redirect(url_for('index'))

@app.route('/remove_arn')
def remove_arn():
    """Remove an ARN from the list"""
    arn = request.args.get('arn', '')
    arns = get_aws_arns()
    
    if arn in arns:
        arns.remove(arn)
        save_aws_arns(arns)
        flash(f"ARN {arn} removed successfully.", "success")
    else:
        flash(f"ARN {arn} not found.", "error")
    
    return redirect(url_for('index'))

@app.route('/run_cleanup', methods=['POST'])
def run_cleanup():
    """Run the AWS cleanup process using wcliaccount.py"""
    wcliaccount_path = get_wcliaccount_path()
    
    if not wcliaccount_path.exists():
        flash(f"Error: Could not find wcliaccount.py at {wcliaccount_path}", "error")
        return redirect(url_for('index'))
    
    # Get selected catalog and ARN
    catalog = request.form.get('catalog', 'aws.Account')
    arn = request.form.get('arn', '')
    
    # Create a temporary JSON file with ARN information
    temp_config = {
        "AccountARN": arn,
        "AccessKeyID": os.getenv("AWS_ACCESS_KEY_ID", ""),
        "SecretAccessKey": os.getenv("AWS_SECRET_ACCESS_KEY", ""),
    }
    
    temp_config_file = Path(os.path.dirname(os.path.abspath(__file__))) / "temp_config.json"
    
    with open(temp_config_file, 'w') as f:
        json.dump(temp_config, f)
    
    try:
        command = [
            sys.executable,
            str(wcliaccount_path),
            "-c", catalog,
            "-a", "Cleanup",
            "-v", "3"
        ]
        
        if arn:  # Add config file parameter if ARN is provided
            command.extend(["-f", str(temp_config_file)])
        
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )
        
        # Clean up temp file
        if temp_config_file.exists():
            os.remove(temp_config_file)
        
        return redirect(url_for(
            'index',
            result=result.stdout,
            result_class="success",
            result_title=f"Cleanup for {catalog} (ARN: {arn}) completed successfully"
        ))
    except subprocess.CalledProcessError as e:
        # Clean up temp file
        if temp_config_file.exists():
            os.remove(temp_config_file)
            
        return redirect(url_for(
            'index',
            result=f"Error Code: {e.returncode}\n\nSTDOUT:\n{e.stdout}\n\nSTDERR:\n{e.stderr}",
            result_class="error",
            result_title=f"Cleanup for {catalog} (ARN: {arn}) failed"
        ))

@app.route('/run_api_cleanup', methods=['POST'])
def run_api_cleanup():
    """Run the AWS cleanup process using the API endpoint"""
    try:
        api_endpoint = request.form.get('api_endpoint')
        json_payload = request.form.get('json_payload')
        task_id = request.form.get('task_id', '')
        
        # Validate JSON
        try:
            payload_dict = json.loads(json_payload)
            
            # Set Task ID if provided
            if task_id and "WarpHeader" in payload_dict:
                payload_dict["WarpHeader"]["TaskID"] = task_id
                json_payload = json.dumps(payload_dict)
                
        except json.JSONDecodeError as e:
            return redirect(url_for(
                'index',
                result=f"Invalid JSON: {str(e)}",
                result_class="error",
                result_title="JSON Validation Error"
            ))
        
        # Send request to API
        headers = {'Content-Type': 'application/json'}
        response = requests.post(api_endpoint, data=json_payload, headers=headers)
        
        if response.status_code >= 200 and response.status_code < 300:
            result_class = "success"
            result_title = "API Cleanup Request Sent Successfully"
        else:
            result_class = "error"
            result_title = f"API Cleanup Failed (Status Code: {response.status_code})"
        
        # Try to format JSON response if possible
        try:
            formatted_response = json.dumps(response.json(), indent=4)
        except:
            formatted_response = response.text
            
        return redirect(url_for(
            'index',
            result=f"Status Code: {response.status_code}\n\nTask ID: {task_id}\n\nResponse:\n{formatted_response}",
            result_class=result_class,
            result_title=result_title
        ))
    except Exception as e:
        return redirect(url_for(
            'index',
            result=f"Error: {str(e)}",
            result_class="error",
            result_title="API Request Failed"
        ))

def main():
    """
    Run the Flask web application for AWS Account Cleanup
    """
    wcliaccount_path = get_wcliaccount_path()
    
    if not wcliaccount_path.exists():
        print(f"Error: Could not find wcliaccount.py at {wcliaccount_path}")
        print("Please ensure you're running this script from the correct directory.")
        return 1
    
    print("=" * 60)
    print(" AWS Account Cleanup Utility Web Interface ".center(60, "="))
    print("=" * 60)
    print(f"\nStarting web server. Access the interface at http://127.0.0.1:5000")
    
    # Run Flask app
    app.run(debug=True)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
