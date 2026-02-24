import os
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional
import json

class MessageSystem:
    def __init__(self):
        self.config = self._load_config()
        self.message_templates = self._load_templates()
    
    def _load_config(self) -> Dict:
        """Load messaging configuration"""
        return {
            'sms': {
                'enabled': os.environ.get('SMS_ENABLED', 'false').lower() == 'true',
                'twilio_account_sid': os.environ.get('TWILIO_ACCOUNT_SID', ''),
                'twilio_auth_token': os.environ.get('TWILIO_AUTH_TOKEN', ''),
                'twilio_phone_number': os.environ.get('TWILIO_PHONE_NUMBER', ''),
                'provider': os.environ.get('SMS_PROVIDER', 'twilio')  # twilio, fast2sms, etc.
            },
            'email': {
                'enabled': os.environ.get('EMAIL_ENABLED', 'false').lower() == 'true',
                'smtp_server': os.environ.get('SMTP_SERVER', 'smtp.gmail.com'),
                'smtp_port': int(os.environ.get('SMTP_PORT', '587')),
                'email_username': os.environ.get('EMAIL_USERNAME', ''),
                'email_password': os.environ.get('EMAIL_PASSWORD', ''),
                'from_name': os.environ.get('EMAIL_FROM_NAME', 'School Attendance System')
            },
            'whatsapp': {
                'enabled': os.environ.get('WHATSAPP_ENABLED', 'false').lower() == 'true',
                'api_url': os.environ.get('WHATSAPP_API_URL', ''),
                'api_key': os.environ.get('WHATSAPP_API_KEY', ''),
                'phone_number_id': os.environ.get('WHATSAPP_PHONE_NUMBER_ID', '')
            }
        }
    
    def _load_templates(self) -> Dict:
        """Load message templates"""
        return {
            'attendance_present': {
                'sms': "🎓 School Update: Your child {student_name} (Roll: {roll_number}) is present in school today at {time}. - {school_name}",
                'email_subject': "✅ Attendance Update - {student_name} Present",
                'email_body': """
                <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px 10px 0 0; text-align: center;">
                            <h2 style="margin: 0;">🎓 School Attendance Update</h2>
                        </div>
                        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
                            <h3 style="color: #28a745; margin-top: 0;">✅ Your child is present in school!</h3>
                            
                            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #28a745;">
                                <p><strong>Student Name:</strong> {student_name}</p>
                                <p><strong>Roll Number:</strong> {roll_number}</p>
                                <p><strong>Class:</strong> {class_name}</p>
                                <p><strong>Check-in Time:</strong> {time}</p>
                                <p><strong>Date:</strong> {date}</p>
                            </div>
                            
                            <p style="color: #666; font-size: 14px;">
                                This is an automated message from the School Attendance Management System. 
                                If you have any questions, please contact the school office.
                            </p>
                            
                            <div style="text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #dee2e6;">
                                <p style="color: #999; font-size: 12px;">
                                    {school_name}<br>
                                    Automated Attendance System
                                </p>
                            </div>
                        </div>
                    </div>
                </body>
                </html>
                """,
                'whatsapp': "🎓 *School Update*\\n\\nYour child *{student_name}* (Roll: {roll_number}) is present in school today at {time}.\\n\\nClass: {class_name}\\nDate: {date}\\n\\n- {school_name}"
            },
            'attendance_absent': {
                'sms': "⚠️ School Update: Your child {student_name} (Roll: {roll_number}) is absent from school today. Please contact the school if this is unexpected. - {school_name}",
                'email_subject': "⚠️ Attendance Alert - {student_name} Absent",
                'email_body': """
                <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <div style="background: linear-gradient(135deg, #ff7675 0%, #e84393 100%); color: white; padding: 20px; border-radius: 10px 10px 0 0; text-align: center;">
                            <h2 style="margin: 0;">⚠️ School Attendance Alert</h2>
                        </div>
                        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
                            <h3 style="color: #dc3545; margin-top: 0;">⚠️ Your child is absent from school</h3>
                            
                            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #dc3545;">
                                <p><strong>Student Name:</strong> {student_name}</p>
                                <p><strong>Roll Number:</strong> {roll_number}</p>
                                <p><strong>Class:</strong> {class_name}</p>
                                <p><strong>Date:</strong> {date}</p>
                            </div>
                            
                            <div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 8px; margin: 20px 0;">
                                <p style="margin: 0; color: #856404;">
                                    <strong>Note:</strong> If this absence is unexpected, please contact the school office immediately.
                                </p>
                            </div>
                            
                            <p style="color: #666; font-size: 14px;">
                                This is an automated message from the School Attendance Management System.
                            </p>
                            
                            <div style="text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #dee2e6;">
                                <p style="color: #999; font-size: 12px;">
                                    {school_name}<br>
                                    Automated Attendance System
                                </p>
                            </div>
                        </div>
                    </div>
                </body>
                </html>
                """,
                'whatsapp': "⚠️ *School Alert*\\n\\nYour child *{student_name}* (Roll: {roll_number}) is absent from school today.\\n\\nClass: {class_name}\\nDate: {date}\\n\\nIf this is unexpected, please contact the school office.\\n\\n- {school_name}"
            }
        }
    
    def send_attendance_notification(self, student_data: Dict, attendance_status: str, check_in_time: str = None) -> Dict:
        """
        Send attendance notification to parents
        
        Args:
            student_data: Dictionary containing student information
            attendance_status: 'present' or 'absent'
            check_in_time: Time when student checked in (for present status)
        
        Returns:
            Dictionary with sending results for each method
        """
        results = {
            'sms': {'sent': False, 'error': None},
            'email': {'sent': False, 'error': None},
            'whatsapp': {'sent': False, 'error': None}
        }
        
        # Prepare message data
        message_data = {
            'student_name': student_data.get('name', 'Unknown'),
            'roll_number': student_data.get('roll', 'N/A'),
            'class_name': student_data.get('class', 'Unknown'),
            'time': check_in_time or datetime.now().strftime('%H:%M:%S'),
            'date': datetime.now().strftime('%B %d, %Y'),
            'school_name': 'Rural School Attendance System'
        }
        
        # Get template based on attendance status
        template_key = f'attendance_{attendance_status}'
        if template_key not in self.message_templates:
            return {'error': f'Template not found for status: {attendance_status}'}
        
        template = self.message_templates[template_key]
        
        # Send SMS
        if self.config['sms']['enabled'] and student_data.get('contact'):
            results['sms'] = self._send_sms(
                phone_number=student_data['contact'],
                message=template['sms'].format(**message_data)
            )
        
        # Send Email
        if self.config['email']['enabled'] and student_data.get('email'):
            results['email'] = self._send_email(
                to_email=student_data['email'],
                subject=template['email_subject'].format(**message_data),
                body=template['email_body'].format(**message_data)
            )
        
        # Send WhatsApp
        if self.config['whatsapp']['enabled'] and student_data.get('contact'):
            results['whatsapp'] = self._send_whatsapp(
                phone_number=student_data['contact'],
                message=template['whatsapp'].format(**message_data)
            )
        
        return results
    
    def _send_sms(self, phone_number: str, message: str) -> Dict:
        """Send SMS using configured provider"""
        try:
            if self.config['sms']['provider'] == 'twilio':
                return self._send_sms_twilio(phone_number, message)
            elif self.config['sms']['provider'] == 'fast2sms':
                return self._send_sms_fast2sms(phone_number, message)
            else:
                return {'sent': False, 'error': 'SMS provider not configured'}
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def _send_sms_twilio(self, phone_number: str, message: str) -> Dict:
        """Send SMS using Twilio"""
        try:
            from twilio.rest import Client
            
            account_sid = self.config['sms']['twilio_account_sid']
            auth_token = self.config['sms']['twilio_auth_token']
            from_number = self.config['sms']['twilio_phone_number']
            
            if not all([account_sid, auth_token, from_number]):
                return {'sent': False, 'error': 'Twilio credentials not configured'}
            
            client = Client(account_sid, auth_token)
            
            # Format phone number (add country code if not present)
            if not phone_number.startswith('+'):
                phone_number = '+91' + phone_number  # Default to India
            
            message_obj = client.messages.create(
                body=message,
                from_=from_number,
                to=phone_number
            )
            
            return {'sent': True, 'message_id': message_obj.sid}
            
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def _send_sms_fast2sms(self, phone_number: str, message: str) -> Dict:
        """Send SMS using Fast2SMS API"""
        try:
            api_key = os.environ.get('FAST2SMS_API_KEY', '')
            if not api_key:
                return {'sent': False, 'error': 'Fast2SMS API key not configured'}
            
            url = "https://www.fast2sms.com/dev/bulkV2"
            
            payload = {
                "message": message,
                "language": "english",
                "route": "q",
                "numbers": phone_number
            }
            
            headers = {
                "authorization": api_key,
                "Content-Type": "application/x-www-form-urlencoded"
            }
            
            response = requests.post(url, data=payload, headers=headers)
            result = response.json()
            
            if result.get('return'):
                return {'sent': True, 'message_id': result.get('request_id')}
            else:
                return {'sent': False, 'error': result.get('message', 'Unknown error')}
                
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def _send_email(self, to_email: str, subject: str, body: str) -> Dict:
        """Send email notification"""
        try:
            smtp_config = self.config['email']
            
            if not all([smtp_config['email_username'], smtp_config['email_password']]):
                return {'sent': False, 'error': 'Email credentials not configured'}
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{smtp_config['from_name']} <{smtp_config['email_username']}>"
            msg['To'] = to_email
            
            # Add HTML body
            html_part = MIMEText(body, 'html')
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(smtp_config['smtp_server'], smtp_config['smtp_port']) as server:
                server.starttls()
                server.login(smtp_config['email_username'], smtp_config['email_password'])
                server.send_message(msg)
            
            return {'sent': True, 'message_id': f"email_{datetime.now().timestamp()}"}
            
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def _send_whatsapp(self, phone_number: str, message: str) -> Dict:
        """Send WhatsApp message"""
        try:
            whatsapp_config = self.config['whatsapp']
            
            if not all([whatsapp_config['api_url'], whatsapp_config['api_key']]):
                return {'sent': False, 'error': 'WhatsApp API not configured'}
            
            # Format phone number
            if not phone_number.startswith('+'):
                phone_number = '+91' + phone_number
            
            url = f"{whatsapp_config['api_url']}/messages"
            
            payload = {
                "messaging_product": "whatsapp",
                "to": phone_number,
                "type": "text",
                "text": {"body": message}
            }
            
            headers = {
                "Authorization": f"Bearer {whatsapp_config['api_key']}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(url, json=payload, headers=headers)
            result = response.json()
            
            if response.status_code == 200:
                return {'sent': True, 'message_id': result.get('messages', [{}])[0].get('id')}
            else:
                return {'sent': False, 'error': result.get('error', {}).get('message', 'Unknown error')}
                
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def get_message_status(self) -> Dict:
        """Get status of messaging services"""
        return {
            'sms': {
                'enabled': self.config['sms']['enabled'],
                'provider': self.config['sms']['provider'],
                'configured': bool(self.config['sms']['twilio_account_sid'] or os.environ.get('FAST2SMS_API_KEY'))
            },
            'email': {
                'enabled': self.config['email']['enabled'],
                'configured': bool(self.config['email']['email_username'] and self.config['email']['email_password'])
            },
            'whatsapp': {
                'enabled': self.config['whatsapp']['enabled'],
                'configured': bool(self.config['whatsapp']['api_url'] and self.config['whatsapp']['api_key'])
            }
        }
    
    def test_message(self, contact: str, email: str = None) -> Dict:
        """Send test message to verify configuration"""
        test_data = {
            'name': 'Test Student',
            'roll': '999',
            'class': 'Test Class',
            'contact': contact,
            'email': email
        }
        
        return self.send_attendance_notification(
            student_data=test_data,
            attendance_status='present',
            check_in_time='10:00:00'
        )

# Global message system instance
message_system = MessageSystem()


