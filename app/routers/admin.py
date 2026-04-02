"""
Admin endpoints for system management
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
from app.services.llm_provider import LLMProvider

router = APIRouter()


class ProviderSwitch(BaseModel):
    provider: str  # "gemini", "openai", or "claude"


@router.get("/llm/providers")
def get_llm_providers() -> Dict[str, Any]:
    """
    Get available LLM providers and current provider

    Returns:
        {
            "available_providers": {"gemini": true, "openai": false, "claude": true},
            "current_provider": "gemini"
        }
    """
    available = LLMProvider.get_available_providers()
    current = LLMProvider.get_current_provider()

    return {
        "available_providers": available,
        "current_provider": current
    }


@router.post("/llm/switch")
def switch_llm_provider(switch: ProviderSwitch) -> Dict[str, str]:
    """
    Switch LLM provider at runtime

    Args:
        switch: ProviderSwitch model with provider name

    Returns:
        Success message with new provider

    Raises:
        HTTPException 400: If provider is invalid or not configured
    """
    try:
        success = LLMProvider.set_provider(switch.provider)

        if success:
            return {
                "status": "success",
                "message": f"Successfully switched to {switch.provider}",
                "current_provider": switch.provider
            }
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to switch to {switch.provider}"
            )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal error: {str(e)}"
        )


@router.get("/llm/status")
def get_llm_status() -> Dict[str, Any]:
    """
    Get detailed LLM provider status

    Returns:
        {
            "current_provider": "gemini",
            "available_providers": {...},
            "provider_details": {
                "gemini": {"configured": true, "model": "gemini-2.5-flash"},
                "openai": {"configured": false, "model": "gpt-4o-mini"},
                "claude": {"configured": true, "model": "claude-3-5-haiku-20241022"}
            }
        }
    """
    from app.core.config import settings

    available = LLMProvider.get_available_providers()
    current = LLMProvider.get_current_provider()

    provider_details = {
        "gemini": {
            "configured": available.get("gemini", False),
            "model": settings.GEMINI_MODEL,
            "api_key_set": bool(settings.GEMINI_API_KEY)
        },
        "openai": {
            "configured": available.get("openai", False),
            "model": settings.OPENAI_MODEL,
            "api_key_set": bool(settings.OPENAI_API_KEY)
        },
        "claude": {
            "configured": available.get("claude", False),
            "model": settings.CLAUDE_MODEL,
            "api_key_set": bool(settings.ANTHROPIC_API_KEY)
        }
    }

    return {
        "current_provider": current,
        "available_providers": available,
        "provider_details": provider_details
    }
