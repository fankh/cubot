"""
Database Handler with SQLAlchemy
Manages conversation history and statistics
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class Conversation(Base):
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(255), nullable=False)
    user_message = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)
    input_tokens = Column(Integer, nullable=False)
    output_tokens = Column(Integer, nullable=False)
    total_tokens = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Database:
    def __init__(self):
        """Initialize database connection"""
        database_url = os.getenv('DATABASE_URL', 'sqlite:///kakaobot.db')
        
        # Handle PostgreSQL URL from environment
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)
        
        self.engine = create_engine(database_url)
        Base.metadata.create_all(self.engine)
        
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
        
        logger.info(f"Database initialized: {database_url}")
    
    def store_conversation(self, user_id: str, user_message: str, 
                          bot_response: str, input_tokens: int, 
                          output_tokens: int) -> None:
        """Store conversation in database"""
        try:
            conversation = Conversation(
                user_id=user_id,
                user_message=user_message,
                bot_response=bot_response,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens
            )
            
            self.session.add(conversation)
            self.session.commit()
            
            logger.info(f"Conversation stored for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error storing conversation: {str(e)}")
            self.session.rollback()
    
    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get usage statistics for a user"""
        try:
            conversations = self.session.query(Conversation).filter_by(
                user_id=user_id
            ).all()
            
            if not conversations:
                return {
                    'user_id': user_id,
                    'total_conversations': 0,
                    'total_tokens_used': 0,
                    'average_tokens_per_conversation': 0,
                    'first_conversation': None,
                    'last_conversation': None
                }
            
            total_tokens = sum(c.total_tokens for c in conversations)
            avg_tokens = total_tokens / len(conversations)
            
            return {
                'user_id': user_id,
                'total_conversations': len(conversations),
                'total_tokens_used': total_tokens,
                'total_input_tokens': sum(c.input_tokens for c in conversations),
                'total_output_tokens': sum(c.output_tokens for c in conversations),
                'average_tokens_per_conversation': round(avg_tokens, 2),
                'first_conversation': conversations[0].created_at.isoformat(),
                'last_conversation': conversations[-1].created_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting user stats: {str(e)}")
            return {'error': str(e)}
