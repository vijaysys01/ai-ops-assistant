
from google import genai
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

# 1. Load environment variables
load_dotenv()

# 2. Create Gemini client
client = genai.Client()


# 3. Define Pydantic model
class CustomerComplaint(BaseModel):
    customer_name: str
    issue: str
    priority: str


# 4. Generate JSON Schema
schema = CustomerComplaint.model_json_schema()


# 5. Create prompt
prompt = """
Analyse this customer complaint:

"My name is Arun. I have been unable to log in
to my account since yesterday. I need this fixed
urgently because I have an important transaction."

Extract:
- customer_name
- issue
- priority
"""


# 6. Send request to Gemini
try:
    response = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": schema
        }
    )

    # 7. Validate Gemini response using Pydantic
    complaint = CustomerComplaint.model_validate_json(
        response.output_text
    )

    # 8. Display extracted information
    print("\nCustomer Complaint Analysis")
    print("---------------------------")
    print("Customer:", complaint.customer_name)
    print("Issue:", complaint.issue)
    print("Priority:", complaint.priority)


except ValidationError as e:
    print("Pydantic Validation Error:")
    print(e)

except Exception as e:
    print("An error occurred:")
    print(e)
