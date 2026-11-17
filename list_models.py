import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

try:
    print("Listing available Groq models...")
    client = Groq(api_key=GROQ_API_KEY)
    for m in client.models.list().data:
        print(f"Model ID: {m.id} | Owned By: {m.owned_by}")
except Exception as e:
    import traceback
    print(f"Error listing Groq models: {e}")
    print(traceback.format_exc())
