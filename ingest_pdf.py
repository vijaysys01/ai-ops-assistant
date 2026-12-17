import os
import chromadb
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

load_dotenv()

# 1. Initialize Gemini and ChromaDB
genai_client = genai.Client()
chroma_client = chromadb.PersistentClient(path="./chroma_db")


collection = chroma_client.get_or_create_collection(name="business_documents")


def split_text_into_chunks(text, chunk_size=500, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


# 2. List your real project PDF files (place them in your project folder or `docs/`)
pdf_files = ["Business Operations Policies & SOPs.pdf","Employee IT Security & Vendor Onboarding SOP.pdf","Customer Refund, Return & Cancellation Policy.pdf"]

for pdf_filename in pdf_files:
    if not os.path.exists(pdf_filename):
        print(f"Skipping {pdf_filename} (file not found)")
        continue

    reader = PdfReader(pdf_filename)
    all_ids = []
    all_texts = []
    all_metadatas = []

    # 3. Loop through each page, chunk it, and preserve page numbers
    for page_index, page in enumerate(reader.pages):
        page_number = page_index + 1
        page_text = page.extract_text() or ""
        page_chunks = split_text_into_chunks(page_text)

        for chunk_index, chunk in enumerate(page_chunks):
            chunk_id = f"{pdf_filename}_p{page_number}_c{chunk_index + 1}"
            all_ids.append(chunk_id)
            all_texts.append(chunk)
            all_metadatas.append({
                "source": pdf_filename,
                "page": page_number,
                "department": "General Operations"
            })

    # 4. Generate Gemini embeddings and store in ChromaDB
    response = genai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=all_texts
    )
    all_embeddings = [item.values for item in response.embeddings]

    collection.upsert(
        ids=all_ids,
        embeddings=all_embeddings,
        documents=all_texts,
        metadatas=all_metadatas
    )
    print(f"Successfully ingested {len(all_texts)} chunks from {pdf_filename}!")

print("Total records in ChromaDB collection:", collection.count())