"""
LLM Provider Abstraction Layer
Supports: Gemini, OpenAI, Claude (Anthropic)
"""
from typing import List, Dict, Optional, Any
from app.core.config import settings
import base64

# Import all LLM SDKs
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = bool(settings.GEMINI_API_KEY)
    if GEMINI_AVAILABLE:
        genai.configure(api_key=settings.GEMINI_API_KEY)
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = bool(settings.OPENAI_API_KEY)
    if OPENAI_AVAILABLE:
        openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    else:
        openai_client = None
except ImportError:
    OPENAI_AVAILABLE = False
    openai_client = None

try:
    from anthropic import Anthropic
    CLAUDE_AVAILABLE = bool(settings.ANTHROPIC_API_KEY)
    if CLAUDE_AVAILABLE:
        try:
            claude_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        except TypeError as e:
            # Handle httpx version compatibility issue
            print(f"⚠️  Claude client initialization failed: {e}")
            print("⚠️  This may be due to httpx version compatibility. Claude provider disabled.")
            CLAUDE_AVAILABLE = False
            claude_client = None
    else:
        claude_client = None
except ImportError:
    CLAUDE_AVAILABLE = False
    claude_client = None


class LLMProvider:
    """
    Unified interface for multiple LLM providers
    """

    def __init__(self, provider: str = None):
        """
        Initialize LLM provider

        Args:
            provider: "gemini", "openai", or "claude" (defaults to settings.LLM_PROVIDER)
        """
        self.provider = provider or settings.LLM_PROVIDER
        self._validate_provider()

    def _validate_provider(self):
        """Validate that the selected provider is available"""
        if self.provider == "gemini" and not GEMINI_AVAILABLE:
            raise ValueError("Gemini provider selected but GEMINI_API_KEY not configured")
        elif self.provider == "openai" and not OPENAI_AVAILABLE:
            raise ValueError("OpenAI provider selected but OPENAI_API_KEY not configured")
        elif self.provider == "claude" and not CLAUDE_AVAILABLE:
            raise ValueError("Claude provider selected but ANTHROPIC_API_KEY not configured")

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        Send chat messages to LLM

        Args:
            messages: List of message dicts with 'role' and 'content'
                     [{"role": "user", "content": "Hello"}]
            **kwargs: Additional provider-specific parameters

        Returns:
            str: LLM response text
        """
        if self.provider == "gemini":
            return self._chat_gemini(messages, **kwargs)
        elif self.provider == "openai":
            return self._chat_openai(messages, **kwargs)
        elif self.provider == "claude":
            return self._chat_claude(messages, **kwargs)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def chat_with_context(self, prompt: str, **kwargs) -> str:
        """
        Simplified chat with a single prompt

        Args:
            prompt: Complete prompt text
            **kwargs: Additional provider-specific parameters

        Returns:
            str: LLM response text
        """
        messages = [{"role": "user", "content": prompt}]
        return self.chat(messages, **kwargs)

    def _chat_gemini(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat with Gemini"""
        model = genai.GenerativeModel(settings.GEMINI_MODEL)

        # Convert messages to Gemini format (simple prompt for now)
        prompt = "\n\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])

        response = model.generate_content(prompt)
        return response.text

    def _chat_openai(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat with OpenAI"""
        # OpenAI uses messages format directly
        response = openai_client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            **kwargs
        )
        return response.choices[0].message.content

    def _chat_claude(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat with Claude (Anthropic)"""
        # Claude separates system messages from user/assistant messages
        system_messages = [msg["content"] for msg in messages if msg["role"] == "system"]
        conversation_messages = [msg for msg in messages if msg["role"] != "system"]

        system_prompt = "\n\n".join(system_messages) if system_messages else None

        response = claude_client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=kwargs.get("max_tokens", 4096),
            system=system_prompt,
            messages=conversation_messages
        )
        return response.content[0].text

    def analyze_image(self, image_paths: List[str], prompt: str, **kwargs) -> str:
        """
        Analyze images with vision capabilities

        Args:
            image_paths: List of local file paths to images
            prompt: Analysis prompt
            **kwargs: Additional parameters

        Returns:
            str: Analysis result
        """
        if self.provider == "gemini":
            return self._analyze_image_gemini(image_paths, prompt, **kwargs)
        elif self.provider == "openai":
            return self._analyze_image_openai(image_paths, prompt, **kwargs)
        elif self.provider == "claude":
            return self._analyze_image_claude(image_paths, prompt, **kwargs)
        else:
            raise ValueError(f"Provider {self.provider} doesn't support vision")

    def _analyze_image_gemini(self, image_paths: List[str], prompt: str, **kwargs) -> str:
        """Analyze images with Gemini Vision"""
        model = genai.GenerativeModel(settings.GEMINI_MODEL)

        # Upload files to Gemini
        uploaded_files = []
        for path in image_paths:
            import mimetypes
            mime_type, _ = mimetypes.guess_type(path)
            uploaded_file = genai.upload_file(path, mime_type=mime_type)
            uploaded_files.append(uploaded_file)

        # Generate content with images
        response = model.generate_content([prompt] + uploaded_files)
        return response.text

    def _analyze_image_openai(self, image_paths: List[str], prompt: str, **kwargs) -> str:
        """Analyze images with OpenAI Vision (GPT-4V)"""
        # Read and encode images
        image_contents = []
        for path in image_paths:
            with open(path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
                image_contents.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{image_data}"
                    }
                })

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt}
                ] + image_contents
            }
        ]

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Vision-capable model
            messages=messages,
            max_tokens=kwargs.get("max_tokens", 4096)
        )
        return response.choices[0].message.content

    def _analyze_image_claude(self, image_paths: List[str], prompt: str, **kwargs) -> str:
        """Analyze images with Claude Vision"""
        # Read and encode images
        image_contents = []
        for path in image_paths:
            with open(path, "rb") as f:
                import mimetypes
                mime_type, _ = mimetypes.guess_type(path)
                if not mime_type:
                    mime_type = "image/jpeg"

                image_data = base64.b64encode(f.read()).decode('utf-8')
                image_contents.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": mime_type,
                        "data": image_data
                    }
                })

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt}
                ] + image_contents
            }
        ]

        response = claude_client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=kwargs.get("max_tokens", 4096),
            messages=messages
        )
        return response.content[0].text

    @staticmethod
    def get_available_providers() -> Dict[str, bool]:
        """Get list of available providers based on API keys"""
        return {
            "gemini": GEMINI_AVAILABLE,
            "openai": OPENAI_AVAILABLE,
            "claude": CLAUDE_AVAILABLE
        }

    @staticmethod
    def get_current_provider() -> str:
        """Get currently configured provider"""
        return settings.LLM_PROVIDER

    @staticmethod
    def set_provider(provider: str) -> bool:
        """
        Change the LLM provider at runtime

        Args:
            provider: "gemini", "openai", or "claude"

        Returns:
            bool: True if changed successfully
        """
        if provider not in ["gemini", "openai", "claude"]:
            raise ValueError(f"Invalid provider: {provider}")

        # Check if provider is available
        available = LLMProvider.get_available_providers()
        if not available.get(provider):
            raise ValueError(f"Provider {provider} is not configured (missing API key)")

        # Update settings
        settings.LLM_PROVIDER = provider
        return True


# Global instance
llm = LLMProvider()


# Convenience functions
def chat(messages: List[Dict[str, str]], provider: str = None, **kwargs) -> str:
    """
    Send chat messages to LLM

    Args:
        messages: List of message dicts
        provider: Override default provider
        **kwargs: Additional parameters

    Returns:
        str: LLM response
    """
    if provider:
        provider_instance = LLMProvider(provider=provider)
    else:
        provider_instance = llm

    return provider_instance.chat(messages, **kwargs)


def analyze_images(image_paths: List[str], prompt: str, provider: str = None, **kwargs) -> str:
    """
    Analyze images with vision model

    Args:
        image_paths: List of image file paths
        prompt: Analysis prompt
        provider: Override default provider
        **kwargs: Additional parameters

    Returns:
        str: Analysis result
    """
    if provider:
        provider_instance = LLMProvider(provider=provider)
    else:
        provider_instance = llm

    return provider_instance.analyze_image(image_paths, prompt, **kwargs)
