from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client()

sample_text = "Customers can request a full refund within 14 days of purchase."

response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=sample_text
)

embedding_vector = response.embeddings[0].values

print("Embedding generated successfully!")
print("Vector dimensions (length):", len(embedding_vector))
print("First 5 numbers:", embedding_vector[:5])