from typing import Literal
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

load_dotenv()

# 1. Define the exact output structure using Pydantic
class ComplaintTicket(BaseModel):
    summary: str = Field(description="One-sentence summary of the customer's issue")
    urgency: Literal["Low", "Medium", "High"] = Field(description="Urgency level of the issue")
    department: Literal["Billing", "Technical Support", "Sales", "General"] = Field(
        description="Which internal team should handle this ticket"
    )
    requires_immediate_escalation: bool = Field(
        description="True if core business operations or payments are blocked"
    )

# 2. Initialize Gemini and bind the Pydantic schema
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)
structured_llm = llm.with_structured_output(ComplaintTicket)

# 3. Create the prompt template
prompt_template = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AI Business Operations Assistant. Analyze the incoming customer message "
        "and extract structured ticket details."
    ),
    ("human", "Customer Message: {complaint_text}")
])

# 4. Build the LCEL chain (no StrOutputParser needed!)
chain = prompt_template | structured_llm

# 5. Execute the chain
sample_complaint = (
    "Our enterprise payment gateway has been down for 3 hours and "
    "none of our customers can complete checkout!"
)

ticket = chain.invoke({"complaint_text": sample_complaint})

print("Structured Ticket Object:", ticket)
print("-" * 50)
print(f"Department : {ticket.department}")
print(f"Urgency    : {ticket.urgency}")
print(f"Escalate?  : {ticket.requires_immediate_escalation}")
print(f"Summary    : {ticket.summary}")