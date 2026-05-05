"""
Step 4 & 5: Flat RAG and Graph RAG Query Systems
"""

import json
import os
import re
from typing import List, Dict, Tuple
import time
from openai import OpenAI
import numpy as np
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv is not None:
    current_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(current_dir)
    load_dotenv(os.path.join(project_root, ".env"))
    load_dotenv(os.path.join(current_dir, ".env"))

# Initialize OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9]+", text.lower()))


def lexical_score(query: str, text: str) -> float:
    query_tokens = tokenize(query)
    text_tokens = tokenize(text)
    if not query_tokens or not text_tokens:
        return 0.0
    overlap = len(query_tokens & text_tokens)
    return overlap / len(query_tokens)


def extractive_answer(question: str, context: str) -> str:
    if not context.strip():
        return "I don't have enough information."

    question_tokens = tokenize(question)
    sentences = re.split(r"(?<=[.!?])\s+", context.replace("\n", " "))
    ranked_sentences = []

    for sentence in sentences:
        score = lexical_score(question, sentence)
        if score > 0:
            ranked_sentences.append((score, sentence.strip()))

    if not ranked_sentences:
        return context[:300].strip()

    ranked_sentences.sort(key=lambda item: item[0], reverse=True)
    top_sentences = [sentence for _, sentence in ranked_sentences[:3]]
    return " ".join(top_sentences)
@dataclass
class QueryResult:
    question: str
    answer: str
    context: str
    source: str
    response_time: float
    tokens_used: int

class FlatRAGSystem:
    """Flat RAG using simple vector similarity with ChromaDB"""
    
    def __init__(self, companies_data: List[Dict]):
        self.companies_data = companies_data
        self.embeddings = {}
        self.use_openai = client is not None
        self._build_embeddings()
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding from OpenAI"""
        if client is None:
            raise RuntimeError("OpenAI client is not configured")
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    
    def _build_embeddings(self):
        """Build embeddings for all company content"""
        print("Building flat RAG embeddings...")
        for i, company in enumerate(self.companies_data, 1):
            if i % 5 == 0:
                print(f"  [{i}/{len(self.companies_data)}]")
            
            content = company['content']
            company_name = company['title']
            
            # Split into chunks
            chunks = [content[j:j+500] for j in range(0, len(content), 500)]
            
            for chunk_idx, chunk in enumerate(chunks):
                if chunk.strip():
                    key = f"{company_name}_{chunk_idx}"
                    chunk_record = {
                        'text': chunk,
                        'company': company_name,
                        'tokens': tokenize(chunk)
                    }

                    if self.use_openai:
                        try:
                            chunk_record['embedding'] = self._get_embedding(chunk[:300])
                        except Exception as error:
                            self.use_openai = False
                            print(f"OpenAI embeddings unavailable, falling back to lexical retrieval: {error}")

                    self.embeddings[key] = chunk_record
        
        print(f"✓ Built {len(self.embeddings)} embeddings")
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity"""
        a = np.array(a)
        b = np.array(b)
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    def retrieve(self, query: str, top_k: int = 3) -> List[str]:
        """Retrieve top-k relevant chunks"""
        similarities = []

        if self.use_openai:
            try:
                query_embedding = self._get_embedding(query)
                for key, data in self.embeddings.items():
                    if 'embedding' in data:
                        sim = self._cosine_similarity(query_embedding, data['embedding'])
                        similarities.append((sim, data['text']))
            except Exception as error:
                self.use_openai = False
                print(f"OpenAI query embedding unavailable, falling back to lexical retrieval: {error}")

        if not similarities:
            for key, data in self.embeddings.items():
                sim = lexical_score(query, data['text'])
                similarities.append((sim, data['text']))
        
        # Sort by similarity and return top-k
        similarities.sort(reverse=True)
        return [text for _, text in similarities[:top_k]]
    
    def answer_query(self, question: str) -> QueryResult:
        """Answer a question using flat RAG"""
        start_time = time.time()
        
        # Retrieve relevant context
        relevant_chunks = self.retrieve(question, top_k=3)
        context = "\n".join(relevant_chunks)
        
        if client is not None and self.use_openai:
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant answering questions about tech companies based on provided context."},
                        {"role": "user", "content": f"""Based on the following context, answer the question. 
If the context doesn't contain relevant information, say "I don't have enough information."

Context:
{context}

Question: {question}

Answer:"""}
                    ],
                    temperature=0.7,
                    max_tokens=200
                )
                answer = response.choices[0].message.content
                tokens_used = response.usage.total_tokens
            except Exception as error:
                self.use_openai = False
                print(f"OpenAI chat unavailable, falling back to extractive answering: {error}")
                answer = extractive_answer(question, context)
                tokens_used = 0
        else:
            answer = extractive_answer(question, context)
            tokens_used = 0

        elapsed_time = time.time() - start_time
        
        return QueryResult(
            question=question,
            answer=answer,
            context=context[:500],
            source="FlatRAG",
            response_time=elapsed_time,
            tokens_used=tokens_used
        )

