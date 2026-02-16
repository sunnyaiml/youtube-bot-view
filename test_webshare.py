import os
import requests
from dotenv import load_dotenv

load_dotenv()

print("Testing Webshare Proxy Retrieval...")

download_url = os.getenv('WEBSHARE_DOWNLOAD_URL')
api_key = os.getenv('WEBSHARE_API_KEY')

print(f"Download URL: {download_url[:20]}..." if download_url else "Download URL: None")
print(f"API Key: {api_key[:5]}..." if api_key else "API Key: None")

if download_url:
    print("\n--- Testing Download URL Method ---")
    try:
        response = requests.get(download_url)
        if response.status_code == 200:
            lines = response.text.strip().splitlines()
            count = len(lines)
            print(f"SUCCESS! Retrieved {count} proxies.")
            if count > 0:
                print(f"Sample: {lines[0]}")
        else:
            print(f"FAILED. Status: {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"ERROR: {e}")

else:
    print("No Download URL configured.")
