
import os
import uuid
from datetime import datetime, timezone

from qdrant_client import QdrantClient, models
from qdrant_client.models import Distance, VectorParams

from .ollama import generate_embedding


# =====================================================
# CONFIGURATION
# =====================================================

COLLECTION = "enterprise_documents"
VECTOR_SIZE = 768
COMPANY_ID = "default"

QDRANT_PATH = os.path.abspath("./data/qdrant")

os.makedirs(QDRANT_PATH, exist_ok=True)


# =====================================================
# QDRANT CLIENT
# =====================================================

client = QdrantClient(path=QDRANT_PATH)


# =====================================================
# HELPERS
# =====================================================

def safe_chunk_index(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def safe_score(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def get_company_id(company_id=None):
    return company_id or COMPANY_ID


def get_embedding(text):
    """Generate one embedding using the existing Ollama function."""

    result = generate_embedding([text])

    if not result or not result[0]:
        raise ValueError("Ollama returned an empty embedding.")

    vector = result[0]

    if len(vector) != VECTOR_SIZE:
        raise ValueError(
            f"Embedding dimension mismatch: "
            f"expected {VECTOR_SIZE}, got {len(vector)}"
        )

    return vector


# =====================================================
# INITIALIZE QDRANT
# =====================================================

def initialize_qdrant():

    if client.collection_exists(COLLECTION):
        return

    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(
            size=VECTOR_SIZE,
            distance=Distance.COSINE
        )
    )


# =====================================================
# SCROLL DOCUMENT POINTS
# =====================================================

def _scroll_document_points(document_id):

    if not document_id:
        return []

    if not client.collection_exists(COLLECTION):
        return []

    points = []
    offset = None

    while True:

        batch, next_offset = client.scroll(
            collection_name=COLLECTION,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(
                            value=str(document_id)
                        )
                    )
                ]
            ),
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        points.extend(batch)

        if next_offset is None:
            break

        offset = next_offset

    points.sort(
        key=lambda point: safe_chunk_index(
            (point.payload or {}).get("chunk_index")
        )
    )

    return points


# =====================================================
# STORE DOCUMENT
# =====================================================

def store_document(
    filename,
    chunks,
    uploaded_by,
    department=None,
    document_type=None,
    version=None,
    company_id=None
):

    initialize_qdrant()

    document_id = str(uuid.uuid4())

    company_id = get_company_id(company_id)

    uploaded_at = datetime.now(
        timezone.utc
    ).isoformat()

    points = []

    for index, chunk in enumerate(chunks):

        if isinstance(chunk, dict):
            text = chunk.get("text", "")
        else:
            text = str(chunk)

        text = text.strip()

        if not text:
            continue

        vector = get_embedding(text)

        payload = {
            "document_id": document_id,
            "company_id": company_id,
            "filename": filename,
            "uploaded_by": str(uploaded_by),
            "uploaded_at": uploaded_at,
            "department": department,
            "document_type": document_type,
            "version": version,
            "chunk_index": index,
            "text": text
        }

        points.append(
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload
            )
        )

    if not points:
        raise ValueError(
            "No valid document chunks could be embedded."
        )

    client.upsert(
        collection_name=COLLECTION,
        points=points,
        wait=True
    )

    return {
        "document_id": document_id,
        "filename": filename,
        "chunks_stored": len(points),
        "uploaded_by": str(uploaded_by),
        "uploaded_at": uploaded_at,
        "company_id": company_id
    }


# =====================================================
# SEMANTIC RETRIEVAL
# =====================================================

def retrieve_documents(
    user_id=None,
    query=None,
    limit=6,
    company_id=None
):

    if not query:
        return []

    initialize_qdrant()

    company_id = get_company_id(company_id)

    query_vector = get_embedding(query)

    response = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        query_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="company_id",
                    match=models.MatchValue(
                        value=company_id
                    )
                )
            ]
        ),
        limit=limit,
        with_payload=True
    )

    documents = []

    for point in response.points:

        payload = point.payload or {}

        documents.append({
            "document_id": payload.get("document_id"),
            "filename": payload.get("filename", "Unknown"),
            "uploaded_by": payload.get("uploaded_by"),
            "uploaded_at": payload.get("uploaded_at"),
            "department": payload.get("department"),
            "document_type": payload.get("document_type"),
            "version": payload.get("version"),
            "chunk_index": safe_chunk_index(
                payload.get("chunk_index")
            ),
            "text": payload.get("text", ""),
            "score": safe_score(point.score)
        })

    return documents


# =====================================================
# RETRIEVE COMPLETE DOCUMENT
# =====================================================

def retrieve_document_chunks(document_id):

    points = _scroll_document_points(document_id)

    documents = []

    for point in points:

        payload = point.payload or {}

        text = payload.get("text", "")

        if not text or not text.strip():
            continue

        documents.append({
            "document_id": payload.get("document_id"),
            "filename": payload.get("filename", "Unknown"),
            "uploaded_by": payload.get("uploaded_by"),
            "uploaded_at": payload.get("uploaded_at"),
            "department": payload.get("department"),
            "document_type": payload.get("document_type"),
            "version": payload.get("version"),
            "chunk_index": safe_chunk_index(
                payload.get("chunk_index")
            ),
            "text": text,
            "score": None
        })

    return documents


# =====================================================
# LIST DOCUMENTS
# =====================================================

def list_documents(company_id=None):

    if not client.collection_exists(COLLECTION):
        return []

    company_id = get_company_id(company_id)

    documents = {}
    offset = None

    while True:

        points, next_offset = client.scroll(
            collection_name=COLLECTION,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="company_id",
                        match=models.MatchValue(
                            value=company_id
                        )
                    )
                ]
            ),
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        for point in points:

            payload = point.payload or {}

            document_id = payload.get("document_id")

            if not document_id:
                continue

            if document_id not in documents:

                documents[document_id] = {
                    "document_id": document_id,
                    "filename": payload.get(
                        "filename",
                        "Unknown"
                    ),
                    "uploaded_by": payload.get("uploaded_by"),
                    "uploaded_at": payload.get("uploaded_at"),
                    "department": payload.get("department"),
                    "document_type": payload.get("document_type"),
                    "version": payload.get("version")
                }

        if next_offset is None:
            break

        offset = next_offset

    return list(documents.values())


# =====================================================
# GET DOCUMENT
# =====================================================

def get_document(document_id):

    chunks = retrieve_document_chunks(document_id)

    if not chunks:
        return None

    first = chunks[0]

    return {
        "document_id": document_id,
        "filename": first.get("filename"),
        "uploaded_by": first.get("uploaded_by"),
        "uploaded_at": first.get("uploaded_at"),
        "department": first.get("department"),
        "document_type": first.get("document_type"),
        "version": first.get("version"),
        "chunks": chunks,
        "chunk_count": len(chunks)
    }


# =====================================================
# DELETE DOCUMENT
# =====================================================

def delete_document(document_id, requested_by):

    if not document_id:
        return False

    points = _scroll_document_points(document_id)

    if not points:
        return False

    uploader = (
        (points[0].payload or {}).get("uploaded_by")
    )

    if str(uploader) != str(requested_by):
        raise PermissionError(
            "You can only delete documents uploaded by you."
        )

    client.delete(
        collection_name=COLLECTION,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(
                            value=str(document_id)
                        )
                    )
                ]
            )
        ),
        wait=True
    )

    remaining = _scroll_document_points(document_id)

    if remaining:
        raise RuntimeError(
            "Document deletion could not be verified."
        )

    return True
