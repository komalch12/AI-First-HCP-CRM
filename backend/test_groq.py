import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.services.groq import groq_service
from pydantic import BaseModel

print("=" * 50)
print("Testing Groq Service Integration...")
print("=" * 50)
print(f"Active Model: {settings.LLM_MODEL}")
has_key = bool(settings.GROQ_API_KEY and settings.GROQ_API_KEY not in ['', 'placeholder_key', 'your_groq_api_key_here', 'your...here'])
print(f"Has Key Configured: {has_key}")

try:
    # 1. Test generate
    print("\n1. Testing Text Generation...")
    resp = groq_service.generate([{"role": "user", "content": "Say hello!"}])
    print(f"Response: {resp}")
    
    # 2. Test JSON output
    print("\n2. Testing Structured JSON Output...")
    class TestSchema(BaseModel):
        greeting: str
        language: str
        
    json_resp = groq_service.generate_json([{"role": "user", "content": "Greet me in French"}], TestSchema)
    print(f"Parsed response: {json_resp}")
    
    # 3. Test streaming
    print("\n3. Testing Streaming...")
    stream = groq_service.generate_stream([{"role": "user", "content": "Write a 5-word sentence."}])
    print("Streamed: ", end="")
    for token in stream:
        print(token, end="", flush=True)
    print()
    print("\nSuccess! Groq integration works perfectly.")
except Exception as e:
    print(f"\nError running Groq: {e}")
    print("\nNote: If you see an authentication or API key error, check your GROQ_API_KEY configuration.")
