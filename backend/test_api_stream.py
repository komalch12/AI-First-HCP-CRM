import httpx
import json

url = "http://127.0.0.1:8000/api/v1/agent/chat/stream"
login_url = "http://127.0.0.1:8000/api/v1/auth/login"

print("Logging in to get authentication token...")
try:
    login_resp = httpx.post(
        login_url,
        data={"username": "kc3139417@gmail.com", "password": "admin"}
    )
    if login_resp.status_code != 200:
        print(f"Failed to log in: {login_resp.status_code} - {login_resp.text}")
        exit(1)
        
    token = login_resp.json()["access_token"]
    print("Login successful! Token acquired.")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "message": "Search for oncologists in NY",
        "history": []
    }
    
    print("\nSending stream request to /agent/chat/stream...")
    with httpx.stream("POST", url, headers=headers, json=payload, timeout=30.0) as r:
        if r.status_code != 200:
            print(f"Stream request failed: {r.status_code} - {r.read().decode('utf-8')}")
            exit(1)
            
        print("Response Streamed:\n")
        for line in r.iter_lines():
            if line.startswith("data: "):
                data = json.loads(line[6:])
                if "token" in data:
                    token_clean = data["token"].encode('ascii', errors='backslashreplace').decode('ascii')
                    print(token_clean, end="", flush=True)
                elif "done" in data:
                    print("\n\nStream Finished! Full response received.")
                    print(f"History contains {len(data['history'])} messages.")
                    
except Exception as e:
    print(f"Error testing API stream: {e}")
