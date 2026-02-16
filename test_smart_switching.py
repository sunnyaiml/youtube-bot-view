from bot.config import config
from bot.proxy.manager import ProxyManager

# Force config for testing
config.PROXY_PROVIDERS = ['brightdata', 'webshare', 'smartproxy']
# Mock logging to avoid clutter
import logging
logging.basicConfig(level=logging.INFO)

print("--- Testing Smart Proxy Manager ---")
print(f"Configured Providers: {config.PROXY_PROVIDERS}")

manager = ProxyManager()
print(f"\nTotal Proxies Loaded: {manager.total_count}")

# Check breakdown
by_provider = {}
for p in manager.proxies:
    if p.provider not in by_provider:
        by_provider[p.provider] = 0
    by_provider[p.provider] += 1

for provider, count in by_provider.items():
    print(f"- {provider}: {count}")

print("\n--- Testing Rotation ---")
for i in range(5):
    proxy = manager.get_next()
    print(f"Simulation {i+1}: Got proxy from {proxy.provider if proxy else 'None'} ({proxy})")
