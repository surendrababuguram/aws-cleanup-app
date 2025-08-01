#!/bin/bash

# AWS Cleanup Application Deployment Script for Linux VM
# This script automates the deployment of the AWS cleanup application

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
SERVICE_NAME="aws-cleanup-app"
PYTHON_VERSION="3.9"
DOMAIN="your-domain.com"  # Change this to your domain
EMAIL="your-email@domain.com"  # Change this for SSL certificate

echo -e "${BLUE}=== AWS Cleanup Application Deployment Script ===${NC}"
echo -e "${YELLOW}Starting deployment process...${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Update system
echo -e "${BLUE}Step 1: Updating system packages...${NC}"
apt update && apt upgrade -y

# Install required packages
echo -e "${BLUE}Step 2: Installing required packages...${NC}"
apt install -y python3 python3-pip python3-venv nginx supervisor ufw git curl wget

# Create application user
echo -e "${BLUE}Step 3: Creating application user...${NC}"
if ! id "$APP_USER" &>/dev/null; then
    useradd -r -s /bin/bash -d $APP_DIR $APP_USER
    echo -e "${GREEN}User $APP_USER created${NC}"
else
    echo -e "${YELLOW}User $APP_USER already exists${NC}"
fi

# Create application directory
echo -e "${BLUE}Step 4: Setting up application directory...${NC}"
mkdir -p $APP_DIR
chown $APP_USER:$APP_USER $APP_DIR

# Copy application files (assumes current directory has the app)
echo -e "${BLUE}Step 5: Copying application files...${NC}"
cp -r aws_cleanup_app $APP_DIR/
cp -r deployment $APP_DIR/
cp *.py $APP_DIR/ 2>/dev/null || true
cp *.json $APP_DIR/ 2>/dev/null || true
cp *.csv $APP_DIR/ 2>/dev/null || true

# Set permissions
chown -R $APP_USER:$APP_USER $APP_DIR
chmod -R 755 $APP_DIR

# Create Python virtual environment
echo -e "${BLUE}Step 6: Creating Python virtual environment...${NC}"
sudo -u $APP_USER python3 -m venv $APP_DIR/venv
sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip

# Install Python dependencies
echo -e "${BLUE}Step 7: Installing Python dependencies...${NC}"
sudo -u $APP_USER $APP_DIR/venv/bin/pip install -r $APP_DIR/deployment/requirements.txt

# Create environment file
echo -e "${BLUE}Step 8: Creating environment configuration...${NC}"
cat > $APP_DIR/.env << EOF
FLASK_APP=aws_cleanup_app.app
FLASK_ENV=production
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
BASE_DIR=$APP_DIR
DEBUG=False
HOST=0.0.0.0
PORT=5000
EOF

chown $APP_USER:$APP_USER $APP_DIR/.env
chmod 600 $APP_DIR/.env

echo -e "${GREEN}Deployment script completed successfully!${NC}"
echo -e "${YELLOW}Next steps:${NC}"
echo -e "1. Configure Nginx (run setup_nginx.sh)"
echo -e "2. Configure Supervisor (run setup_supervisor.sh)"
echo -e "3. Configure firewall (run setup_firewall.sh)"
echo -e "4. Start services"
