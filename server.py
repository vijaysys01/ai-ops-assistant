import sqlite3
from typing import Literal, Optional
from dotenv import load_dotenv
from fastapi import FastAPI
from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException
load_dotenv()

# 1. Initialize FastAPI
app = FastAPI(title="AI-powered Business Operations Assistant")
DB_PATH = "operations.db"


# 2. Initialize SQLite database & create `tickets` table if it doesn't exist
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_complaint TEXT NOT NULL,
            summary TEXT NOT NULL,
            urgency TEXT NOT NULL,
            department TEXT NOT NULL,
            requires_immediate_escalation BOOLEAN NOT NULL,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


init_db()


# 3. Pydantic schemas
class TicketRequest(BaseModel):
    complaint_text: str


class ComplaintTicket(BaseModel):
    summary: str = Field(description="One-sentence summary of the customer's issue")
    urgency: Literal["Low", "Medium", "High"] = Field(description="Urgency level of the issue")
    department: Literal["Billing", "Technical Support", "Sales", "General"] = Field(
        description="Which internal team should handle this ticket"
    )
    requires_immediate_escalation: bool = Field(
        description="True if core business operations or payments are blocked"
    )


class PolicyQuestionRequest(BaseModel):
    question: str


# 4. Initialize LLM & Flow A Structured Extraction Chain
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)
structured_llm = llm.with_structured_output(ComplaintTicket)

ticket_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AI Business Operations Assistant. Analyze the incoming customer message "
        "and extract structured ticket details."
    ),
    ("human", "Customer Message: {complaint_text}")
])

ticket_chain = ticket_prompt | structured_llm


# 5. Initialize Flow B RAG Retriever & Chain (reads your existing ./chroma_db)
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

vector_store = Chroma(
    collection_name="business_documents",
    embedding_function=embeddings,
    persist_directory="./chroma_db"
)

retriever = vector_store.as_retriever(search_kwargs={"k": 3})


def format_docs(docs):
    formatted = []
    for doc in docs:
        source = doc.metadata.get("source", "Unknown")
        page = doc.metadata.get("page", "N/A")
        formatted.append(f"[Source: {source}, Page: {page}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)

rag_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AI Business Operations Assistant. Answer the question strictly using ONLY "
        "the information inside the <context> tags below. If the answer cannot be found in the "
        "context, say: 'I could not find that information in the company documents.'and DO NOT include any Source or Page citation. "
        "Otherwise, end your answer with the exact filename and Page number from the header." 
        "(e.g., Source: business_operations_policies.pdf, Page 1). \n\n"
        "<context>\n{context}\n</context>"
    ),
    ("human", "{question}")
])

rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | rag_prompt
    | llm
    | StrOutputParser()
)


# 6. Endpoints (Health Check, Flow A, Flow B SQL, Flow B RAG)
@app.get("/")
def health_check():
    return {"status": "online", "service": "AI Business Operations Assistant"}


@app.post("/analyze-ticket")
def analyze_ticket(request: TicketRequest):
    ticket: ComplaintTicket = ticket_chain.invoke({"complaint_text": request.complaint_text})

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO tickets (raw_complaint, summary, urgency, department, requires_immediate_escalation)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            request.complaint_text,
            ticket.summary,
            ticket.urgency,
            ticket.department,
            ticket.requires_immediate_escalation,
        ),
    )
    ticket_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "ticket_id": ticket_id,
        "summary": ticket.summary,
        "urgency": ticket.urgency,
        "department": ticket.department,
        "requires_immediate_escalation": ticket.requires_immediate_escalation,
        "status": "Open"
    }


@app.get("/tickets")
def get_tickets(status: Optional[str] = None, urgency: Optional[str] = None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM tickets WHERE 1=1"
    params = []
    
    if status:
        query += " AND LOWER(status) = LOWER(?)"
        params.append(status)

    if urgency:
        query += " AND LOWER(urgency) = LOWER(?)"
        params.append(urgency)

    query += " ORDER BY id DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    tickets_list = [dict(row) for row in rows]
    for ticket in tickets_list:
       ticket["requires_immediate_escalation"] = bool(ticket["requires_immediate_escalation"])
    return {
        "total_count": len(tickets_list),
        "tickets": tickets_list
    }


@app.post("/ask-policy")
def ask_policy(request: PolicyQuestionRequest):
    answer = rag_chain.invoke(request.question)
    return {
        "question": request.question,
        "answer": answer
    } 
# update ticket status :
class TicketStatusUpdate(BaseModel):
    status: Literal["Open", "Escalated", "Resolved", "Rejected"]


@app.patch("/tickets/{ticket_id}")
def update_ticket_status(ticket_id: int, update: TicketStatusUpdate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tickets SET status = ? WHERE id = ?",
        (update.status, ticket_id)
    )
    rows_updated = cursor.rowcount
    conn.commit()
    conn.close()

    if rows_updated == 0:
        raise HTTPException(status_code=404, detail=f"Ticket #{ticket_id} not found")

    return {
        "ticket_id": ticket_id,
        "updated_status": update.status,
        "message": f"Ticket #{ticket_id} status updated to {update.status}"
    }

