import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

# 1. Connect to Gemini and our existing ChromaDB folder
genai_client = genai.Client()
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="business_documents")

# 2. Define a user question
user_question = "Who needs to finish the supplier agreement and what is the deadline?"

# 3. Convert the question into an embedding using the SAME model
response = genai_client.models.embed_content(
    model="gemini-embedding-001",
    contents=user_question
)
question_embedding = response.embeddings[0].values

# 4. Search ChromaDB for the top 2 most relevant records
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=2
)

# 5. Inspect the retrieved results
print("User Question:", user_question)
print("-" * 50)

top_document = results["documents"][0][0]
top_metadata = results["metadatas"][0][0]
top_distance = results["distances"][0][0]

print("Top Match Text:", top_document)
print("Top Match Metadata:", top_metadata)
print("Distance Score:", top_distance)
