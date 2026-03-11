from datetime import datetime
from typing import List

import pytz
from config.config import MONGODB_URL
from pymongo import MongoClient
import logging

logger = logging.getLogger(__name__)

IST = pytz.timezone("Asia/Kolkata")

class EmptyData(Exception):
    pass

def _as_ist(value):
    if not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        value = pytz.UTC.localize(value)
    return value.astimezone(IST).isoformat()


class MongoConnection:
    def __init__(self):
        self.client = MongoClient(MONGODB_URL)
        self.db = self.client['ai_agent']
        self.collection = self.db['agent_conversation']

    def add_data(self, new_user: dict) -> None:
        document = {key: _as_ist(value) for key, value in new_user.items()}
        self.collection.insert_one(document) 

    def fetch_user_data(self):
        query = {"status": "active", "is_deleted": False, "role": "admin"}
        users = self.collection.find(query)
        
        for user in users[:10]:
            pass

    def fetch_user_by_id(self, target_user_id: int):
        user = self.collection.find_one({"user_id": target_user_id})    
        if user:            
            return user
        else:
            logger.info(f"No user found with user_id: {target_user_id}")
            return 

    def fetch_session_by_id(self, target_session_id: int):
        session = self.collection.find_one({"session_id": target_session_id})    
        if session:            
            return session
        else:
            logger.info(f"No session found with session_id: {target_session_id}")
            return 
        
    def fetch_conversation_by_sessionid(self, target_consersation_id: List[str]):
        cursor = self.collection.find({"conversation_id": {"$in": target_consersation_id}})
        if cursor:
            logger.info("consersation Found:", cursor)
            return list(cursor)
        else:
            logger.info(f"No consersation found with consersation_ids: {target_consersation_id}")
            return 

# conn = MongoConnection()
# print(conn.fetch_conversation_by_sessionid(['d0633a7c-68af-46ee-829']))


# add_user_data({"user_id":11111})
# fetch_user_data()
# fetch_user_by_id(101)
# fetch_session_by_id(1111)