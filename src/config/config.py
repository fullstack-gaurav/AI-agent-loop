import os

# Database
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://ds:ds@localhost:5432/ds")
MONGODB_URL = os.environ.get("MONGODB_URL","mongodb://ds:ds@localhost:27017/?authSource=admin")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
REDIS_STREAM = os.environ.get("REDIS_STREAM", "conversation_events")
REDIS_GROUP = os.environ.get("REDIS_GROUP", "conversation_workers")
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "")
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "")

# Auth
ISSUER = os.environ.get("PLATFORM_JWT_ISSUER", "platform-service")
AUDIENCE = os.environ.get("PLATFORM_JWT_AUDIENCE", "agent-runtime")
PLATFORM_JWT_SECRET = os.environ.get("PLATFORM_JWT_SECRET", None)
PLATFORM_JWT_TTL_SECONDS = int(os.environ.get("PLATFORM_JWT_TTL_SECONDS", "9000"))
ADMIN_KEY = os.environ.get("PLATFORM_TOKEN_ISSUER_ADMIN_KEY",None)


# Models
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
MODEL_TYPE_MAPPER = {"GPT": OPENAI_API_KEY}



# MCP
MCP_GATEWAY_URL = os.environ.get("MCP_GATEWAY_URL", "http://host.docker.internal:8081/mcp")