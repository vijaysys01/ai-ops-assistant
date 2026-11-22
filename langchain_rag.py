from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

# 1. Load PDF page-by-page (automatically attaches 'source' and 'page' metadata)
loader = PyPDFLoader("sample_policy.pdf")
pages = loader.load()

# 2. Split text intelligently at paragraph/sentence boundaries with overlap
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
chunks = splitter.split_documents(pages)
print(f"Loaded {len(pages)} pages and created {len(chunks)} smart chunks.")

# 3. Embed & store chunks in a dedicated LangChain Chroma collection
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vector_store = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    collection_name="business_documents",
    persist_directory="./chroma_db"
)

# 4. Turn the vector store into a standard LangChain Retriever (Top-3 matches)
retriever = vector_store.as_retriever(search_kwargs={"k": 3})

# Helper function to format retrieved Document objects into clean text with page numbers
def format_docs(docs):
    formatted = []
    for doc in docs:
        page_num = doc.metadata.get("page", 0) + 1  # PyPDFLoader uses 0-based page index
        source = doc.metadata.get("source", "Unknown")
        formatted.append(f"[Source: {source}, Page {page_num}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)

# 5. Grounded RAG Prompt Template
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AI Business Operations Assistant. Answer the question strictly using ONLY "
        "the provided <context>. Cite the source and page number. If the answer is not in the "
        "context, say 'I could not find that information in the company documents.'"
    ),
    ("human", "<context>\n{context}\n</context>\n\nQuestion: {question}")
])

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)

# 6. Build the end-to-end LCEL RAG Chain
rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

# 7. Test the RAG chain
question = input("\nAsk a question about your company documents: ")
answer = rag_chain.invoke(question)

print("\nLangChain RAG Answer:")
print("-" * 50)
print(answer)