class GraphRAGSystem:
    """Graph RAG using Neo4j knowledge graph"""
    
    def __init__(self, graph_data: Dict):
        self.graph_data = graph_data
        self.entities = {e['name']: e['type'] for e in graph_data.get('entities', [])}
        self.relations = graph_data.get('relations', [])
        self.company_summaries = graph_data.get('company_summaries', {})
        self.use_openai = client is not None
        self._build_relation_index()
    
    def _build_relation_index(self):
        """Build index for fast relation lookup"""
        self.outgoing_relations = {}
        self.incoming_relations = {}
        
        for rel in self.relations:
            subject = rel['subject']
            obj = rel['object']
            rel_type = rel['relation']
            
            if subject not in self.outgoing_relations:
                self.outgoing_relations[subject] = []
            self.outgoing_relations[subject].append({
                'target': obj,
                'type': rel_type,
                'info': rel
            })
            
            if obj not in self.incoming_relations:
                self.incoming_relations[obj] = []
            self.incoming_relations[obj].append({
                'source': subject,
                'type': rel_type,
                'info': rel
            })
    
    def extract_entities_from_query(self, question: str) -> List[str]:
        """Extract entity names from question"""
        # Simple matching against known entities
        found_entities = []
        question_lower = question.lower()
        
        for entity in self.entities.keys():
            if entity.lower() in question_lower:
                found_entities.append(entity)

        if found_entities:
            return found_entities

        question_tokens = tokenize(question)
        for entity in self.entities.keys():
            entity_tokens = tokenize(entity)
            if entity_tokens and entity_tokens & question_tokens:
                found_entities.append(entity)
        
        return found_entities
    
    def traverse_neighbors(self, entity: str, hops: int = 2) -> Dict:
        """Traverse graph to find neighbors"""
        visited = set()
        neighbors_by_hop = {0: [entity]}
        
        for hop in range(hops):
            current_hop_entities = neighbors_by_hop.get(hop, [])
            next_hop_entities = set()
            
            for current_entity in current_hop_entities:
                if current_entity not in visited:
                    visited.add(current_entity)
                    
                    # Get outgoing relations
                    if current_entity in self.outgoing_relations:
                        for rel in self.outgoing_relations[current_entity]:
                            next_hop_entities.add(rel['target'])
                    
                    # Get incoming relations
                    if current_entity in self.incoming_relations:
                        for rel in self.incoming_relations[current_entity]:
                            next_hop_entities.add(rel['source'])
            
            if next_hop_entities:
                neighbors_by_hop[hop + 1] = list(next_hop_entities)
        
        return {
            'start_entity': entity,
            'neighbors_by_hop': neighbors_by_hop,
            'total_neighbors': len(visited)
        }
    
    def get_context_from_graph(self, entities: List[str], hops: int = 2) -> str:
        """Get context from graph for given entities"""
        context_parts = []
        seen_relations = set()
        
        for entity in entities:
            if entity in self.entities:
                context_parts.append(f"Entity: {entity} (Type: {self.entities[entity]})")
                if entity in self.company_summaries:
                    context_parts.append(f"Summary: {self.company_summaries[entity]}")
                traversal = self.traverse_neighbors(entity, hops=hops)
                for hop, hop_entities in traversal['neighbors_by_hop'].items():
                    if hop == 0:
                        continue
                    context_parts.append(f"Hop {hop}: {', '.join(hop_entities[:8])}")
                
                # Get relations
                if entity in self.outgoing_relations:
                    for rel in self.outgoing_relations[entity][:8]:
                        relation_key = (entity, rel['type'], rel['target'])
                        if relation_key not in seen_relations:
                            context_parts.append(f"  → {rel['target']} ({rel['type']})")
                            seen_relations.add(relation_key)
                
                if entity in self.incoming_relations:
                    for rel in self.incoming_relations[entity][:8]:
                        relation_key = (rel['source'], rel['type'], entity)
                        if relation_key not in seen_relations:
                            context_parts.append(f"  ← {rel['source']} ({rel['type']})")
                            seen_relations.add(relation_key)
        
        return "\n".join(context_parts)
    
    def answer_query(self, question: str) -> QueryResult:
        """Answer a question using graph RAG"""
        start_time = time.time()
        
        # Extract entities from question
        entities = self.extract_entities_from_query(question)
        
        # If no entities found, try to get them from LLM
        if not entities and client is not None and self.use_openai:
            # Try to use LLM to extract entities
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "user", "content": f"Extract main entities from this question: {question}. Return just the entity names separated by commas."}
                    ],
                    temperature=0.3,
                    max_tokens=50
                )
                extracted_text = response.choices[0].message.content
                potential_entities = [e.strip() for e in extracted_text.split(',')]
                
                # Match against known entities
                for potential in potential_entities:
                    if potential in self.entities:
                        entities.append(potential)
            except Exception as error:
                self.use_openai = False
                print(f"OpenAI entity extraction unavailable, using local matching only: {error}")
        
        # Get graph context
        graph_context = self.get_context_from_graph(entities, hops=2)
        
        if client is not None and self.use_openai:
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant answering questions about tech companies using a knowledge graph."},
                        {"role": "user", "content": f"""Based on the following knowledge graph information, answer the question:

Knowledge Graph Context:
{graph_context if graph_context else "No specific entities found in graph"}

Question: {question}

Answer:"""}
                    ],
                    temperature=0.7,
                    max_tokens=200
                )
                answer = response.choices[0].message.content
                tokens_used = response.usage.total_tokens
            except Exception as error:
                self.use_openai = False
                print(f"OpenAI graph answering unavailable, falling back to extractive answering: {error}")
                answer = extractive_answer(question, graph_context)
                tokens_used = 0
        else:
            answer = extractive_answer(question, graph_context)
            tokens_used = 0

        elapsed_time = time.time() - start_time
        
        return QueryResult(
            question=question,
            answer=answer,
            context=graph_context[:500],
            source="GraphRAG",
            response_time=elapsed_time,
            tokens_used=tokens_used
        )

def main():
    """Main query system function"""
    print("=" * 60)
    print("STEP 4-5: RAG QUERY SYSTEMS")
    print("=" * 60)
    
    # Load data
    if not os.path.exists("data/raw_companies.json"):
        print("Error: Please run step 1 first")
        return None
    
    if not os.path.exists("data/extracted_graph.json"):
        print("Error: Please run step 2 first")
        return None
    
    with open("data/raw_companies.json", 'r', encoding='utf-8') as f:
        companies_data = json.load(f)
    
    with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    # Build systems
    print("\nInitializing FlatRAG...")
    flat_rag = FlatRAGSystem(companies_data)
    
    print("Initializing GraphRAG...")
    graph_rag = GraphRAGSystem(graph_data)
    
    return flat_rag, graph_rag

if __name__ == "__main__":
    main()
