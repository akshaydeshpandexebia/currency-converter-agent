from fastapi import FastAPI, Request, Form
# FastAPI: Used to create the web application and define API endpoints.
# Request: Contains information about the incoming browser request.
# Form: Extracts values submitted through an HTML form.

from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
# Jinja2Templates allows FastAPI to render HTML templates & allows Python variables to be passed into HTML.

from main import ask_agent


# Initialize FastAPI application
app = FastAPI(
    title="Currency Converter Agent"
)
# The app object represents FastAPI application.
# Uvicorn will use this object to start the web server.

# Configure HTML templates directory
templates = Jinja2Templates(
    directory="templates"   #Specifies the folder containing HTML templates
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
    question: str = Form(...)    #extracts the value of the HTML form field whose name is "question"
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
        answer = ask_agent(question)        # ask_agent() is imported from main.py.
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

    except Exception:
# If Groq, Frankfurter API or the agent encounters an unexpected error, the application should
# return a readable message instead of a traceback.
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "answer": None,
                "error": "Something went wrong while processing your request. Please try again.",
                "question": question
            }
        )