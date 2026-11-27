import os
import logging
from typing import Optional, Dict, Any, List
from app.config import settings

logger = logging.getLogger(__name__)

supabase_client = None

try:
    if settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY):
        from supabase import create_client, Client
        key_to_use = settings.SUPABASE_SERVICE_ROLE_KEY if settings.SUPABASE_SERVICE_ROLE_KEY else settings.SUPABASE_KEY
        supabase_client: Optional[Client] = create_client(settings.SUPABASE_URL, key_to_use)
        logger.info("Successfully connected to Supabase client.")
    else:
        logger.warning("Supabase credentials not fully set. System running in hybrid/local-resilient mode.")
except Exception as e:
    logger.error(f"Error initializing Supabase client: {str(e)}")
    supabase_client = None


def get_db():
    """
    Returns the active Supabase client or None if offline/unconfigured.
    """
    return supabase_client


def is_supabase_connected() -> bool:
    """
    Check whether Supabase connection is established.
    """
    return supabase_client is not None
