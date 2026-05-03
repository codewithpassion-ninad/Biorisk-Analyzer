"""Test script to verify configuration loads correctly"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

try:
    from config import settings
    print("✅ Config loaded successfully!")
    print(f"✅ CORS Origins: {settings.cors_origins}")
    print(f"✅ IBM Cloud API Key: {'Set' if settings.ibm_cloud_api_key else 'Not Set'}")
    print(f"✅ IBM watsonx Project ID: {'Set' if settings.ibm_watsonx_project_id else 'Not Set'}")
    print(f"✅ App Name: {settings.app_name}")
    print(f"✅ App Version: {settings.app_version}")
    print("\n🎉 Configuration is valid and ready to use!")
except Exception as e:
    print(f"❌ Error loading config: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Made with Bob
