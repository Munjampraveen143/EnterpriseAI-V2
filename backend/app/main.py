
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    UploadFile,
    File
)
from fastapi.security import OAuth2PasswordRequestForm

from .database import (
    initialize_database,
    get_connection
)

from .schemas import (
    RegisterRequest,
    QuestionRequest
)

from .auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

from .ollama import check_ollama

from .vectorstore import (
    initialize_qdrant,
    store_document,
    list_documents,
    get_document,
    delete_document
)

from .documents import (
    extract_text,
    chunk_text
)

from .graph import run_agent


app = FastAPI(
    title="EnterpriseAI V2",
    description="LangGraph + Qdrant + Ollama Intelligence Platform",
    version="2.0.0"
)


@app.on_event("startup")
def startup():
    initialize_database()
    initialize_qdrant()


@app.get("/")
def home():
    return {
        "application": "EnterpriseAI V2",
        "status": "running"
    }


@app.get("/health")
def health():
    try:
        ollama = check_ollama()

        return {
            "api": "running",
            "ollama": "connected",
            "models": [
                model["name"]
                for model in ollama.get("models", [])
            ]
        }

    except Exception as error:
        raise HTTPException(
            503,
            f"Ollama unavailable: {error}"
        )


# USER REGISTRATION

@app.post("/auth/register")
def register(request: RegisterRequest):

    if len(request.password) < 12:
        raise HTTPException(
            400,
            "Password must have at least 12 characters"
        )

    with get_connection() as db:

        existing = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (request.email,)
        ).fetchone()

        if existing:
            raise HTTPException(
                409,
                "Email already registered"
            )

        cursor = db.execute(
            """
            INSERT INTO users(email, hashed_password)
            VALUES (?, ?)
            """,
            (
                request.email,
                hash_password(request.password)
            )
        )

        db.commit()

        return {
            "message": "Registration successful",
            "user_id": cursor.lastrowid
        }


# USER LOGIN

@app.post("/auth/login")
def login(
    form: OAuth2PasswordRequestForm = Depends()
):

    with get_connection() as db:

        user = db.execute(
            """
            SELECT id, email, hashed_password, is_active
            FROM users
            WHERE email = ?
            """,
            (form.username,)
        ).fetchone()

    if (
        not user
        or not verify_password(
            form.password,
            user["hashed_password"]
        )
        or not user["is_active"]
    ):
        raise HTTPException(
            401,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_access_token(user["id"])

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# CURRENT USER

@app.get("/auth/me")
def current_user(user=Depends(get_current_user)):
    return user


# UPLOAD DOCUMENT

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    user=Depends(get_current_user)
):

    allowed = [
        ".pdf",
        ".docx",
        ".txt",
        ".md",
        ".csv"
    ]

    filename = file.filename or "document.txt"

    extension = (
        "." + filename.rsplit(".", 1)[-1].lower()
        if "." in filename
        else ""
    )

    if extension not in allowed:
        raise HTTPException(
            400,
            "Unsupported file format"
        )

    content = await file.read(
        20 * 1024 * 1024 + 1
    )

    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(
            413,
            "Maximum upload size is 20 MB"
        )

    try:
        text = extract_text(filename, content)
        chunks = chunk_text(text)

        if not chunks:
            raise ValueError("No readable text found")

        count = store_document(
            user_id=user["id"],
            filename=filename,
            chunks=chunks
        )

        return {
            "filename": filename,
            "chunks_indexed": count,
            "status": "success"
        }

    except Exception as error:
        raise HTTPException(
            400,
            str(error)
        )


# LIST SHARED DOCUMENTS

@app.get("/documents")
def get_documents(
    user=Depends(get_current_user)
):
    try:
        return {
            "documents": list_documents()
        }

    except Exception:
        raise HTTPException(
            500,
            "Could not load documents"
        )


# PREVIEW DOCUMENT

@app.get("/documents/{document_id}")
def preview_document(
    document_id: str,
    user=Depends(get_current_user)
):
    try:
        document = get_document(document_id)

        if not document:
            raise HTTPException(
                404,
                "Document not found"
            )

        return document

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            500,
            "Could not preview document"
        )


# DELETE DOCUMENT

@app.delete("/documents/{document_id}")
def remove_document(
    document_id: str,
    user=Depends(get_current_user)
):
    try:
        result = delete_document(
            document_id=document_id,
            requested_by=user["id"]
        )

        if result["reason"] == "not_found":
            raise HTTPException(
                404,
                "Document not found"
            )

        if result["reason"] == "forbidden":
            raise HTTPException(
                403,
                "Only the original uploader can delete this document"
            )

        return {
            "message": "Document deleted successfully",
            "chunks_deleted": result["chunks_deleted"]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            500,
            "Could not delete document"
        )


# AGENTIC AI QUESTION ANSWERING

@app.post("/ask")
def ask_question(
    request: QuestionRequest,
    user=Depends(get_current_user)
):
    try:
        result = run_agent(
            user_id=user["id"],
            question=request.question
        )

        return {
            "user": user["email"],
            "answer": result.get("answer"),
            "sources": result.get("sources", []),
            "generated_sql": result.get("generated_sql"),
            "sales_context": result.get("sales_context")
        }

    except Exception as error:
        raise HTTPException(
            500,
            str(error)
        )
