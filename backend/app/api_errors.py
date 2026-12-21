"""JSON errors for DungeonForge's generation endpoint."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.algorithms.validation import DungeonValidationError
from app.generators.pipeline import GenerationFailed

logger = logging.getLogger(__name__)


class FieldIssue(BaseModel):
    field: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    attempts: int | None = None
    issues: list[FieldIssue] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: ErrorDetail


ERROR_RESPONSES = {
    409: {"model": ErrorResponse, "description": "No dungeon found within the attempt limit"},
    422: {"model": ErrorResponse, "description": "Invalid request body or settings"},
    500: {"model": ErrorResponse, "description": "Internal generation error"},
}


def error_response(status: int, detail: ErrorDetail) -> JSONResponse:
    body = ErrorResponse(detail=detail)
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issues = []
        for error in exc.errors():
            location = error["loc"]
            if location and location[0] == "body":
                location = location[1:]
            field = ".".join(map(str, location)) or "body"
            if error["type"] == "json_invalid":
                field = "body"
            issues.append(FieldIssue(field=field, message=error["msg"]))
        return error_response(422, ErrorDetail(
            code="invalid_request",
            message="Check the request body and dungeon settings.",
            issues=issues,
        ))

    @app.exception_handler(GenerationFailed)
    async def generation_failed(request: Request, exc: GenerationFailed):
        return error_response(409, ErrorDetail(
            code="generation_failed",
            message="No dungeon found within the attempt limit. Try another seed or looser constraints.",
            attempts=len(exc.attempts),
        ))

    @app.exception_handler(DungeonValidationError)
    async def invalid_dungeon(request: Request, exc: DungeonValidationError):
        logger.exception("Generated dungeon failed validation", exc_info=exc)
        return error_response(500, ErrorDetail(
            code="invalid_dungeon",
            message="The generated dungeon failed internal validation.",
        ))

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception("Unexpected API error", exc_info=exc)
        return error_response(500, ErrorDetail(
            code="internal_error",
            message="An unexpected server error occurred.",
        ))
