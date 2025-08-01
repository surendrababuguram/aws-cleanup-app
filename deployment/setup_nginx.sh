#!/bin/bash

# Nginx Configuration Script for AWS Cleanup Application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="aws-cleanup-app"
DOMAIN="your-domain.com"  # Change this to your domain or IP
APP_PORT=5000

echo -e "${BLUE}=== Configuring Nginx for AWS Cleanup Application ===${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Create Nginx configuration
echo -e "${BLUE}Creating Nginx configuration...${NC}"

cat > /etc/nginx/sites-available/$APP_NAME << EOF
server {
    listen 80;
    server_name $DOMAIN;
    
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
        alias /opt/aws-cleanup-app/aws_cleanup_app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # Main application
    location / {
        proxy_pass http://127.0.0.1:$APP_PORT;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Buffer settings
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
    }
    
    # Health check endpoint
    location /health {
        proxy_pass http://127.0.0.1:$APP_PORT/health;
        access_log off;
    }
    
    # Deny access to sensitive files
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }
    
    location ~ \.(env|json|py|sh)$ {
        deny all;
        access_log off;
        log_not_found off;
    }
}
EOF

# Enable the site
echo -e "${BLUE}Enabling Nginx site...${NC}"
ln -sf /etc/nginx/sites-available/$APP_NAME /etc/nginx/sites-enabled/

# Remove default site if it exists
if [ -f /etc/nginx/sites-enabled/default ]; then
    rm /etc/nginx/sites-enabled/default
    echo -e "${YELLOW}Removed default Nginx site${NC}"
fi

# Test Nginx configuration
echo -e "${BLUE}Testing Nginx configuration...${NC}"
nginx -t

if [ $? -eq 0 ]; then
    echo -e "${GREEN}Nginx configuration is valid${NC}"
    
    # Reload Nginx
    systemctl reload nginx
    systemctl enable nginx
    
    echo -e "${GREEN}Nginx configured and reloaded successfully!${NC}"
else
    echo -e "${RED}Nginx configuration test failed!${NC}"
    exit 1
fi

echo -e "${YELLOW}Nginx setup completed!${NC}"
echo -e "${BLUE}Your application will be available at: http://$DOMAIN${NC}"
