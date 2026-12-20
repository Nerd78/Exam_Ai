from langchain_core.documents import Document
from typing import List
import os


def enrich_metadata(
    docs: List[Document],
    source_path: str
) -> List[Document]:

    for idx, doc in enumerate(docs):
        doc.metadata.update({
            "source": os.path.basename(source_path),
            "ingestion_id": idx,
            "type": "raw_ingestion"
        })

    return docs
