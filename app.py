from starlette.concurrency import run_in_threadpool
from fastapi import FastAPI, Request, Form
# FastAPI: Used to create the web application and define API endpoints.
# Request: Contains information about the incoming browser request.
# Form: Extracts values submitted through an HTML form.

from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
# Jinja2Templates allows FastAPI to render HTML templates & allows Python variables to be passed into HTML.

from main import ask_agent
from pathlib import Path
import webbrowser
import threading
import uvicorn

# Initialize FastAPI application
app = FastAPI(
    title="Currency Converter Agent"
)
# The app object represents FastAPI application.
# Uvicorn will use this object to start the web server.

# Configure HTML templates directory
BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

# Homepage route
@app.get("/", response_class=HTMLResponse)  #GET endpoint to display info
async def home(request: Request):   #handles the initial page request details of the browser request.

    return templates.TemplateResponse(  
        request=request,        # Pass the incoming request to Jinja2.
        name="index.html",
        context={
            "answer": None,     # No agent answer exists when the page first opens.
            "error": None,      # No error exists when the page first opens.
            "question": ""      # Initially, the textbox should be empty.
        }
    )


# Handle user question submission
@app.post("/", response_class=HTMLResponse)     #POST endpoint executes when the user submits the HTML form.
async def submit_question(
    request: Request,
    question: str = Form("")    #extracts the value of the HTML form field whose name is "question"
):

    # Validate empty input
    if not question.strip():    #removes leading and trailing whitespace to catch Empty textbox/ only spaces
         # If the user submits an empty question, return the same HTML page with an error message.
         # Because we return here, ask_agent() is never executed. This prevents unnecessary Groq API calls.
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "answer": None,
                "error": "Please enter a question.",
                "question": ""      # Clear the textbox.
            }
        )

    try:

        # Call existing currency converter agent
        answer = await run_in_threadpool(ask_agent, question)        # ask_agent() is imported from main.py.
        # Return the same HTML page. & pass the agent's answer.
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "answer": answer,       # Agent's response is passed to HTML.
                "error": None,
                "question": question    # Preserve the user's original question in the textbox.
            }
        )

    except ValueError as e:

        # Display specific configuration errors, such as missing GROQ_API_KEY.
        error_message = str(e)

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "answer": None,
                "error": error_message,
                "question": question
            }
        )

    except Exception:

        # Display a generic message for unexpected errors.
        error_message = (
            "Something went wrong while processing your request. "
            "Please try again."
        )

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "answer": None,
                "error": error_message,
                "question": question
            }
        )

# Execute this block only when app.py is run directly.
if __name__ == "__main__":

    # Schedule the browser to open after 2 seconds.
    threading.Timer(
        2,
        lambda: webbrowser.open("http://127.0.0.1:8000")
    ).start()

    # Start the FastAPI application using Uvicorn.
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=False
    )
