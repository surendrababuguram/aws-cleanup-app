#!/bin/bash

# Complete Deployment Script - One-command deployment
# This script combines all deployment steps into a single command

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
DOMAIN="${1:-localhost}"  # Pass domain as first argument
EMAIL="${2:-admin@localhost}"  # Pass email as second argument

echo -e "${BLUE}"
echo "=========================================="
echo "  AWS Cleanup Application Deployment"
echo "=========================================="
echo -e "${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   echo "Usage: sudo $0 [domain] [email]"
   echo "Example: sudo $0 example.com admin@example.com"
   exit 1
fi

echo -e "${YELLOW}Configuration:${NC}"
echo "Domain: $DOMAIN"
echo "Email: $EMAIL"
echo "App Directory: $APP_DIR"
echo ""

read -p "Continue with deployment? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Deployment cancelled.${NC}"
    exit 1
fi

# Step 1: System Update and Package Installation
echo -e "${BLUE}[1/10] Updating system and installing packages...${NC}"
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv nginx supervisor ufw git curl wget certbot python3-certbot-nginx

# Step 2: Create Application User
echo -e "${BLUE}[2/10] Creating application user...${NC}"
if ! id "$APP_USER" &>/dev/null; then
    useradd -r -s /bin/bash -d $APP_DIR $APP_USER
    echo -e "${GREEN}User $APP_USER created${NC}"
else
    echo -e "${YELLOW}User $APP_USER already exists${NC}"
fi

# Step 3: Setup Application Directory
echo -e "${BLUE}[3/10] Setting up application directory...${NC}"
mkdir -p $APP_DIR
mkdir -p $APP_DIR/logs
mkdir -p /opt/backups

# Copy application files (assumes script is run from app directory)
cp -r aws_cleanup_app $APP_DIR/
cp -r deployment $APP_DIR/
cp *.py $APP_DIR/ 2>/dev/null || true
cp *.json $APP_DIR/ 2>/dev/null || true
cp *.csv $APP_DIR/ 2>/dev/null || true

# Set permissions
chown -R $APP_USER:$APP_USER $APP_DIR
chmod -R 755 $APP_DIR

# Step 4: Python Environment Setup
echo -e "${BLUE}[4/10] Setting up Python environment...${NC}"
sudo -u $APP_USER python3 -m venv $APP_DIR/venv
sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip
sudo -u $APP_USER $APP_DIR/venv/bin/pip install -r $APP_DIR/deployment/requirements.txt

# Step 5: Application Configuration
echo -e "${BLUE}[5/10] Configuring application...${NC}"
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')

cat > $APP_DIR/.env << EOF
FLASK_APP=aws_cleanup_app.app
FLASK_ENV=production
SECRET_KEY=$SECRET_KEY
BASE_DIR=$APP_DIR
DEBUG=False
HOST=0.0.0.0
PORT=5000
EOF

chown $APP_USER:$APP_USER $APP_DIR/.env
chmod 600 $APP_DIR/.env

# Step 6: Supervisor Configuration
echo -e "${BLUE}[6/10] Configuring Supervisor...${NC}"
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
EOF

supervisorctl reread
supervisorctl update
supervisorctl start $APP_NAME

# Step 7: Nginx Configuration
echo -e "${BLUE}[7/10] Configuring Nginx...${NC}"
cat > /etc/nginx/sites-available/$APP_NAME << EOF
server {
    listen 80;
    server_name $DOMAIN;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    
    # Logging
    access_log /var/log/nginx/${APP_NAME}_access.log;
    error_log /var/log/nginx/${APP_NAME}_error.log;
    
    # Static files
    location /static {
        alias $APP_DIR/aws_cleanup_app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # Main application
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Health check
    location /health {
        proxy_pass http://127.0.0.1:5000/health;
        access_log off;
    }
}
EOF

# Enable site and remove default
ln -sf /etc/nginx/sites-available/$APP_NAME /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl reload nginx
systemctl enable nginx

# Step 8: Firewall Configuration
echo -e "${BLUE}[8/10] Configuring firewall...${NC}"
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow from 127.0.0.1 to any port 5000
ufw limit ssh
ufw --force enable

# Step 9: SSL Setup (if domain is not localhost)
if [[ "$DOMAIN" != "localhost" && "$DOMAIN" != "127.0.0.1" ]]; then
    echo -e "${BLUE}[9/10] Setting up SSL certificate...${NC}"
    
    # Stop nginx temporarily
    systemctl stop nginx
    
    # Get certificate
    certbot certonly --standalone -d $DOMAIN --email $EMAIL --agree-tos --no-eff-email --non-interactive
    
    if [ $? -eq 0 ]; then
        # Update nginx config for SSL
        cat > /etc/nginx/sites-available/$APP_NAME << EOF
# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name $DOMAIN;
    return 301 https://\$server_name\$request_uri;
}

