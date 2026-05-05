"""
Interactive Testing and Query Script
Allows running queries on both FlatRAG and GraphRAG systems
"""

import json
import importlib.util
import os
import sys
from typing import Optional
from datetime import datetime


def load_rag_classes():
    module_path = os.path.join(os.path.dirname(__file__), "4_rag_systems.py")
    spec = importlib.util.spec_from_file_location("rag_systems_step", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FlatRAGSystem, module.GraphRAGSystem

def load_systems():
    """Load both RAG systems"""
    try:
        FlatRAGSystem, GraphRAGSystem = load_rag_classes()
    except ImportError:
        print("Error: Could not import RAG systems. Please run the pipeline first.")
        return None, None
    
    # Load data
    if not os.path.exists("data/raw_companies.json") or not os.path.exists("data/extracted_graph.json"):
        print("Error: Data not found. Please run the pipeline first.")
        return None, None
    
    with open("data/raw_companies.json", 'r', encoding='utf-8') as f:
        companies_data = json.load(f)
    
    with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    print("Loading FlatRAG system...")
    flat_rag = FlatRAGSystem(companies_data)
    
    print("Loading GraphRAG system...")
    graph_rag = GraphRAGSystem(graph_data)
    
    return flat_rag, graph_rag

def compare_answers(question: str, flat_rag, graph_rag):
    """Compare answers from both systems"""
    
    print(f"\n{'='*80}")
    print(f"Question: {question}")
    print(f"{'='*80}\n")
    
    # Get FlatRAG answer
    print("Querying FlatRAG...", end="", flush=True)
    try:
        flat_result = flat_rag.answer_query(question)
        print(" ✓")
        print(f"FlatRAG Answer:")
        print(f"  {flat_result.answer}")
        print(f"  Tokens: {flat_result.tokens_used}, Time: {flat_result.response_time:.2f}s\n")
    except Exception as e:
        print(f" ✗ Error: {e}")
        flat_result = None
    
    # Get GraphRAG answer
    print("Querying GraphRAG...", end="", flush=True)
    try:
        graph_result = graph_rag.answer_query(question)
        print(" ✓")
        print(f"GraphRAG Answer:")
        print(f"  {graph_result.answer}")
        print(f"  Tokens: {graph_result.tokens_used}, Time: {graph_result.response_time:.2f}s\n")
    except Exception as e:
        print(f" ✗ Error: {e}")
        graph_result = None
    
    # Comparison
    if flat_result and graph_result:
        print("Comparison:")
        print(f"  Token efficiency: GraphRAG uses {abs((graph_result.tokens_used - flat_result.tokens_used) / flat_result.tokens_used * 100):.1f}% " +
              ("less" if graph_result.tokens_used < flat_result.tokens_used else "more") + " tokens")
        print(f"  Speed: GraphRAG is {abs((graph_result.response_time - flat_result.response_time) / flat_result.response_time * 100):.1f}% " +
              ("faster" if graph_result.response_time < flat_result.response_time else "slower"))
        
        # Uncertainty detection
        flat_uncertain = any(marker in flat_result.answer.lower() 
                           for marker in ["i don't know", "i'm not sure", "no information"])
        graph_uncertain = any(marker in graph_result.answer.lower() 
                            for marker in ["i don't know", "i'm not sure", "no information"])
        
        if flat_uncertain and not graph_uncertain:
            print(f"  ⚠ GraphRAG avoided uncertainty while FlatRAG couldn't answer!")
        elif graph_uncertain and not flat_uncertain:
            print(f"  ⚠ FlatRAG more confident than GraphRAG")
        else:
            print(f"  Both systems provided similar confidence levels")

def interactive_mode(flat_rag, graph_rag):
    """Interactive query mode"""
    
    print("\n" + "="*80)
    print("INTERACTIVE QUERY MODE")
    print("="*80)
    print("Ask questions about tech companies.")
    print("Type 'quit' to exit, 'help' for options\n")
    
    while True:
        question = input("Your question: ").strip()
        
        if question.lower() == 'quit':
            print("Goodbye!")
            break
        elif question.lower() == 'help':
            print("""
Options:
  - Ask any question about tech companies (e.g., "Who founded Google?")
  - 'compare' - Run side-by-side comparison
  - 'quit' - Exit
""")
        elif question.lower() == 'compare':
            # Show example comparison
            example_q = "What is the relationship between Google and its parent company?"
            compare_answers(example_q, flat_rag, graph_rag)
        elif question:
            compare_answers(question, flat_rag, graph_rag)

def run_demo_queries():
    """Run demo queries"""
    
    demo_questions = [
        "What is Apple's main business?",
        "How are Microsoft and Google competing?",
        "What major acquisitions has Meta made?",
    ]
    
    flat_rag, graph_rag = load_systems()
    if not flat_rag or not graph_rag:
        return
    
    for question in demo_questions:
        compare_answers(question, flat_rag, graph_rag)

def main():
    """Main interactive script"""
    
    print("="*80)
    print("GraphRAG - Interactive Query System")
    print("="*80)
    
    # Load systems
    flat_rag, graph_rag = load_systems()
    
    if not flat_rag or not graph_rag:
        print("Failed to load systems.")
        return
    
    print("\nSystems loaded successfully!")
    print("\nOptions:")
    print("1. Interactive mode (ask questions)")
    print("2. Run demo comparison")
    print("3. Exit")
    
    choice = input("\nSelect option (1-3): ").strip()
    
    if choice == '1':
        interactive_mode(flat_rag, graph_rag)
    elif choice == '2':
        run_demo_queries()
    else:
        print("Goodbye!")

if __name__ == "__main__":
    main()
