
import requests

# Information provided by user
PROVIDED_URL = "https://proxy.webshare.io/api/v2/proxy/list/download/swpsutcpssuvhuvqryzbydhtkwxhguaabpkmnbyu/-/any/username/direct/-/?plan_id=12583258"
PROVIDED_KEY = "3h27tt51p49fmrncxxuzeyhb79xa6lza97csphdp"
PROXY_IP_PORT = "31.59.20.176:6754"
PROXY_USER = "fjorhjip"
PROXY_PASS = "amaqz3wbaxcl"

def test_url(url, name="URL"):
    print(f"\n--- Testing {name} ---")
    print(f"URL: {url}")
    try:
        response = requests.get(url, timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("Success! Content sample:")
            print(response.text[:200])
            return True
        else:
            print(f"Failed. Response: {response.text}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_proxy_connection(host, port, user, password):
    print(f"\n--- Testing Proxy Connection ({host}:{port}) ---")
    proxy_url = f"http://{user}:{password}@{host}:{port}"
    proxies = {
        "http": proxy_url,
        "https": proxy_url
    }
    try:
        response = requests.get("https://ipv4.webshare.io/", proxies=proxies, timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response Body (IP): {response.text.strip()}")
        return True
    except Exception as e:
        print(f"Proxy Connection Error: {e}")
        return False

# 1. Test original URL
test_url(PROVIDED_URL, "Original Provided URL")

# 2. Test URL with new key substituted
# The token in the URL is 'swpsutcpssuvhuvqryzbydhtkwxhguaabpkmnbyu'
# We replace it with PROVIDED_KEY
new_url = PROVIDED_URL.replace("swpsutcpssuvhuvqryzbydhtkwxhguaabpkmnbyu", PROVIDED_KEY)
test_url(new_url, "URL with New Key")

# 3. Test API direct access with key (General API endpoint)
api_url = "https://proxy.webshare.io/api/v2/proxy/list/"
print(f"\n--- Testing General API with Key ---")
try:
    response = requests.get(
        api_url, 
        headers={"Authorization": f"Token {PROVIDED_KEY}"},
        params={"mode": "direct", "page": 1, "page_size": 5}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("Success! API Key is valid.")
        data = response.json()
        print(f"Count: {data.get('count')}")
        results = data.get('results', [])
        if results:
            print(f"Sample Proxy: {results[0]}")
    else:
        print(f"Failed. {response.text}")
except Exception as e:
    print(f"Error: {e}")

# 4. Test specific proxy connection
test_proxy_connection(
    PROXY_IP_PORT.split(':')[0], 
    PROXY_IP_PORT.split(':')[1], 
    PROXY_USER, 
    PROXY_PASS
)
