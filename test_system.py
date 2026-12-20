"""Test script for paper generation system."""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app.llm.ollama_connector import OllamaConnector, OllamaConfig
from backend.app.storage.vector_store import load_vectorstore
from backend.app.models import (
    PaperConfig,
    WeightageConfig,
    DifficultyWeightage,
    QuestionType,
    DifficultyLevel
)
from backend.app.generation import PaperBuilder


def test_ollama_connection():
    """Test Ollama is running."""
    print("=" * 60)
    print("TEST 1: Ollama Connection")
    print("=" * 60)
    
    try:
        config = OllamaConfig(model_name="phi")  # Use available model
        ollama = OllamaConnector(config)
        models = ollama.list_models()
        print(f"✓ Connected to Ollama")
        print(f"✓ Available models: {models}")
        return ollama
    except Exception as e:
        print(f"✗ Failed to connect to Ollama: {str(e)}")
        print("  Make sure Ollama is running: ollama serve")
        return None


def test_vectorstore():
    """Test FAISS vectorstore."""
    print("\n" + "=" * 60)
    print("TEST 2: Vector Store")
    print("=" * 60)
    
    try:
        vectorstore = load_vectorstore()
        print(f"✓ Loaded vectorstore")
        
        # Try a simple search
        docs = vectorstore.similarity_search("test topic", k=2)
        print(f"✓ Retrieved {len(docs)} documents")
        if docs:
            print(f"  Sample: {docs[0].page_content[:100]}...")
        return vectorstore
    except Exception as e:
        print(f"✗ Failed to load vectorstore: {str(e)}")
        return None


def test_paper_config():
    """Test PaperConfig model."""
    print("\n" + "=" * 60)
    print("TEST 3: Paper Configuration")
    print("=" * 60)
    
    try:
        config = PaperConfig(
            paper_name="Test Paper",
            total_questions=5,  # Small number for testing
            total_marks=15,
            duration_minutes=30,
            passing_marks=7,
            question_type_weightage=WeightageConfig(
                long_answer_percentage=40,
                short_answer_percentage=40,
                mcq_percentage=20
            ),
            difficulty_weightage=DifficultyWeightage(
                easy_percentage=40,
                medium_percentage=40,
                hard_percentage=20
            ),
            topics=["general knowledge", "science"]
        )
        print(f"✓ Paper config created:")
        print(f"  - Questions: {config.total_questions}")
        print(f"  - Total marks: {config.total_marks}")
        print(f"  - Duration: {config.duration_minutes} minutes")
        print(f"  - Long answer: {config.question_type_weightage.long_answer_percentage}%")
        print(f"  - Short answer: {config.question_type_weightage.short_answer_percentage}%")
        print(f"  - MCQ: {config.question_type_weightage.mcq_percentage}%")
        return config
    except Exception as e:
        print(f"✗ Failed to create config: {str(e)}")
        return None


def test_question_generation(ollama, vectorstore, config):
    """Test question generation."""
    print("\n" + "=" * 60)
    print("TEST 4: Question Generation (Individual)")
    print("=" * 60)
    
    if not ollama or not vectorstore:
        print("✗ Skipping - Ollama or vectorstore not available")
        return False
    
    try:
        from backend.app.generation import MCQGenerator
        
        gen = MCQGenerator(ollama)
        
        # Use actual topics from config to search vector store
        topic = config.topics[0] if config.topics else "science"
        
        # Retrieve relevant context from vector store
        docs = vectorstore.similarity_search(topic, k=2)
        context = "\n".join([doc.page_content for doc in docs])
        
        if not context:
            context = f"Content about {topic} for educational purposes."
        
        print(f"Generating single MCQ question about '{topic}'...")
        question = gen.generate(
            topic=topic,
            context=context,
            difficulty=DifficultyLevel.EASY,
            marks=1
        )
        
        print(f"✓ Generated question:")
        print(f"  ID: {question.id}")
        print(f"  Type: {question.question_type.value}")
        print(f"  Difficulty: {question.difficulty.value}")
        print(f"  Question: {question.question_text}")
        print(f"  Marks: {question.marks}")
        if question.options:
            print(f"  Options: {len(question.options)}")
        return True
    except Exception as e:
        print(f"✗ Failed to generate question: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_paper_generation(ollama, vectorstore, config):
    """Test full paper generation."""
    print("\n" + "=" * 60)
    print("TEST 5: Full Paper Generation")
    print("=" * 60)
    
    if not ollama or not vectorstore:
        print("✗ Skipping - Ollama or vectorstore not available")
        return False
    
    try:
        builder = PaperBuilder(ollama, vectorstore)
        
        print(f"Generating paper with {config.total_questions} questions...")
        print("This may take a few minutes...")
        
        paper = builder.generate_paper(config, num_retrieval_results=2)
        
        print(f"✓ Paper generated successfully:")
        print(f"  Paper ID: {paper.id}")
        print(f"  Total questions: {len(paper.questions)}")
        print(f"  Total marks: {sum(q.marks for q in paper.questions)}")
        print(f"\n  Questions breakdown:")
        
        for qtype in QuestionType:
            count = len(paper.get_questions_by_type(qtype))
            if count > 0:
                print(f"    - {qtype.value}: {count}")
        
        print(f"\n  Difficulty breakdown:")
        for diff in DifficultyLevel:
            count = len(paper.get_questions_by_difficulty(diff))
            if count > 0:
                print(f"    - {diff.value}: {count}")
        
        # Show sample questions
        print(f"\n  Sample questions:")
        for i, q in enumerate(paper.questions[:2], 1):
            print(f"    {i}. {q.question_text[:60]}...")
        
        return paper
    except Exception as e:
        print(f"✗ Failed to generate paper: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 15 + "ExamAI System - Test Suite" + " " * 17 + "║")
    print("╚" + "═" * 58 + "╝")
    
    # Test 1: Ollama
    ollama = test_ollama_connection()
    
    # Test 2: Vectorstore
    vectorstore = test_vectorstore()
    
    # Test 3: Config
    config = test_paper_config()
    
    # Test 4: Individual question generation
    if ollama and vectorstore:
        test_question_generation(ollama, vectorstore, config)
    
    # Test 5: Full paper generation
    if ollama and vectorstore and config:
        paper = test_paper_generation(ollama, vectorstore, config)
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETE")
    print("=" * 60)
    print("\nNext steps:")
    print("1. If all tests passed → Run: python test_system.py")
    print("2. Build Evaluation Module for answer checking")
    print("3. Build Chat Module for RAG conversations")
    print("4. Build Google Forms Exporter")


if __name__ == "__main__":
    main()
