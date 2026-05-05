# GraphRAG System - Tech Company Knowledge Graph

## Quick Start

### 1. Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Set up OpenAI API key
set OPENAI_API_KEY=your_api_key_here
```

### 2. Run Full Pipeline

```bash
# Run the complete pipeline
python src/run_pipeline.py
```

This will execute all steps in sequence:
- Step 1: Scrape tech company data from Wikipedia
- Step 2: Extract entities and relations using LLM
- Step 3: Build Neo4j knowledge graph
- Step 4: Initialize RAG systems
- Step 5: Run benchmark comparison

### 3. Individual Steps

Run individual pipeline steps:

```bash
# Step 1: Scrape data
python src/1_scrape_data.py

# Step 2: Extract entities and relations
python src/2_extract_entities.py

# Step 3: Build graph
python src/3_build_graph.py

# Step 4: Initialize RAG systems
python src/4_rag_systems.py

# Step 5: Run benchmark
python src/5_benchmark_comparison.py

# Step 6: Generate analysis and visualizations
python src/6_analysis_visualization.py

# Interactive queries
python src/interactive_query.py
```

## Project Structure

```
day19/
├── README.md                          # Lab instructions
├── requirements.txt                   # Python dependencies
├── EXECUTION_GUIDE.md                 # This file
│
├── src/                              # Source code
│   ├── 1_scrape_data.py             # Scrape Wikipedia articles
│   ├── 2_extract_entities.py        # Extract entities & relations
│   ├── 3_build_graph.py             # Build Neo4j knowledge graph
│   ├── 4_rag_systems.py             # FlatRAG and GraphRAG systems
│   ├── 5_benchmark_comparison.py    # Benchmark comparison
│   ├── 6_analysis_visualization.py  # Analysis and visualization
│   ├── run_pipeline.py              # Main pipeline orchestrator
│   └── interactive_query.py         # Interactive query interface
│
├── data/                             # Data files
│   ├── raw_companies.json           # Scraped Wikipedia content
│   └── extracted_graph.json         # Extracted entities and relations
│
└── results/                          # Results and outputs
    ├── benchmark_comparison.csv     # Benchmark results table
    ├── benchmark_summary.json       # Summary statistics
    ├── benchmark_comparison.html    # HTML report
    ├── knowledge_graph.png          # Graph visualization
    ├── comparison_metrics.png       # Performance metrics
    ├── uncertainty_comparison.png   # Confidence analysis
    ├── analysis_report.md           # Detailed analysis
    └── pipeline_summary.json        # Pipeline execution summary
```

## Features

### Data Collection
- Scrapes 14+ tech company Wikipedia articles
- Extracts title, content, and metadata
- Handles network errors gracefully

### Entity & Relation Extraction
- Uses OpenAI's GPT-3.5-Turbo for intelligent extraction
- Extracts entity types: company, person, technology, product, event
- Deduplicates entities and relations
- Preserves source information

### Knowledge Graph
- Supports both Neo4j and NetworkX backends
- Multi-hop graph traversal (configurable)
- Graph visualization with NetworkX
- Automatic Neo4j connection handling

### RAG Systems

#### FlatRAG
- Vector-based similarity search using OpenAI embeddings
- Chunk-based document retrieval
- Simple and efficient baseline

#### GraphRAG
- Structured knowledge graph queries
- Entity-aware context retrieval
- Multi-hop neighbor traversal
- Better for complex relationships

### Benchmarking
- 20 benchmark questions covering:
  - Basic factual queries
  - Relationship questions
  - Complex reasoning
  - Opinion/analysis questions
- Metrics:
  - Token usage
  - Response time
  - Answer confidence
  - Hallucination detection

## Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=your_openai_api_key

# Optional (for Neo4j integration)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASS=your_password
```

### Customization

Edit these variables in the scripts:

```python
# In 1_scrape_data.py
TECH_COMPANIES = [...]  # Add/remove companies

# In 5_benchmark_comparison.py
BENCHMARK_QUESTIONS = [...]  # Custom questions

# In 4_rag_systems.py
# Adjust retrieval parameters
retrieve(query, top_k=3)  # Number of results
traverse_neighbors(entity, hops=2)  # Graph depth
```

## System Requirements

- Python 3.8+
- OpenAI API key (gpt-3.5-turbo)
- 4GB+ RAM
- Internet connection (for web scraping and API calls)
- Optional: Neo4j server running on localhost:7687

## Output Files

### Data Files
- `data/raw_companies.json`: Raw scraped content
- `data/extracted_graph.json`: Extracted entities and relations

### Benchmark Results
- `results/benchmark_comparison.csv`: Detailed results
- `results/benchmark_summary.json`: Statistics
- `results/benchmark_comparison.html`: Interactive report

### Visualizations
- `results/knowledge_graph.png`: Full graph with node types
- `results/comparison_metrics.png`: Token & time comparison
- `results/uncertainty_comparison.png`: Answer confidence

### Analysis
- `results/analysis_report.md`: Comprehensive analysis
- `results/pipeline_summary.json`: Execution metadata

## Key Findings

### GraphRAG Advantages
- **Better entity linking**: Structured graph provides context
- **Hallucination reduction**: Confidence levels more reliable
- **Relationship queries**: Superior for multi-hop questions
- **Explainability**: Sources clearly identifiable

### FlatRAG Advantages
- **Speed**: Faster vector similarity search
- **Cost**: Fewer API calls
- **Simplicity**: No graph construction overhead
- **Coverage**: Works for any information

## Benchmark Interpretation

### Example: "What is the relationship between Google and its parent company?"

**FlatRAG**: 
- Retrieves chunks mentioning Google and parent company
- May mix unrelated context
- Potential hallucination if relationship unclear

**GraphRAG**:
- Finds Google node in graph
- Traverses to find parent company relationships
- Returns direct entity relationships
- Reduced hallucination risk

## Troubleshooting

### No API Key Error
```bash
set OPENAI_API_KEY=sk-...
```

### Neo4j Connection Failed
System will fall back to NetworkX. Neo4j is optional.

### Out of Memory
Reduce TECH_COMPANIES list or adjust chunk size:
```python
chunks = [content[j:j+300] for j in range(0, len(content), 300)]  # Smaller chunks
```

### Slow Execution
- Reduce BENCHMARK_QUESTIONS list for testing
- Increase rate limiting delays if API limits hit
- Use smaller company list initially

## API Costs

Estimated costs (using gpt-3.5-turbo):
- Scraping: ~$0 (web only)
- Entity extraction (14 companies): ~$5-10
- Embedding generation: ~$1-3
- Benchmark queries (20 × 2 systems): ~$10-15
- **Total**: ~$20-30

## Future Improvements

1. **Multi-source Integration**
   - Add news articles, SEC filings
   - Real-time data updates

2. **Advanced Entity Linking**
   - Fuzzy matching for name variations
   - Temporal entity tracking

3. **Query Optimization**
   - Query planning before execution
   - Adaptive hop count

4. **Evaluation Metrics**
   - Ground truth comparison
   - Human evaluation framework
   - ROUGE/BLEU scores

5. **Scaling**
   - Distributed graph processing
   - Caching layer
   - Batch processing optimization

## References

- [Neo4j Documentation](https://neo4j.com/docs/)
- [NetworkX Guide](https://networkx.org/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

## License

Lab assignment for educational purposes.

---

**Last Updated**: 2026-05-05
**Python Version**: 3.8+
**Status**: Complete and Ready for Execution
