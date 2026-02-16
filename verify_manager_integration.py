
from bot.proxy.manager import ProxyManager
from bot.config import config

print(f"Configured Provider: {config.PROXY_PROVIDERS}")
print(f"API Key present: {bool(config.WEBSHARE_API_KEY)}")

pm = ProxyManager()
print(f"Total Proxies Loaded: {pm.get_proxy_count()}")

if pm.get_proxy_count() > 0:
    print("SUCCESS: Proxies loaded via Manager.")
    print(f"First Proxy Provider: {pm.proxies[0].provider}")
    print(f"Sample: {pm.proxies[0]}")
else:
    print("FAILURE: No proxies loaded.")
