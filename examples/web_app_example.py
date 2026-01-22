#!/usr/bin/env python3
"""
Example: Using Rotoger in a web application (FastAPI).
"""

from fastapi import FastAPI, Request
from rotoger import AsyncRotoger
import structlog
import os
import time
import asyncio

# Initialize logger (application-wide)
rotoger = AsyncRotoger()

app = FastAPI()


@app.on_event("startup")
async def startup():
    """Initialize logger on application startup."""
    await rotoger.initialize()
    logger = rotoger.get_logger()
    logger.info("Application starting", version="1.0.0")


@app.on_event("shutdown")
async def shutdown():
    """Shutdown logger on application shutdown."""
    await rotoger.shutdown()
    logger = rotoger.get_logger()
    logger.info("Application shutting down")


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Middleware to log all requests."""
    logger = rotoger.get_logger()
    
    # Set request context
    request_id = request.headers.get("X-Request-ID", f"req-{int(time.time())}")
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        client_ip=request.client.host if request.client else None
    )
    
    start_time = time.time()
    logger.info("Request started")
    
    try:
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000
        
        logger.info(
            "Request completed",
            status_code=response.status_code,
            duration_ms=duration_ms
        )
        
        return response
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(
            "Request failed",
            error=str(e),
            duration_ms=duration_ms,
            exc_info=True
        )
        raise


@app.get("/")
async def root():
    """Root endpoint."""
    logger = rotoger.get_logger()
    logger.info("Root endpoint accessed")
    return {"message": "Hello World"}


@app.get("/users/{user_id}")
async def get_user(user_id: int):
    """Get user endpoint."""
    logger = rotoger.get_logger()
    
    logger.info("Fetching user", user_id=user_id)
    
    # Simulate database query
    await asyncio.sleep(0.1)
    
    logger.info("User fetched", user_id=user_id, found=True)
    return {"user_id": user_id, "name": f"User {user_id}"}


@app.post("/users")
async def create_user(user_data: dict):
    """Create user endpoint."""
    logger = rotoger.get_logger()
    
    logger.info("Creating user", username=user_data.get("username"))
    
    # Simulate user creation
    await asyncio.sleep(0.1)
    
    user_id = 123
    logger.info("User created", user_id=user_id, username=user_data.get("username"))
    
    return {"user_id": user_id, **user_data}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
