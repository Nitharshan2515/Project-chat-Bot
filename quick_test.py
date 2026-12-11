from dotenv import load_dotenv
load_dotenv()
import os
from openai import OpenAI

key = os.getenv('OPENAI_API_KEY')
print(f"Key loaded: {key[:15]}...{key[-8:]}")
print(f"Model: {os.getenv('OPENAI_MODEL')}")

client = OpenAI(api_key=key, timeout=10.0)

print("\nTesting quick chat completion...")
try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Say: Hi!"}],
        max_tokens=10
    )
    print("SUCCESS!")
    print("Reply:", response.choices[0].message.content)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
