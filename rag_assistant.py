import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

# 1. Connect to Gemini and our existing ChromaDB collection
genai_client = genai.Client()
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="business_documents")

# 2. Receive user question
user_question = "Who needs to finish the supplier agreement and what is the deadline?"

# 3. RETRIEVAL: Embed the question and search ChromaDB
embed_response = genai_client.models.embed_content(
    model="gemini-embedding-001",
    contents=user_question
)
question_embedding = embed_response.embeddings[0].values

results = collection.query(
    query_embeddings=[question_embedding],
    n_results=2
)

retrieved_text = results["documents"][0][0]
retrieved_meta = results["metadatas"][0][0]

# 4. AUGMENTATION: Build a grounded prompt with delimiters and metadata
prompt = f"""
You are a helpful Business Operations Assistant.
Answer the user's question strictly using ONLY the information inside the <context> tags below.
If the answer cannot be found in the context, say: "I could not find that information in the company documents."
Always cite the Source file and Page number at the end of your answer.

<context>
Source: {retrieved_meta['source']} (Page {retrieved_meta['page']})
Department: {retrieved_meta['department']}
Content: {retrieved_text}
</context>

User Question: {user_question}
"""

# 5. GENERATION: Send the grounded prompt to Gemini
chat_response = genai_client.interactions.create(
    model="gemini-3.5-flash-lite",
    input=prompt
)

print("AI Assistant Answer:")
print("-" * 50 )
print(chat_response.output_text)