#!/bin/bash

echo "🚀 Starting WhatsApp Commerce Engine..."

# Check if backend virtual environment exists
if [ ! -d "backend/venv" ]; then
    echo "❌ Backend virtual environment not found!"
    echo "Please run: cd backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Function to check if port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null ; then
        echo "⚠️  Port $1 is already in use"
        return 1
    else
        return 0
    fi
}

# Check ports
echo "🔍 Checking ports..."
if ! check_port 8000; then
    echo "Backend port 8000 is busy. Trying to stop existing process..."
    pkill -f "python.*main.py" || true
    sleep 2
fi

if ! check_port 8080; then
    echo "Frontend port 8080 is busy. Trying to stop existing process..."
    pkill -f "python.*http.server.*8080" || true
    sleep 2
fi

# Start backend
echo "🔧 Starting backend server..."
cd backend
source venv/bin/activate
python main.py &
BACKEND_PID=$!
cd ..

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
sleep 3

# Test backend
if curl -s http://127.0.0.1:8000/health > /dev/null; then
    echo "✅ Backend started successfully on http://127.0.0.1:8000"
else
    echo "❌ Backend failed to start"
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
fi

# Start frontend
echo "🌐 Starting frontend server..."
cd frontend
python3 -m http.server 8080 &
FRONTEND_PID=$!
cd ..

# Wait for frontend to start
sleep 2

# Test frontend
if curl -s http://127.0.0.1:8080 > /dev/null; then
    echo "✅ Frontend started successfully on http://127.0.0.1:8080"
else
    echo "❌ Frontend failed to start"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
    exit 1
fi

echo ""
echo "🎉 WhatsApp Commerce Engine is now running!"
echo "=================================="
echo "🌐 Frontend: http://127.0.0.1:8080"
echo "🔧 Backend API: http://127.0.0.1:8000"
echo "📚 API Docs: http://127.0.0.1:8000/docs"
echo "🧪 Test Connection: http://127.0.0.1:8080/test-connection.html"
echo "🐛 Debug Registration: http://127.0.0.1:8080/debug-register.html"
echo "=================================="
echo ""
echo "💡 Tips:"
echo "- If you see 'Failed to fetch' errors, disable ad blockers"
echo "- Try using incognito/private mode"
echo "- Check the troubleshooting guide: TROUBLESHOOTING.md"
echo ""
echo "🛑 To stop the servers, press Ctrl+C or run: pkill -f 'python.*main.py|python.*http.server'"
echo ""

# Keep script running and handle Ctrl+C
trap 'echo ""; echo "🛑 Stopping servers..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true; echo "✅ Servers stopped"; exit 0' INT

# Wait for user to stop
echo "Press Ctrl+C to stop the servers..."
wait