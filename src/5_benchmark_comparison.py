"""
Step 5: Benchmark Comparison between Flat RAG and Graph RAG
"""

import json
import importlib.util
import os
import re
import time
from typing import List, Dict
from datetime import datetime
import pandas as pd


def tokenize(text: str) -> set[str]:
    return set(part.lower() for part in re.findall(r"[a-zA-Z0-9]+", text))


def overlap_ratio(left: str, right: str) -> float:
    left_tokens = tokenize(left)
    right_tokens = tokenize(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens)


def load_rag_classes():
    module_path = os.path.join(os.path.dirname(__file__), "4_rag_systems.py")
    spec = importlib.util.spec_from_file_location("rag_systems_step", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FlatRAGSystem, module.GraphRAGSystem

# Benchmark questions
BENCHMARK_QUESTIONS = [
    # Basic questions
    "Who founded Apple?",
    "What is Microsoft's main business?",
    "When was Google founded?",
    "What does Amazon do?",
    "What is Meta famous for?",
    
    # Relationship questions
    "Which companies compete with Google?",
    "What are the subsidiaries of Meta?",
    "Who are the main competitors of Microsoft?",
    "What technologies does Apple use?",
    "Which company acquired Instagram?",
    
    # Complex reasoning
    "Compare the founding years of Apple, Microsoft, and Google",
    "What is the relationship between Facebook and Meta?",
    "Which tech giants have AI divisions?",
    "What are the main products of the five largest tech companies?",
    "How are tech companies like Apple and Google related?",
    
    # Opinion/Analysis questions (to test hallucination)
    "Why is Microsoft better than Apple?",
    "Which company has the best technology?",
    "Rate the companies by innovation",
    "What is the most important tech company?",
    "Which company will dominate the future?",
]

class RAGComparison:
    """Compare FlatRAG and GraphRAG systems"""
    
    def __init__(self):
        self.results = {
            'FlatRAG': [],
            'GraphRAG': [],
            'comparison': []
        }
    
    def evaluate_answer(self, question: str, answer: str, context: str, system: str) -> Dict:
        """Evaluate an answer using uncertainty, relevance, and grounding heuristics."""
        
        # Check for hallucination indicators
        hallucination_indicators = [
            "i don't have enough information",
            "i'm not sure",
            "i don't know",
            "the context doesn't mention",
            "i cannot determine",
            "no information available"
        ]
        
        is_uncertain = any(indicator in answer.lower() for indicator in hallucination_indicators)
        question_overlap = overlap_ratio(question, answer)
        context_overlap = overlap_ratio(answer, context)
        context_relevance = overlap_ratio(question, context)
        
        # Check answer length
        answer_length = len(answer.split())
        
        contains_opinion_language = any(
            opinion_word in answer.lower()
            for opinion_word in ["i think", "probably", "maybe", "i believe"]
        )
        is_grounded = context_overlap >= 0.35 and context_relevance >= 0.15
        is_relevant = question_overlap >= 0.30
        is_factual = (not is_uncertain) and is_grounded and is_relevant and (not contains_opinion_language)
        
        return {
            'question': question,
            'system': system,
            'answer': answer,
            'is_uncertain': is_uncertain,
            'answer_length': answer_length,
            'is_grounded': is_grounded,
            'is_relevant': is_relevant,
            'is_factual': is_factual,
            'question_overlap': question_overlap,
            'context_overlap': context_overlap,
            'timestamp': datetime.now().isoformat()
        }
    
    def run_comparison(self, flat_rag, graph_rag, questions: List[str] = None) -> pd.DataFrame:
        """Run comparison on benchmark questions"""
        
        if questions is None:
            questions = BENCHMARK_QUESTIONS
        
        print(f"\nRunning benchmark on {len(questions)} questions...")
        print("=" * 80)
        
        comparison_results = []
        
        for i, question in enumerate(questions, 1):
            print(f"\n[{i}/{len(questions)}] Question: {question}")
            
            # FlatRAG query
            print("  Querying FlatRAG...", end="", flush=True)
            try:
                flat_result = flat_rag.answer_query(question)
                print(" ✓")
                flat_eval = self.evaluate_answer(question, flat_result.answer, flat_result.context, "FlatRAG")
            except Exception as e:
                print(f" ✗ Error: {e}")
                flat_result = None
                flat_eval = None
            
            # GraphRAG query
            print("  Querying GraphRAG...", end="", flush=True)
            try:
                graph_result = graph_rag.answer_query(question)
                print(" ✓")
                graph_eval = self.evaluate_answer(question, graph_result.answer, graph_result.context, "GraphRAG")
            except Exception as e:
                print(f" ✗ Error: {e}")
                graph_result = None
                graph_eval = None
            
            # Compare
            if flat_result and graph_result:
                comparison = {
                    'question': question,
                    'flat_answer': flat_result.answer[:200],
                    'graph_answer': graph_result.answer[:200],
                    'flat_uncertain': flat_eval['is_uncertain'],
                    'graph_uncertain': graph_eval['is_uncertain'],
                    'flat_tokens': flat_result.tokens_used,
                    'graph_tokens': graph_result.tokens_used,
                    'flat_time': flat_result.response_time,
                    'graph_time': graph_result.response_time,
                    'flat_grounded': flat_eval['is_grounded'],
                    'graph_grounded': graph_eval['is_grounded'],
                    'flat_relevant': flat_eval['is_relevant'],
                    'graph_relevant': graph_eval['is_relevant'],
                    'flat_factual': flat_eval['is_factual'],
                    'graph_factual': graph_eval['is_factual'],
                    'flat_length': flat_eval['answer_length'],
                    'graph_length': graph_eval['answer_length'],
                }
                
                # Detect hallucinations and unsupported confidence.
                if (not flat_eval['is_factual']) and graph_eval['is_factual']:
                    comparison['hallucination_note'] = "FlatRAG unsupported, GraphRAG grounded"
                elif (not graph_eval['is_factual']) and flat_eval['is_factual']:
                    comparison['hallucination_note'] = "GraphRAG unsupported, FlatRAG grounded"
                elif flat_eval['is_uncertain'] and not graph_eval['is_uncertain']:
                    comparison['hallucination_note'] = "FlatRAG uncertain, GraphRAG has answer"
                elif graph_eval['is_uncertain'] and not flat_eval['is_uncertain']:
                    comparison['hallucination_note'] = "GraphRAG uncertain, FlatRAG has answer"
                else:
                    comparison['hallucination_note'] = "Both provide answers" if not flat_eval['is_uncertain'] else "Both uncertain"
                
                comparison_results.append(comparison)
                
                # Print comparison
                print(f"  FlatRAG:  {flat_eval['answer_length']} words, {flat_result.tokens_used} tokens, {flat_result.response_time:.2f}s")
                print(f"  GraphRAG: {graph_eval['answer_length']} words, {graph_result.tokens_used} tokens, {graph_result.response_time:.2f}s")
                print(f"  Note: {comparison['hallucination_note']}")
        
        df = pd.DataFrame(comparison_results)
        return df
    
    def save_results(self, df: pd.DataFrame, output_dir: str = "results"):
        """Save comparison results"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save as CSV
        csv_path = os.path.join(output_dir, "benchmark_comparison.csv")
        df.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"\n✓ Saved comparison to {csv_path}")
        
        # Save summary statistics
        summary = {
            'total_questions': int(len(df)),
            'flat_avg_tokens': float(df['flat_tokens'].mean()),
            'graph_avg_tokens': float(df['graph_tokens'].mean()),
            'flat_avg_time': float(df['flat_time'].mean()),
            'graph_avg_time': float(df['graph_time'].mean()),
            'flat_uncertain_count': int(df['flat_uncertain'].sum()),
            'graph_uncertain_count': int(df['graph_uncertain'].sum()),
            'flat_grounded_count': int(df['flat_grounded'].sum()),
            'graph_grounded_count': int(df['graph_grounded'].sum()),
            'flat_factual_count': int(df['flat_factual'].sum()),
            'graph_factual_count': int(df['graph_factual'].sum()),
        }
        
        summary_path = os.path.join(output_dir, "benchmark_summary.json")
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        print(f"✓ Saved summary to {summary_path}")
        
        # Generate comparison table
        comparison_html = df.to_html(index=False)
        html_path = os.path.join(output_dir, "benchmark_comparison.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(f"""
<html>
<head>
    <title>FlatRAG vs GraphRAG Benchmark</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>FlatRAG vs GraphRAG Benchmark Comparison</h1>
    <h2>Summary Statistics</h2>
    <pre>{json.dumps(summary, indent=2)}</pre>
    <h2>Detailed Results</h2>
    {comparison_html}
</body>
</html>
""")
        print(f"✓ Saved HTML report to {html_path}")
        
        return summary

def main():
    """Main comparison function"""
    print("=" * 60)
    print("STEP 5: BENCHMARK COMPARISON")
    print("=" * 60)
    
    # Load systems
    try:
        FlatRAGSystem, GraphRAGSystem = load_rag_classes()
    except Exception:
        print("Error: Could not import RAG systems. Make sure step 4 is complete.")
        return None
    
    import json
    
    if not os.path.exists("data/raw_companies.json") or not os.path.exists("data/extracted_graph.json"):
        print("Error: Please run steps 1-2 first")
        return None
    
    with open("data/raw_companies.json", 'r', encoding='utf-8') as f:
        companies_data = json.load(f)
    
    with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    # Initialize systems
    print("\nInitializing systems...")
    try:
        flat_rag = FlatRAGSystem(companies_data)
        graph_rag = GraphRAGSystem(graph_data)
    except Exception as e:
        print(f"Error initializing systems: {e}")
        return None
    
    # Run comparison
    comparator = RAGComparison()
    df = comparator.run_comparison(flat_rag, graph_rag, BENCHMARK_QUESTIONS)
    
    # Save results
    summary = comparator.save_results(df)
    
    # Print summary
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)
    print(f"Total Questions: {summary['total_questions']}")
    print(f"\nToken Usage:")
    print(f"  FlatRAG avg:  {summary['flat_avg_tokens']:.0f} tokens")
    print(f"  GraphRAG avg: {summary['graph_avg_tokens']:.0f} tokens")
    print(f"\nResponse Time:")
    print(f"  FlatRAG avg:  {summary['flat_avg_time']:.2f}s")
    print(f"  GraphRAG avg: {summary['graph_avg_time']:.2f}s")
    print(f"\nAnswer Quality:")
    print(f"  FlatRAG uncertain: {summary['flat_uncertain_count']}")
    print(f"  GraphRAG uncertain: {summary['graph_uncertain_count']}")
    print(f"  FlatRAG factual: {summary['flat_factual_count']}")
    print(f"  GraphRAG factual: {summary['graph_factual_count']}")
    
    return df

if __name__ == "__main__":
    main()
