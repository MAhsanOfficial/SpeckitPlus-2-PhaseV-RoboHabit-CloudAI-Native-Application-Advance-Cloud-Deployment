"""
Audit Log Service
Phase V Cloud-Native Todo Chatbot

This service provides immutable audit logging for all task operations.
It consumes events from Kafka and stores audit records in PostgreSQL
with support for querying and compliance reporting.
"""

__version__ = "1.0.0"
__author__ = "Cloud-Native Team"
