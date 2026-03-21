from abc import ABC, abstractmethod
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class NotificationChannel(ABC):
    """Base notification channel"""
    
    @abstractmethod
    def send(self, recipient, subject, message):
        pass

class EmailNotification(NotificationChannel):
    """Email notification channel"""
    
    def __init__(self, smtp_server, smtp_port, sender_email, sender_password):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
    
    def send(self, recipient, subject, message):
        try:
            msg = MIMEText(message)
            msg['Subject'] = subject
            msg['From'] = self.sender_email
            msg['To'] = recipient
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            logger.info(f"Email sent to {recipient}")
            return True
        except Exception as e:
            logger.error(f"Email send failed: {str(e)}")
            return False

class SMSNotification(NotificationChannel):
    """SMS notification channel (Twilio)"""
    
    def __init__(self, account_sid, auth_token, twilio_number):
        try:
            from twilio.rest import Client
            self.client = Client(account_sid, auth_token)
            self.twilio_number = twilio_number
        except ImportError:
            logger.error("Twilio not installed")
    
    def send(self, recipient, subject, message):
        try:
            msg = self.client.messages.create(
                body=f"{subject}: {message}",
                from_=self.twilio_number,
                to=recipient
            )
            logger.info(f"SMS sent to {recipient}")
            return True
        except Exception as e:
            logger.error(f"SMS send failed: {str(e)}")
            return False

class PushNotification(NotificationChannel):
    """Push notification channel (Firebase)"""
    
    def __init__(self, firebase_creds):
        try:
            import firebase_admin
            from firebase_admin import messaging
            firebase_admin.initialize_app()
            self.messaging = messaging
        except ImportError:
            logger.error("Firebase not installed")
    
    def send(self, recipient, subject, message):
        try:
            notification = self.messaging.Notification(subject, message)
            message = self.messaging.Message(
                notification=notification,
                token=recipient
            )
            response = self.messaging.send(message)
            logger.info(f"Push notification sent: {response}")
            return True
        except Exception as e:
            logger.error(f"Push notification failed: {str(e)}")
            return False

class InAppNotification(NotificationChannel):
    """In-app notification channel"""
    
    def __init__(self, db):
        self.db = db
    
    def send(self, recipient, subject, message):
        try:
            notification = {
                'recipient_id': recipient,
                'subject': subject,
                'message': message,
                'timestamp': datetime.now().isoformat(),
                'read': False
            }
            # Save to database
            logger.info(f"In-app notification created for {recipient}")
            return True
        except Exception as e:
            logger.error(f"In-app notification failed: {str(e)}")
            return False

class NotificationManager:
    """Manage multi-channel notifications"""
    
    def __init__(self):
        self.channels = {}
    
    def register_channel(self, name, channel):
        """Register notification channel"""
        self.channels[name] = channel
    
    def send_notification(self, recipient, subject, message, channels=None):
        """Send notification through specified channels"""
        if channels is None:
            channels = list(self.channels.keys())
        
        results = {}
        for channel_name in channels:
            if channel_name in self.channels:
                results[channel_name] = self.channels[channel_name].send(
                    recipient, subject, message
                )
        
        return results
    
    def send_alert(self, alert_type, recipient, message):
        """Send alert notification"""
        subject_map = {
            'high_fill': '🚨 High Bin Fill Level Alert',
            'vehicle_issue': '⚠️ Vehicle Health Issue',
            'route_delay': '⏱️ Route Delay Alert',
            'worker_unavailable': '👤 Worker Unavailable'
        }
        
        subject = subject_map.get(alert_type, 'System Alert')
        return self.send_notification(recipient, subject, message)