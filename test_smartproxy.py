import os
import requests
from dotenv import load_dotenv

load_dotenv()

print("Testing SmartProxy Connectivity...")

host = os.getenv('SMARTPROXY_HOST', 'gate.smartproxy.com')
port = os.getenv('SMARTPROXY_PORT', '7000')
username = os.getenv('SMARTPROXY_USERNAME')
password = os.getenv('SMARTPROXY_PASSWORD')

print(f"Proxy: {username}@{host}:{port}")

proxies = {
    "http": f"http://{username}:{password}@{host}:{port}",
    "https": f"http://{username}:{password}@{host}:{port}",
}

try:
    print("Checking IP...")
    response = requests.get("https://ipv4.jsonip.com", proxies=proxies, timeout=15)
    
    if response.status_code == 200:
        ip = response.json().get('ip')
        print(f"SUCCESS! Connected via SmartProxy.")
        print(f"Your IP: {ip}")
    else:
        print(f"FAILED. Status Code: {response.status_code}")
        print(f"Response: {response.text}")

except Exception as e:
    print(f"ERROR: {e}")
