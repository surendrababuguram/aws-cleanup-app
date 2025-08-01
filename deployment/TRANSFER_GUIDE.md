# Transfer Guide: Windows to Linux VM

## Quick Transfer Methods

### Method 1: Using SCP (Secure Copy)
```bash
# From Windows (using WSL, Git Bash, or PowerShell with OpenSSH)
scp -r d:\warp user@your-linux-vm:/tmp/aws-cleanup-app

# Then on Linux VM
sudo mv /tmp/aws-cleanup-app /opt/
```

### Method 2: Using Git
```bash
# On Windows - Initialize git repo and push to GitHub/GitLab
cd d:\warp
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/aws-cleanup-app.git
git push -u origin main

# On Linux VM - Clone the repository
git clone https://github.com/yourusername/aws-cleanup-app.git /tmp/aws-cleanup-app
```

### Method 3: Using WinSCP (GUI Tool)
1. Download WinSCP from https://winscp.net/
2. Connect to your Linux VM using SSH credentials
3. Upload the entire `d:\warp` folder to `/tmp/aws-cleanup-app`

### Method 4: Using rsync (if available)
```bash
# From Windows with WSL
rsync -avz /mnt/d/warp/ user@your-linux-vm:/tmp/aws-cleanup-app/
```

## Deployment Commands for Linux VM

### Quick One-Command Deployment
```bash
# After transferring files to Linux VM
cd /tmp/aws-cleanup-app
sudo chmod +x deployment/*.sh
sudo ./deployment/deploy_complete.sh your-domain.com your-email@domain.com
```

### Step-by-Step Deployment
```bash
# 1. Make scripts executable
sudo chmod +x deployment/*.sh

# 2. Run main deployment
sudo ./deployment/deploy.sh

# 3. Configure web server
sudo ./deployment/setup_nginx.sh

# 4. Configure process manager
sudo ./deployment/setup_supervisor.sh

# 5. Configure firewall
sudo ./deployment/setup_firewall.sh

# 6. Setup SSL (optional)
sudo ./deployment/setup_ssl.sh
```

## Pre-deployment Checklist

### Linux VM Requirements
- [ ] Ubuntu 20.04+ or CentOS 8+
- [ ] Minimum 2GB RAM (4GB recommended)
- [ ] 20GB+ disk space
- [ ] Root or sudo access
- [ ] Internet connectivity
- [ ] Ports 80, 443, 22 accessible

### Network Configuration
- [ ] Domain name configured (if using SSL)
- [ ] DNS pointing to VM IP address
- [ ] Firewall ports opened (80, 443, 22)
- [ ] SSH access configured

### Files to Update Before Deployment
1. Edit `deployment/setup_nginx.sh` - Change `DOMAIN` variable
2. Edit `deployment/setup_ssl.sh` - Change `DOMAIN` and `EMAIL` variables
3. Edit `deployment/deploy_complete.sh` - Update domain/email defaults

## Example Transfer and Deployment

### Complete Example
```bash
# Step 1: Transfer files (choose one method)

# Option A: Using SCP
scp -r d:\warp user@192.168.1.100:/tmp/aws-cleanup-app

# Option B: Using Git
git init
git add .
git commit -m "AWS cleanup app"
git remote add origin https://github.com/username/aws-cleanup-app.git
git push -u origin main

# Step 2: Connect to Linux VM
ssh user@192.168.1.100

# Step 3: Deploy application
cd /tmp/aws-cleanup-app
sudo chmod +x deployment/*.sh
sudo ./deployment/deploy_complete.sh example.com admin@example.com

# Step 4: Test deployment
curl http://localhost:5000/health
curl http://example.com
```

## Post-Deployment Tasks

### Security Configuration
```bash
# Change default password immediately
# Login to https://your-domain.com
# Go to User Management > Change Password

# Review firewall settings
sudo ufw status

# Check SSL certificate
sudo certbot certificates

# Review nginx configuration
sudo nginx -t
```

### Monitoring Setup
```bash
# Check application status
aws-app status

# View logs
aws-app logs

# Create backup
aws-app backup

# Health check
aws-app health
```

### Regular Maintenance
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Restart services
aws-app restart

# Check disk space
df -h

# Monitor logs
sudo tail -f /var/log/supervisor/aws-cleanup-app.log
```

## Troubleshooting

### Common Transfer Issues
- **Permission denied**: Use `sudo` or check SSH key configuration
- **Connection refused**: Verify SSH service is running and port 22 is open
- **File not found**: Ensure paths are correct on both Windows and Linux

### Common Deployment Issues
- **Script not executable**: Run `sudo chmod +x deployment/*.sh`
- **Service failed to start**: Check logs with `aws-app logs`
- **Nginx configuration error**: Run `sudo nginx -t` to test config
- **SSL certificate failed**: Ensure domain DNS is pointing to VM IP

### Getting Help
```bash
# Check service status
sudo systemctl status nginx
sudo systemctl status supervisor

# View detailed logs
sudo journalctl -u nginx -f
sudo journalctl -u supervisor -f

# Test application manually
sudo -u awscleanup /opt/aws-cleanup-app/venv/bin/python /opt/aws-cleanup-app/aws_cleanup_app/app.py
```
