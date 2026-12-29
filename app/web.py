"""Web interface. Start it with: python -m app.web"""

import logging
import os
import threading
import webbrowser
from functools import lru_cache
from pathlib import Path
from typing import Annotated

import openai
import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from .agent import answer_question
from .database import (
    get_dataset_summary,
    initialise_database,
    require_database,
)
from .execution_logger import save_execution_record

logger = logging.getLogger(__name__)

# Local only: there is no sign-in, and every question uses the owner's key.
HOST = "127.0.0.1"
STATIC_DIR = Path(__file__).resolve().parent / "static"

NO_KEY_MESSAGE = (
    "No OpenAI key is set up. Add OPENAI_API_KEY to the .env file in the "
    "project folder, then ask again."
)

app = FastAPI(title="Customer Analytics AI Agent")


class Question(BaseModel):
    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=500
        ),
    ]
    previous_response_id: Annotated[
        str | None, StringConstraints(max_length=200)
    ] = None


class Answer(BaseModel):
    answer: str
    response_id: str
    # The exact tool results the answer was written from.
    evidence: list[dict]


@lru_cache
def create_client(api_key):
    return openai.OpenAI(api_key=api_key, timeout=60)


def get_client():
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise HTTPException(503, NO_KEY_MESSAGE)

    return create_client(api_key)


@app.get("/api/dataset")
def dataset():
    return get_dataset_summary()


# A plain "def": FastAPI runs it in a worker thread, so a slow model call
# does not block other requests.
@app.post("/api/ask")
def ask(body: Question, client=Depends(get_client)) -> Answer:
    try:
        result = answer_question(
            client, body.question, body.previous_response_id
        )
    except openai.OpenAIError as error:
        # The details can include account information, so they stay here.
        logger.exception("OpenAI request failed")
        raise HTTPException(502, describe_openai_error(error)) from error

    try:
        save_execution_record(body.question, result.text, result.metrics)
    except OSError:
        logger.exception("The execution log could not be written")

    if result.response_id is None or not result.text:
        raise HTTPException(
            502,
            "The agent could not finish that one. Try a narrower question.",
        )

    return Answer(
        answer=result.text,
        response_id=result.response_id,
        evidence=result.metrics.tool_results,
    )


def describe_openai_error(error):
    if isinstance(error, openai.AuthenticationError):
        return (
            "OpenAI rejected the key. Check OPENAI_API_KEY in the .env "
            "file, then restart the app."
        )

    if isinstance(error, openai.RateLimitError):
        return (
            "OpenAI is refusing requests because of a usage limit. Wait a "
            "minute, or check the account's credit."
        )

    if isinstance(error, openai.APIConnectionError):
        return (
            "OpenAI could not be reached. Check the internet connection "
            "and ask again."
        )

    return "OpenAI could not answer that request. Try asking again."


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={
            "Content-Security-Policy": "default-src 'self'",
            "Cache-Control": "no-cache",
        },
    )


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def main():
    logging.basicConfig(level=logging.WARNING)

    # Creates the demo data on first use and never changes an existing file.
    initialise_database()
    require_database()

    port = int(os.getenv("PORT", "8000"))
    url = f"http://{HOST}:{port}"
    print(f"Open {url} in your browser. Press Ctrl+C here to stop.")

    opener = threading.Timer(1, webbrowser.open, [url])
    opener.daemon = True
    opener.start()

    uvicorn.run(app, host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
