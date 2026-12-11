#!/usr/bin/env python
"""Test NITHU AI without external dependencies"""
from app import app
import json

print("\n" + "="*60)
print("NITHU AI - QUICK TEST")
print("="*60)

client = app.test_client()

# Test 1: Health
print("\n[1/3] Health check...")
r = client.get('/health')
health = json.loads(r.data)
print(f"  Status: {r.status_code}")
print(f"  API Key: {'✓ Configured' if health.get('api_key_configured') else '✗ Missing'}")
print(f"  Model: {health.get('model')}")

if not health.get('api_key_configured'):
    print("\n✗ API key not loaded properly!")
    exit(1)

# Test 2: Create conversation
print("\n[2/3] Creating conversation...")
r = client.post('/api/conversations', json={'title': 'Test Chat'})
conv = json.loads(r.data)
conv_id = conv['conversation']['id']
print(f"  ✓ Conversation #{conv_id} created")

# Test 3: Send chat message
print("\n[3/3] Testing AI chat...")
print("  Sending: 'Reply with exactly 5 words.'")
r = client.post('/api/chat', json={
    'message': 'Reply with exactly 5 words.',
    'conversation_id': conv_id
})
result = json.loads(r.data)

print(f"  Response status: {r.status_code}")

if r.status_code == 200 and 'reply' in result:
    print(f"  ✓ SUCCESS!")
    print(f"  ✓ AI Reply: {result['reply'][:100]}")
    print("\n" + "="*60)
    print("✓✓✓ NITHU AI IS FULLY WORKING! ✓✓✓")
    print("="*60)
    print("\n🚀 Open http://localhost:5000 in your browser now!")
else:
    print(f"  ✗ Error: {result.get('error', 'Unknown')}")
    if 'quota' in str(result).lower() or 'billing' in str(result).lower():
        print("\n  💡 Add credits: https://platform.openai.com/settings/billing")
