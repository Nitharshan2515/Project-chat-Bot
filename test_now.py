#!/usr/bin/env python
"""Quick live test of NITHU AI"""
from app import app
import json

print("\n" + "="*70)
print("🚀 NITHU AI - LIVE TEST WITH gpt-6-luna")
print("="*70)

client = app.test_client()

# Health check
print("\n[1/2] Checking configuration...")
r = client.get('/health')
health = json.loads(r.data)
print(f"  ✓ API Key: {'Configured' if health['api_key_configured'] else 'Missing'}")
print(f"  ✓ Model: {health['model']}")
print(f"  ✓ Database: {health['db']}")

# Create conversation
print("\n[2/2] Testing AI response...")
r = client.post('/api/conversations', json={'title': 'Live Test'})
conv_id = json.loads(r.data)['conversation']['id']
print(f"  ✓ Created conversation #{conv_id}")

# Send message
print(f"  → Asking AI: 'Say exactly: NITHU AI works perfectly!'")
r = client.post('/api/chat', json={
    'message': 'Say exactly: NITHU AI works perfectly!',
    'conversation_id': conv_id
})

result = json.loads(r.data)

if r.status_code == 200 and 'reply' in result:
    print(f"\n  ✓✓✓ SUCCESS! ✓✓✓")
    print(f"  🤖 AI Reply: {result['reply']}")
    print("\n" + "="*70)
    print("✅ NITHU AI IS FULLY OPERATIONAL!")
    print("="*70)
    print("\n🌐 Open in browser: http://localhost:5000")
    print("💜 Start chatting with Nithu now!")
else:
    print(f"\n  ✗ Error (Status {r.status_code}): {result.get('error', 'Unknown')}")
    if 'quota' in str(result).lower() or 'billing' in str(result).lower():
        print("\n  💡 Add credits: https://platform.openai.com/settings/billing")
