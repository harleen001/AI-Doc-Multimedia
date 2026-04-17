"""
Quick-start script for local development.
Run: python start.py
"""
import os, subprocess, sys

if not os.path.exists(".env"):
    print("No .env file found. Copying .env.example → .env")
    import shutil
    shutil.copy(".env.example", ".env")
    print("Edit .env and add your GROQ_API_KEY, then re-run this script.\n")

os.environ.setdefault("DATABASE_URL", "sqlite:///./qa_app.db")

subprocess.run([
    sys.executable, "-m", "uvicorn",
    "app.main:app",
    "--host", "0.0.0.0",
    "--port", "8000",
    "--reload",
], check=True)
