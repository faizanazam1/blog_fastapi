import os

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from database import Base, engine
from routers import auth, comments, posts, users
from templating import templates

Base.metadata.create_all(bind=engine)

os.makedirs("media/profile_pics", exist_ok=True)

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/media", StaticFiles(directory="media"), name="media")

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(users.router)


@app.exception_handler(StarletteHTTPException)
def http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = exception.detail or "An error occurred. Please check your request and try again."
    if request.url.path.startswith("/api"):
        return JSONResponse(status_code=exception.status_code, content={"detail": message})
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": exception.status_code, "title": exception.status_code, "message": message},
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    code = status.HTTP_422_UNPROCESSABLE_CONTENT
    if request.url.path.startswith("/api"):
        errors = [{"loc": error["loc"], "msg": error["msg"]} for error in exception.errors()]
        return JSONResponse(status_code=code, content={"detail": errors})
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": code, "title": code, "message": "Invalid request. Please check your input and try again."},
        status_code=code,
    )
