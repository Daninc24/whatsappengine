#!/bin/bash

# Start only the frontend server
echo "🌐 Starting frontend server..."

cd frontend

echo "✅ Frontend server starting at http://localhost:8080"
echo "Press Ctrl+C to stop"

python3 -m http.server 8080