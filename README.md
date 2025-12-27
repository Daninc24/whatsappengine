# WhatsApp Commerce Engine

A scalable WhatsApp-based commerce platform for emerging markets, starting with Kenya.

## Features
- WhatsApp-based ordering system
- M-Pesa & card payments
- Mini store builder
- Auto invoice generation
- Merchant dashboard

## Tech Stack
- Frontend: Vanilla JavaScript
- Backend: Python FastAPI
- Database: MongoDB Atlas
- Payments: M-Pesa STK Push, Stripe
- Messaging: WhatsApp Business Cloud API

## Quick Start

**Automated Setup:**
```bash
chmod +x setup.sh
./setup.sh
cp backend/.env.example backend/.env
# Edit backend/.env with your credentials
./start.sh
```

**Manual Setup:**
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
python -m http.server 8080
```

See [SETUP.md](SETUP.md) for detailed setup instructions.

## Project Structure
```
├── backend/           # FastAPI backend
├── frontend/          # Vanilla JS frontend
├── docs/             # Documentation
└── deployment/       # Docker & deployment configs
```