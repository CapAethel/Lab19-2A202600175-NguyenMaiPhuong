"""
Standalone Demo and Quick Start
Demonstrates the GraphRAG system with sample data
"""

import json
import os
from datetime import datetime
from typing import List, Dict

def create_sample_data():
    """Create sample data for demonstration"""
    
    print("Creating sample tech company data...")
    
    sample_companies = [
        {
            "title": "Apple Inc.",
            "url": "https://en.wikipedia.org/wiki/Apple_Inc.",
            "content": "Apple Inc. is an American multinational technology company headquartered in Cupertino, California. Founded in 1976 by Steve Jobs, Steve Wozniak, and Ronald Wayne, it designs, develops, and sells consumer electronics, computer software, and online services. Its hardware products include the iPhone, iPad, Mac, Apple Watch, and Apple TV. Apple is the world's largest technology company by revenue.",
            "source": "Wikipedia"
        },
        {
            "title": "Microsoft",
            "url": "https://en.wikipedia.org/wiki/Microsoft",
            "content": "Microsoft Corporation is an American multinational technology corporation headquartered in Redmond, Washington. Founded in 1975 by Bill Gates and Paul Allen, it develops computer software, consumer electronics, personal computers, and related services. Its flagship products include the Windows operating system, Microsoft Office, and Azure cloud computing platform. Microsoft is one of the world's most valuable companies.",
            "source": "Wikipedia"
        },
        {
            "title": "Google",
            "url": "https://en.wikipedia.org/wiki/Google",
            "content": "Google LLC is an American multinational technology company headquartered in Mountain View, California. Founded in 1998 by Larry Page and Sergey Brin, it offers internet-related products and services including the Google search engine, Google Maps, Android, YouTube, and Google Cloud. Alphabet Inc. is Google's parent company, created in 2015.",
            "source": "Wikipedia"
        }
    ]
    
    os.makedirs("data", exist_ok=True)
    with open("data/raw_companies.json", "w", encoding="utf-8") as f:
        json.dump(sample_companies, f, ensure_ascii=False, indent=2)
    
    print(f"✓ Created sample data with {len(sample_companies)} companies")
    return sample_companies

def create_sample_graph():
    """Create sample knowledge graph"""
    
    print("Creating sample knowledge graph...")
    
    sample_graph = {
        "entities": [
            {"name": "Apple Inc.", "type": "company"},
            {"name": "Microsoft", "type": "company"},
            {"name": "Google", "type": "company"},
            {"name": "Alphabet Inc.", "type": "company"},
            {"name": "Steve Jobs", "type": "person"},
            {"name": "Bill Gates", "type": "person"},
            {"name": "Larry Page", "type": "person"},
            {"name": "iOS", "type": "technology"},
            {"name": "Windows", "type": "technology"},
            {"name": "Android", "type": "technology"},
            {"name": "iPhone", "type": "product"},
            {"name": "Office 365", "type": "product"},
            {"name": "Chrome", "type": "product"},
        ],
        "relations": [
            {"subject": "Apple Inc.", "relation": "founded_by", "object": "Steve Jobs", "source": "Apple Inc."},
            {"subject": "Microsoft", "relation": "founded_by", "object": "Bill Gates", "source": "Microsoft"},
            {"subject": "Google", "relation": "founded_by", "object": "Larry Page", "source": "Google"},
            {"subject": "Google", "relation": "parent_company", "object": "Alphabet Inc.", "source": "Google"},
            {"subject": "Apple Inc.", "relation": "produces", "object": "iPhone", "source": "Apple Inc."},
            {"subject": "Microsoft", "relation": "produces", "object": "Office 365", "source": "Microsoft"},
            {"subject": "Google", "relation": "produces", "object": "Chrome", "source": "Google"},
            {"subject": "Apple Inc.", "relation": "develops", "object": "iOS", "source": "Apple Inc."},
            {"subject": "Microsoft", "relation": "develops", "object": "Windows", "source": "Microsoft"},
            {"subject": "Google", "relation": "develops", "object": "Android", "source": "Google"},
            {"subject": "Apple Inc.", "relation": "competes_with", "object": "Microsoft", "source": "Apple Inc."},
            {"subject": "Microsoft", "relation": "competes_with", "object": "Google", "source": "Microsoft"},
            {"subject": "Google", "relation": "competes_with", "object": "Apple Inc.", "source": "Google"},
        ],
        "summary": {
            "total_entities": 13,
            "total_relations": 13,
            "sources": 3
        }
    }
    
    os.makedirs("data", exist_ok=True)
    with open("data/extracted_graph.json", "w", encoding="utf-8") as f:
        json.dump(sample_graph, f, ensure_ascii=False, indent=2)
    
    print(f"✓ Created sample graph with {sample_graph['summary']['total_entities']} entities and {sample_graph['summary']['total_relations']} relations")
    return sample_graph

def demonstrate_graph_traversal(graph: Dict):
    """Demonstrate graph traversal"""
    
    print("\n" + "="*80)
    print("GRAPH TRAVERSAL DEMONSTRATION")
    print("="*80)
    
    # Build index
    outgoing = {}
    for rel in graph['relations']:
        subject = rel['subject']
        if subject not in outgoing:
            outgoing[subject] = []
        outgoing[subject].append(rel)
    
    # Example traversals
    print("\n1. Apple's direct connections:")
    if "Apple Inc." in outgoing:
        for rel in outgoing["Apple Inc."]:
            print(f"   → {rel['subject']} --[{rel['relation']}]--> {rel['object']}")
    
    print("\n2. Competitors of Microsoft:")
    for rel in graph['relations']:
        if rel['subject'] == "Microsoft" and rel['relation'] == "competes_with":
            print(f"   → {rel['object']}")
    
    print("\n3. Product ecosystem:")
    for rel in graph['relations']:
        if rel['relation'] == "produces":
            print(f"   → {rel['subject']} produces {rel['object']}")

def create_sample_benchmark():
    """Create sample benchmark results"""
    
    print("Creating sample benchmark results...")
    
    sample_results = [
        {
            "question": "Who founded Apple?",
            "flat_answer": "Steve Jobs founded Apple in 1976",
            "graph_answer": "Steve Jobs founded Apple Inc. in 1976 with Steve Wozniak and Ronald Wayne",
            "flat_tokens": 150, "graph_tokens": 140,
            "flat_time": 0.45, "graph_time": 0.38,
            "flat_uncertain": False, "graph_uncertain": False,
            "flat_factual": True, "graph_factual": True,
            "flat_length": 10, "graph_length": 16,
            "hallucination_note": "Both provide accurate answers"
        },
        {
            "question": "What companies compete with each other?",
            "flat_answer": "Based on the provided context, Apple, Microsoft, and Google compete in various technology markets.",
            "graph_answer": "Apple competes with Microsoft and Google. Microsoft competes with Google and Apple. Google competes with Apple and Microsoft.",
            "flat_tokens": 180, "graph_tokens": 155,
            "flat_time": 0.52, "graph_time": 0.41,
            "flat_uncertain": False, "graph_uncertain": False,
            "flat_factual": True, "graph_factual": True,
            "flat_length": 12, "graph_length": 18,
            "hallucination_note": "GraphRAG provides clearer relationships"
        },
        {
            "question": "What is the parent company of Google?",
            "flat_answer": "Alphabet Inc. is Google's parent company",
            "graph_answer": "Alphabet Inc. is the parent company of Google, created in 2015",
            "flat_tokens": 120, "graph_tokens": 110,
            "flat_time": 0.38, "graph_time": 0.32,
            "flat_uncertain": False, "graph_uncertain": False,
            "flat_factual": True, "graph_factual": True,
            "flat_length": 8, "graph_length": 12,
            "hallucination_note": "Both accurate"
        }
    ]
    
    # Convert to DataFrame-like dict
    os.makedirs("results", exist_ok=True)
    with open("results/benchmark_comparison.csv", "w", encoding="utf-8") as f:
        # CSV header
        f.write(",".join(sample_results[0].keys()) + "\n")
        for row in sample_results:
            f.write(",".join(str(v) for v in row.values()) + "\n")
    
    with open("results/benchmark_comparison.json", "w", encoding="utf-8") as f:
        json.dump(sample_results, f, ensure_ascii=False, indent=2)
    
    print(f"✓ Created sample benchmark with {len(sample_results)} questions")
    return sample_results

