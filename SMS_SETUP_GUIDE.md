# 📱 SMS Setup Guide - Real SMS Messaging

## Current Status
The system is currently running in **SIMULATION MODE** - SMS messages are logged as successful but not actually sent to phones.

## 🔧 How to Enable Real SMS

### Option 1: GSM Modem/Phone (Recommended for Offline)
1. **Connect a GSM modem or phone via USB**
2. **Install pyserial**: `pip install pyserial`
3. **Configure the modem port** in environment variables:
   ```bash
   set OFFLINE_SMS_GSM_PORT=COM3  # Windows
   # or
   export OFFLINE_SMS_GSM_PORT=/dev/ttyUSB0  # Linux
   ```

### Option 2: Online SMS Service (Requires Internet)
1. **Sign up for an SMS service** (TextLocal, Twilio, etc.)
2. **Set environment variables**:
   ```bash
   set ONLINE_SMS_API_KEY=your_api_key_here
   set ONLINE_SMS_SENDER=TXTLCL
   ```

### Option 3: Local SMS Gateway
1. **Set up a local SMS gateway** on your network
2. **Configure the gateway URL**:
   ```bash
   set OFFLINE_SMS_LOCAL_GATEWAY_URL=http://your-gateway:8080/sms/send
   set OFFLINE_SMS_LOCAL_GATEWAY_API_KEY=your_key
   ```

## 🚀 Quick Test Setup (FREE!)

### For Testing with TextLocal (FREE SMS):
1. **Run the setup script**:
   ```bash
   python setup_free_sms.py
   ```
2. **Or manually**:
   - Go to https://www.textlocal.in/
   - Sign up for a FREE account
   - Get your API key from dashboard
   - Set environment variable:
     ```bash
     set TEXTLOCAL_API_KEY=your_textlocal_api_key
     ```
3. **Restart the application**

### 🎉 Benefits of TextLocal:
- ✅ **FREE SMS credits** for new users
- ✅ **No monthly fees**
- ✅ **Works with Indian numbers**
- ✅ **Reliable delivery**
- ✅ **Easy setup**

### For Testing with GSM Modem:
1. Connect a phone/modem via USB
2. Install pyserial: `pip install pyserial`
3. Find the COM port (Device Manager on Windows)
4. Set environment variable:
   ```bash
   set OFFLINE_SMS_GSM_PORT=COM3
   ```
5. Restart the application

## 📋 Current Configuration
- **GSM Modem**: Simulation mode (no real SMS)
- **Local Gateway**: Disabled
- **File Queue**: Enabled (messages saved for later)

## 🔍 Troubleshooting
- Check the terminal output for SMS status messages
- Look for "SIMULATION MODE" warnings
- Verify phone numbers are in correct format (+91XXXXXXXXXX)
- Check SMS logs in `data/sms_log.json`

## 💡 Next Steps
1. Choose your preferred SMS method
2. Set up the required hardware/software
3. Configure environment variables
4. Test with a single SMS
5. Verify parent receives the message
