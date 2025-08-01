#!/bin/bash

# Firewall Configuration Script for AWS Cleanup Application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Configuring Firewall for AWS Cleanup Application ===${NC}"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Reset UFW to default state
echo -e "${BLUE}Configuring UFW firewall...${NC}"
ufw --force reset

# Set default policies
ufw default deny incoming
ufw default allow outgoing

# Allow SSH (be careful not to lock yourself out!)
ufw allow ssh
ufw allow 22/tcp

# Allow HTTP and HTTPS
ufw allow 80/tcp
ufw allow 443/tcp

# Allow specific IP ranges for admin access (optional)
# Uncomment and modify the following lines to restrict admin access
# ufw allow from 192.168.0.0/16 to any port 22
# ufw allow from 10.0.0.0/8 to any port 22

# Allow internal application port (only from localhost)
ufw allow from 127.0.0.1 to any port 5000

# Rate limiting for SSH to prevent brute force attacks
ufw limit ssh

# Enable UFW
echo -e "${BLUE}Enabling UFW firewall...${NC}"
ufw --force enable

# Show status
echo -e "${GREEN}Firewall configured successfully!${NC}"
echo -e "${YELLOW}Current firewall status:${NC}"
ufw status verbose

echo -e "${YELLOW}Security recommendations:${NC}"
echo -e "1. Change default SSH port from 22 to a custom port"
echo -e "2. Use SSH key authentication instead of passwords"
echo -e "3. Install fail2ban for additional protection"
echo -e "4. Regularly update the system"
echo -e "5. Monitor application logs for suspicious activity"
