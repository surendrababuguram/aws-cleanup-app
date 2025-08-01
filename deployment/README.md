# AWS Cleanup Application Deployment Guide

## Overview
This guide provides step-by-step instructions for deploying the AWS Cleanup Application to a Linux VM using best practices for production environments.

## Prerequisites

### System Requirements
- Linux VM (Ubuntu 20.04+ or CentOS 8+ recommended)
- Minimum 2GB RAM, 4GB recommended
- 20GB+ disk space
- Python 3.8+
- Root or sudo access

### Network Requirements
- Port 80 (HTTP) and 443 (HTTPS) accessible from internet
- Port 22 (SSH) for management
- Domain name (optional but recommended for SSL)

## Quick Deployment

### 1. Prepare the VM
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install git
sudo apt install -y git

# Clone or upload your application files
# Option A: If using git
git clone <your-repo-url> /tmp/aws-cleanup-app

# Option B: Upload files via SCP
scp -r /local/path/to/aws-cleanup-app user@your-vm:/tmp/
```

### 2. Run Deployment Script
```bash
# Copy deployment files to VM
cd /tmp/aws-cleanup-app

# Make scripts executable
chmod +x deployment/*.sh

# Run main deployment script
sudo ./deployment/deploy.sh
```

### 3. Configure Web Server
```bash
# Configure Nginx
sudo ./deployment/setup_nginx.sh

# Configure Supervisor (process manager)
sudo ./deployment/setup_supervisor.sh

# Configure firewall
sudo ./deployment/setup_firewall.sh
```

### 4. Set Up SSL (Optional but Recommended)
```bash
# Edit the domain in setup_ssl.sh first
sudo nano deployment/setup_ssl.sh

# Run SSL setup
sudo ./deployment/setup_ssl.sh
```

## Manual Deployment Steps

### 1. System Setup
```bash
# Create application user
sudo useradd -r -s /bin/bash -d /opt/aws-cleanup-app awscleanup

# Create application directory
sudo mkdir -p /opt/aws-cleanup-app
sudo chown awscleanup:awscleanup /opt/aws-cleanup-app

# Install system dependencies
sudo apt install -y python3 python3-pip python3-venv nginx supervisor ufw
```

### 2. Application Setup
```bash
# Copy application files
sudo cp -r aws_cleanup_app /opt/aws-cleanup-app/
sudo cp -r deployment /opt/aws-cleanup-app/
sudo cp *.py /opt/aws-cleanup-app/
sudo cp *.json /opt/aws-cleanup-app/

# Set permissions
sudo chown -R awscleanup:awscleanup /opt/aws-cleanup-app
sudo chmod -R 755 /opt/aws-cleanup-app

# Create virtual environment
sudo -u awscleanup python3 -m venv /opt/aws-cleanup-app/venv

# Install dependencies
sudo -u awscleanup /opt/aws-cleanup-app/venv/bin/pip install -r /opt/aws-cleanup-app/deployment/requirements.txt
```

### 3. Configuration
```bash
# Create environment file
sudo tee /opt/aws-cleanup-app/.env << EOF
FLASK_APP=aws_cleanup_app.app
FLASK_ENV=production
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
BASE_DIR=/opt/aws-cleanup-app
DEBUG=False
HOST=0.0.0.0
PORT=5000
EOF

sudo chown awscleanup:awscleanup /opt/aws-cleanup-app/.env
sudo chmod 600 /opt/aws-cleanup-app/.env
```

### 4. Service Configuration

#### Supervisor Configuration
```bash
sudo tee /etc/supervisor/conf.d/aws-cleanup-app.conf << EOF
[program:aws-cleanup-app]
command=/opt/aws-cleanup-app/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --timeout 120 aws_cleanup_app.app:app
directory=/opt/aws-cleanup-app
user=awscleanup
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/supervisor/aws-cleanup-app.log
EOF

sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start aws-cleanup-app
```

#### Nginx Configuration
```bash
sudo tee /etc/nginx/sites-available/aws-cleanup-app << EOF
server {
    listen 80;
    server_name your-domain.com;  # Change this
    
    location /static {
        alias /opt/aws-cleanup-app/aws_cleanup_app/static;
    }
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/aws-cleanup-app /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 5. Firewall Setup
```bash
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
```

## Application Management

### Using the Management Script
```bash
# Make management script executable
sudo chmod +x /opt/aws-cleanup-app/deployment/manage_app.sh

# Create symlink for easy access
sudo ln -s /opt/aws-cleanup-app/deployment/manage_app.sh /usr/local/bin/aws-app

# Usage examples
aws-app start      # Start the application
aws-app stop       # Stop the application
aws-app restart    # Restart the application
aws-app status     # Show status
aws-app logs       # Show logs
aws-app health     # Health check
aws-app backup     # Create backup
```

### Manual Commands
```bash
# Check application status
sudo supervisorctl status aws-cleanup-app

# View logs
sudo tail -f /var/log/supervisor/aws-cleanup-app.log

# Restart application
sudo supervisorctl restart aws-cleanup-app

# Reload Nginx
sudo systemctl reload nginx
```

## Security Considerations

### 1. SSL/HTTPS Setup
- Use Let's Encrypt for free SSL certificates
- Force HTTPS redirects
- Set security headers

### 2. Firewall Configuration
- Only open necessary ports
- Consider IP whitelisting for admin access
- Use fail2ban for brute force protection

### 3. Application Security
- Change default passwords immediately
- Use strong secret keys
- Regular security updates
- Monitor access logs

### 4. System Hardening
```bash
# Disable root login via SSH
sudo sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config

# Use SSH keys instead of passwords
sudo sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config

# Restart SSH service
sudo systemctl restart ssh

# Install fail2ban
sudo apt install -y fail2ban

# Configure automatic updates
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure unattended-upgrades
```

## Monitoring and Maintenance

### 1. Log Monitoring
```bash
# Application logs
sudo tail -f /var/log/supervisor/aws-cleanup-app.log

# Nginx access logs
sudo tail -f /var/log/nginx/aws-cleanup-app_access.log

# Nginx error logs
sudo tail -f /var/log/nginx/aws-cleanup-app_error.log

# System logs
sudo journalctl -f -u nginx
sudo journalctl -f -u supervisor
```

### 2. Regular Maintenance
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Restart services monthly
sudo systemctl restart supervisor
sudo systemctl reload nginx

# Clean old logs
sudo find /var/log -name "*.log" -mtime +30 -delete

# Check disk space
df -h
```

### 3. Backup Strategy
```bash
# Create regular backups
sudo crontab -e

# Add this line for daily backups at 2 AM
0 2 * * * /opt/aws-cleanup-app/deployment/manage_app.sh backup
```

## Troubleshooting

### Common Issues

#### Application Won't Start
```bash
# Check supervisor logs
sudo supervisorctl tail aws-cleanup-app

# Check application directory permissions
ls -la /opt/aws-cleanup-app/

# Test application manually
sudo -u awscleanup /opt/aws-cleanup-app/venv/bin/python /opt/aws-cleanup-app/aws_cleanup_app/app.py
```

#### Nginx Issues
```bash
# Test Nginx configuration
sudo nginx -t

# Check Nginx error logs
sudo tail -f /var/log/nginx/error.log

# Restart Nginx
sudo systemctl restart nginx
```

#### Database/File Permission Issues
```bash
# Fix file permissions
sudo chown -R awscleanup:awscleanup /opt/aws-cleanup-app/
sudo chmod -R 644 /opt/aws-cleanup-app/
sudo chmod -R +X /opt/aws-cleanup-app/
```

### Performance Tuning

#### Gunicorn Workers
```bash
# Calculate optimal worker count: (2 x CPU cores) + 1
nproc  # Check CPU count

# Edit supervisor config
sudo nano /etc/supervisor/conf.d/aws-cleanup-app.conf

# Adjust --workers parameter
command=/opt/aws-cleanup-app/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --timeout 120 aws_cleanup_app.app:app
```

#### Nginx Optimization
```bash
# Edit Nginx configuration
sudo nano /etc/nginx/nginx.conf

# Adjust worker processes and connections
worker_processes auto;
worker_connections 1024;
```

## Production Checklist

- [ ] Change all default passwords
- [ ] Set strong SECRET_KEY
- [ ] Configure SSL certificates
- [ ] Set up firewall rules
- [ ] Configure monitoring
- [ ] Set up automated backups
- [ ] Test disaster recovery
- [ ] Document admin procedures
- [ ] Configure log rotation
- [ ] Set up health checks

## Support

For issues and questions:
1. Check application logs
2. Review this documentation
3. Check supervisor and nginx status
4. Verify file permissions
5. Test network connectivity

Remember to keep your system updated and monitor the application regularly for optimal performance and security.
