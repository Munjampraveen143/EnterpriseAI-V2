
from backend.app.vectorstore import retrieve_document_chunks

DOCUMENT_ID = "b4740f9f-687a-41be-bfd7-f6916044f0e6"

chunks = retrieve_document_chunks(DOCUMENT_ID)

print("\nTOTAL CHUNKS:", len(chunks))

for index, chunk in enumerate(chunks, start=1):
    print(f"\n{'=' * 70}")
    print(f"CHUNK {index}")
    print("=" * 70)
    print(chunk)
