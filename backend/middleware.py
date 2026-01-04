"""
Rate limiting and security middleware
"""
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
import time
import re
from config import settings

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Rate limit storage (in-memory for now, use Redis in production)
rate_limit_storage = {}

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Custom rate limiting middleware"""
    
    def __init__(self, app, calls: int = 60, period: int = 60):
        super().__init__(app)
        self.calls = calls
        self.period = period
    
    async def dispatch(self, request: Request, call_next: Callable):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/"]:
            return await call_next(request)
        
        # Get client identifier
        client_id = self.get_client_id(request)
        
        # Check rate limit
        if not self.check_rate_limit(client_id, request.url.path):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later."
            )
        
        response = await call_next(request)
        return response
    
    def get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting"""
        # Try to get IP from various headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to client host
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def check_rate_limit(self, client_id: str, path: str) -> bool:
        """Check if request is within rate limit"""
        current_time = time.time()
        
        # Different limits for auth endpoints
        if "/auth/" in path:
            limit = settings.rate_limit_auth_per_minute
        else:
            limit = settings.rate_limit_per_minute
        
        # Get or create rate limit entry
        if client_id not in rate_limit_storage:
            rate_limit_storage[client_id] = {
                "requests": [],
                "auth_requests": []
            }
        
        # Clean old requests
        storage = rate_limit_storage[client_id]
        request_list = storage["auth_requests"] if "/auth/" in path else storage["requests"]
        
        # Remove requests older than period
        request_list[:] = [req_time for req_time in request_list 
                          if current_time - req_time < self.period]
        
        # Check if limit exceeded
        if len(request_list) >= limit:
            return False
        
        # Add current request
        request_list.append(current_time)
        return True

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to responses"""
    
    async def dispatch(self, request: Request, call_next: Callable):
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Only add HSTS in production
        if settings.environment == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response

