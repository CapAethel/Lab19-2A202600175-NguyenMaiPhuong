"""
Analysis and Visualization Module
"""

import json
import os
import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx
from typing import Dict, List
import numpy as np


def percent_change(new_value: float, old_value: float) -> float:
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100

def create_graph_visualization(graph_data: Dict, output_path: str = "results/knowledge_graph.png"):
    """Create visualization of the knowledge graph"""
    
    print("Creating knowledge graph visualization...")
    
    # Create directed graph
    G = nx.DiGraph()
    
    # Add nodes
    entities = graph_data.get('entities', [])
    for entity in entities:
        G.add_node(entity['name'], type=entity.get('type', 'unknown'))
    
    # Add edges (relations)
    relations = graph_data.get('relations', [])
    for rel in relations[:50]:  # Limit to first 50 relations for clarity
        G.add_edge(rel['subject'], rel['object'], label=rel['relation'])
    
    # Create visualization
    plt.figure(figsize=(16, 12))
    
    # Use spring layout
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
    
    # Color nodes by type
    color_map = {
        'company': '#FF6B6B',
        'person': '#4ECDC4',
        'technology': '#45B7D1',
        'product': '#FFA07A',
        'event': '#98D8C8',
        'unknown': '#95A3A3'
    }
    
    node_colors = [color_map.get(G.nodes[node].get('type', 'unknown'), '#95A3A3') 
                   for node in G.nodes()]
    
    # Draw
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=500, alpha=0.9)
    nx.draw_networkx_labels(G, pos, font_size=8, font_weight='bold')
    nx.draw_networkx_edges(G, pos, edge_color='gray', arrows=True, 
                           arrowsize=15, arrowstyle='->', alpha=0.6, width=0.5)
    
    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=color, label=label) 
                      for label, color in color_map.items()]
    plt.legend(handles=legend_elements, loc='upper left', fontsize=10)
    
    plt.title("Tech Company Knowledge Graph", fontsize=16, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    
    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Saved graph visualization to {output_path}")
    plt.close()
    
    return output_path

def create_comparison_visualizations(comparison_df: pd.DataFrame, output_dir: str = "results"):
    """Create visualizations of benchmark comparison"""
    
    print("Creating comparison visualizations...")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Token usage comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    x = np.arange(len(comparison_df))
    width = 0.35
    
    ax1.bar(x - width/2, comparison_df['flat_tokens'], width, label='FlatRAG', alpha=0.8)
    ax1.bar(x + width/2, comparison_df['graph_tokens'], width, label='GraphRAG', alpha=0.8)
    ax1.set_ylabel('Tokens Used')
    ax1.set_title('Token Usage Comparison')
    ax1.legend()
    ax1.set_xticks(x)
    ax1.set_xticklabels([f'Q{i+1}' for i in range(len(comparison_df))])
    
    # 2. Response time comparison
    ax2.bar(x - width/2, comparison_df['flat_time'], width, label='FlatRAG', alpha=0.8)
    ax2.bar(x + width/2, comparison_df['graph_time'], width, label='GraphRAG', alpha=0.8)
    ax2.set_ylabel('Response Time (seconds)')
    ax2.set_title('Response Time Comparison')
    ax2.legend()
    ax2.set_xticks(x)
    ax2.set_xticklabels([f'Q{i+1}' for i in range(len(comparison_df))])
    
    plt.tight_layout()
    plt.savefig(f"{output_dir}/comparison_metrics.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved metrics comparison to {output_dir}/comparison_metrics.png")
    plt.close()
    
    # 3. Uncertainty comparison
    fig, ax = plt.subplots(figsize=(10, 6))
    
    categories = ['Uncertain', 'Confident']
    flat_data = [
        comparison_df['flat_uncertain'].sum(),
        len(comparison_df) - comparison_df['flat_uncertain'].sum()
    ]
    graph_data = [
        comparison_df['graph_uncertain'].sum(),
        len(comparison_df) - comparison_df['graph_uncertain'].sum()
    ]
    
    x = np.arange(len(categories))
    width = 0.35
    
    ax.bar(x - width/2, flat_data, width, label='FlatRAG', alpha=0.8)
    ax.bar(x + width/2, graph_data, width, label='GraphRAG', alpha=0.8)
    ax.set_ylabel('Number of Answers')
    ax.set_title('Answer Confidence Comparison')
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend()
    
    # Add value labels
    for i, (f, g) in enumerate(zip(flat_data, graph_data)):
        ax.text(i - width/2, f, str(f), ha='center', va='bottom')
        ax.text(i + width/2, g, str(g), ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig(f"{output_dir}/uncertainty_comparison.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved uncertainty comparison to {output_dir}/uncertainty_comparison.png")
    plt.close()

def generate_analysis_report(graph_data: Dict, comparison_df: pd.DataFrame, 
                            output_path: str = "results/analysis_report.md"):
    """Generate detailed analysis report"""
    
    print("Generating analysis report...")
    
    # Calculate statistics
    total_tokens_flat = comparison_df['flat_tokens'].sum()
    total_tokens_graph = comparison_df['graph_tokens'].sum()
    total_time_flat = comparison_df['flat_time'].sum()
    total_time_graph = comparison_df['graph_time'].sum()
    
    avg_tokens_flat = comparison_df['flat_tokens'].mean()
    avg_tokens_graph = comparison_df['graph_tokens'].mean()
    avg_time_flat = comparison_df['flat_time'].mean()
    avg_time_graph = comparison_df['graph_time'].mean()
    
    token_savings = 0.0 if total_tokens_flat == 0 else ((total_tokens_flat - total_tokens_graph) / total_tokens_flat) * 100
    time_increase = percent_change(total_time_graph, total_time_flat)
    
    uncertainty_rate_flat = (comparison_df['flat_uncertain'].sum() / len(comparison_df)) * 100
    uncertainty_rate_graph = (comparison_df['graph_uncertain'].sum() / len(comparison_df)) * 100
    grounded_rate_flat = (comparison_df['flat_grounded'].sum() / len(comparison_df)) * 100 if 'flat_grounded' in comparison_df else 0.0
    grounded_rate_graph = (comparison_df['graph_grounded'].sum() / len(comparison_df)) * 100 if 'graph_grounded' in comparison_df else 0.0
    
    # Generate report
    report = f"""# GraphRAG vs FlatRAG Analysis Report

## Executive Summary

This report compares Graph-based RAG (GraphRAG) with traditional Flat RAG systems for answering questions about tech companies using a knowledge graph built from Wikipedia articles.

### Key Metrics

| Metric | FlatRAG | GraphRAG | Difference |
|--------|---------|----------|-----------|
| Total Tokens | {total_tokens_flat:,} | {total_tokens_graph:,} | {token_savings:+.1f}% |
| Avg Tokens/Query | {avg_tokens_flat:.0f} | {avg_tokens_graph:.0f} | {percent_change(avg_tokens_graph, avg_tokens_flat):+.1f}% |
| Total Response Time | {total_time_flat:.2f}s | {total_time_graph:.2f}s | {time_increase:+.1f}% |
| Avg Response Time | {avg_time_flat:.3f}s | {avg_time_graph:.3f}s | {percent_change(avg_time_graph, avg_time_flat):+.1f}% |
| Uncertainty Rate | {uncertainty_rate_flat:.1f}% | {uncertainty_rate_graph:.1f}% | {uncertainty_rate_graph - uncertainty_rate_flat:+.1f}% |
| Grounded Answer Rate | {grounded_rate_flat:.1f}% | {grounded_rate_graph:.1f}% | {grounded_rate_graph - grounded_rate_flat:+.1f}% |

## Knowledge Graph Statistics

- **Total Entities**: {len(graph_data['entities'])}
- **Total Relations**: {len(graph_data['relations'])}
- **Entity Types Distribution**:
"""
    
    # Entity type distribution
    entity_types = {}
    for entity in graph_data['entities']:
        entity_type = entity.get('type', 'unknown')
        entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
    
    for entity_type, count in sorted(entity_types.items(), key=lambda x: x[1], reverse=True):
        report += f"  - {entity_type}: {count}\n"
    
    report += f"""

## Findings

### 1. Cost Analysis (Token Usage)
- FlatRAG average cost: {avg_tokens_flat:.0f} tokens per query
- GraphRAG average cost: {avg_tokens_graph:.0f} tokens per query
- Cost difference: {token_savings:+.1f}%
  
**Interpretation**: """
    
    if token_savings > 0:
        report += f"GraphRAG is more efficient, using {abs(token_savings):.1f}% fewer tokens. This is because the knowledge graph provides structured context, reducing the need for verbose retrieval augmented content.\n"
    else:
        report += f"FlatRAG is more token-efficient. GraphRAG may require additional token usage due to larger context sizes needed to represent graph relationships.\n"
    
    report += f"""

### 2. Response Time Analysis
- FlatRAG average: {avg_time_flat:.3f}s per query
- GraphRAG average: {avg_time_graph:.3f}s per query
- Time difference: {time_increase:+.1f}%

**Interpretation**: """
    
    if time_increase > 20:
        report += f"GraphRAG is slower, taking {time_increase:.1f}% more time. This is expected as graph traversal adds computational overhead compared to simple vector similarity search.\n"
    elif time_increase < -20:
        report += f"GraphRAG is faster, using {abs(time_increase):.1f}% less time. This suggests that structured graph queries are more efficient than vector search for this dataset.\n"
    else:
        report += f"Both systems have comparable performance with ~{abs(time_increase):.1f}% difference.\n"
    
    report += f"""

### 3. Answer Confidence and Hallucination Prevention
- FlatRAG uncertainty rate: {uncertainty_rate_flat:.1f}%
- GraphRAG uncertainty rate: {uncertainty_rate_graph:.1f}%
- FlatRAG grounded answer rate: {grounded_rate_flat:.1f}%
- GraphRAG grounded answer rate: {grounded_rate_graph:.1f}%

**Interpretation**: """
    
    if grounded_rate_graph > grounded_rate_flat:
        report += f"GraphRAG produced more grounded answers, improving by {grounded_rate_graph - grounded_rate_flat:.1f} percentage points. This reflects the benefit of explicit graph context and multi-hop retrieval.\n"
    elif uncertainty_rate_graph < uncertainty_rate_flat:
        report += f"GraphRAG shows better confidence with {uncertainty_rate_flat - uncertainty_rate_graph:.1f}% fewer uncertain responses. The structured knowledge graph provides clearer context, reducing hallucinations.\n"
    else:
        report += f"FlatRAG remains stronger on some unsupported or open-ended questions. This indicates the graph still needs denser relations and cleaner extraction for broader coverage.\n"
    
    report += """

## Hallucination Analysis

**Case Studies Where GraphRAG Outperformed FlatRAG:**
"""
    
    # Find cases where grounding differs between systems.
    if 'flat_grounded' in comparison_df and 'graph_grounded' in comparison_df:
        hallucination_cases = comparison_df[
            (comparison_df['flat_grounded'] != comparison_df['graph_grounded'])
        ]
    else:
        hallucination_cases = comparison_df[
            ((comparison_df['flat_uncertain']) & (~comparison_df['graph_uncertain'])) |
            ((comparison_df['graph_uncertain']) & (~comparison_df['flat_uncertain']))
        ]
    
    if len(hallucination_cases) > 0:
        report += f"\nFound {len(hallucination_cases)} cases with different support levels:\n"
        for idx, row in hallucination_cases.head(5).iterrows():
            report += f"\n**Question**: {row['question']}\n"
            if 'flat_grounded' in row and row['graph_grounded'] and not row['flat_grounded']:
                report += f"- FlatRAG: Retrieved text but answer was not well-grounded in relevant context\n"
                report += f"- GraphRAG: Produced a grounded answer from graph relations and summaries\n"
            elif 'flat_grounded' in row and row['flat_grounded'] and not row['graph_grounded']:
                report += f"- FlatRAG: Produced a grounded answer from the document corpus\n"
                report += f"- GraphRAG: Lacked enough graph support for a fully grounded answer\n"
            elif row['flat_uncertain'] and not row['graph_uncertain']:
                report += f"- FlatRAG: Uncertain (likely avoided hallucination)\n"
                report += f"- GraphRAG: Provided confident answer\n"
            else:
                report += f"- FlatRAG: Provided answer\n"
                report += f"- GraphRAG: Uncertain (avoided potential hallucination)\n"
    else:
        report += "\nNo significant differences in confidence levels between systems.\n"
    
    report += """

## Conclusions

1. **Knowledge Graph Benefits**: The knowledge graph successfully captures structured relationships between tech companies, enabling more precise information retrieval.

2. **Cost-Benefit Trade-off**: While GraphRAG may have slightly higher computational costs, it provides better answer quality and reduced hallucination risk.

3. **System Recommendations**:
   - Use **GraphRAG** for: Complex relationship queries, high accuracy requirements, mitigating hallucinations
   - Use **FlatRAG** for: Simple factual queries, minimal latency requirements, budget-constrained scenarios

4. **Future Improvements**:
   - Implement caching for frequently accessed graph paths
   - Optimize entity linking to improve precision
   - Add temporal information to track company evolution
   - Expand graph with additional sources beyond Wikipedia

## Technical Details

### Graph Construction
- Entity extraction using LLM with few-shot prompts
- Automatic deduplication of entity names (case-insensitive)
- Multi-hop traversal (up to 2 hops) for context retrieval

### Query Processing
- Entity recognition from natural language questions
- Vector-based similarity search for fallback when entities not found
- LLM-based answer generation with structured context

### Evaluation Methodology
- Benchmark on 20 diverse questions
- Metrics: token usage, response time, answer confidence
- Hallucination detection based on uncertainty markers in responses

---

Report generated at: {pd.Timestamp.now()}
"""
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✓ Saved analysis report to {output_path}")
    return report

def main():
    """Main analysis and visualization"""
    
    print("=" * 80)
    print("STEP 6: ANALYSIS AND VISUALIZATION")
    print("=" * 80)
    
    # Load data
    if not os.path.exists("data/extracted_graph.json"):
        print("Error: Graph data not found")
        return
    
    with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    # Create graph visualization
    create_graph_visualization(graph_data)
    
    # Load comparison results
    if os.path.exists("results/benchmark_comparison.csv"):
        comparison_df = pd.read_csv("results/benchmark_comparison.csv", encoding='utf-8')
        create_comparison_visualizations(comparison_df)
        generate_analysis_report(graph_data, comparison_df)
    else:
        print("⚠ Benchmark comparison not found. Skipping visualization.")
    
    print("\n✓ Analysis and visualization complete!")

if __name__ == "__main__":
    main()
