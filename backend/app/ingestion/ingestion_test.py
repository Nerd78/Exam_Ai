from backend.app.ingestion.dispatcher import load_document

if __name__ == "__main__":
    path = r"backend/app/ingestion/volume1.pdf"    # change this

    documents = load_document(path)

    print("Total documents loaded:", len(documents))
    print("\n--- First Document Preview ---\n")
    print(documents[0].page_content[:500])
    print("\nMetadata:", documents[0].metadata)
