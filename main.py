
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()

prompt = """
Analyse this customer complaint:

"My name is Arun. I have been unable to log in
to my account since yesterday. I need this fixed
urgently because I have an important transaction."

Extract the following information:
- customer_name
- issue
- priority

Return the result as JSON only.
"""

response = client.interactions.create(
    model="gemini-3.5-flash-lite",
    input=prompt
)

print(response.output_text)
