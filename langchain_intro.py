from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

# 1. Initialize the Gemini chat model through LangChain
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)

# 2. Define a reusable Prompt Template with system and human roles
prompt_template = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AI Business Operations Assistant. "
        "Summarize the customer complaint in 1 sentence and classify its urgency as Low, Medium, or High."
    ),
    ("human", "Customer Complaint: {complaint_text}")
])

# 3. Parse the LLM output directly into a clean Python string
output_parser = StrOutputParser()

# 4. Connect the components into a pipeline using LCEL (pipe operator |)
chain = prompt_template | llm | output_parser

# 5. Run the chain with a sample customer complaint
sample_complaint = (
    "Our enterprise payment gateway has been down for 3 hours and "
    "none of our customers can complete checkout!"
)

result = chain.invoke({"complaint_text": sample_complaint})

print("LangChain Output:")
print("-" * 50)
print(result)