from contextlib import asynccontextmanager

from fastapi import FastAPI
from apps.api.dependencies import create_application_dependencies
from common.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = setup_logging()
    import events  # registers event handlers on the shared bus
    logger.info("application starting")
    app.state.dependencies = create_application_dependencies()
    yield
    logger.info("application stopping")
