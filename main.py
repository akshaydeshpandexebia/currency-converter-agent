# STEP 1: Import required libraries
# Import os to access environment variables
import os

# Import load_dotenv to read the .env file
from dotenv import load_dotenv

# Import ChatGroq to connect LangChain with GroqCloud
from langchain_groq import ChatGroq

# Import create_agent to create our AI agent
from langchain.agents import create_agent

# Import convert_currency function from currency_agent.py
from currency_agent import convert_currency


# STEP 2: Load environment variables from .env
# This makes GROQ_API_KEY available to our Python application.
load_dotenv()


# STEP 3: Retrieve Groq API key

groq_api_key = os.getenv("GROQ_API_KEY")

def get_llm():

    if not groq_api_key:

        raise ValueError(
            "GROQ_API_KEY is missing. "
            "Please configure it in your .env file."
        )

    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0,
        max_tokens=500,
        timeout=30,
        max_retries=1,
        api_key=groq_api_key
    )

    return llm

if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")


# STEP 4: Initialize Groq LLM which runs on cloud
#ChatGroq is the main class in the langchain-groq package used to connect Python applications to Groq's fast LLM inference API

# llm = ChatGroq(
#     model="openai/gpt-oss-20b",
#     temperature=0,
#     max_tokens=500,
#     timeout=30,
#     max_retries=1,
#     api_key=groq_api_key
# )


# STEP 5: Create the Currency Converter Agent

agent = create_agent(
    model=get_llm(),
    tools=[convert_currency],
    system_prompt="""
    You are a helpful currency conversion assistant.

    Your responsibilities:

     1. Understand currency conversion requests.

    2. Identify the amount, source currency and target currency.

    3. Do not restrict currency conversions to a predefined list of currency codes.

    When a user requests a currency conversion:
    1. Identify the amount.
    2. Identify the source currency.
    3. Identify the target currency.
    4. Call the convert_currency tool.
    5. Present the conversion result clearly.

    If the requested currency is not supported by the API, explain that the currency is currently unsupported.

    4. If the user says dollars without specifying the country, ask for clarification.

    5. Always use the convert_currency tool for actual currency conversions.

    6. Never invent or guess exchange rates.

    7. Display the converted amount clearly.

    8. Always mention the exchange rate date and source of the exchange rate.

    9. If the amount or currency pair is missing, ask the user for clarification.

    10. Do not perform financial transactions. Only provide currency conversion information.

    Always use the provided tool for currency conversion. Never guess exchange rates.
    """
)


def ask_agent(user_query: str) -> str:

    response = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": user_query
            }
        ]
    })

    # Extract the final agent response
    messages = response["messages"]

 # Traverse messages in reverse order This helps us identify the final AI response.
    for message in reversed(messages):

        if message.type == "ai" and message.content:

            content = message.content

            if isinstance(content, str):
                return content

            return str(content)

    return "Sorry, I could not generate an answer."


# Retain terminal-based functionality
 # This block executes ONLY when we directly run: # python main.py
    # It does NOT execute when another Python file imports ask_agent from main.py.
if __name__ == "__main__":

    print("Currency Converter Agent Started!")
 # Create an interactive terminal loop. The user can continue asking questions until they enter 'exit'.
    while True:

        user_query = input("\nAsk your question (or type exit): ")

        if user_query.lower() == "exit":
            break

        try:
            answer = ask_agent(user_query)
            print("\nAgent:", answer)

        except Exception as e:
            print("\nError:", str(e))
