import requests
import json

print("=" * 60)
print("NITHU AI - FINAL TEST")
print("=" * 60)

# Test 1: Health
print("\n1. Testing /health endpoint...")
r = requests.get("http://localhost:5000/health")
health = r.json()
print(f"   Status: {r.status_code}")
print(f"   API Key Configured: {health.get('api_key_configured')}")
print(f"   Model: {health.get('model')}")

# Test 2: Create conversation
print("\n2. Creating new conversation...")
r = requests.post("http://localhost:5000/api/conversations", 
                  json={"title": "Test Chat"})
conv = r.json()
print(f"   Status: {r.status_code}")
conv_id = conv['conversation']['id']
print(f"   Conversation ID: {conv_id}")

# Test 3: Send a message (will show billing error if no credits)
print("\n3. Sending test message...")
r = requests.post("http://localhost:5000/api/chat",
                  json={"message": "Say: Hi!", "conversation_id": conv_id},
                  timeout=15)
print(f"   Status: {r.status_code}")
result = r.json()
if 'error' in result:
    print(f"   ERROR: {result['error']}")
else:
    print(f"   SUCCESS! Reply: {result.get('reply', '')[:50]}...")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
