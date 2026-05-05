"""
Step 3: Build Neo4j Knowledge Graph
"""

import json
import os
from typing import Dict, List
from neo4j import GraphDatabase
import time

class Neo4jGraphBuilder:
    """Class to build and manage Neo4j knowledge graph"""
    
    def __init__(self, uri: str = "bolt://localhost:7687", 
                 username: str = "neo4j", 
                 password: str = "password"):
        """Initialize Neo4j connection"""
        try:
            self.driver = GraphDatabase.driver(uri, auth=(username, password))
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            print(f"✓ Connected to Neo4j at {uri}")
        except Exception as e:
            print(f"Warning: Could not connect to Neo4j: {e}")
            print("  Make sure Neo4j is running or use local version")
            self.driver = None
    
    def clear_database(self):
        """Clear all nodes and relationships"""
        if not self.driver:
            print("Neo4j driver not initialized")
            return
        
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("✓ Database cleared")
    
    def add_entity(self, name: str, entity_type: str):
        """Add an entity node"""
        if not self.driver:
            return
        
        with self.driver.session() as session:
            session.run(
                "MERGE (e:Entity {name: $name, type: $type})",
                name=name,
                type=entity_type
            )
    
    def add_relation(self, subject: str, relation_type: str, obj: str):
        """Add a relationship between two entities"""
        if not self.driver:
            return
        
        with self.driver.session() as session:
            session.run(
                """
                MATCH (s:Entity {name: $subject})
                MATCH (o:Entity {name: $object})
                MERGE (s)-[r:RELATION {type: $relation_type}]->(o)
                """,
                subject=subject,
                relation_type=relation_type,
                object=obj
            )
    
    def build_graph(self, graph_data: Dict):
        """Build complete graph from extracted data"""
        if not self.driver:
            print("Cannot build graph: Neo4j driver not initialized")
            return
        
        print("\nBuilding Neo4j graph...")
        self.clear_database()
        
        # Add entities
        entities = graph_data.get('entities', [])
        print(f"Adding {len(entities)} entities...")
        for i, entity in enumerate(entities, 1):
            if i % 10 == 0:
                print(f"  [{i}/{len(entities)}]")
            self.add_entity(entity['name'], entity.get('type', 'unknown'))
        
        # Add relations
        relations = graph_data.get('relations', [])
        print(f"Adding {len(relations)} relations...")
        for i, rel in enumerate(relations, 1):
            if i % 50 == 0:
                print(f"  [{i}/{len(relations)}]")
            self.add_relation(
                rel['subject'],
                rel['relation'],
                rel['object']
            )
        
        print(f"✓ Graph built successfully")
    
    def get_graph_stats(self) -> Dict:
        """Get statistics about the graph"""
        if not self.driver:
            return {}
        
        with self.driver.session() as session:
            nodes_result = session.run("MATCH (n) RETURN count(n) as count")
            relations_result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            
            nodes_count = nodes_result.single()['count'] if nodes_result else 0
            relations_count = relations_result.single()['count'] if relations_result else 0
        
        return {
            'nodes': nodes_count,
            'relations': relations_count
        }
    
    def query_neighbors(self, entity_name: str, hops: int = 2) -> Dict:
        """Query neighbors of an entity within specified hops"""
        if not self.driver:
            return {}
        
        with self.driver.session() as session:
            query = f"""
            MATCH path=(start:Entity {{name: $name}})-[*0..{hops}]-(neighbor)
            RETURN DISTINCT neighbor.name as name, neighbor.type as type
            """
            results = session.run(query, name=entity_name)
            neighbors = [dict(record) for record in results]
        
        return {'entity': entity_name, 'neighbors': neighbors}
    
    def find_entity(self, entity_name: str) -> Dict:
        """Find an entity in the graph"""
        if not self.driver:
            return {}
        
        with self.driver.session() as session:
            result = session.run(
                "MATCH (e:Entity {name: $name}) RETURN e.name as name, e.type as type",
                name=entity_name
            )
            record = result.single()
            return dict(record) if record else None
    
    def close(self):
        """Close the driver"""
        if self.driver:
            self.driver.close()

def build_graph_locally(graph_data: Dict) -> Dict:
    """Build graph using networkx for visualization (when Neo4j not available)"""
    try:
        import networkx as nx
        import matplotlib.pyplot as plt
    except ImportError:
        print("Please install networkx and matplotlib for local visualization")
        return {}
    
    print("\nBuilding local NetworkX graph...")
    G = nx.DiGraph()
    
    # Add nodes
    entities = graph_data.get('entities', [])
    for entity in entities:
        G.add_node(entity['name'], type=entity.get('type', 'unknown'))
    
    # Add edges
    relations = graph_data.get('relations', [])
    for rel in relations:
        G.add_edge(rel['subject'], rel['object'], label=rel['relation'])
    
    print(f"✓ Local graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    
    # Save graph
    os.makedirs('results', exist_ok=True)
    import json
    graph_json = {
        'nodes': [{'id': node, 'type': G.nodes[node].get('type', 'unknown')} 
                  for node in G.nodes()],
        'edges': [{'source': u, 'target': v, 'label': G[u][v].get('label', '')} 
                  for u, v in G.edges()]
    }
    with open('results/graph_networkx.json', 'w') as f:
        json.dump(graph_json, f, indent=2)
    
    return G

def main():
    """Main graph building function"""
    print("=" * 60)
    print("STEP 3: BUILD NEO4J KNOWLEDGE GRAPH")
    print("=" * 60)
    
    # Load extracted data
    if not os.path.exists("data/extracted_graph.json"):
        print("Error: Please run step 2 first (extract_entities.py)")
        return None
    
    with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    # Try to connect to Neo4j
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_pass = os.getenv("NEO4J_PASS", "password")
    
    builder = Neo4jGraphBuilder(neo4j_uri, neo4j_user, neo4j_pass)
    
    # Build graph
    if builder.driver:
        builder.build_graph(graph_data)
        stats = builder.get_graph_stats()
        print(f"\nGraph Statistics:")
        print(f"- Nodes: {stats.get('nodes', 0)}")
        print(f"- Relations: {stats.get('relations', 0)}")
        builder.close()
    else:
        print("\n⚠ Neo4j not available. Building local NetworkX graph for visualization...")
        G = build_graph_locally(graph_data)
    
    return graph_data

if __name__ == "__main__":
    main()
