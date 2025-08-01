# AWS Cleanup Application

A comprehensive web-based AWS account cleanup utility with user management, activity logging, and automated cleanup processes.

## Features

### 🔧 Core Functionality
- **AWS Account Cleanup**: Automated cleanup of AWS resources using configurable ARNs
- **Multi-Credential Support**: Manage multiple AWS credentials and accounts
- **Batch Operations**: Clean multiple AWS accounts simultaneously
- **Template-Based Cleanup**: Use predefined cleanup templates for different scenarios

### 👥 User Management
- **Role-Based Access Control**: Admin and regular user roles
- **User Authentication**: Secure login system with session management
- **User Activity Tracking**: Comprehensive logging of all user actions

### 📊 Activity Logging & Monitoring
- **AWS Activity Tracking**: Track which user used which master ARN and cleanup ARN
- **Timestamp Logging**: Detailed timestamps for all operations
- **Location Tracking**: IP address and location information for user activities
- **Success/Failure Tracking**: Monitor cleanup operation results
- **Activity Statistics**: Usage statistics and trends
- **Activity Dashboard**: Dedicated dashboard for viewing AWS activities

### 🛡️ Security Features
- **Secure Authentication**: Password hashing and session management
- **Activity Auditing**: Complete audit trail of all system activities
- **Access Control**: Restricted access to sensitive operations
- **Security Headers**: Comprehensive security headers for web protection

## Screenshots

### Main Dashboard
![Main Dashboard](docs/images/dashboard.png)

### User Management
![User Management](docs/images/user-management.png)

### AWS Activities Dashboard
![AWS Activities](docs/images/aws-activities.png)

## Quick Start

### Prerequisites
- Python 3.8+
- Flask and dependencies (see requirements.txt)
- AWS credentials configured
- Web browser for accessing the interface

### Local Development
```bash
# Clone the repository
git clone https://github.com/yourusername/aws-cleanup-app.git
cd aws-cleanup-app

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r deployment/requirements.txt

# Set environment variables
export FLASK_APP=aws_cleanup_app.app
export FLASK_ENV=development

# Run the application
python -m aws_cleanup_app.app
```

The application will be available at http://localhost:5000

### Default Login
- **Username**: admin
- **Password**: admin123
- ⚠️ **Important**: Change the default password immediately after first login

## Production Deployment

### Linux VM Deployment
For production deployment on a Linux VM, use the automated deployment scripts:

```bash
# Transfer files to Linux VM
scp -r . user@your-vm:/tmp/aws-cleanup-app

# Run complete deployment
sudo ./deployment/deploy_complete.sh your-domain.com your-email@domain.com
```

### Manual Deployment
See [deployment/README.md](deployment/README.md) for detailed manual deployment instructions.

### Docker Deployment (Coming Soon)
Docker support is planned for future releases.

## Project Structure

```
aws-cleanup-app/
├── aws_cleanup_app/              # Main application package
│   ├── __init__.py              # Application factory
│   ├── app.py                   # Application entry point
│   ├── config.py                # Configuration settings
│   ├── controllers/             # Route controllers
│   │   ├── auth_controller.py   # Authentication routes
│   │   ├── main_controller.py   # Main application routes
│   │   ├── api_controller.py    # API endpoints
│   │   └── ...
│   ├── models/                  # Data models
│   │   ├── auth.py             # User authentication model
│   │   ├── arns.py             # ARN management
│   │   ├── activity_logger.py  # Activity logging system
│   │   └── ...
│   ├── services/               # Business logic
│   │   ├── cleanup_service.py  # AWS cleanup operations
│   │   └── ...
│   ├── templates/              # HTML templates
│   │   ├── base.html           # Base template
│   │   ├── auth/               # Authentication templates
│   │   └── ...
│   ├── static/                 # Static assets
│   │   ├── css/                # Stylesheets
│   │   ├── js/                 # JavaScript files
│   │   └── images/             # Images
│   └── utils/                  # Utility functions
├── deployment/                  # Deployment scripts and configs
│   ├── deploy_complete.sh      # One-command deployment
│   ├── requirements.txt        # Python dependencies
│   ├── README.md              # Deployment guide
│   └── ...
├── docs/                       # Documentation
├── tests/                      # Test files
└── README.md                  # This file
```

## API Documentation

### Authentication Endpoints
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/profile` - User profile

### Cleanup Endpoints
- `POST /api/cleanup` - Single account cleanup
- `POST /api/multi_cleanup` - Multiple account cleanup
- `GET /api/status/{task_id}` - Check cleanup status

### Activity Endpoints
- `GET /auth/activities` - Get user activities
- `GET /auth/aws-activities` - Get AWS cleanup activities
- `GET /api/activities/stats` - Get activity statistics

## Configuration

### Environment Variables
- `FLASK_ENV` - Application environment (development/production)
- `SECRET_KEY` - Flask secret key for sessions
- `BASE_DIR` - Application base directory
- `DEBUG` - Enable/disable debug mode

### Application Settings
Configure the application through the `config.py` file or environment variables.

## Development

### Setting Up Development Environment
```bash
# Clone repository
git clone https://github.com/yourusername/aws-cleanup-app.git
cd aws-cleanup-app

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -r deployment/requirements.txt
pip install pytest pytest-cov black flake8

# Run tests
pytest

# Run with development server
python -m aws_cleanup_app.app
```

### Code Style
This project uses:
- **Black** for code formatting
- **Flake8** for linting
- **pytest** for testing

### Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Testing

Run the test suite:
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=aws_cleanup_app

# Run specific test file
pytest tests/test_auth.py
```

## Monitoring and Maintenance

### Application Management
Use the built-in management script for production environments:
```bash
aws-app start      # Start application
aws-app stop       # Stop application
aws-app restart    # Restart application
aws-app status     # Show status
aws-app logs       # View logs
aws-app health     # Health check
aws-app backup     # Create backup
```

### Log Files
- Application logs: `/var/log/supervisor/aws-cleanup-app.log`
- Nginx access logs: `/var/log/nginx/aws-cleanup-app_access.log`
- Nginx error logs: `/var/log/nginx/aws-cleanup-app_error.log`

## Security

### Security Features
- Password hashing using SHA-256
- Session management with Flask-Login
- CSRF protection
- Security headers (XSS, Content-Type, Frame Options)
- Input validation and sanitization

### Security Best Practices
- Change default passwords immediately
- Use HTTPS in production
- Regular security updates
- Monitor access logs
- Restrict admin access

## Troubleshooting

### Common Issues

#### Application Won't Start
```bash
# Check logs
aws-app logs

# Check process status
aws-app status

# Test manually
python -m aws_cleanup_app.app
```

#### Database/Permission Issues
```bash
# Fix file permissions
sudo chown -R awscleanup:awscleanup /opt/aws-cleanup-app
```

#### Network Issues
```bash
# Check firewall
sudo ufw status

# Test local connectivity
curl http://localhost:5000/health
```

## Changelog

### Version 1.0.0 (Current)
- Initial release
- AWS cleanup functionality
- User management system
- Activity logging and monitoring
- Production deployment scripts
- Web-based interface

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For support and questions:
1. Check the [documentation](docs/)
2. Review [troubleshooting guide](#troubleshooting)
3. Check [GitHub issues](https://github.com/yourusername/aws-cleanup-app/issues)
4. Create a new issue for bugs or feature requests

## Acknowledgments

- Flask framework for the web application
- Bootstrap for UI components
- AWS SDK for AWS integration
- All contributors and users of this project

---

**⚠️ Important Security Notice**: This application manages AWS resources and credentials. Always follow security best practices, use HTTPS in production, and regularly update the system.
