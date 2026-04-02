from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.database import engine, Base
from app.routers import auth, homework, stats, chat, admin
import os

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Study Buddy Helper API - AI Homework Tutor", version="2.0.0")

# CORS middleware - Allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Mount uploads directory
uploads_dir = "uploads"
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(homework.router, prefix="/homework", tags=["Homework"])
app.include_router(chat.router, prefix="/api", tags=["AI Chat & Analysis"])
app.include_router(stats.router, prefix="/stats", tags=["Statistics"])
app.include_router(admin.router, prefix="/admin", tags=["Admin"])

@app.get("/")
def read_root():
    return {"message": "Welcome to Study Buddy Helper API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
