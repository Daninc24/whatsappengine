# WhatsApp Commerce Engine - Setup Instructions

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd whatsapp-commerce-engine
   ```

2. **Run the setup script**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

3. **Configure environment variables**
   ```bash
   cp backend/.env.example backend/.env
   # Edit backend/.env with your actual credentials
   ```

4. **Start the application**
   ```bash
   ./start.sh
   ```

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and update with your credentials:

- **MONGODB_URL**: Your MongoDB connection string
- **SECRET_KEY**: JWT secret key (generate a secure random string)
- **WHATSAPP_TOKEN**: WhatsApp Business API token
- **MPESA_CONSUMER_KEY/SECRET**: M-Pesa API credentials
- **STRIPE_SECRET_KEY**: Stripe payment processing key

## URLs

- **Frontend**: http://localhost:8081 (or 8080 with start_dev.sh)
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## Security Notes

- Never commit `.env` files to version control
- Use strong, unique secret keys in production
- Enable HTTPS in production environments
- Regularly rotate API keys and secrets