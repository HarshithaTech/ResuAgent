from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .routers import resume, admin

app = FastAPI(title="ResuAgent API - AI Career Roadmap & Job Description Matcher")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resume.router)
app.include_router(admin.router)

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "service": "ResuAgent API",
        "version": "2.0.0",
        "message": "AI Career Roadmap & Job Description Matcher API is running."
    }

@app.exception_handler(Exception)
async def debug_exception_handler(request: Request, exc: Exception):
    import traceback
    error_msg = traceback.format_exc()
    with open("server_error.log", "a") as f:
        f.write(f"🔥 SERVER ERROR:\n{error_msg}\n{'-'*20}\n")
    print(f"🔥 SERVER ERROR: {error_msg}", flush=True)
    return JSONResponse(
        status_code=500,
        content={"message": "Internal Server Error", "detail": str(exc)},
    )
