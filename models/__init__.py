"""
Database models for job database project.
Note: Using SQLite3 directly, these are helper classes for reference.
"""
from enum import Enum


class ApplicationStatus(Enum):
    """Application status enumeration."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    OFFER_RECEIVED = "offer_received"
    OFFER_ACCEPTED = "offer_accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


__all__ = ['ApplicationStatus']
