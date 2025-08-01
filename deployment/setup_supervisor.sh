#!/bin/bash

# Supervisor Configuration Script for AWS Cleanup Application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="aws-cleanup-app"
APP_USER="awscleanup"
APP_DIR="/opt/aws-cleanup-app"

echo -e "${BLUE}=== Configuring Supervisor for AWS Cleanup Application ===${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Create Supervisor configuration
echo -e "${BLUE}Creating Supervisor configuration...${NC}"

cat > /etc/supervisor/conf.d/$APP_NAME.conf << EOF
[program:$APP_NAME]
command=$APP_DIR/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --timeout 120 --worker-class sync --max-requests 1000 --max-requests-jitter 100 aws_cleanup_app.app:app
directory=$APP_DIR
user=$APP_USER
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/supervisor/$APP_NAME.log
stdout_logfile_maxbytes=50MB
stdout_logfile_backups=10
environment=PATH="$APP_DIR/venv/bin",FLASK_ENV="production"

[program:$APP_NAME-worker]
command=$APP_DIR/venv/bin/python -m aws_cleanup_app.worker
directory=$APP_DIR
user=$APP_USER
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/supervisor/$APP_NAME-worker.log
stdout_logfile_maxbytes=50MB
stdout_logfile_backups=10
numprocs=2
process_name=%(program_name)s_%(process_num)02d
environment=PATH="$APP_DIR/venv/bin",FLASK_ENV="production"
EOF

# Create log directory
mkdir -p /var/log/supervisor
chown supervisor:supervisor /var/log/supervisor

# Reload Supervisor configuration
echo -e "${BLUE}Reloading Supervisor configuration...${NC}"
supervisorctl reread
supervisorctl update

# Start the application
echo -e "${BLUE}Starting application services...${NC}"
supervisorctl start $APP_NAME
supervisorctl start $APP_NAME-worker:*

# Enable Supervisor service
systemctl enable supervisor

echo -e "${GREEN}Supervisor configured successfully!${NC}"
echo -e "${YELLOW}Application status:${NC}"
supervisorctl status
