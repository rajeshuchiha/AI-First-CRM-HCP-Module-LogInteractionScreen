from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.agent.graph import run_agent
from app.agent.tools import empty_interaction
from app.config import settings
from app.database import get_db, init_db
from app.models import CURRENT_INTERACTION_ID, InteractionRecord
from app.schemas import ChatMessage, ChatRequest, ChatResponse, InteractionResponse, InteractionState, UpdateInteractionRequest


app = FastAPI(title="AI CRM Interaction Logger")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def get_current_record(db: Session) -> InteractionRecord:
    record = db.get(InteractionRecord, CURRENT_INTERACTION_ID)
    if record is None:
        record = InteractionRecord(id=CURRENT_INTERACTION_ID, data=empty_interaction(), conversation=[])
        db.add(record)
        db.commit()
        db.refresh(record)
    return record


def serialize_record(record: InteractionRecord) -> InteractionResponse:
    return InteractionResponse(
        interaction=InteractionState.model_validate(record.data),
        conversation=[ChatMessage.model_validate(message) for message in record.conversation],
    )


@app.get("/interaction", response_model=InteractionResponse)
def read_interaction(db: Session = Depends(get_db)) -> InteractionResponse:
    return serialize_record(get_current_record(db))


@app.put("/interaction", response_model=InteractionResponse)
def update_interaction(payload: UpdateInteractionRequest, db: Session = Depends(get_db)) -> InteractionResponse:
    record = get_current_record(db)
    record.data = payload.interaction.model_dump(mode="json")
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_record(record)


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    record = get_current_record(db)
    conversation = list(record.conversation or [])

    try:
        result = run_agent(payload.message, record.data, conversation)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Agent processing failed: {exc}") from exc

    conversation.extend(
        [
            {"role": "user", "content": payload.message, "tool_name": None},
            {"role": "assistant", "content": result["response"], "tool_name": result["tool_name"]},
        ]
    )

    record.data = result["interaction"]
    record.conversation = conversation
    db.add(record)
    db.commit()
    db.refresh(record)

    return ChatResponse(
        message=result["response"],
        interaction=InteractionState.model_validate(record.data),
        conversation=[ChatMessage.model_validate(message) for message in record.conversation],
        tool_name=result["tool_name"],
    )

