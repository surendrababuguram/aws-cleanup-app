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
    const credName = document.getElementById('api-cred-select').value;
    
    // Show loading indicator
    loader.style.display = 'inline-block';
    
    // Fetch updated payload for the selected catalog with the current credential
    fetch(`/api/payload/${selectedCatalog}?credential=${encodeURIComponent(credName)}`)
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

// Remove the updateTaskIdInPayload function since we're no longer manually setting Task IDs
// function updateTaskIdInPayload() { ... }

// Remove the updateTaskIdAndConfirm function since Task IDs are now generated server-side
// function updateTaskIdAndConfirm() { ... }

// Remove the regenerateTaskId function since we're generating Task IDs server-side
// function regenerateTaskId() { ... }

// Add a new function to just confirm API cleanup
function confirmApiCleanup() {
    const selectedCred = document.getElementById('api-cred-select').value;
    document.getElementById('api-cred-input').value = selectedCred;
    return confirm('Are you sure you want to run the AWS cleanup process using the API?');
}

function removeArn(arn) {
    if (confirm('Are you sure you want to remove this ARN?')) {
        window.location.href = `/arn/remove?arn=${arn}`;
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
    const jsonPayloadText = document.getElementById('json_payload').value;
    const credName = document.getElementById('api-cred-select').value;
    const catalogName = document.getElementById('api-catalog-select').value;
    
    // Validate JSON before proceeding
    try {
        // Make sure we have valid JSON
        if (!jsonPayloadText || jsonPayloadText.trim() === '' || jsonPayloadText === 'undefined') {
            throw new Error('Empty or invalid JSON payload');
        }
        JSON.parse(jsonPayloadText); // Just to validate
    } catch (error) {
        console.error('JSON parsing error:', error);
        alert(`Error parsing JSON payload: ${error.message}\n\nPlease make sure the payload is valid JSON.`);
        return;
    }
    
    const resultsContainer = document.getElementById('multi-results-container');
    const resultsDiv = document.getElementById('multi-results');
    
    // Show the results container and loading message
    resultsContainer.style.display = 'block';
    resultsDiv.innerHTML = '<p>Processing multiple ARNs... Please wait. This may take several minutes for a large number of ARNs.</p>';
    
    // Use the new server-side endpoint for processing multiple ARNs
    fetch('/api/multi_cleanup', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            arns: arnsArray,
            endpoint: apiEndpoint,
            payload: jsonPayloadText,
            credential: credName,
            catalog: catalogName
        })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`Server returned status: ${response.status} ${response.statusText}`);
        }
        return response.json();
    })
    .then(data => {
        if (!data.success) {
            throw new Error(data.error || 'Unknown error occurred');
        }
        
        console.log('Multi-ARN cleanup completed:', data);
        updateMultiResults(data.results, data.completed, data.total);
    })
    .catch(error => {
        console.error('Error in multiple ARN cleanup:', error);
        resultsDiv.innerHTML = `
            <div class="result error">
                <h3>Error Processing Multiple ARNs</h3>
                <p>${error.message}</p>
                <p>Please check the console for more details or try again.</p>
            </div>
        `;
    });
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

function updateSelectedCred(mode) {
    const selectId = mode === 'simple' ? 'cred-select' : 'api-cred-select';
    const selectedCred = document.getElementById(selectId).value;
    
    if (mode === 'simple') {
        document.getElementById('selected-cred-display').textContent = selectedCred;
        document.getElementById('cred-input').value = selectedCred;
    } else if (mode === 'api') {
        document.getElementById('api-cred-input').value = selectedCred;
        updateCredInPayload(selectedCred);
    }
}

function updateCredInPayload(credName) {
    try {
        // We'll update credentials server-side since we don't want to expose secrets in JavaScript
        const apiCatalog = document.getElementById('api-catalog-select').value;
        
        // Show loading indicator
        const loader = document.getElementById('loader');
        if (loader) loader.style.display = 'inline-block';
        
        // Fetch updated payload with the new credentials
        fetch(`/api/payload/${apiCatalog}?credential=${encodeURIComponent(credName)}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`Server returned ${response.status}: ${response.statusText}`);
                }
                return response.json();
            })
            .then(data => {
                if (data && data.payload) {
                    document.getElementById('json_payload').value = data.payload;
                } else {
                    throw new Error('Server returned empty or invalid payload');
                }
                
                if (loader) loader.style.display = 'none';
            })
            .catch(error => {
                console.error('Error updating credentials in payload:', error);
                if (loader) loader.style.display = 'none';
                alert('Failed to load credential data: ' + error.message);
            });
    } catch (error) {
        console.error('Error updating credentials in payload:', error);
        if (document.getElementById('loader')) 
            document.getElementById('loader').style.display = 'none';
    }
}

// Replace updateTaskIdCredAndConfirm with this
function updateSelectedCredAndConfirm() {
    const selectedCred = document.getElementById('api-cred-select').value;
    document.getElementById('api-cred-input').value = selectedCred;
    return confirm('Are you sure you want to run the AWS cleanup process using the API?');
}

function setDefaultCredential(name) {
    if (confirm(`Set "${name}" as the default credentials?`)) {
        window.location.href = `/credentials/set_default?name=${encodeURIComponent(name)}`;
    }
}

function removeCredential(name) {
    if (confirm(`Are you sure you want to delete the credentials "${name}"? This action cannot be undone.`)) {
        window.location.href = `/credentials/remove?name=${encodeURIComponent(name)}`;
    }
}

// Initialize event listeners when the document is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize catalog 
    updateCatalog();
    
    // Initialize credential selectors
    const credSelect = document.getElementById('cred-select');
    if (credSelect) {
        updateSelectedCred('simple');
    }
    
    // Initialize API credential selector
    const apiCredSelect = document.getElementById('api-cred-select');
    if (apiCredSelect) {
        updateSelectedCred('api');
    }
});

// Update this function to generate task IDs without TCS prefix
function generateTaskId(catalog, arn) {
    const date = new Date();
    const timestamp = date.toISOString().replace(/[:\-T]/g, '').slice(0, 14);
    const catalogCode = catalog.replace(/\./g, '');
    const randomPart = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
    
    // Remove TCS prefix from task ID format
    return `${catalogCode}-${timestamp}-${randomPart}-${arn}`;
}
