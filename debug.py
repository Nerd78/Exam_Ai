import requests

response = requests.post(
    "http://127.0.0.1:11434/api/chat",
    json={
        "model": "phi",
        "messages": [{"role": "user", "content": "hello"}],
        "stream": False
    },
    timeout=30
)

print("Status:", response.status_code)
print("Response:", response.text)