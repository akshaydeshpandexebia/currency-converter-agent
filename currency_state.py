from typing import TypedDict,Optional

#It defines the structure of the State that will be shared between different LangGraph nodes.
#total=False --> TypedDict expects all declared keys to be present. total=False means all fields are optional.
class CurrencyState(TypedDict, total=False):

   # Original natural-language request from user
    user_request: str

    # Values extracted by Groq
    amount: Optional[float]         #value can be either a floating-point number or None.
    from_currency: Optional[str]
    to_currency: Optional[str]

    # LLM interpretation status
    needs_clarification: bool
    clarification_message: str

    # Validation information
    is_valid: bool
    error: str

    # Conversion information
    exchange_rate: float
    converted_amount: float
    result: str

    # Final response
    #final_response: str