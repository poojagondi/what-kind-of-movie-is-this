from logic import extract_metadata, identify_film
import sys

def test_url(url):
    print(f"Testing URL: {url}")
    metadata = extract_metadata(url)
    if metadata:
        print(f"Title: {metadata.get('title')}")
        result = identify_film(metadata)
        print("Identification Result:", result)
    else:
        print("Failed to get metadata")

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.youtube.com/shorts/uD3-uT8uSQU"
    test_url(url)
