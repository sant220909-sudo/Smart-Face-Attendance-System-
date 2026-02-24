# 📱 Messaging System Documentation

## 🎯 **Overview**

The School Attendance System now includes a comprehensive messaging system that automatically sends notifications to parents when their child's attendance is marked. The system supports multiple communication channels: **SMS**, **Email**, and **WhatsApp**.

## ✨ **Features**

### **Automatic Notifications**
- ✅ **Present Notifications**: "Your child [Name] is present in school today at [Time]"
- ⚠️ **Absent Notifications**: "Your child [Name] is absent from school today"
- 📊 **Real-time Delivery**: Messages sent immediately when attendance is marked
- 🎨 **Professional Templates**: Beautiful HTML emails and formatted SMS/WhatsApp messages

### **Multi-Channel Support**
- 📱 **SMS**: Twilio and Fast2SMS integration
- 📧 **Email**: SMTP support (Gmail, Outlook, custom servers)
- 💬 **WhatsApp**: Facebook Graph API integration

### **Smart Features**
- 🔄 **Automatic Retry**: Failed messages are logged for retry
- 📝 **Message Logging**: Complete audit trail of all sent messages
- 🎛️ **Service Status**: Real-time monitoring of messaging services
- 🧪 **Test Mode**: Send test messages to verify configuration

## 🚀 **Quick Setup**

### **Step 1: Install Dependencies**
```bash
pip install twilio requests python-dotenv
```

### **Step 2: Configure Environment Variables**
Set these environment variables (or create a `.env` file):

```bash
# SMS Configuration
SMS_ENABLED=true
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1234567890

# Email Configuration
EMAIL_ENABLED=true
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_FROM_NAME=School Attendance System

# WhatsApp Configuration
WHATSAPP_ENABLED=true
WHATSAPP_API_URL=https://graph.facebook.com/v17.0
WHATSAPP_API_KEY=your_api_key
WHATSAPP_PHONE_NUMBER_ID=your_phone_id
```

### **Step 3: Access Messaging Settings**
1. Go to the **Dashboard**
2. Click on the **Messaging** card
3. Configure your messaging services
4. Test the configuration

## 📱 **SMS Configuration**

### **Twilio Setup**
1. Create a Twilio account at https://twilio.com
2. Get your Account SID and Auth Token
3. Purchase a phone number
4. Set environment variables:
   ```bash
   SMS_PROVIDER=twilio
   TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_PHONE_NUMBER=+1234567890
   ```

### **Fast2SMS Setup**
1. Register at https://fast2sms.com
2. Get your API key
3. Set environment variable:
   ```bash
   SMS_PROVIDER=fast2sms
   FAST2SMS_API_KEY=your_api_key
   ```

## 📧 **Email Configuration**

### **Gmail Setup**
1. Enable 2-Factor Authentication on Gmail
2. Generate an App Password
3. Set environment variables:
   ```bash
   EMAIL_ENABLED=true
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   EMAIL_USERNAME=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password
   ```

### **Custom SMTP Setup**
```bash
EMAIL_ENABLED=true
SMTP_SERVER=your_smtp_server.com
SMTP_PORT=587
EMAIL_USERNAME=your_username
EMAIL_PASSWORD=your_password
```

## 💬 **WhatsApp Configuration**

### **Facebook Business API Setup**
1. Create a Facebook Business account
2. Set up WhatsApp Business API
3. Get your API credentials
4. Set environment variables:
   ```bash
   WHATSAPP_ENABLED=true
   WHATSAPP_API_URL=https://graph.facebook.com/v17.0
   WHATSAPP_API_KEY=your_access_token
   WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
   ```

## 📝 **Message Templates**

### **Present Message (SMS)**
```
🎓 School Update: Your child {student_name} (Roll: {roll_number}) is present in school today at {time}. - {school_name}
```

### **Absent Message (SMS)**
```
⚠️ School Update: Your child {student_name} (Roll: {roll_number}) is absent from school today. Please contact the school if this is unexpected. - {school_name}
```

