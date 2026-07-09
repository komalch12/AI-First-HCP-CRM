import json
import logging
from typing import List, Dict, Any, Generator, Optional, Type
from pydantic import BaseModel
from groq import Groq, APIConnectionError, APIStatusError, APITimeoutError
import tenacity
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings

logger = logging.getLogger(__name__)


def is_transient_error(exception: Exception) -> bool:
    """Checks if the exception is a transient API error suitable for retrying."""
    if isinstance(exception, (APIConnectionError, APITimeoutError)):
        return True
    if isinstance(exception, APIStatusError):
        # 429 is Rate Limit, 5xx are server errors
        return exception.status_code == 429 or exception.status_code >= 500
    return False


class GroqService:
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.LLM_MODEL
        self._client = None

    @property
    def client(self) -> Groq:
        """Lazily instantiates the Groq client to allow dynamic key updates at runtime."""
        # Use active setting key
        current_key = settings.GROQ_API_KEY
        if not current_key or current_key in ["", "your_groq_api_key_here", "placeholder_key"]:
            raise ValueError("Groq API Key is not configured. Falling back to Mock Demo mode.")
        
        # Re-initialize client if key has changed
        if not self._client or self.api_key != current_key:
            self.api_key = current_key
            self._client = Groq(api_key=self.api_key)
            
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception) & tenacity.retry_if_exception(is_transient_error),
        reraise=True,
        before_sleep=lambda retry_state: logger.warning(
            f"Groq API call failed. Retrying in {retry_state.next_action.sleep:.2f}s... (Error: {retry_state.outcome.exception()})"
        )
    )
    def _call_create(self, **kwargs) -> Any:
        """Low-level method to invoke chat completions with tenacity retries."""
        return self.client.chat.completions.create(model=self.model, **kwargs)

    def generate(self, messages: List[Dict[str, str]], temperature: float = 0.1) -> str:
        """Generates a standard text completion response."""
        try:
            response = self._call_create(
                messages=messages,
                temperature=temperature,
                stream=False
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"Error in GroqService.generate: {str(e)}")
            raise e

    def generate_stream(self, messages: List[Dict[str, str]], temperature: float = 0.1) -> Generator[str, None, None]:
        """Streams text completion response tokens."""
        try:
            response = self._call_create(
                messages=messages,
                temperature=temperature,
                stream=True
            )
            for chunk in response:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except Exception as e:
            logger.error(f"Error in GroqService.generate_stream: {str(e)}")
            raise e

    def generate_json(self, messages: List[Dict[str, str]], schema: Type[BaseModel], temperature: float = 0.1) -> Any:
        """Generates a structured JSON response matching a Pydantic schema model."""
        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        system_instruction = (
            f"\n\nCRITICAL: You must return valid JSON output that exactly adheres to the schema below. "
            f"Do not include any preambles, explanations, or code blocks in your response. "
            f"Schema:\n{schema_json}"
        )
        
        # Append instruction to system message or last message to enforce schema formatting
        formatted_messages = [msg.copy() for msg in messages]
        if formatted_messages:
            # Try to append to the system message or create one
            system_msg = next((m for m in formatted_messages if m["role"] == "system"), None)
            if system_msg:
                system_msg["content"] += system_instruction
            else:
                formatted_messages.insert(0, {"role": "system", "content": system_instruction})
        
        try:
            response = self._call_create(
                messages=formatted_messages,
                temperature=temperature,
                response_format={"type": "json_object"},
                stream=False
            )
            content = response.choices[0].message.content or "{}"
            parsed_json = json.loads(content)
            return schema.model_validate(parsed_json)
        except Exception as e:
            logger.error(f"Error in GroqService.generate_json: {str(e)}. Raw output was: {content if 'content' in locals() else 'None'}")
            raise e


# Singleton instance
groq_service = GroqService()
