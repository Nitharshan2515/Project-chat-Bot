from dotenv import load_dotenv
load_dotenv()
import ai_service

print("Testing OpenAI connection...")
try:
    reply = ai_service.get_ai_reply([
        {"role": "user", "content": "Just say: NITHU AI is working perfectly!"}
    ])
    print("SUCCESS!")
    print("Reply:", reply)
except ValueError as e:
    print("ERROR:", e)
except Exception as e:
    print("UNEXPECTED ERROR:", e)
