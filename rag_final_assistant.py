import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

# 1. Connect to Gemini and our persistent ChromaDB collection
genai_client = genai.Client()
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="business_documents")

# 2. Ask a question dynamically in the terminal
user_question = input("Ask a question about your company documents: ")

# 3. RETRIEVAL: Embed the question and search Top-3 chunks
embed_response = genai_client.models.embed_content(
    model="gemini-embedding-001",
    contents=user_question
)
question_embedding = embed_response.embeddings[0].values

results = collection.query(
    query_embeddings=[question_embedding],
    n_results=3
)

retrieved_docs = results["documents"][0]
retrieved_metas = results["metadatas"][0]

# 4. Build combined context block from all 3 retrieved chunks
context_blocks = []
for doc, meta in zip(retrieved_docs, retrieved_metas):
    block = (
        f"Source: {meta['source']} (Page {meta['page']})\n"
        f"Content: {doc}"
    )
    context_blocks.append(block)

combined_context = "\n\n---\n\n".join(context_blocks)

# 5. AUGMENTATION: Grounded prompt with delimiters
prompt = f"""
You are an AI Business Operations Assistant.
Answer the user's question strictly using ONLY the information inside the <context> tags below.
If the answer is not in the context, say: "I could not find that information in the company documents."
Cite the exact Source file and Page number(s) used in your answer.


<context>
{combined_context}
</context>

User Question: {user_question}
"""
# 6. GENERATION: Send to Gemini
chat_response = genai_client.interactions.create(
    model="gemini-3.5-flash-lite",
    input=prompt
)

print("\nAI Assistant Answer:")
print("-" * 50)
print(chat_response.output_text)