def split_text_into_chunks(text, chunk_size=120, overlap=30):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


sample_policy = (
    "Section 1: Refund Policy. Customers may request a full refund within 14 days of purchase "
    "provided the service has not been consumed. Section 2: Billing Escalations. All high-priority "
    "payment failures must be routed to the Billing Team within 2 hours of ticket creation."
)

result_chunks = split_text_into_chunks(sample_policy)

print("Total chunks created:", len(result_chunks))
print("-" * 50)
for index, text_chunk in enumerate(result_chunks):
    print(f"Chunk {index + 1}: {text_chunk}")