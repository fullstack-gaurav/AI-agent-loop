from common.logging import setup_logging

setup_logging()

from fastapi import FastAPI
from apps.api.lifespan import lifespan
from fastapi.middleware.cors import CORSMiddleware
from apps.api.routers.auth import auth_router
from apps.api.routers.conversations import conversation_router

app = FastAPI(
    title="AI runtime service",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router) 
app.include_router(conversation_router)

