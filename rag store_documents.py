import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

# 1. Connect to Gemini and our local ChromaDB folder
genai_client = genai.Client()
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="business_documents")

# 2. Prepare our sample business records (parallel lists)
doc_ids = ["doc_1", "doc_2", "doc_3"]

doc_texts = [
    "Customers can request a full refund within 14 days of purchase if the service was not used.",
    "High-priority payment failure tickets must be escalated to the Billing Team within 2 hours.",
    "Action item from Monday ops meeting: Sarah must finalize the Q4 vendor contract by Friday."
]

doc_metadatas = [
    {"source": "refund_policy.pdf", "page": 1, "department": "Customer Support"},
    {"source": "support_sop.pdf", "page": 4, "department": "Billing"},
    {"source": "ops_meeting_notes.txt", "page": 1, "department": "Operations"}
]

# 3. Generate embeddings for all 3 texts at once
response = genai_client.models.embed_content(
    model="gemini-embedding-001",
    contents=doc_texts
)

doc_embeddings = [item.values for item in response.embeddings]

# 4. Store IDs, embeddings, original text, and metadata in ChromaDB
collection.add(
    ids=doc_ids,
    embeddings=doc_embeddings,
    documents=doc_texts,
    metadatas=doc_metadatas
)

print("Records stored successfully!")
print("Total records in collection:", collection.count())