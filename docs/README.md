# AWS Cleanup Application Documentation

Welcome to the AWS Cleanup Application documentation. This guide provides comprehensive information about installation, configuration, usage, and development.

## Table of Contents

1. [Quick Start](quick-start.md)
2. [Installation Guide](installation.md)
3. [Configuration](configuration.md)
4. [User Guide](user-guide.md)
5. [API Documentation](api.md)
6. [Deployment Guide](deployment.md)
7. [Development Guide](development.md)
8. [Security Guide](security.md)
9. [Troubleshooting](troubleshooting.md)
10. [FAQ](faq.md)

## Overview

The AWS Cleanup Application is a web-based tool designed to help organizations manage and clean up their AWS resources efficiently. It provides:

- **User Management**: Role-based access control with admin and user roles
- **AWS Integration**: Support for multiple AWS accounts and credentials
- **Activity Logging**: Comprehensive tracking of all cleanup operations
- **Batch Operations**: Clean multiple accounts simultaneously
- **Web Interface**: Easy-to-use web-based interface
- **Production Ready**: Complete deployment automation for Linux environments

## Key Features

### 🔧 Core Functionality
- Automated AWS resource cleanup
- Multi-credential support
- Template-based operations
- Batch processing capabilities

### 👥 User Management
- Secure authentication system
- Role-based access control
- User activity tracking
- Session management

### 📊 Monitoring & Logging
- Real-time activity tracking
- Detailed operation logs
- Success/failure monitoring
- Location and timestamp tracking

### 🛡️ Security
- Password hashing and encryption
- Session-based authentication
- Security headers and CSRF protection
- Comprehensive audit trails

## Getting Started

### Quick Installation
```bash
# Clone repository
git clone https://github.com/yourusername/aws-cleanup-app.git
cd aws-cleanup-app

# Install dependencies
pip install -r deployment/requirements.txt

# Run application
python -m aws_cleanup_app.app
```

### Production Deployment
```bash
# Deploy to Linux VM
sudo ./deployment/deploy_complete.sh your-domain.com your-email@domain.com
```

## Architecture

The application follows a modular Flask architecture:

```
Application Layer (Flask)
├── Controllers (Routes & Request Handling)
├── Services (Business Logic)
├── Models (Data Management)
└── Templates (UI Components)

Infrastructure Layer
├── Nginx (Reverse Proxy)
├── Gunicorn (WSGI Server)
├── Supervisor (Process Management)
└── UFW (Firewall)
```

## Support

- **Documentation**: Check this documentation
- **Issues**: Report bugs on GitHub
- **Security**: Report security issues privately
- **Community**: Join discussions and ask questions

## Contributing

We welcome contributions! Please see our [Contributing Guide](../CONTRIBUTING.md) for details.

## License

This project is licensed under the MIT License - see the [LICENSE](../LICENSE) file for details.
