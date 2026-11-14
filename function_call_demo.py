
from google import genai
from dotenv import load_dotenv
import json

load_dotenv()
client = genai.Client()


# 1. Actual Python function
def create_support_ticket(customer_name, issue):

    print("\nCreating support ticket...")

    ticket_id = 101

    return {
        "status": "success",
        "ticket_id": ticket_id,
        "customer_name": customer_name,
        "issue": issue
    }


# 2. Describe the function to Gemini
create_ticket_tool = {
    "type": "function",
    "name": "create_support_ticket",
    "description": "Create a support ticket for a customer",
    "parameters": {
        "type": "object",
        "properties": {
            "customer_name": {"type": "string"},
            "issue": {"type": "string"}
        },
        "required": ["customer_name", "issue"]
    }
}


# 3. Send customer request to Gemini
interaction = client.interactions.create(
    model="gemini-3.5-flash-lite",
    input="My name is Arun. I cannot log in to my account. Create a support ticket.",
    tools=[create_ticket_tool]
)


# 4. Execute Gemini's function-call request
for step in interaction.steps:

    if step.type == "function_call":

        print("Function requested:", step.name)
        print("Arguments:", step.arguments)

        if step.name == "create_support_ticket":

            result = create_support_ticket(**step.arguments)

            print("Python execution result:", result)

            # 5. Send execution result back to Gemini
            final_interaction = client.interactions.create(
                model="gemini-3.5-flash-lite",
                previous_interaction_id=interaction.id,
                tools=[create_ticket_tool],
                input=[
                    {
                        "type": "function_result",
                        "name": step.name,
                        "call_id": step.id,
                        "result": [
                            {
                                "type": "text",
                                "text": json.dumps(result)
                            }
                        ]
                    }
                ]
            )

            # 6. Display Gemini's final response
            print("\nGemini's final response:")
            print(final_interaction.output_text)
