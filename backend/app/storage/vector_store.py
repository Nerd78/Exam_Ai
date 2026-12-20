import os
from langchain_community.vectorstores import FAISS
from backend.app.processing.embedding import get_embeddings

FAISS_INDEX_PATH = "faiss_index"


def create_vectorstore(chunks):
    embeddings = get_embeddings()

    vectorstore = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    vectorstore.save_local(FAISS_INDEX_PATH)

    return vectorstore


def load_vectorstore():
    embeddings = get_embeddings()

    return FAISS.load_local(
        FAISS_INDEX_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )
