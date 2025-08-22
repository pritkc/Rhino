"""Email service for Gmail API integration and email processing."""

import base64
import email
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2.credentials import Credentials
from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.auth import auth_service
from app.config import EMAIL_CLASSIFICATION_KEYWORDS, settings
from app.models import Email, EmailType, User


class EmailService:
    """Service for fetching and processing emails from Gmail."""
    
    def __init__(self):
        self.gmail_service = None
    
    def _get_gmail_service(self, access_token: str):
        """Get authenticated Gmail service."""
        credentials = Credentials(token=access_token)
        return build('gmail', 'v1', credentials=credentials)
    
    async def fetch_emails(
        self, 
        user: User, 
        access_token: str, 
        db: AsyncSession,
        max_results: int = 100
    ) -> List[Email]:
        """Fetch emails from Gmail and store in database."""
        try:
            service = self._get_gmail_service(access_token)
            
            # Get the last sync time or default to 30 days ago
            if user.last_email_sync:
                query = f"after:{user.last_email_sync.strftime('%Y/%m/%d')}"
            else:
                query = "newer_than:30d"
            
            # Search for emails
            results = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            processed_emails = []
            
            for message in messages:
                try:
                    # Check if email already exists
                    existing = await db.execute(
                        select(Email).where(
                            and_(
                                Email.user_id == user.user_id,
                                Email.gmail_message_id == message['id']
                            )
                        )
                    )
                    
                    if existing.scalar_one_or_none():
                        continue  # Skip if already processed
                    
                    # Get full message
                    msg = service.users().messages().get(
                        userId='me',
                        id=message['id'],
                        format='full'
                    ).execute()
                    
                    # Parse email
                    email_data = self._parse_email(msg)
                    
                    # Create email record
                    email_record = Email(
                        user_id=user.user_id,
                        gmail_message_id=message['id'],
                        gmail_thread_id=msg.get('threadId'),
                        subject=email_data['subject'],
                        body=email_data['body'],
                        sender=email_data['sender'],
                        recipient=email_data['recipient'],
                        received_at=email_data['received_at'],
                        email_type=self._classify_email(email_data),
                        raw_headers=email_data['headers'],
                    )
                    
                    db.add(email_record)
                    processed_emails.append(email_record)
                    
                except Exception as e:
                    print(f"Error processing email {message['id']}: {e}")
                    continue
            
            # Update last sync time
            user.last_email_sync = datetime.utcnow()
            
            await db.commit()
            return processed_emails
            
        except HttpError as e:
            if e.resp.status == 401:
                # Token expired, try to refresh
                new_token = await auth_service.refresh_access_token(user)
                if new_token:
                    await db.commit()
                    return await self.fetch_emails(user, new_token, db, max_results)
                else:
                    raise Exception("Gmail access token expired and could not be refreshed")
            else:
                raise Exception(f"Gmail API error: {e}")
        
        except Exception as e:
            await db.rollback()
            raise Exception(f"Failed to fetch emails: {e}")
    
    def _parse_email(self, message: Dict) -> Dict:
        """Parse Gmail message into structured data."""
        headers = {}
        for header in message['payload'].get('headers', []):
            headers[header['name'].lower()] = header['value']
        
        # Extract basic info
        subject = headers.get('subject', '')
        sender = headers.get('from', '')
        recipient = headers.get('to', '')
        date_str = headers.get('date', '')
        
        # Parse date
        received_at = None
        if date_str:
            try:
                # Parse RFC 2822 date format
                import email.utils
                parsed_date = email.utils.parsedate_tz(date_str)
                if parsed_date:
                    timestamp = email.utils.mktime_tz(parsed_date)
                    received_at = datetime.fromtimestamp(timestamp)
            except:
                pass
        
        # Extract body
        body = self._extract_body(message['payload'])
        
        return {
            'subject': subject,
            'sender': sender,
            'recipient': recipient,
            'received_at': received_at,
            'body': body,
            'headers': headers,
        }
    
    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from payload."""
        body = ""
        
        if 'parts' in payload:
            # Multipart message
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body_data = part['body']['data']
                        body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
                        break
                elif part['mimeType'] == 'text/html':
                    if 'data' in part['body']:
                        body_data = part['body']['data']
                        html_body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
                        body = self._html_to_text(html_body)
        else:
            # Single part message
            if payload['mimeType'] == 'text/plain':
                if 'data' in payload['body']:
                    body_data = payload['body']['data']
                    body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            elif payload['mimeType'] == 'text/html':
                if 'data' in payload['body']:
                    body_data = payload['body']['data']
                    html_body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
                    body = self._html_to_text(html_body)
        
        return body.strip()
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text(separator='\n', strip=True)
        except:
            return html
    
    def _classify_email(self, email_data: Dict) -> EmailType:
        """Classify email based on content."""
        subject = email_data['subject'].lower()
        body = email_data['body'].lower()
        sender = email_data['sender'].lower()
        
        # Combine text for analysis
        text = f"{subject} {body}"
        
        # Check for automated emails (no-reply addresses)
        if any(pattern in sender for pattern in ['no-reply', 'noreply', 'donotreply', 'automated']):
            # Check specific patterns for automated emails
            for email_type, keywords in EMAIL_CLASSIFICATION_KEYWORDS.items():
                if any(keyword in text for keyword in keywords):
                    return getattr(EmailType, email_type.upper())
        
        # Check for general patterns
        for email_type, keywords in EMAIL_CLASSIFICATION_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                return getattr(EmailType, email_type.upper())
        
        return EmailType.UNKNOWN
    
    def extract_company_from_sender(self, sender: str) -> Optional[str]:
        """Extract company name from sender email."""
        if not sender:
            return None
        
        # Extract domain from email
        email_match = re.search(r'@([^>\s]+)', sender)
        if not email_match:
            return None
        
        domain = email_match.group(1).lower()
        
        # Remove common email providers
        common_providers = {
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
            'aol.com', 'icloud.com', 'mail.com', 'protonmail.com'
        }
        
        if domain in common_providers:
            return None
        
        # Clean up domain to company name
        company = domain.split('.')[0]
        return company.replace('-', ' ').title()
    
    def extract_urls_from_body(self, body: str) -> List[str]:
        """Extract URLs from email body."""
        url_pattern = r'https?://[^\s<>"\']+[^\s<>"\',.]'
        urls = re.findall(url_pattern, body)
        return urls
    
    def is_job_related_email(self, email_data: Dict) -> Tuple[bool, float]:
        """Determine if email is job-related and confidence score."""
        subject = email_data['subject'].lower()
        body = email_data['body'].lower()
        sender = email_data['sender'].lower()
        
        text = f"{subject} {body}"
        
        # Job-related keywords with weights
        job_keywords = {
            'application': 3,
            'interview': 3,
            'position': 2,
            'job': 2,
            'career': 2,
            'hiring': 3,
            'recruiter': 3,
            'hr': 2,
            'human resources': 2,
            'opportunity': 2,
            'role': 2,
            'employment': 2,
            'candidate': 2,
            'resume': 2,
            'cv': 2,
        }
        
        score = 0
        total_possible = len(job_keywords) * 3  # Max possible score
        
        for keyword, weight in job_keywords.items():
            if keyword in text:
                score += weight
        
        # Additional scoring for sender patterns
        if any(pattern in sender for pattern in ['hr', 'recruiting', 'talent', 'careers']):
            score += 5
        
        # Normalize score to 0-1 range
        confidence = min(score / total_possible, 1.0)
        
        # Consider it job-related if confidence > 0.3
        is_job_related = confidence > 0.3
        
        return is_job_related, confidence


# Global email service instance
email_service = EmailService()



