#!/usr/bin/env python
"""Quick test of NITHU AI with the new API key"""
import sys
import requests

print("\n" + "="*60)
print("NITHU AI - COMPLETE TEST")
print("="*60)

BASE = "http://localhost:5000"

# Test 1: Health check
print("\n[1/3] Health check...")
try:
    r = requests.get(f"{BASE}/health", timeout=5)
    health = r.json()
    print(f"  ✓ Status: {r.status_code}")
    print(f"  ✓ API Key: {'✓ Configured' if health.get('api_key_configured') else '✗ Not set'}")
    print(f"  ✓ Model: {health.get('model')}")
except Exception as e:
    print(f"  ✗ FAILED: {e}")
    sys.exit(1)

# Test 2: Create conversation
print("\n[2/3] Creating conversation...")
try:
    r = requests.post(f"{BASE}/api/conversations", 
                     json={"title": "Test Chat"}, 
                     timeout=5)
    conv = r.json()
    conv_id = conv['conversation']['id']
    print(f"  ✓ Created conversation #{conv_id}")
except Exception as e:
    print(f"  ✗ FAILED: {e}")
    sys.exit(1)

# Test 3: Send message to AI
print("\n[3/3] Sending message to OpenAI...")
try:
    r = requests.post(f"{BASE}/api/chat",
                     json={
                         "message": "Reply with exactly 5 words only.",
                         "conversation_id": conv_id
                     },
                     timeout=20)
    result = r.json()
    
    if r.status_code == 200 and 'reply' in result:
        print(f"  ✓ SUCCESS!")
        print(f"  ✓ AI Reply: {result['reply']}")
    else:
        print(f"  ✗ Status: {r.status_code}")
        print(f"  ✗ Error: {result.get('error', 'Unknown error')}")
        if 'quota' in str(result).lower() or 'billing' in str(result).lower():
            print("\n  💡 TIP: Add credits at https://platform.openai.com/settings/billing")
        sys.exit(1)
        
except requests.Timeout:
    print("  ✗ TIMEOUT: OpenAI request took too long")
    print("  💡 This usually means billing isn't set up yet")
    sys.exit(1)
except Exception as e:
    print(f"  ✗ FAILED: {e}")
    sys.exit(1)

print("\n" + "="*60)
print("✓ ALL TESTS PASSED - NITHU AI IS WORKING!")
print("="*60)
print("\n🚀 Open http://localhost:5000 in your browser!")
