#!/bin/bash

# SSL Certificate Setup Script using Let's Encrypt (Certbot)

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
DOMAIN="your-domain.com"  # Change this to your domain
EMAIL="your-email@domain.com"  # Change this to your email

echo -e "${BLUE}=== Setting up SSL Certificate with Let's Encrypt ===${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Install Certbot
echo -e "${BLUE}Installing Certbot...${NC}"
apt update
apt install -y certbot python3-certbot-nginx

# Stop Nginx temporarily
systemctl stop nginx

# Obtain SSL certificate
echo -e "${BLUE}Obtaining SSL certificate for $DOMAIN...${NC}"
certbot certonly --standalone -d $DOMAIN --email $EMAIL --agree-tos --no-eff-email

# Update Nginx configuration for SSL
echo -e "${BLUE}Updating Nginx configuration for SSL...${NC}"

cat > /etc/nginx/sites-available/aws-cleanup-app << EOF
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
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;
    ssl_stapling on;
    ssl_stapling_verify on;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    
    # Logging
    access_log /var/log/nginx/aws-cleanup-app_access.log;
    error_log /var/log/nginx/aws-cleanup-app_error.log;
    
    # Static files
    location /static {
        alias /opt/aws-cleanup-app/aws_cleanup_app/static;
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
        proxy_pass http://127.0.0.1:5000/health;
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

# Test Nginx configuration
nginx -t

# Start Nginx
systemctl start nginx

# Setup automatic certificate renewal
echo -e "${BLUE}Setting up automatic certificate renewal...${NC}"
crontab -l | grep -v certbot | crontab -
(crontab -l 2>/dev/null; echo "0 2 * * * certbot renew --quiet --post-hook 'systemctl reload nginx'") | crontab -

echo -e "${GREEN}SSL certificate setup completed successfully!${NC}"
echo -e "${BLUE}Your application is now available at: https://$DOMAIN${NC}"