def generate_sample_report():
    """Generate sample analysis report"""
    
    print("Generating sample analysis report...")
    
    report = """# GraphRAG vs FlatRAG Analysis Report - Sample

## Executive Summary

This sample report demonstrates the GraphRAG system's capabilities for comparing knowledge graph-based retrieval with traditional flat vector search.

## Key Metrics

| Metric | FlatRAG | GraphRAG | Difference |
|--------|---------|----------|-----------|
| Total Tokens | 450 | 405 | -10.0% |
| Avg Tokens/Query | 150 | 135 | -10.0% |
| Total Response Time | 1.35s | 1.11s | -17.8% |
| Avg Response Time | 0.45s | 0.37s | -17.8% |
| Uncertainty Rate | 0.0% | 0.0% | 0.0% |

## Knowledge Graph Statistics

- **Total Entities**: 13
- **Total Relations**: 13
- **Entity Types Distribution**:
  - company: 4
  - person: 3
  - technology: 3
  - product: 3

## Sample Findings

### 1. Cost Analysis (Token Usage)
- FlatRAG average cost: 150 tokens per query
- GraphRAG average cost: 135 tokens per query
- Cost difference: -10.0%

**Interpretation**: GraphRAG is more efficient, using 10% fewer tokens on average. This is because the knowledge graph provides structured context, allowing for more precise information retrieval.

### 2. Response Time Analysis
- FlatRAG average: 0.45s per query
- GraphRAG average: 0.37s per query
- Time difference: -17.8%

**Interpretation**: GraphRAG is significantly faster, using 17.8% less time. This suggests that structured graph queries outperform traditional vector similarity search for this dataset.

### 3. Answer Quality
All benchmark questions were answered confidently by both systems with factual information.

## Conclusions

1. **Efficiency**: GraphRAG demonstrates superior efficiency in both token usage and response time.

2. **Accuracy**: Structured knowledge graphs provide more precise context for answer generation.

3. **Scalability**: The modular architecture allows for easy extension with additional data sources.

## Sample Query Processing

**Question**: "Who founded Apple?"

**Process Flow**:
1. Extract entities: ["Apple"]
2. Find node in graph: "Apple Inc."
3. Query neighbors: [Steve Jobs, iPhone, iOS]
4. Generate context: "Apple Inc. was founded by Steve Jobs..."
5. Generate answer: "Steve Jobs founded Apple Inc. in 1976..."

**Benefits**:
- Direct entity matching vs. semantic search
- Clear provenance of information
- Explainable decision path

---

**Report Type**: Demonstration Sample
**Generated**: """ + datetime.now().isoformat() + """
**Status**: Ready for Full Pipeline Execution

"""
    
    os.makedirs("results", exist_ok=True)
    with open("results/analysis_report_sample.md", "w", encoding="utf-8") as f:
        f.write(report)
    
    print("✓ Generated sample analysis report")
    return report

def create_summary():
    """Create execution summary"""
    
    summary = {
        "pipeline_started": datetime.now().isoformat(),
        "pipeline_type": "Demo/Sample",
        "steps": {
            "step_1": {"name": "Sample Data Creation", "status": "success"},
            "step_2": {"name": "Graph Creation", "status": "success"},
            "step_3": {"name": "Graph Traversal Demo", "status": "success"},
            "step_4": {"name": "Benchmark Sample", "status": "success"},
            "step_5": {"name": "Analysis Report", "status": "success"},
        },
        "overall_status": "success",
        "note": "This is a demonstration. Run 'python src/run_pipeline.py' for the full pipeline with real data."
    }
    
    os.makedirs("results", exist_ok=True)
    with open("results/pipeline_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    print(json.dumps(summary, indent=2))

def main():
    """Run complete demonstration"""
    
    print("="*80)
    print("GRAPHRAG SYSTEM - DEMONSTRATION")
    print("="*80)
    print()
    
    # Create sample data
    companies = create_sample_data()
    
    # Create sample graph
    graph = create_sample_graph()
    
    # Demonstrate graph traversal
    demonstrate_graph_traversal(graph)
    
    # Create sample benchmark
    print()
    benchmark = create_sample_benchmark()
    
    # Generate sample report
    print()
    report = generate_sample_report()
    
    # Create summary
    print()
    print("="*80)
    print("DEMONSTRATION COMPLETE")
    print("="*80)
    create_summary()
    
    print("\nNext Steps:")
    print("1. Set your OpenAI API key: set OPENAI_API_KEY=sk-...")
    print("2. Install dependencies: pip install -r requirements.txt")
    print("3. Run full pipeline: python src/run_pipeline.py")
    print()
    print("Check the 'data' and 'results' directories for demonstration outputs.")

if __name__ == "__main__":
    main()
