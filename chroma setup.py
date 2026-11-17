import chromadb

client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = client.get_or_create_collection(
    name="business_documents"
)

print("Collection name:", collection.name)
print("Total documents currently in collection:", collection.count())