"""Example usage of the IndexPipeline."""

from backend.app.pipeline.index_pipeline import IndexPipeline, build_index_from_files, search_index


def example_build_index():
    """Example: Build index from documents."""
    file_paths = [
        "C:\\Users\\swaya\\OneDrive\\Desktop\\ExamAI\\backend\\app\\sample-local-pdf.pdf",
    ]
    # Build the index
    pipeline = build_index_from_files(file_paths)
    
    # Or use the class directly for more control
    # pipeline = IndexPipeline()
    # vectorstore = pipeline.run(file_paths)


def example_search_index():
    """Example: Search an existing index."""
    query = "how long is pdf?"
    
    results = search_index(query, k=5)
    
    print(f"Found {len(results)} results:")
    for i, doc in enumerate(results, 1):
        print(f"\n{i}. {doc.metadata.get('source', 'Unknown')}")
        print(f"   {doc.page_content[:200]}...")


def example_advanced_usage():
    """Example: Advanced usage with more control."""
    pipeline = IndexPipeline(index_path="custom_index")
    
    # Build index from initial files
    files = ["document1.pdf", "document2.pdf"]
    pipeline.run(files)
    
    # Later, add more documents
    new_files = ["document3.pdf"]
    pipeline.add_documents(new_files)
    
    # Search the combined index
    results = pipeline.query("search term", k=10)
    
    for doc in results:
        print(f"Score: {doc.metadata}")
        print(f"Content: {doc.page_content}\n")


if __name__ == "__main__":
    # Uncomment to run examples:
    example_build_index()
    example_search_index()
    #example_advanced_usage()
    pass
