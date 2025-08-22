"""AI service for email parsing and data extraction using transformers."""

import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from decimal import Decimal

import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    AutoModelForTokenClassification,
    pipeline,
)
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from app.config import settings
from app.models import ApplicationStatus, EmailType


class AIService:
    """Service for AI-powered email processing and data extraction."""
    
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.models_loaded = False
        
        # Model instances (loaded lazily)
        self.classification_model = None
        self.ner_model = None
        self.embedding_model = None
        self.sentiment_analyzer = None
        
    def _load_models(self):
        """Load AI models lazily."""
        if self.models_loaded:
            return
        
        try:
            # Load classification model for email type detection
            self.classification_model = pipeline(
                "text-classification",
                model="microsoft/DialoGPT-medium",
                device=0 if self.device == "cuda" else -1
            )
            
            # Load NER model for entity extraction
            self.ner_model = pipeline(
                "ner",
                model="dbmdz/bert-large-cased-finetuned-conll03-english",
                aggregation_strategy="simple",
                device=0 if self.device == "cuda" else -1
            )
            
            # Load embedding model for similarity
            self.embedding_model = SentenceTransformer(
                "all-MiniLM-L6-v2",
                device=self.device
            )
            
            # Load sentiment analyzer
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                device=0 if self.device == "cuda" else -1
            )
            
            self.models_loaded = True
            print("AI models loaded successfully")
            
        except Exception as e:
            print(f"Error loading AI models: {e}")
            # Fallback to basic processing without AI models
            self.models_loaded = False
    
    async def extract_application_data(
        self, 
        email_subject: str, 
        email_body: str, 
        sender: str
    ) -> Tuple[Dict[str, Any], float]:
        """Extract job application data from email content."""
        try:
            self._load_models()
            
            # Combine text for processing
            full_text = f"{email_subject}\n\n{email_body}"
            
            # Extract basic information
            extracted_data = {}
            confidence_scores = []
            
            # Extract company name
            company_name, company_conf = self._extract_company_name(sender, full_text)
            if company_name:
                extracted_data['company_name'] = company_name
                confidence_scores.append(company_conf)
            
            # Extract job title
            job_title, title_conf = self._extract_job_title(full_text)
            if job_title:
                extracted_data['job_title'] = job_title
                confidence_scores.append(title_conf)
            
            # Extract application status
            status, status_conf = self._extract_application_status(full_text)
            if status:
                extracted_data['status'] = status
                confidence_scores.append(status_conf)
            
            # Extract dates
            dates = self._extract_dates(full_text)
            if dates:
                extracted_data['dates'] = dates
                confidence_scores.append(0.8)  # High confidence for date extraction
            
            # Extract location
            location, loc_conf = self._extract_location(full_text)
            if location:
                extracted_data['location'] = location
                confidence_scores.append(loc_conf)
            
            # Extract contact information
            contacts = self._extract_contacts(full_text, sender)
            if contacts:
                extracted_data['contacts'] = contacts
                confidence_scores.append(0.7)
            
            # Extract URLs (job description links)
            urls = self._extract_urls(full_text)
            if urls:
                extracted_data['urls'] = urls
                confidence_scores.append(0.9)
            
            # Extract salary information
            salary = self._extract_salary(full_text)
            if salary:
                extracted_data['salary'] = salary
                confidence_scores.append(0.6)
            
            # Calculate overall confidence
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            
            return extracted_data, float(overall_confidence)
            
        except Exception as e:
            print(f"Error in AI extraction: {e}")
            # Fallback to rule-based extraction
            return self._fallback_extraction(email_subject, email_body, sender)
    
    def _extract_company_name(self, sender: str, text: str) -> Tuple[Optional[str], float]:
        """Extract company name from sender and text."""
        try:
            # Try to extract from sender email domain
            email_match = re.search(r'@([^>\s]+)', sender)
            if email_match:
                domain = email_match.group(1).lower()
                
                # Skip common email providers
                common_providers = {
                    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
                    'aol.com', 'icloud.com', 'mail.com', 'protonmail.com'
                }
                
                if domain not in common_providers:
                    company = domain.split('.')[0]
                    company_name = company.replace('-', ' ').title()
                    return company_name, 0.8
            
            # Use NER to find organizations in text
            if self.ner_model:
                entities = self.ner_model(text[:1000])  # Limit text length
                for entity in entities:
                    if entity['entity_group'] == 'ORG' and entity['score'] > 0.8:
                        return entity['word'], entity['score']
            
            # Fallback: look for common company patterns
            company_patterns = [
                r'([A-Z][a-zA-Z\s&]+(?:Inc|LLC|Corp|Company|Ltd)\.?)',
                r'(?:at|with|from)\s+([A-Z][a-zA-Z\s&]+)(?:\s|,|\.)',
            ]
            
            for pattern in company_patterns:
                matches = re.findall(pattern, text)
                if matches:
                    return matches[0].strip(), 0.6
            
            return None, 0.0
            
        except Exception as e:
            print(f"Error extracting company name: {e}")
            return None, 0.0
    
    def _extract_job_title(self, text: str) -> Tuple[Optional[str], float]:
        """Extract job title from text."""
        try:
            # Common job title patterns
            title_patterns = [
                r'(?:position|role|job)\s+(?:of|as|for)\s+([^,\n\.]+)',
                r'([A-Z][a-zA-Z\s]+(?:Engineer|Developer|Manager|Analyst|Specialist|Coordinator|Assistant|Director|Lead))',
                r'(?:applying for|application for)\s+([^,\n\.]+)',
                r'(?:the|a)\s+([A-Z][a-zA-Z\s]+(?:position|role))',
            ]
            
            for pattern in title_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    title = matches[0].strip()
                    # Clean up the title
                    title = re.sub(r'\s+', ' ', title)
                    if len(title) > 3 and len(title) < 100:
                        return title, 0.7
            
            return None, 0.0
            
        except Exception as e:
            print(f"Error extracting job title: {e}")
            return None, 0.0
    
    def _extract_application_status(self, text: str) -> Tuple[Optional[str], float]:
        """Extract application status from text."""
        try:
            text_lower = text.lower()
            
            # Status patterns with keywords
            status_patterns = {
                ApplicationStatus.APPLIED: [
                    'application received', 'thank you for applying', 
                    'application submitted', 'we have received'
                ],
                ApplicationStatus.UNDER_REVIEW: [
                    'under review', 'reviewing your application',
                    'being reviewed', 'review process'
                ],
                ApplicationStatus.INTERVIEW_SCHEDULED: [
                    'interview', 'schedule', 'phone screen',
                    'video call', 'meeting', 'would you be available'
                ],
                ApplicationStatus.OFFER_EXTENDED: [
                    'offer', 'congratulations', 'pleased to offer',
                    'extend an offer', 'job offer'
                ],
                ApplicationStatus.REJECTED: [
                    'regret to inform', 'unfortunately', 'not moving forward',
                    'decided not to proceed', 'position has been filled'
                ]
            }
            
            for status, keywords in status_patterns.items():
                for keyword in keywords:
                    if keyword in text_lower:
                        return status.value, 0.8
            
            return None, 0.0
            
        except Exception as e:
            print(f"Error extracting status: {e}")
            return None, 0.0
    
    def _extract_dates(self, text: str) -> List[Dict[str, Any]]:
        """Extract dates from text."""
        try:
            dates = []
            
            # Date patterns
            date_patterns = [
                r'(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
                r'(\w+\s+\d{1,2},?\s+\d{4})',
                r'(\d{1,2}\s+\w+\s+\d{4})',
            ]
            
            for pattern in date_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    try:
                        # Try to parse the date
                        from dateutil.parser import parse
                        parsed_date = parse(match)
                        
                        # Determine date type based on context
                        date_type = "general"
                        context = text[max(0, text.find(match) - 50):text.find(match) + 50]
                        
                        if any(word in context.lower() for word in ['interview', 'meeting', 'call']):
                            date_type = "interview"
                        elif any(word in context.lower() for word in ['deadline', 'due', 'by']):
                            date_type = "deadline"
                        elif any(word in context.lower() for word in ['start', 'begin']):
                            date_type = "start_date"
                        
                        dates.append({
                            "type": date_type,
                            "date": parsed_date.date().isoformat(),
                            "original_text": match
                        })
                        
                    except:
                        continue
            
            return dates
            
        except Exception as e:
            print(f"Error extracting dates: {e}")
            return []
    
    def _extract_location(self, text: str) -> Tuple[Optional[Dict], float]:
        """Extract location information from text."""
        try:
            # Location patterns
            location_patterns = [
                r'(?:in|at|located in)\s+([A-Z][a-zA-Z\s]+,\s*[A-Z]{2})',
                r'([A-Z][a-zA-Z\s]+,\s*[A-Z]{2}\s*\d{5})',
                r'(?:remote|work from home|wfh)',
            ]
            
            for pattern in location_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    location_str = matches[0]
                    
                    if 'remote' in location_str.lower():
                        return {
                            "city": None,
                            "state": None,
                            "country": "US",
                            "remote": True
                        }, 0.9
                    
                    # Parse city, state
                    parts = location_str.split(',')
                    if len(parts) >= 2:
                        city = parts[0].strip()
                        state = parts[1].strip()[:2]  # Take first 2 chars for state code
                        
                        return {
                            "city": city,
                            "state": state,
                            "country": "US",
                            "remote": False
                        }, 0.7
            
            return None, 0.0
            
        except Exception as e:
            print(f"Error extracting location: {e}")
            return None, 0.0
    
    def _extract_contacts(self, text: str, sender: str) -> List[Dict[str, Any]]:
        """Extract contact information from text."""
        try:
            contacts = []
            
            # Extract sender info
            sender_name = re.search(r'([^<]+)<', sender)
            sender_email = re.search(r'<([^>]+)>', sender)
            
            if sender_name or sender_email:
                contact = {
                    "name": sender_name.group(1).strip() if sender_name else None,
                    "email": sender_email.group(1) if sender_email else sender,
                    "role": "recruiter"  # Default assumption
                }
                contacts.append(contact)
            
            # Extract additional contacts from text
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, text)
            
            for email in emails:
                if email not in [c["email"] for c in contacts]:
                    contacts.append({
                        "name": None,
                        "email": email,
                        "role": "contact"
                    })
            
            return contacts
            
        except Exception as e:
            print(f"Error extracting contacts: {e}")
            return []
    
    def _extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text."""
        try:
            url_pattern = r'https?://[^\s<>"\']+[^\s<>"\',.]'
            urls = re.findall(url_pattern, text)
            
            # Filter for job-related URLs
            job_urls = []
            for url in urls:
                if any(keyword in url.lower() for keyword in [
                    'job', 'career', 'position', 'apply', 'linkedin', 'indeed', 
                    'glassdoor', 'workday', 'greenhouse', 'lever'
                ]):
                    job_urls.append(url)
            
            return job_urls
            
        except Exception as e:
            print(f"Error extracting URLs: {e}")
            return []
    
    def _extract_salary(self, text: str) -> Optional[str]:
        """Extract salary information from text."""
        try:
            # Salary patterns
            salary_patterns = [
                r'\$\d{2,3}[,\d]*(?:\s*-\s*\$\d{2,3}[,\d]*)?(?:\s*(?:per|/)\s*(?:year|annum|hour))?',
                r'\d{2,3}[,\d]*k?(?:\s*-\s*\d{2,3}[,\d]*k?)?\s*(?:per|/)\s*(?:year|annum)',
                r'salary.*?\$\d{2,3}[,\d]*',
            ]
            
            for pattern in salary_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    return matches[0]
            
            return None
            
        except Exception as e:
            print(f"Error extracting salary: {e}")
            return None
    
    def _fallback_extraction(
        self, 
        subject: str, 
        body: str, 
        sender: str
    ) -> Tuple[Dict[str, Any], float]:
        """Fallback extraction without AI models."""
        extracted_data = {}
        
        # Basic company extraction from sender
        email_match = re.search(r'@([^>\s]+)', sender)
        if email_match:
            domain = email_match.group(1).lower()
            if domain not in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
                company = domain.split('.')[0].replace('-', ' ').title()
                extracted_data['company_name'] = company
        
        # Basic status extraction
        text_lower = f"{subject} {body}".lower()
        if any(word in text_lower for word in ['application received', 'thank you for applying']):
            extracted_data['status'] = ApplicationStatus.APPLIED.value
        elif any(word in text_lower for word in ['interview', 'schedule']):
            extracted_data['status'] = ApplicationStatus.INTERVIEW_SCHEDULED.value
        elif any(word in text_lower for word in ['regret', 'unfortunately', 'not moving forward']):
            extracted_data['status'] = ApplicationStatus.REJECTED.value
        
        return extracted_data, 0.5  # Lower confidence for fallback
    
    async def classify_email_type(self, subject: str, body: str, sender: str) -> Tuple[EmailType, float]:
        """Classify email type using AI."""
        try:
            self._load_models()
            
            text = f"{subject}\n{body}"
            
            # Use rule-based classification first (more reliable)
            from app.config import EMAIL_CLASSIFICATION_KEYWORDS
            
            text_lower = text.lower()
            for email_type, keywords in EMAIL_CLASSIFICATION_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in text_lower:
                        return getattr(EmailType, email_type.upper()), 0.8
            
            # If no clear match, use AI classification
            if self.classification_model:
                result = self.classification_model(text[:512])  # Limit text length
                # This is a placeholder - you'd need a custom model trained on email types
                # For now, return UNKNOWN with low confidence
                return EmailType.UNKNOWN, 0.3
            
            return EmailType.UNKNOWN, 0.0
            
        except Exception as e:
            print(f"Error in email classification: {e}")
            return EmailType.UNKNOWN, 0.0
    
    def calculate_email_similarity(self, email1: str, email2: str) -> float:
        """Calculate similarity between two emails."""
        try:
            if not self.embedding_model:
                self._load_models()
            
            if not self.embedding_model:
                # Fallback to simple text similarity
                from difflib import SequenceMatcher
                return SequenceMatcher(None, email1, email2).ratio()
            
            # Generate embeddings
            embeddings = self.embedding_model.encode([email1, email2])
            
            # Calculate cosine similarity
            similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            return float(similarity)
            
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return 0.0


# Global AI service instance
ai_service = AIService()



