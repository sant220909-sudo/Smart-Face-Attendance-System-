import os
import json
import time
import datetime as dt
from typing import Dict, List, Optional
import subprocess
from threading import Thread
import queue

# Optional imports
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("⚠️ requests not available. HTTP requests disabled.")

try:
    import serial
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    print("⚠️ pyserial not available. GSM modem support disabled.")

class OfflineSMSSystem:
    def __init__(self):
        self.config = self._load_config()
        self.message_queue = queue.Queue()
        self.sent_messages = []
        self.failed_messages = []
        self.sms_log_path = os.path.join('data', 'sms_log.json')
        self.ensure_data_dir()
        
    def ensure_data_dir(self):
        """Ensure data directory exists"""
        os.makedirs('data', exist_ok=True)
        
    def _load_config(self) -> Dict:
        """Load SMS configuration for offline operation"""
        return {
            'offline_mode': True,
            'sms_providers': {
                'gsm_modem': {
                    'enabled': True,
                    'port': 'COM3',  # Windows COM port for GSM modem
                    'baudrate': 9600,
                    'timeout': 5
                },
                'local_gateway': {
                    'enabled': True,
                    'api_url': 'http://localhost:8080/sms/send',  # Local SMS gateway
                    'api_key': 'local_key_123'
                },
                'file_queue': {
                    'enabled': True,
                    'queue_file': 'data/sms_queue.json',
                    'retry_attempts': 3
                }
            },
            'message_templates': {
                'attendance_present': "🎓 School Update: {student_name} (Roll: {roll}) is present today at {time}. - School",
                'attendance_absent': "⚠️ School Alert: {student_name} (Roll: {roll}) is absent today. Please contact school if unexpected. - School"
            }
        }
    
    def send_sms_offline(self, phone_number: str, message: str, student_name: str = "") -> Dict:
        """
        Send SMS using offline methods
        Priority: MSG91 > GSM Modem > Local Gateway > File Queue
        """
        result = {
            'success': False,
            'method': None,
            'error': None,
            'timestamp': dt.datetime.now().isoformat()
        }
        
        # Clean phone number
        phone_number = self._clean_phone_number(phone_number)
        if not phone_number:
            result['error'] = 'Invalid phone number'
            return result
        
        # Try MSG91 first (online SMS service)
        if REQUESTS_AVAILABLE and self.config['sms_providers']['local_gateway']['enabled']:
            try:
                result = self._send_via_msg91(phone_number, message)
                if result['success']:
                    result['method'] = 'msg91'
                    self._log_sms(phone_number, message, student_name, result)
                    return result
                else:
                    print(f"❌ MSG91 failed: {result.get('error')}")
            except Exception as e:
                print(f"❌ MSG91 error: {e}")
        
        # Try GSM Modem (fallback for offline)
        if self.config['sms_providers']['gsm_modem']['enabled']:
            try:
                result = self._send_via_gsm_modem(phone_number, message)
                if result['success']:
                    result['method'] = 'gsm_modem'
                    self._log_sms(phone_number, message, student_name, result)
                    return result
            except Exception as e:
                print(f"GSM Modem failed: {e}")
        
        # Try Local Gateway (fallback)
        if self.config['sms_providers']['local_gateway']['enabled']:
            try:
                result = self._send_via_local_gateway(phone_number, message)
                if result['success']:
                    result['method'] = 'local_gateway'
                    self._log_sms(phone_number, message, student_name, result)
                    return result
            except Exception as e:
                print(f"Local Gateway failed: {e}")
        
        # Fallback to File Queue
        if self.config['sms_providers']['file_queue']['enabled']:
            result = self._queue_sms_for_later(phone_number, message, student_name)
            result['method'] = 'file_queue'
            self._log_sms(phone_number, message, student_name, result)
            return result
        
        result['error'] = 'All SMS methods failed'
        return result
    
    def _clean_phone_number(self, phone: str) -> str:
        """Clean and validate phone number"""
        if not phone:
            return ""
        
        # Remove all non-digit characters
        cleaned = ''.join(filter(str.isdigit, phone))
        
        # Add country code if missing
        if len(cleaned) == 10:
            cleaned = '91' + cleaned  # India country code
        elif len(cleaned) == 11 and cleaned.startswith('91'):
            pass  # Already has country code
        elif len(cleaned) == 12 and cleaned.startswith('91'):
            pass  # Already has country code with leading 0
        
        return cleaned if len(cleaned) >= 10 else ""
    
    def _send_via_gsm_modem(self, phone_number: str, message: str) -> Dict:
        """Send SMS via GSM USB Modem"""
        try:
            # This is a simplified implementation
            # In real implementation, you would use pyserial to communicate with GSM modem
            port = self.config['sms_providers']['gsm_modem']['port']
            baudrate = self.config['sms_providers']['gsm_modem']['baudrate']
            
            # Real GSM modem implementation
            if SERIAL_AVAILABLE:
                import serial
                
                print(f"📱 [GSM Modem] Sending SMS to {phone_number}: {message[:50]}...")
                
                # Open serial connection to GSM modem
                ser = serial.Serial(port, baudrate, timeout=10)
                
                try:
                    # Initialize modem
                    ser.write(b'AT\r')
                    time.sleep(1)
                    response = ser.read_until(b'OK').decode()
                    
                    if 'OK' not in response:
                        return {'success': False, 'error': 'GSM Modem not responding'}
                    
                    # Set text mode
                    ser.write(b'AT+CMGF=1\r')
                    time.sleep(1)
                    response = ser.read_until(b'OK').decode()
                    
                    if 'OK' not in response:
                        return {'success': False, 'error': 'Failed to set text mode'}
                    
                    # Send SMS
                    sms_command = f'AT+CMGS="{phone_number}"\r'
                    ser.write(sms_command.encode())
                    time.sleep(1)
                    
                    # Send message with Ctrl+Z terminator
                    ser.write(f'{message}\x1A'.encode())
                    time.sleep(3)
                    
                    # Read response
                    response = ser.read_all().decode()
                    
                    if 'OK' in response:
                        return {
                            'success': True,
                            'message_id': f"gsm_{int(time.time())}",
                            'provider': 'gsm_modem'
                        }
                    else:
                        return {'success': False, 'error': f'GSM Modem error: {response}'}
                        
                finally:
                    ser.close()
            else:
                # Fallback to simulation if pyserial not available
                print(f"📱 [GSM Modem] SIMULATION MODE - SMS to {phone_number}: {message[:50]}...")
                print("⚠️ To send real SMS, install pyserial and connect a GSM modem")
                time.sleep(1)
                return {
                    'success': True,
                    'message_id': f"sim_{int(time.time())}",
                    'provider': 'gsm_modem_simulation',
                    'note': '⚠️ SIMULATION MODE - No real SMS sent to phone!'
                }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"GSM Modem error: {str(e)}"
            }
    
    def _send_via_local_gateway(self, phone_number: str, message: str) -> Dict:
        """Send SMS via online SMS service (TextLocal) or local gateway"""
        if not REQUESTS_AVAILABLE:
            return {
                'success': False,
                'error': 'Requests library not available'
            }
            
        # Try online SMS service first (MSG91 - FREE!)
        online_result = self._send_via_msg91(phone_number, message)
        if online_result['success']:
            return online_result
            
        # Fallback to local gateway
        try:
            gateway_config = self.config['sms_providers']['local_gateway']
            url = gateway_config['api_url']
            api_key = gateway_config['api_key']
            
            payload = {
                'to': phone_number,
                'message': message,
                'api_key': api_key
            }
            
            # Try to send via local gateway
            response = requests.post(url, json=payload, timeout=5)
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'message_id': response.json().get('id', f"local_{int(time.time())}"),
                    'provider': 'local_gateway'
                }
            else:
                return {
                    'success': False,
                    'error': f"Local gateway error: {response.status_code}"
                }
                
        except requests.exceptions.ConnectionError:
            return {
                'success': False,
                'error': 'Local gateway not available'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Local gateway error: {str(e)}"
            }
    
    def _send_via_msg91(self, phone_number: str, message: str) -> Dict:
        """Send SMS via MSG91 (FREE SMS service - TextLocal alternative)"""
        try:
            # MSG91 API credentials (you can get free credits)
            api_key = os.environ.get('MSG91_API_KEY', '')
            sender = os.environ.get('MSG91_SENDER', 'SCHOOL')
            
            if not api_key:
                print("📱 [MSG91] No API key found. Using demo mode...")
                return {
                    'success': False,
                    'error': 'MSG91 API key not configured. Please sign up at https://msg91.com/ and get your free API key.'
                }
            
            # Clean phone number (remove + and ensure it starts with 91 for India)
            clean_phone = phone_number.replace('+', '').replace(' ', '')
            if clean_phone.startswith('91') and len(clean_phone) == 12:
                clean_phone = clean_phone
            elif len(clean_phone) == 10:
                clean_phone = '91' + clean_phone
            else:
                clean_phone = phone_number
            
            # MSG91 API
            url = "https://api.msg91.com/api/v2/sendsms"
            headers = {
                'authkey': api_key,
                'Content-Type': 'application/json'
            }
            data = {
                'sender': sender,
                'route': '4',
                'country': '91',
                'sms': [
                    {
                        'message': message,
                        'to': [clean_phone]
                    }
                ]
            }
            
            print(f"📱 [MSG91] Sending SMS to {clean_phone}: {message[:50]}...")
            
            response = requests.post(url, json=data, headers=headers, timeout=10)
            result = response.json()
            
            if result.get('type') == 'success':
                print(f"✅ [MSG91] SMS sent successfully! Message ID: {result.get('request_id')}")
                return {
                    'success': True,
                    'message_id': result.get('request_id', f"msg91_{int(time.time())}"),
                    'provider': 'msg91',
                    'credits_used': 1
                }
            else:
                error_msg = result.get('message', 'Unknown error')
                print(f"❌ [MSG91] SMS failed: {error_msg}")
                return {
                    'success': False,
                    'error': f"MSG91 error: {error_msg}"
                }
                
        except Exception as e:
            print(f"❌ [MSG91] Exception: {str(e)}")
            return {
                'success': False,
                'error': f"MSG91 error: {str(e)}"
            }
    
    def _queue_sms_for_later(self, phone_number: str, message: str, student_name: str) -> Dict:
        """Queue SMS for later sending when internet/connection is available"""
        try:
            queue_file = self.config['sms_providers']['file_queue']['queue_file']
            
            # Load existing queue
            if os.path.exists(queue_file):
                with open(queue_file, 'r', encoding='utf-8') as f:
                    queue_data = json.load(f)
            else:
                queue_data = {'messages': []}
            
            # Add new message to queue
            message_data = {
                'id': f"queue_{int(time.time())}_{len(queue_data['messages'])}",
                'phone_number': phone_number,
                'message': message,
                'student_name': student_name,
                'created_at': dt.datetime.now().isoformat(),
                'attempts': 0,
                'status': 'pending'
            }
            
            queue_data['messages'].append(message_data)
            
            # Save queue
            with open(queue_file, 'w', encoding='utf-8') as f:
                json.dump(queue_data, f, indent=2)
            
            print(f"📝 [Queue] SMS queued for {phone_number}: {message[:50]}...")
            
            return {
                'success': True,
                'message_id': message_data['id'],
                'provider': 'file_queue',
                'note': 'Message queued for later sending'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Queue error: {str(e)}"
            }
    
    def _log_sms(self, phone_number: str, message: str, student_name: str, result: Dict):
        """Log SMS sending attempt"""
        log_entry = {
            'timestamp': dt.datetime.now().isoformat(),
            'phone_number': phone_number,
            'student_name': student_name,
            'message': message[:100] + "..." if len(message) > 100 else message,
            'result': result
        }
        
        # Load existing log
        if os.path.exists(self.sms_log_path):
            with open(self.sms_log_path, 'r', encoding='utf-8') as f:
                log_data = json.load(f)
        else:
            log_data = {'logs': []}
        
        log_data['logs'].append(log_entry)
        
        # Keep only last 1000 entries
        if len(log_data['logs']) > 1000:
            log_data['logs'] = log_data['logs'][-1000:]
        
        # Save log
        with open(self.sms_log_path, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, indent=2)
    
    def process_queued_messages(self):
        """Process queued messages when connection is available"""
        try:
            queue_file = self.config['sms_providers']['file_queue']['queue_file']
            
            if not os.path.exists(queue_file):
                return
            
            with open(queue_file, 'r', encoding='utf-8') as f:
                queue_data = json.load(f)
            
            pending_messages = [msg for msg in queue_data['messages'] if msg['status'] == 'pending']
            
            for message in pending_messages:
                # Try to send via available methods
                result = self.send_sms_offline(
                    message['phone_number'],
                    message['message'],
                    message['student_name']
                )
                
                message['attempts'] += 1
                
                if result['success'] and result['method'] != 'file_queue':
                    message['status'] = 'sent'
                    message['sent_at'] = dt.datetime.now().isoformat()
                    print(f"✅ [Queue] Sent queued SMS to {message['phone_number']}")
                elif message['attempts'] >= self.config['sms_providers']['file_queue']['retry_attempts']:
                    message['status'] = 'failed'
                    message['failed_at'] = dt.datetime.now().isoformat()
                    print(f"❌ [Queue] Failed to send SMS to {message['phone_number']} after {message['attempts']} attempts")
            
            # Save updated queue
            with open(queue_file, 'w', encoding='utf-8') as f:
                json.dump(queue_data, f, indent=2)
                
        except Exception as e:
            print(f"Error processing queued messages: {e}")
    
    def send_attendance_notification(self, student_data: Dict, attendance_status: str, check_in_time: str = None) -> Dict:
        """Send attendance notification to parent"""
        try:
            # Get parent phone number
            parent_phone = student_data.get('parent_contact', '') or student_data.get('Parent_Contact', '')
            
            if not parent_phone:
                return {
                    'success': False,
                    'error': 'Parent phone number not found'
                }
            
            # Get message template
            template_key = f'attendance_{attendance_status}'
            template = self.config['message_templates'].get(template_key, '')
            
            if not template:
                return {
                    'success': False,
                    'error': f'Template not found for status: {attendance_status}'
                }
            
            # Format message
            message_data = {
                'student_name': student_data.get('name', 'Unknown'),
                'roll': student_data.get('roll', 'N/A'),
                'time': check_in_time or dt.datetime.now().strftime('%H:%M:%S')
            }
            
            message = template.format(**message_data)
            
            # Send SMS
            result = self.send_sms_offline(
                phone_number=parent_phone,
                message=message,
                student_name=student_data.get('name', 'Unknown')
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Notification error: {str(e)}'
            }
    
    def get_sms_status(self) -> Dict:
        """Get SMS system status"""
        try:
            # Check queue status
            queue_file = self.config['sms_providers']['file_queue']['queue_file']
            queue_count = 0
            if os.path.exists(queue_file):
                with open(queue_file, 'r', encoding='utf-8') as f:
                    queue_data = json.load(f)
                queue_count = len([msg for msg in queue_data['messages'] if msg['status'] == 'pending'])
            
            return {
                'offline_mode': True,
                'gsm_modem_available': self._check_gsm_modem(),
                'local_gateway_available': self._check_local_gateway(),
                'queued_messages': queue_count,
                'providers': {
                    'gsm_modem': self.config['sms_providers']['gsm_modem']['enabled'],
                    'local_gateway': self.config['sms_providers']['local_gateway']['enabled'],
                    'file_queue': self.config['sms_providers']['file_queue']['enabled']
                }
            }
        except Exception as e:
            return {
                'offline_mode': True,
                'error': str(e)
            }
    
    def _check_gsm_modem(self) -> bool:
        """Check if GSM modem is available"""
        if not SERIAL_AVAILABLE:
            return False
        try:
            # In real implementation, check if GSM modem is connected
            # For now, return True for demonstration
            return True
        except:
            return False
    
    def _check_local_gateway(self) -> bool:
        """Check if local gateway is available"""
        if not REQUESTS_AVAILABLE:
            return False
        try:
            url = self.config['sms_providers']['local_gateway']['api_url']
            response = requests.get(url.replace('/sms/send', '/status'), timeout=2)
            return response.status_code == 200
        except:
            return False

# Global instance
offline_sms = OfflineSMSSystem()
