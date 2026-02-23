"""Langfuse observability integration."""

from langfuse.callback import CallbackHandler

from agent.config import settings
from agent.logging_config import get_logger

logger = get_logger(__name__)


def get_langfuse_handler(
    session_id: str | None = None,
    user_id: str | None = None,
) -> CallbackHandler | None:
    """Create a Langfuse callback handler for tracing.

    Returns None if Langfuse is disabled or misconfigured.
    """
    if not settings.langfuse_enabled:
        return None

    try:
        handler = CallbackHandler(
            host=settings.langfuse_host,
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            session_id=session_id,
            user_id=user_id,
        )
        return handler
    except Exception as e:
        logger.warning("langfuse_init_failed", error=str(e))
        return None
