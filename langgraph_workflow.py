# --------------------------------------------------
# STEP 1: IMPORT REQUIRED LIBRARIES
# --------------------------------------------------

import os
import re
import requests

from typing import Optional
from pydantic import BaseModel, Field

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from langgraph.graph import StateGraph, START, END

from currency_state import CurrencyState

# --------------------------------------------------
# STEP 2: LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()

# --------------------------------------------------
# STEP 3: INITIALIZE GROQ LLM
# --------------------------------------------------
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    max_tokens=500
)


# --------------------------------------------------
# STEP 4: DEFINE STRUCTURED OUTPUT SCHEMA
# --------------------------------------------------

class CurrencyRequest(BaseModel):

    amount: Optional[float] = Field(
        description="Amount the user wants to convert. "
                    "Return null if missing."
    )

    from_currency: Optional[str] = Field(
        description="Three-letter ISO 4217 source currency code. "
                    "Return null if missing or ambiguous."
    )

    to_currency: Optional[str] = Field(
        description="Three-letter ISO 4217 target currency code. "
                    "Return null if missing or ambiguous."
    )

    needs_clarification: bool = Field(
        description="True if required information is missing "
                    "or ambiguous."
    )

    clarification_message: str = Field(
        description="Ask the user for the missing or ambiguous "
                    "information. Empty string if no clarification "
                    "is required."
    )


# --------------------------------------------------
# STEP 5: CONFIGURE STRUCTURED OUTPUT
# --------------------------------------------------

structured_llm = llm.with_structured_output(CurrencyRequest)

# --------------------------------------------------
# STEP 6: CREATE THE PROMPT
# --------------------------------------------------

prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are a currency request extraction assistant.

        Your job is ONLY to extract currency conversion details.

        Extract these fields:

        1. Amount
        2. Source currency
        3. Target currency

        Rules:

        - Convert currency names into ISO 4217 codes.
        - For example, Indian rupees = INR.
        - US dollars = USD.
        - Euro = EUR.
        - Japanese yen = JPY.

        - Never invent a missing amount.
        - Never invent a missing currency.
        - If the user says an ambiguous currency such as
          dollars without sufficient context, ask for clarification.
        - If any required information is missing,
          set needs_clarification to True.
        - Return an empty clarification_message when
          clarification is not required.
        - Do not calculate exchange rates.
        - Do not calculate converted amounts.
        - Do not answer anything outside this extraction task.
        """
    ),

    (
        "human",
        "{user_request}"
    )

])


# --------------------------------------------------
# STEP 7: CONNECT PROMPT WITH GROQ
# --------------------------------------------------

currency_extraction_chain = prompt | structured_llm


# --------------------------------------------------
# STEP 8: CREATE LLM-POWERED NODE
# --------------------------------------------------

def understand_request(state: CurrencyState):

    print("\n--- GROQ LLM NODE EXECUTING ---")

    # Retrieve original user request from shared state
    user_request = state["user_request"]

    # Invoke Groq through our extraction chain
    response = currency_extraction_chain.invoke({       #actual LLM execution
        "user_request": user_request
    })

    # Extract structured values from Pydantic response
    return {

        "amount": response.amount,

        "from_currency": (
            response.from_currency.upper()
            if response.from_currency
            else None
        ),

        "to_currency": (
            response.to_currency.upper()
            if response.to_currency
            else None
        ),

        "needs_clarification": response.needs_clarification,

        "clarification_message": response.clarification_message

    }


# --------------------------------------------------
# STEP 9: VALIDATE EXTRACTED CURRENCY INFORMATION
# --------------------------------------------------

def validate_input(state: CurrencyState):

    print("\n--- VALIDATION NODE EXECUTING ---")

    # Check whether the LLM needs clarification
    if state.get("needs_clarification", False):

        return {
            "is_valid": False,
            "error": state.get(
                "clarification_message",
                "Please provide complete currency details."
            ),
            "result": state.get(
                "clarification_message",
                "Please provide complete currency details."
            )
        }

    amount = state.get("amount")
    from_currency = state.get("from_currency")
    to_currency = state.get("to_currency")

    # Check whether all required information exists
    if amount is None or not from_currency or not to_currency:

        return {
            "is_valid": False,
            "error": "Missing currency information.",
            "result": "Please provide amount, source currency "
                      "and target currency."
        }

    # Validate amount
    if amount <= 0:

        return {
            "is_valid": False,
            "error": "Amount must be greater than zero.",
            "result": "Invalid amount. Please enter a positive amount."
        }

    # Validate currency code format
    if not re.fullmatch(r"[A-Z]{3}", from_currency):

        return {
            "is_valid": False,
            "error": "Invalid source currency format.",
            "result": "Invalid source currency code."
        }

    if not re.fullmatch(r"[A-Z]{3}", to_currency):

        return {
            "is_valid": False,
            "error": "Invalid target currency format.",
            "result": "Invalid target currency code."
        }

    # All validations passed
    return {
        "is_valid": True,
        "error": ""
    }



# ------------------------------------------
# NODE 1: VALIDATE INPUT
# ------------------------------------------

def validate_input(state: CurrencyState):

    print("Executing validate_input node")

    amount = state["amount"]

    from_currency = state["from_currency"]

    to_currency = state["to_currency"]

    if amount <= 0:

        return {
            "is_valid": False,
            "error_message": "Amount must be greater than zero."
        }

    # Validate currency codes
    if (
        len(from_currency) != 3
        or len(to_currency) != 3
        or not from_currency.isalpha()
        or not to_currency.isalpha()
    ):

        return {
            "is_valid": False,
            "error_message": "Invalid currency code."
        }

    # Validation successful
    return {
        "is_valid": True,
        "error_message": ""
    }

# --------------------------------------------------
# CONDITIONAL ROUTING FUNCTION
# --------------------------------------------------

def route_after_validation(state: CurrencyState):

    """
    Decides which node should execute after validation.
    """

    # CASE 1: Invalid input

    if not state["is_valid"]:

        return "invalid"


    # CASE 2: Identical currencies

    elif state["from_currency"] == state["to_currency"]:

        return "same_currency"


    # CASE 3: Valid input with different currencies

    else:

        return "convert"

# --------------------------------------------------
# HANDLE IDENTICAL CURRENCIES
# --------------------------------------------------

def same_currency_handler(state: CurrencyState):

    """
    Handles requests where source and target currencies
    are identical.
    """

    amount = state["amount"]


    # Exchange rate is always 1

    exchange_rate = 1


    # Converted amount is equal to original amount

    converted_amount = amount


    return {

        "exchange_rate": exchange_rate,

        "converted_amount": converted_amount

    }

# ------------------------------------------
# NODE 2: CALCULATE CONVERSION
# ------------------------------------------

def calculate_conversion(state: CurrencyState):
    """
    Calls exchange-rate API and calculates converted amount.
    """
    amount = state["amount"]

    from_currency = state["from_currency"]

    to_currency = state["to_currency"]

    # Construct API URL
    url = (
        f"https://api.frankfurter.dev/v2/rate/"
        f"{from_currency}/{to_currency}"
    )
    try:
        # Make API GET request
        response = requests.get(url, timeout=10)

        # Raise error/exception if API returns unsuccessful HTTP status
        response.raise_for_status()

        # Extract API response
        api_data = response.json()

        # API v2 returns a list of rate records
        exchange_rate = float(api_data["rate"])

        # Calculate converted amount
        converted_amount = amount * exchange_rate

        # Return updated state
        return {
            "exchange_rate": exchange_rate,
            "converted_amount": converted_amount,
            "error_message": ""
        }

    except Exception as e:
        return {
            "error_message": f"Currency conversion failed: {str(e)}"
        }
    
    
    #old logic without API call-
    #exchange_rate = 90.25   # For learning purposes, use a fixed exchange rate.
    #converted_amount = state["amount"] * exchange_rate
    #return {
    #    "exchange_rate": exchange_rate,
    #    "converted_amount": round(converted_amount, 2)
    #}


# ------------------------------------------
# NODE 3: GENERATE RESPONSE
# ------------------------------------------

def generate_response(state: CurrencyState):
    """
    Generates the final response using the current state.
    """
    print("Executing generate_response node")
    if state.get("error_message"):
        final_response = state["error_message"]

    else:
        amount = state["amount"]
        from_currency = state["from_currency"]
        to_currency = state["to_currency"]
        exchange_rate = state["exchange_rate"]
        converted_amount = state["converted_amount"]

        final_response = (
            f"{amount} {from_currency} = "
            f"{converted_amount:.2f} {to_currency}\n"
            f"Exchange Rate: 1 {from_currency} = "
            f"{exchange_rate} {to_currency}"
        )

    return {
        "final_response": final_response
    }

    #Old logic-
    # response = (
    #     f"Currency Conversion Successful!\n"

    #     f"Amount: {state['amount']} "
    #     f"{state['from_currency']}\n"

    #     f"Exchange Rate: "
    #     f"1 {state['from_currency']} = "
    #     f"{state['exchange_rate']} "
    #     f"{state['to_currency']}\n"

    #     f"Converted Amount: "
    #     f"{state['converted_amount']} "
    #     f"{state['to_currency']}"

    # )

    # return {
    #     "final_response": response
    # }

def display_conversion_details(state: CurrencyState):

    print("Original Amount:", state["amount"])

    print("Converted Amount:", state["converted_amount"])

    return {}

# ------------------------------------------
# CREATE STATEGRAPH
# ------------------------------------------

builder = StateGraph(CurrencyState)


# Register nodes
builder.add_node("validate_input", validate_input)  #add_node(node_name, function_name to execute when node runs)

builder.add_node( "same_currency_handler", same_currency_handler)

builder.add_node("calculate_conversion", calculate_conversion)

builder.add_node("display_conversion_details", display_conversion_details)

builder.add_node("generate_response", generate_response)

# Define edges
builder.add_edge(START, "validate_input")   #just pass the function (Node) validate_input (Correct) NOT validate_input() 

# Add conditional routing after validation
builder.add_conditional_edges(
    "validate_input",       #starting node
    route_after_validation, #function that decides the path to pass wo () so it doesnt execute immed
    {
        "invalid": END,     #termination of graph execution.
        "same_currency": "same_currency_handler",
        "convert": "calculate_conversion"
    }
)

# Connect identical currency handler to response generation
builder.add_edge("same_currency_handler", "generate_response")

# Connect conversion node to response generation
builder.add_edge("calculate_conversion", "generate_response")

#Old logic- calculate_conversion was fixed flow after validate_input
#builder.add_edge("validate_input", "calculate_conversion")
#builder.add_edge("calculate_conversion", "display_conversion_details")
#builder.add_edge("display_conversion_details", "generate_response")

builder.add_edge("generate_response", END)


# Compile graph
graph = builder.compile()   #prepares that structure for execution and performs graph validation.


# ------------------------------------------
# EXECUTE GRAPH
# ------------------------------------------
if __name__ == "__main__":
    initial_state = {
        "amount": 100,
        "from_currency": "EUR",
        "to_currency": "INR"
    }

    result = graph.invoke(initial_state)

    print("\nFinal Output:")

    print(result["final_response"])

# --------------------------------------------------
# VISUALIZE GRAPH
# --------------------------------------------------

#print(graph.get_graph().draw_mermaid())    