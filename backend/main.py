from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from logic import extract_metadata, identify_film
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frames as static files
frames_path = os.path.join(os.path.dirname(__file__), "frames")
if not os.path.exists(frames_path):
    os.makedirs(frames_path)
app.mount("/frames", StaticFiles(directory=frames_path), name="frames")

class URLRequest(BaseModel):
    url: str

@app.get("/")
async def root():
    return {"message": "Film Identification API is running"}

@app.post("/identify")
async def identify(request: URLRequest):
    url = request.url
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    metadata = extract_metadata(url)
    if not metadata:
        raise HTTPException(status_code=500, detail="Failed to extract metadata")
    
    result = identify_film(metadata, url)
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
