"""Start the Soil Analytics server:  python run.py"""
import os

import uvicorn
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    print(f"\n  Soil Analytics running at  http://{host}:{port}\n  API documentation at       http://{host}:{port}/docs\n  Press Ctrl+C to stop.\n")
    uvicorn.run("backend.app.main:app", host=host, port=port, reload=False)
