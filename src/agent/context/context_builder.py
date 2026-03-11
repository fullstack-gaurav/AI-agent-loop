from infrastructure.mongodb.client import MongoConnection
from infrastructure.database.client import fetch_conversation_by_sessionid
from typing import List
from common.logging import get_logger
from agent.utils.schemas import ContextRequest

"""
Building the context for a question by adding previous conversations (MongoDB)
"""

logger = get_logger(__name__)

class ConncectionError(Exception):
    pass


class ContextBuilder:

    def __init__(self):
        self.mongodb = MongoConnection()

    def build(self, request: ContextRequest):        
        previous_conversations = self._get_conversations(request)        
        return self._assemble(request.prompt, previous_conversations)

    def _get_conversations(self, request):
        ids = self._get_conversation_ids(request)
        logger.info(f"ids: {ids}")
                
        if ids:
            try:
                conversations = self.mongodb.fetch_conversation_by_sessionid(ids)
            except:
                raise ConncectionError("MongoDB connection failed")

            if conversations:
                conversations = [f"Timestamp: {row.get('created_at')}; prompt: {row.get('prompt')}; response: {row.get('response')} \n" for row in conversations]
                return conversations
        return list()

    def _get_conversation_ids(self, request: ContextRequest) -> list[str]:
        records = fetch_conversation_by_sessionid(request.user_id, request.session_id)
        logger.info(f"records: {records}")        

        ids: list[str] = []
        for record in records or []:
            conversation_id = record.get("conversation_id")
            if isinstance(conversation_id, str):
                ids.append(conversation_id)
        return ids

    def _assemble(self, prompt: str, 
                  history: List[str], 
                  ) -> str:
        context = []
        if history:
            context.append("Previous conversation:\n" + "\n".join(f"- {h}" for h in history))        
        context.append(f"Current request:\n{prompt}")
        return "\n\n".join(context)


# request = ContextRequest(user_id = 0 ,
#                          session_id = '3e32aed9-d5c5-4a55-b81',                         
#                          prompt = 'mmm'
#                          )

# context = ContextBuilder()
# print("================")
# print(context.build(request))