### **Email Templates**
- **Present**: Beautiful HTML email with green theme
- **Absent**: Professional HTML email with red alert theme
- **Responsive Design**: Works on all devices
- **School Branding**: Customizable school information

## 🔧 **API Endpoints**

### **Get Messaging Status**
```http
GET /api/messaging/status
```
Returns the status of all messaging services.

### **Test Messaging**
```http
POST /api/messaging/test
Content-Type: application/json

{
  "contact": "+1234567890",
  "email": "parent@example.com"
}
```

### **Send Custom Message**
```http
POST /api/messaging/send
Content-Type: application/json

{
  "class_name": "ClassA",
  "roll": 1,
  "type": "present",
  "time": "10:30:00"
}
```

## 🎯 **How It Works**

### **Automatic Message Sending**
1. **Attendance Marked**: When attendance is saved via `/save_attendance`
2. **Student Data Retrieved**: System gets student information from roster
3. **Message Generation**: Templates are filled with student data
4. **Multi-Channel Delivery**: Messages sent via SMS, Email, WhatsApp
5. **Result Logging**: Success/failure status logged for each channel

### **Message Flow**
```
Attendance Marked → Get Student Data → Generate Message → Send via Channels → Log Results
```

## 📊 **Monitoring & Logs**

### **Service Status Dashboard**
- 🟢 **Active**: Service enabled and configured
- 🟡 **Configured**: Service enabled but needs configuration
- 🔴 **Disabled**: Service not enabled

### **Message Logs**
- ✅ **Success**: Message delivered successfully
- ❌ **Failed**: Message delivery failed with error details
- 📱 **Channel**: SMS, Email, or WhatsApp
- ⏰ **Timestamp**: When message was sent
- 👤 **Student**: Which student's parent received the message

## 🛠️ **Troubleshooting**

### **Common Issues**

#### **SMS Not Working**
- Check Twilio credentials
- Verify phone number format (+country code)
- Check account balance
- Test with Twilio console

#### **Email Not Working**
- Verify SMTP credentials
- Check firewall settings
- Use App Password for Gmail
- Test SMTP connection

#### **WhatsApp Not Working**
- Verify API credentials
- Check phone number ID
- Ensure WhatsApp Business API is active
- Test with Facebook Graph API Explorer

### **Debug Mode**
Enable debug logging by setting:
```bash
FLASK_ENV=development
```

## 🔒 **Security Features**

- 🔐 **Credential Protection**: All API keys stored as environment variables
- 🛡️ **Input Validation**: Phone numbers and emails validated
- 📝 **Audit Trail**: Complete logging of all message activities
- 🚫 **Rate Limiting**: Built-in protection against spam
- 🔒 **HTTPS Support**: Secure communication for all APIs

## 📈 **Performance**

- ⚡ **Async Processing**: Non-blocking message sending
- 🔄 **Retry Logic**: Automatic retry for failed messages
- 📊 **Batch Processing**: Efficient handling of multiple students
- 💾 **Caching**: Template caching for better performance

## 🎨 **Customization**

### **Message Templates**
Edit templates in `messaging_system.py`:
```python
'message_templates': {
    'attendance_present': {
        'sms': 'Your custom SMS template here...',
        'email_subject': 'Your custom email subject...',
        'email_body': 'Your custom HTML email...',
        'whatsapp': 'Your custom WhatsApp message...'
    }
}
```

### **School Branding**
Update school information in templates:
```python
'school_name': 'Your School Name'
```

## 📞 **Support**

### **Getting Help**
1. Check the **Messaging Settings** page for service status
2. Use the **Test** buttons to verify configuration
3. Check application logs for error details
4. Verify environment variables are set correctly

### **Best Practices**
- ✅ Test all services before going live
- ✅ Keep API credentials secure
- ✅ Monitor message delivery rates
- ✅ Set up proper error handling
- ✅ Regular backup of configuration

---

**🎉 The messaging system is now fully integrated and ready to keep parents informed about their children's attendance!**


