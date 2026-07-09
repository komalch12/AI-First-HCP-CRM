import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.agents.mock_agent import run_mock_agent
from uuid import UUID

db = SessionLocal()
try:
    user_id = UUID("00000000-0000-0000-0000-000000000000")
    print("Running mock agent directly...")
    reply = run_mock_agent("Search for oncologists in NY", db, user_id)
    print("\nMock Agent Reply:")
    print("-" * 50)
    print(reply.encode('ascii', errors='backslashreplace').decode('ascii'))
    print("-" * 50)
except Exception as e:
    print(f"Failed to run mock agent: {e}")
finally:
    db.close()
