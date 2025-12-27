#!/bin/bash

# WhatsApp Commerce Engine - Development Startup Script

echo "🚀 Starting WhatsApp Commerce Engine..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "✅ Servers stopped"
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

# Start backend
echo "🔧 Starting backend server..."
python3 run_backend.py &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
sleep 5

# Test backend
echo "🧪 Testing backend connection..."
python3 test_backend.py

# Start frontend
echo "🌐 Starting frontend server..."
python3 run_frontend.py &
FRONTEND_PID=$!

echo ""
echo "✅ WhatsApp Commerce Engine is running!"
echo ""
echo "🔗 Frontend: http://localhost:8080"
echo "🔗 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all servers"

# Wait for user to stop
wait