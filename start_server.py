#!/usr/bin/env python3
"""
RipsFisher Server Launcher
Use this to start the server with custom VPS/domain settings
"""

import argparse
from app import RipsFisher

def main():
    parser = argparse.ArgumentParser(description='RipsFisher Security Testing Tool')
    parser.add_argument('--host', default='0.0.0.0', help='Host IP address (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=5000, help='Port number (default: 5000)')
    parser.add_argument('--domain', required=True, help='Domain name for phishing links')
    
    args = parser.parse_args()
    
    print(f"Starting RipsFisher with:")
    print(f"  Host: {args.host}")
    print(f"  Port: {args.port}")
    print(f"  Domain: {args.domain}")
    print(f"  Phishing URLs will be: http://{args.domain}:{args.port}/phish/TEMPLATE_NAME")
    print("\nMake sure your DNS is configured to point your domain to this server's IP!")
    
    app = RipsFisher()
    app.run(host=args.host, port=args.port, domain=args.domain)

if __name__ == '__main__':
    main()
