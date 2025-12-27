#!/usr/bin/env python3
"""
Simple frontend server for development
"""
import subprocess
import sys
import os
import http.server
import socketserver
from pathlib import Path

def start_frontend_server():
    """Start the frontend server"""
    print("🌐 Starting frontend server on port 8081...")
    
    # Change to frontend directory
    frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
    if os.path.exists(frontend_dir):
        os.chdir(frontend_dir)
    
    # Check if we're in the right directory
    if not os.path.exists("index.html"):
        print("❌ index.html not found. Please run this script from the project root.")
        sys.exit(1)
    
    try:
        # Start simple HTTP server
        PORT = 8081  # Changed from 8080 to avoid conflicts
        Handler = http.server.SimpleHTTPRequestHandler
        
        with socketserver.TCPServer(("", PORT), Handler) as httpd:
            print(f"✅ Frontend server running at http://localhost:{PORT}")
            print("Press Ctrl+C to stop")
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n🛑 Frontend server stopped")
    except Exception as e:
        print(f"❌ Failed to start frontend server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    start_frontend_server()