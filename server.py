import sqlite3
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

load_dotenv()

# 1. Initialize FastAPI
app = FastAPI(title="AI Business Operations Assistant API")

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


# 3. Pydantic schemas (Incoming request + Gemini structured output)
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


# 4. Initialize LangChain + Gemini structured extraction chain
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


# 5. Endpoints
@app.get("/")
def health_check():
    return {"status": "online", "service": "AI Business Operations Assistant"}


@app.post("/analyze-ticket")
def analyze_ticket(request: TicketRequest):
    # Step A: Extract structured fields via Gemini + Pydantic
    ticket: ComplaintTicket = ticket_chain.invoke({"complaint_text": request.complaint_text})

    # Step B: Save ticket into SQLite (`operations.db`)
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

    # Step C: Return structured JSON + database ID back to caller
    return {
        "ticket_id": ticket_id,
        "summary": ticket.summary,
        "urgency": ticket.urgency,
        "department": ticket.department,
        "requires_immediate_escalation": ticket.requires_immediate_escalation,
        "status": "Open"
    }