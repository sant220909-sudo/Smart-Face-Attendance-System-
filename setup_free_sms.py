#!/usr/bin/env python3
"""
Free SMS Setup Script for Attendance System
This script helps you set up TextLocal for free SMS messaging
"""

import os
import requests
import json

def setup_msg91():
    """Setup MSG91 for free SMS"""
    print("🎉 Welcome to FREE SMS Setup!")
    print("=" * 50)
    print("📱 MSG91 offers FREE SMS credits for new users!")
    print("=" * 50)
    
    print("\n📋 Steps to get FREE SMS:")
    print("1. Go to: https://msg91.com/")
    print("2. Click 'Sign Up' (it's FREE!)")
    print("3. Verify your email")
    print("4. Go to 'API' section in dashboard")
    print("5. Copy your API key")
    print("6. Come back here and enter it")
    
    print("\n💡 Benefits:")
    print("✅ FREE SMS credits for new users")
    print("✅ No monthly fees")
    print("✅ Works with Indian mobile numbers")
    print("✅ Reliable delivery")
    print("✅ TextLocal alternative")
    
    # Get API key from user
    api_key = input("\n🔑 Enter your MSG91 API key (or press Enter to skip): ").strip()
    
    if api_key:
        # Test the API key
        print("\n🧪 Testing your API key...")
        test_result = test_msg91_api(api_key)
        
        if test_result['success']:
            print("✅ API key is valid!")
            print(f"💰 Credits remaining: {test_result.get('credits', 'Unknown')}")
            
            # Save to environment
            save_api_key(api_key)
            print("\n🎉 Setup complete! Your SMS system is ready!")
            print("📱 Parents will now receive real SMS messages!")
            
        else:
            print(f"❌ API key test failed: {test_result['error']}")
            print("Please check your API key and try again.")
    else:
        print("\n⏭️ Skipping API key setup.")
        print("You can set it up later by running this script again.")
        print("Or set environment variable: MSG91_API_KEY=your_key")

def test_msg91_api(api_key):
    """Test MSG91 API key"""
    try:
        # Test with balance check
        url = "https://api.msg91.com/api/balance.php"
        data = {'authkey': api_key, 'type': '4'}
        
        response = requests.post(url, data=data, timeout=10)
        result = response.json()
        
        if 'error' not in result:
            return {
                'success': True,
                'credits': result.get('balance', 'Unknown')
            }
        else:
            return {
                'success': False,
                'error': result.get('error', 'Unknown error')
            }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def save_api_key(api_key):
    """Save API key to environment"""
    try:
        # Create a .env file
        with open('.env', 'w') as f:
            f.write(f"MSG91_API_KEY={api_key}\n")
            f.write("MSG91_SENDER=SCHOOL\n")
        
        print("💾 API key saved to .env file")
        
        # Also set environment variable for current session
        os.environ['MSG91_API_KEY'] = api_key
        os.environ['MSG91_SENDER'] = 'SCHOOL'
        
    except Exception as e:
        print(f"⚠️ Could not save API key: {e}")
        print("You can manually set: MSG91_API_KEY=your_key")

def load_env_file():
    """Load environment variables from .env file"""
    try:
        if os.path.exists('.env'):
            with open('.env', 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value
            print("📁 Loaded environment variables from .env file")
    except Exception as e:
        print(f"⚠️ Could not load .env file: {e}")

if __name__ == "__main__":
    print("🚀 Free SMS Setup for Attendance System")
    print("=" * 50)
    
    # Load existing environment
    load_env_file()
    
    # Check if already configured
    if os.environ.get('MSG91_API_KEY'):
        print("✅ MSG91 is already configured!")
        print(f"🔑 API Key: {os.environ['MSG91_API_KEY'][:10]}...")
        
        # Test current configuration
        test_result = test_msg91_api(os.environ['MSG91_API_KEY'])
        if test_result['success']:
            print(f"💰 Credits remaining: {test_result.get('credits', 'Unknown')}")
        else:
            print(f"❌ API key test failed: {test_result['error']}")
            print("Please run setup again with a valid API key.")
    else:
        setup_msg91()
    
    print("\n🎯 Next Steps:")
    print("1. Restart your attendance system")
    print("2. Mark attendance for SURvi")
    print("3. Check if parent receives SMS!")
    print("\n📞 Support: If you need help, check SMS_SETUP_GUIDE.md")
