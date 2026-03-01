import subprocess
import json
import re
import sys
import cv2
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv


def _normalize_video_url(url):
    """Convert YouTube Shorts / Reels URLs to a form yt-dlp handles reliably."""
    url = (url or "").strip()
    # YouTube Shorts: .../shorts/VIDEO_ID -> .../watch?v=VIDEO_ID
    m = re.match(r"(https?://)?(www\.)?youtube\.com/shorts/([a-zA-Z0-9_-]+)", url, re.IGNORECASE)
    if m:
        return f"https://www.youtube.com/watch?v={m.group(3)}"
    # youtu.be/VIDEO_ID
    m = re.match(r"(https?://)?youtu\.be/([a-zA-Z0-9_-]+)", url, re.IGNORECASE)
    if m:
        return f"https://www.youtube.com/watch?v={m.group(2)}"
    return url

load_dotenv()

# Initialize Gemini Client
# It automatically picks up GEMINI_API_KEY from the environment
try:
    client = genai.Client()
except Exception as e:
    print(f"Warning: Could not initialize Gemini client: {e}")
    client = None

def extract_metadata(url):
    """
    Uses yt-dlp to extract metadata from a video URL.
    """
    url = _normalize_video_url(url)
    try:
        cmd = [sys.executable, "-m", "yt_dlp", "--dump-json", "--no-warnings", "--no-check-certificates", url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            print(f"yt-dlp stderr: {result.stderr}")
            return None
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        print("Error extracting metadata: yt-dlp timed out")
        return None
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        return None

def extract_frame(url, timestamp_sec=2):
    """
    Extracts a frame from the video URL at a specific timestamp.
    Instead of downloading the full video and using OpenCV (which has codec issues),
    we use yt-dlp to download the thumbnail.
    """
    url = _normalize_video_url(url)
    try:
        import hashlib
        import tempfile
        import shutil
        import glob
        
        url_hash = hashlib.md5(url.encode()).hexdigest()
        frame_filename = f"frame_{url_hash}.jpg"
        
        backend_dir = os.path.dirname(__file__)
        frame_dir = os.path.join(backend_dir, "frames")
        if not os.path.exists(frame_dir):
            os.makedirs(frame_dir)
            
        frame_path = os.path.join(frame_dir, frame_filename)
        
        # Avoid re-extracting if we already have it
        if os.path.exists(frame_path):
            return frame_filename
            
        # Download the thumbnail directly to a temporary file
        with tempfile.TemporaryDirectory() as tmpdirname:
            # Use yt-dlp to download the thumbnail
            cmd = [
                sys.executable, "-m", "yt_dlp",
                "--write-thumbnail", "--skip-download",
                "-o", os.path.join(tmpdirname, "thumb"),
                "--no-warnings", "--no-check-certificates",
                url
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if result.returncode != 0:
                return None
            
            # Find the downloaded thumbnail (it might have different extensions like .jpg, .webp)
            thumbs = glob.glob(os.path.join(tmpdirname, "thumb*"))
            if thumbs:
                best_thumb = thumbs[0]
                # If it's a webp, we might need to convert it, but Gemini accepts webp too.
                # However, for our frontend, let's keep it simple by just copying it.
                # To guarantee a .jpg extension, we should ideally convert it, but let's just copy it for now.
                # If we have OpenCV, use it just to convert format:
                img = cv2.imread(best_thumb)
                if img is not None:
                    cv2.imwrite(frame_path, img)
                else:
                    shutil.copy(best_thumb, frame_path)
                return frame_filename
                
            return None
            
    except Exception as e:
        print(f"Error extracting frame: {e}")
        return None

def identify_from_image(image_filename):
    """
    Uses Gemini Pro Vision to identify the movie from a frame.
    """
    if not client:
        return None
        
    try:
        backend_dir = os.path.dirname(__file__)
        frame_path = os.path.join(backend_dir, "frames", image_filename)
        
        if not os.path.exists(frame_path):
            return None
            
        print(f"Sending {image_filename} to Gemini...")
        
        # Open and upload the image (or just pass the path depending on file size/method)
        # Using path upload for simplicity with the newer SDK
        sample_file = client.files.upload(file=frame_path)
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                sample_file, 
                "What movie, TV show, or specific media is this frame from? Answer with ONLY the title. If you are entirely unsure, reply with 'Unknown'."
            ]
        )
        
        title = response.text.strip()
        if title.lower() == 'unknown':
            return None
            
        return title
    except Exception as e:
        print(f"Error in Gemini identification: {e}")
        return None

def identify_film(metadata, url):
    """
    Heuristic-based approach to identify a film from metadata and visual cues.
    """
    if not metadata:
        return None
    
    title = metadata.get("title", "")
    description = metadata.get("description", "")
    tags = metadata.get("tags", [])
    
    # Extract a frame for visual identification
    frame_filename = extract_frame(url)
    
    patterns = [
        r"(?:Movie|Film):\s*([A-Za-z0-9\s:]+)",
        r"(?:from|in)\s+([A-Za-z0-9\s:]+)\s*(?:\(\d{4}\))?",
        r"([A-Za-z0-9\s:]+)\s*\(\d{4}\)",
    ]
    
    candidates = []
    for p in patterns:
        match = re.search(p, title, re.IGNORECASE)
        if match: candidates.append(match.group(1).strip())
        match = re.search(p, description, re.IGNORECASE)
        if match: candidates.append(match.group(1).strip())
            
    if tags:
        candidates.extend([t for t in tags if len(t) > 3])

    hashtag_pattern = r"#([a-zA-Z0-9]{3,})"
    candidates.extend(re.findall(hashtag_pattern, title))
    candidates.extend(re.findall(hashtag_pattern, description))

    ignored_hashtags = {'shorts', 'videoessay', 'viral', 'trending', 'foryou', 'fyp', 'edit'}
    candidates = list(dict.fromkeys([c.lower() for c in candidates if c and c.lower() not in ignored_hashtags]))
    
    result = {
        "title": title,
        "possible_films": candidates[:5],
        "metadata_found": len(candidates) > 0,
        "frame_url": f"/frames/{frame_filename}" if frame_filename else None,
        "thumbnail": metadata.get("thumbnail"),
        "ai_prediction": None
    }
    
    # Attempt AI identification if we have a frame
    if frame_filename:
        ai_title = identify_from_image(frame_filename)
        if ai_title:
            result["ai_prediction"] = ai_title
            # Prepend to possible films if not already there
            if not result["metadata_found"]:
                result["metadata_found"] = True
            if ai_title not in result["possible_films"]:
                result["possible_films"].insert(0, ai_title)
    
    if not result["metadata_found"]:
        result["message"] = "Could not automatically identify from caption. Use the extracted frame for visual identification."
        
    return result
