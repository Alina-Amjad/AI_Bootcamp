import os
from typing import Optional
from service import ServiceError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from service import (
    ServiceError,
    TicketResult,
    analyze_ticket,
    build_messages,
    mock_reply,
)

app = FastAPI(title="BMW Helpdesk Ticket API")


class TicketRequest(BaseModel):
    ticket: str = Field(..., min_length=1, max_length=1000)
    version: Optional[str] = None
    mode: Optional[str] = None


@app.post("/analyze", response_model=TicketResult)
def analyze_endpoint(payload: TicketRequest) -> TicketResult:
    cleaned = payload.ticket.strip()
    if not cleaned:
        raise HTTPException(
            status_code=422,
            detail="Whenever you're ready, share a few words about the ticket and I'll gladly help sort it out.",
        )

    selected_mode = payload.mode or os.getenv("LLM_MODE", "mock")
    selected_version = payload.version or os.getenv("PROMPT_VERSION", "v2")

    try:
        return analyze_ticket(
            cleaned,
            version=selected_version,
            mode=selected_mode,
        )
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="I couldn't quite read that entry as written—sharing a short text note (up to 1,000 characters) works best.",
        )
    except ServiceError:
        raise HTTPException(
            status_code=502,
            detail="I ran into a little snag while reviewing that ticket. Please give it another try in a moment.",
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Something got tangled up while putting that summary together. Please try again shortly.",
        )