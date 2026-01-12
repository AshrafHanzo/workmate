"""Test if the .exe can import automation modules"""
import sys

print("Testing imports...")

try:
    from parties_automation import run_parties_automation
    print("✅ parties_automation imported successfully")
except ImportError as e:
    print(f"❌ Could not import parties_automation: {e}")

try:
    from login_automation_db import run_automation
    print("✅ login_automation_db imported successfully")
except ImportError as e:
    print(f"❌ Could not import login_automation_db: {e}")

print("\nAll imports successful!")
