# Import Requests to make HTTP API calls/ call the external Frankfurter API
import requests

# Import Decimal for accurate financial calculations
from decimal import Decimal

# Import LangChain's tool decorator
from langchain.tools import tool

def is_valid_currency(currency_code):
    url = "https://api.frankfurter.dev/v1/currencies"
    response = requests.get(
        url,
        timeout=10
    )
    response.raise_for_status()
    supported_currencies = response.json()
    return currency_code.upper() in supported_currencies

# Convert a normal Python function into a LangChain tool
@tool
def convert_currency(
    amount: float,
    from_currency: str,
    to_currency: str
) -> str:

    """
    Convert an amount from one currency to another.

    Parameters:
    amount: Amount to convert.
    from_currency: Source currency code, e.g. USD.
    to_currency: Target currency code, e.g. INR.
    """

    # STEP 1: Validate the amount.
    # A currency conversion amount must be greater than zero.
    if amount <= 0:
        return "Error: Amount must be greater than zero."

    # STEP 2: Normalize currency codes.
    # This converts values such as usd or inr into uppercase.
    from_currency = from_currency.strip().upper()
    to_currency = to_currency.strip().upper()

    # STEP 3: Validate the currency code format.
    # Currency codes should contain exactly three alphabetic characters.
    if (
        len(from_currency) != 3
        or not from_currency.isalpha()
        or len(to_currency) != 3
        or not to_currency.isalpha()
    ):
        return "Error: Please enter valid three-letter currency codes."

    if not is_valid_currency(from_currency):

        return f"Invalid source currency: {from_currency}"


    if not is_valid_currency(to_currency):

        return f"Invalid destination currency: {to_currency}"

    # STEP 4: Handle conversion between identical currencies.
    # No external API call is required in this situation.
    if from_currency == to_currency:

        return (
            f"{amount} {from_currency} = "
            f"{amount} {to_currency}. Exchange rate: 1."
        )

    # STEP 5: Construct the Frankfurter API endpoint.
    # The endpoint contains the source and target currency codes.
    url = (
        f"https://api.frankfurter.dev/v2/rate/"
        f"{from_currency}/{to_currency}"
    )

    try:

        # STEP 6: Send an HTTP GET request to Frankfurter.
        # The timeout prevents the application from waiting indefinitely.
        response = requests.get(url, timeout=10)

        # STEP 7: Raise an exception for HTTP errors.
        # For example, an unsupported currency may return HTTP 404.
        response.raise_for_status()

        # STEP 8: Convert the JSON API response into a Python dictionary.
        data = response.json()

        # STEP 9: Extract the exchange rate from the API response.
        # Decimal avoids unnecessary floating-point precision errors.
        rate = Decimal(str(data["rate"]))

        # STEP 10: Calculate the converted currency amount.
        converted_amount = (
            Decimal(str(amount)) * rate)
        #).quantize(Decimal("0.01"))

        # STEP 11: Extract the date of the exchange rate.
        rate_date = data["date"]

        # STEP 12: Return the complete conversion result.
        return (
            f"Conversion successful!\n"
            f"Amount: {amount} {from_currency}\n"
            f"Exchange Rate: 1 {from_currency} = "
            f"{rate} {to_currency}\n"
            f"Converted Amount: "
            f"{converted_amount} {to_currency}\n"
            f"Rate Date: {rate_date}\n"
            f"Source: Frankfurter API"
        )

    # STEP 13: Handle HTTP errors returned by the API.
    except requests.exceptions.HTTPError as e:

        return (
            f"Currency API returned an HTTP error: {str(e)}"
        )

    # STEP 14: Handle network problems and connection timeouts.
    except requests.exceptions.RequestException as e:

        return f"Network/API error: {str(e)}"

    # STEP 15: Handle unexpected or invalid API responses.
    except (KeyError, ValueError, ArithmeticError) as e:

        return f"Could not process exchange rate: {str(e)}"
