from starlette.types import ASGIApp, Receive, Scope, Send

from app.domain.repositories.session import session_context_manager


class SessionManagementMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        db_session_factory = scope["app"].state.db_session_factory
        with session_context_manager(db_session_factory):
            scope["state"]["db_session_factory"] = db_session_factory
            await self.app(scope, receive, send)
