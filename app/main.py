from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.config import get_settings
from app.routes import brain, knowledge_ui, sales

VERSION = brain.VERSION


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Barter Broker Brain",
        description="Master barter broker + salesperson layer for Barter of America.",
        version=VERSION,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, max_age=86400 * 14)
    app.include_router(brain.router, prefix="/v1")
    app.include_router(sales.router, prefix="/v1")
    app.include_router(knowledge_ui.router)

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(url="/knowledge/login", status_code=302)

    return app


app = create_app()
