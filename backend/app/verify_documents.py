
from backend.app.vectorstore import (
    list_documents,
    retrieve_document_chunks
)

print("\n========== DOCUMENT INVENTORY ==========\n")

documents = list_documents()

for document in documents:
    document_id = document["document_id"]
    filename = document["filename"]

    chunks = retrieve_document_chunks(document_id)

    print("Filename:", filename)
    print("Document ID:", document_id)
    print("Chunk count:", len(chunks))

    if filename.lower() == "sree.pdf":
        full_text = "\n".join(
            chunk.get("text", "")
            for chunk in chunks
        )

        print("\nJAYASREE SEARCH:")
        print("Name found:", "Jayasree" in full_text.lower())

        for keyword in [
            "education",
            "Jaya Prakash",
            "8.2",
            "Hyderabad"
        ]:
            print(
                f"{keyword}:",
                keyword.lower() in full_text.lower()
            )

        print("\nDOCUMENT TEXT:\n")
        print(full_text[:5000])

    print("\n" + "=" * 50)

print("\nInventory check completed.")
