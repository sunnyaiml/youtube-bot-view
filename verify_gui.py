
import sys
import os

# Add current dir to path
sys.path.append(os.getcwd())

print("Testing imports...")
try:
    import gui.theme
    print("Theme imported")
    import gui.components
    print("Components imported")
    from gui.components import ProviderCard
    print("ProviderCard found")
    import gui.app
    print("App imported")
    print("ALL GOOD")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
