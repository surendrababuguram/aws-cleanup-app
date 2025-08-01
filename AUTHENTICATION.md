# AWS Account Cleanup Utility - Authentication Guide

## Overview

The AWS Account Cleanup Utility now includes a secure authentication system to protect access to the application. This ensures that only authorized users can perform cleanup operations on AWS accounts.

## Features

### 🔐 User Authentication
- **Secure Login**: Users must authenticate before accessing any functionality
- **Session Management**: Login sessions persist across browser sessions (if "Remember me" is checked)
- **Automatic Logout**: Sessions expire and users are redirected to login when unauthorized

### 👥 User Management
- **Role-Based Access**: Two user roles - Users and Administrators
- **User Administration**: Admins can create, view, and delete user accounts
- **Password Management**: Users can change their own passwords
- **Password Reset**: Admins can reset passwords for other users
- **Secure Password Generation**: Built-in secure password generator
- **Activity Logging**: All user management activities are logged

### 🛡️ Security Features
- **Password Hashing**: All passwords are securely hashed using SHA-256
- **Route Protection**: All application routes require authentication
- **Flash Messages**: Clear feedback for login attempts and actions

## Default Credentials

When you first run the application, a default administrator account is created:

```
Username: admin
Password: admin123
```

**⚠️ Important**: Change this default password immediately after first login!

## User Roles

### Administrator
- Full access to all application features
- Can manage user accounts (create, delete users)
- Can reset passwords for other users
- Can view user activity logs
- Can access user management interface
- Can view all logs and perform all cleanup operations

### Regular User
- Can access all cleanup functionality
- Can view logs and perform AWS cleanup operations
- Can change their own password
- Cannot manage other users

## Getting Started

1. **First Login**
   - Navigate to `http://127.0.0.1:5000`
   - You'll be redirected to the login page
   - Use the default credentials: `admin` / `admin123`

2. **Change Default Password**
   - After login, click on your username in the top navigation
   - Select "Profile"
   - Click "Change Password"
   - Set a secure new password

3. **Create Additional Users** (Admin only)
   - From your profile page, click "Manage Users"
   - Click "Add New User"
   - Fill in username, password (or generate a secure one), and select role
   - Click "Create User"

4. **Reset User Passwords** (Admin only)
   - From the user management page, click "Reset Password" next to any user
   - Either enter a new password or click "Generate" for a secure random password
   - Confirm the password and click "Reset Password"
   - The user will need to use the new password for their next login

5. **View Activity Log** (Admin only)
   - From the user management page, click "Activity Log"
   - View all user management activities with timestamps
   - Track password resets, user creation, and deletions

## Navigation

### Top Navigation Bar
- **Username**: Shows current logged-in user
- **Role Badge**: Shows whether user is Admin or User
- **Profile**: Access user profile and password change
- **Manage Users**: (Admin only) User management interface
- **Activity Log**: (Admin only) View user management activity history
- **Logout**: Sign out of the application

### Main Application
After authentication, you'll have access to all the original functionality:
- Simple Mode cleanup
- API Mode cleanup
- ARN management
- AWS credentials management
- Log viewing

## Password Management Features

### Secure Password Generation
- **Automatic Generation**: Admins can generate secure random passwords
- **12-Character Length**: Generated passwords are 12 characters long
- **Character Complexity**: Includes uppercase, lowercase, numbers, and special characters
- **Visual Feedback**: Temporarily shows generated passwords with toggle visibility
- **Copy Protection**: Generated passwords are displayed in alerts for easy copying

### Password Reset Process
1. **Admin Access**: Only administrators can reset other users' passwords
2. **Security Confirmation**: Requires confirmation before password reset
3. **Immediate Effect**: Password changes take effect immediately
4. **Activity Logging**: All password resets are logged with timestamps
5. **User Notification**: Clear feedback about successful resets

### Self-Service Password Change
- Users can change their own passwords through their profile
- Requires current password verification
- Minimum 6-character requirement
- Password confirmation validation
- Activity logging for audit purposes

## Security Best Practices

1. **Strong Passwords**: Use passwords with at least 6 characters (minimum enforced)
2. **Regular Password Changes**: Update passwords periodically
3. **Limited Admin Accounts**: Only create administrator accounts when necessary
4. **Session Management**: Log out when finished, especially on shared computers
5. **User Cleanup**: Remove user accounts that are no longer needed
6. **Activity Monitoring**: Regularly review the activity log for suspicious activities
7. **Password Security**: Use the built-in password generator for secure passwords

### Can't Access Application
- **Symptom**: Redirected to login page
- **Solution**: You need to log in with valid credentials

## Troubleshooting

### Can't Access Application
- **Symptom**: Redirected to login page
- **Solution**: You need to log in with valid credentials

### Forgot Password
- **For Admin**: If you're the admin, you can create a new admin account by:
  1. Stop the application
  2. Delete the `users.json` file
  3. Restart the application (creates new default admin account)
- **For Users**: Contact your administrator to have your password reset

### Login Issues
- Check username and password spelling
- Ensure Caps Lock is off
- Try refreshing the page
- Check browser console for any errors

### Password Reset Issues
- **Only Admins**: Only administrators can reset other users' passwords
- **Self-Reset**: Users must use "Change Password" for their own passwords
- **Generation Fails**: If password generation fails, try refreshing the page

## Files Created

The authentication system creates these files in the application directory:

- **`users.json`**: Stores user accounts with hashed passwords and role information
- **`user_activity.log`**: Logs all user management activities with timestamps

**Note**: Never edit these files manually. Use the web interface for user management.

## Technical Details

- **Framework**: Flask-Login for session management
- **Password Hashing**: SHA-256 (can be upgraded to bcrypt for enhanced security)
- **Session Storage**: Flask sessions with secure secret key
- **User Storage**: JSON file-based storage (can be upgraded to database)

## Future Enhancements

Potential improvements for production use:
- Database-backed user storage
- Password complexity requirements
- Account lockout after failed attempts
- Email-based password reset
- Two-factor authentication
- Audit logging for user actions

---

For any issues or questions, please refer to the application logs or contact your system administrator.