# HTTPS server
server {
    listen 443 ssl http2;
    server_name $DOMAIN;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/$DOMAIN/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    
    # Logging
    access_log /var/log/nginx/${APP_NAME}_access.log;
    error_log /var/log/nginx/${APP_NAME}_error.log;
    
    # Static files
    location /static {
        alias $APP_DIR/aws_cleanup_app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # Main application
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Health check
    location /health {
        proxy_pass http://127.0.0.1:5000/health;
        access_log off;
    }
}
EOF
        
        # Setup auto-renewal
        (crontab -l 2>/dev/null; echo "0 2 * * * certbot renew --quiet --post-hook 'systemctl reload nginx'") | crontab -
    fi
    
    # Start nginx
    systemctl start nginx
else
    echo -e "${YELLOW}[9/10] Skipping SSL setup for localhost${NC}"
fi

# Step 10: Setup Management Tools
echo -e "${BLUE}[10/10] Setting up management tools...${NC}"

# Make management script executable and create symlink
chmod +x $APP_DIR/deployment/manage_app.sh
ln -sf $APP_DIR/deployment/manage_app.sh /usr/local/bin/aws-app

# Create daily backup cron job
(crontab -l 2>/dev/null; echo "0 2 * * * /usr/local/bin/aws-app backup") | crontab -

# Add health check route to application
cat > $APP_DIR/health_check.py << EOF
from flask import jsonify
import psutil
import os

def setup_health_check(app):
    @app.route('/health')
    def health_check():
        try:
            # Check disk space
            disk_usage = psutil.disk_usage('/')
            disk_percent = (disk_usage.used / disk_usage.total) * 100
            
            # Check memory
            memory = psutil.virtual_memory()
            
            # Check if app files exist
            app_healthy = os.path.exists('$APP_DIR/aws_cleanup_app')
            
            status = {
                'status': 'healthy' if app_healthy and disk_percent < 90 else 'warning',
                'disk_usage_percent': round(disk_percent, 2),
                'memory_usage_percent': round(memory.percent, 2),
                'app_directory_exists': app_healthy
            }
            
            return jsonify(status), 200 if status['status'] == 'healthy' else 503
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 500
EOF

# Final system check
echo -e "${BLUE}Running final system check...${NC}"
sleep 5

# Check if application is responding
if curl -sf http://localhost:5000/health > /dev/null 2>&1; then
    APP_STATUS="${GREEN}✓ Running${NC}"
else
    APP_STATUS="${RED}✗ Not responding${NC}"
fi

# Check if nginx is running
if systemctl is-active --quiet nginx; then
    NGINX_STATUS="${GREEN}✓ Running${NC}"
else
    NGINX_STATUS="${RED}✗ Not running${NC}"
fi

echo -e "${GREEN}"
echo "=========================================="
echo "         DEPLOYMENT COMPLETED!"
echo "=========================================="
echo -e "${NC}"

echo -e "${BLUE}Application Status:${NC}"
echo -e "  Application: $APP_STATUS"
echo -e "  Nginx: $NGINX_STATUS"
echo -e "  Firewall: ${GREEN}✓ Configured${NC}"

echo ""
echo -e "${BLUE}Access Information:${NC}"
if [[ "$DOMAIN" != "localhost" && "$DOMAIN" != "127.0.0.1" ]]; then
    echo -e "  URL: ${GREEN}https://$DOMAIN${NC}"
    echo -e "  HTTP: ${YELLOW}http://$DOMAIN${NC} (redirects to HTTPS)"
else
    echo -e "  URL: ${GREEN}http://$DOMAIN${NC}"
fi

echo ""
echo -e "${BLUE}Management Commands:${NC}"
echo -e "  Start:    ${YELLOW}aws-app start${NC}"
echo -e "  Stop:     ${YELLOW}aws-app stop${NC}"
echo -e "  Restart:  ${YELLOW}aws-app restart${NC}"
echo -e "  Status:   ${YELLOW}aws-app status${NC}"
echo -e "  Logs:     ${YELLOW}aws-app logs${NC}"
echo -e "  Health:   ${YELLOW}aws-app health${NC}"
echo -e "  Backup:   ${YELLOW}aws-app backup${NC}"

echo ""
echo -e "${BLUE}Default Login:${NC}"
echo -e "  Username: ${YELLOW}admin${NC}"
echo -e "  Password: ${YELLOW}admin123${NC}"
echo -e "  ${RED}⚠ Change the default password immediately!${NC}"

echo ""
echo -e "${BLUE}Important Files:${NC}"
echo -e "  App Directory: ${YELLOW}$APP_DIR${NC}"
echo -e "  Config File: ${YELLOW}$APP_DIR/.env${NC}"
echo -e "  Logs: ${YELLOW}/var/log/supervisor/$APP_NAME.log${NC}"
echo -e "  Nginx Config: ${YELLOW}/etc/nginx/sites-available/$APP_NAME${NC}"

echo ""
echo -e "${GREEN}Deployment completed successfully!${NC}"
echo -e "${YELLOW}Please change the default password and review the security settings.${NC}"
