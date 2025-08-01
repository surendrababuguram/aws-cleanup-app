#!/usr/bin/env python3

from aws_cleanup_app import create_app

if __name__ == "__main__":
    app = create_app()
    
    print("=" * 60)
    print(" AWS Account Cleanup Utility Web Interface ".center(60, "="))
    print("=" * 60)
    print(f"\nStarting web server. Access the interface at http://127.0.0.1:5000")
    
    app.run(debug=True)
