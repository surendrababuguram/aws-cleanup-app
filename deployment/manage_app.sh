#!/bin/bash

# Application Management Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

APP_NAME="aws-cleanup-app"

show_help() {
    echo -e "${BLUE}AWS Cleanup Application Management Script${NC}"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  start         Start the application"
    echo "  stop          Stop the application"
    echo "  restart       Restart the application"
    echo "  status        Show application status"
    echo "  logs          Show application logs"
    echo "  logs-follow   Follow application logs"
    echo "  backup        Create application backup"
    echo "  update        Update application from git"
    echo "  health        Check application health"
    echo "  help          Show this help message"
}

start_app() {
    echo -e "${BLUE}Starting AWS Cleanup Application...${NC}"
    supervisorctl start $APP_NAME
    supervisorctl start $APP_NAME-worker:*
    systemctl start nginx
    echo -e "${GREEN}Application started successfully!${NC}"
}

stop_app() {
    echo -e "${YELLOW}Stopping AWS Cleanup Application...${NC}"
    supervisorctl stop $APP_NAME
    supervisorctl stop $APP_NAME-worker:*
    echo -e "${GREEN}Application stopped successfully!${NC}"
}

restart_app() {
    echo -e "${BLUE}Restarting AWS Cleanup Application...${NC}"
    supervisorctl restart $APP_NAME
    supervisorctl restart $APP_NAME-worker:*
    systemctl reload nginx
    echo -e "${GREEN}Application restarted successfully!${NC}"
}

show_status() {
    echo -e "${BLUE}=== Application Status ===${NC}"
    echo -e "${YELLOW}Supervisor Services:${NC}"
    supervisorctl status | grep $APP_NAME
    echo ""
    echo -e "${YELLOW}Nginx Status:${NC}"
    systemctl status nginx --no-pager -l
    echo ""
    echo -e "${YELLOW}System Resources:${NC}"
    ps aux | grep -E "(gunicorn|nginx)" | grep -v grep
}

show_logs() {
    echo -e "${BLUE}=== Application Logs ===${NC}"
    echo -e "${YELLOW}Recent Application Logs:${NC}"
    tail -n 50 /var/log/supervisor/$APP_NAME.log
    echo ""
    echo -e "${YELLOW}Recent Nginx Access Logs:${NC}"
    tail -n 20 /var/log/nginx/${APP_NAME}_access.log
    echo ""
    echo -e "${YELLOW}Recent Nginx Error Logs:${NC}"
    tail -n 20 /var/log/nginx/${APP_NAME}_error.log
}

follow_logs() {
    echo -e "${BLUE}Following application logs (Ctrl+C to exit)...${NC}"
    tail -f /var/log/supervisor/$APP_NAME.log
}

backup_app() {
    echo -e "${BLUE}Creating application backup...${NC}"
    
    BACKUP_DIR="/opt/backups"
    DATE=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="$BACKUP_DIR/${APP_NAME}_backup_$DATE.tar.gz"
    
    mkdir -p $BACKUP_DIR
    
    tar -czf $BACKUP_FILE \
        --exclude='/opt/aws-cleanup-app/venv' \
        --exclude='/opt/aws-cleanup-app/__pycache__' \
        --exclude='/opt/aws-cleanup-app/**/__pycache__' \
        /opt/aws-cleanup-app \
        /etc/nginx/sites-available/$APP_NAME \
        /etc/supervisor/conf.d/$APP_NAME.conf
    
    echo -e "${GREEN}Backup created: $BACKUP_FILE${NC}"
    
    # Keep only last 5 backups
    ls -t $BACKUP_DIR/${APP_NAME}_backup_*.tar.gz | tail -n +6 | xargs -r rm
    echo -e "${YELLOW}Old backups cleaned up (keeping last 5)${NC}"
}

update_app() {
    echo -e "${BLUE}Updating application...${NC}"
    
    # Create backup before update
    backup_app
    
    # Stop application
    stop_app
    
    # Update code (assumes application is in git repository)
    cd /opt/aws-cleanup-app
    git pull origin main
    
    # Update dependencies
    /opt/aws-cleanup-app/venv/bin/pip install -r deployment/requirements.txt
    
    # Start application
    start_app
    
    echo -e "${GREEN}Application updated successfully!${NC}"
}

health_check() {
    echo -e "${BLUE}=== Health Check ===${NC}"
    
    # Check if processes are running
    if pgrep -f "gunicorn.*aws_cleanup_app" > /dev/null; then
        echo -e "${GREEN}✓ Application process is running${NC}"
    else
        echo -e "${RED}✗ Application process is not running${NC}"
    fi
    
    # Check if nginx is running
    if systemctl is-active --quiet nginx; then
        echo -e "${GREEN}✓ Nginx is running${NC}"
    else
        echo -e "${RED}✗ Nginx is not running${NC}"
    fi
    
    # Check application response
    if curl -sf http://localhost:5000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Application is responding${NC}"
    else
        echo -e "${RED}✗ Application is not responding${NC}"
    fi
    
    # Check disk space
    DISK_USAGE=$(df /opt | tail -1 | awk '{print $5}' | sed 's/%//')
    if [ $DISK_USAGE -lt 80 ]; then
        echo -e "${GREEN}✓ Disk usage: ${DISK_USAGE}%${NC}"
    else
        echo -e "${RED}⚠ High disk usage: ${DISK_USAGE}%${NC}"
    fi
    
    # Check memory usage
    MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}')
    echo -e "${BLUE}Memory usage: ${MEMORY_USAGE}%${NC}"
}

# Main script logic
case "${1:-help}" in
    start)
        start_app
        ;;
    stop)
        stop_app
        ;;
    restart)
        restart_app
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    logs-follow)
        follow_logs
        ;;
    backup)
        backup_app
        ;;
    update)
        update_app
        ;;
    health)
        health_check
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}Unknown command: $1${NC}"
        show_help
        exit 1
        ;;
esac
