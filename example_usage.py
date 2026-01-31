"""
Example Usage of Table-to-Knowledge Graph Pipeline
"""

import json
from table_to_kg_pipeline import (
    TableToKGPipeline,
    OntologyRegistry,
    OntologyDefinition,
    TableMetadata,
    ColumnMetadata,
    PipelineConfig
)


# ============================================================================
# EXAMPLE 1: Family Relations Table
# ============================================================================

def example_family_relations():
    """Example with family relations - demonstrates descriptor-based edges"""
    
    print("\n" + "="*80)
    print("EXAMPLE 1: Family Relations Table")
    print("="*80)
    
    # Define ontologies
    ontology_registry = OntologyRegistry(
        ontologies={
            "person_name": OntologyDefinition(
                name="person_name",
                description="Name of a person",
                data_type="string",
                patterns=[r'^[A-Z][a-z]+ [A-Z][a-z]+$', r'^[A-Z][a-z]+$'],
                examples=["John Doe", "Alice", "Bob Smith"],
                is_identifier=True,
                synonyms=["name", "full_name", "person"]
            )
        }
    )
    
    # Create table metadata
    table_metadata = TableMetadata(
        table_name="family_relations",
        columns=[
            ColumnMetadata(
                name="person_name_a",
                data_type="varchar",
                nullable=False,
                unique_count=5,
                total_count=5,
                sample_values=["Alice", "Alice", "Bob", "Carol", "Alice"],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="person_name_b",
                data_type="varchar",
                nullable=False,
                unique_count=5,
                total_count=5,
                sample_values=["Bob", "Carol", "Carol", "David", "Eve"],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="relation_type",
                data_type="varchar",
                nullable=False,
                unique_count=3,
                total_count=5,
                sample_values=["spouse", "parent", "parent", "sibling", "parent"],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="relationship_start_date",
                data_type="date",
                nullable=True,
                sample_values=["2015-06-20", "1990-03-15", "1990-03-15", "1992-08-10", "1995-11-22"],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="is_active",
                data_type="boolean",
                nullable=False,
                sample_values=[True, True, True, True, True],
                is_primary_key=False,
                is_foreign_key=False
            )
        ],
        row_count=5,
        sample_rows=[
            {
                "person_name_a": "Alice",
                "person_name_b": "Bob",
                "relation_type": "spouse",
                "relationship_start_date": "2015-06-20",
                "is_active": True
            },
            {
                "person_name_a": "Alice",
                "person_name_b": "Carol",
                "relation_type": "parent",
                "relationship_start_date": "1990-03-15",
                "is_active": True
            },
            {
                "person_name_a": "Bob",
                "person_name_b": "Carol",
                "relation_type": "parent",
                "relationship_start_date": "1990-03-15",
                "is_active": True
            },
            {
                "person_name_a": "Carol",
                "person_name_b": "David",
                "relation_type": "sibling",
                "relationship_start_date": "1992-08-10",
                "is_active": True
            },
            {
                "person_name_a": "Alice",
                "person_name_b": "Eve",
                "relation_type": "parent",
                "relationship_start_date": "1995-11-22",
                "is_active": True
            }
        ],
        primary_keys=[],
        foreign_keys={}
    )
    
    # Configure pipeline
    config = PipelineConfig(
        openai_api_key="YOUR_API_KEY_HERE",  # Replace with your key
        openai_model="gpt-4o"
    )
    
    # Create pipeline
    pipeline = TableToKGPipeline(ontology_registry, config)
    
    # Process table
    kg = pipeline.process_table(table_metadata)
    
    # Display results
    print_knowledge_graph_summary(kg)
    print_sample_triplets(kg, num_samples=5)
    
    return kg


# ============================================================================
# EXAMPLE 2: Customer Purchases Table
# ============================================================================

def example_customer_purchases():
    """Example with customer purchases - demonstrates simple edges"""
    
    print("\n" + "="*80)
    print("EXAMPLE 2: Customer Purchases Table")
    print("="*80)
    
    # Define ontologies
    ontology_registry = OntologyRegistry(
        ontologies={
            "email": OntologyDefinition(
                name="email",
                description="Email address",
                data_type="string",
                patterns=[r'^[\w\.-]+@[\w\.-]+\.\w+$'],
                examples=["user@example.com"],
                is_identifier=True,
                synonyms=["email_address", "contact_email"]
            )
        }
    )
    
    # Create table metadata
    table_metadata = TableMetadata(
        table_name="customer_purchases",
        columns=[
            ColumnMetadata(
                name="customer_email",
                data_type="varchar",
                nullable=False,
                unique_count=3,
                total_count=5,
                sample_values=[
                    "alice@example.com",
                    "bob@example.com",
                    "alice@example.com",
                    "carol@example.com",
                    "bob@example.com"
                ],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="product_id",
                data_type="integer",
                nullable=False,
                unique_count=4,
                total_count=5,
                sample_values=[101, 102, 103, 101, 104],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="product_name",
                data_type="varchar",
                nullable=False,
                unique_count=4,
                total_count=5,
                sample_values=["Laptop", "Mouse", "Keyboard", "Laptop", "Monitor"],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="purchase_amount",
                data_type="decimal",
                nullable=False,
                sample_values=[1200.00, 25.99, 89.99, 1200.00, 350.00],
                is_primary_key=False,
                is_foreign_key=False
            ),
            ColumnMetadata(
                name="purchase_date",
                data_type="date",
                nullable=False,
                sample_values=["2024-01-15", "2024-01-16", "2024-01-17", "2024-01-18", "2024-01-19"],
                is_primary_key=False,
                is_foreign_key=False
            )
        ],
        row_count=5,
        sample_rows=[
            {
                "customer_email": "alice@example.com",
                "product_id": 101,
                "product_name": "Laptop",
                "purchase_amount": 1200.00,
                "purchase_date": "2024-01-15"
            },
            {
                "customer_email": "bob@example.com",
                "product_id": 102,
                "product_name": "Mouse",
                "purchase_amount": 25.99,
                "purchase_date": "2024-01-16"
            },
            {
                "customer_email": "alice@example.com",
                "product_id": 103,
                "product_name": "Keyboard",
                "purchase_amount": 89.99,
                "purchase_date": "2024-01-17"
            },
            {
                "customer_email": "carol@example.com",
                "product_id": 101,
                "product_name": "Laptop",
                "purchase_amount": 1200.00,
                "purchase_date": "2024-01-18"
            },
            {
                "customer_email": "bob@example.com",
                "product_id": 104,
                "product_name": "Monitor",
                "purchase_amount": 350.00,
                "purchase_date": "2024-01-19"
            }
        ],
        primary_keys=[],
        foreign_keys={}
    )
    
    # Configure pipeline
    config = PipelineConfig(
        openai_api_key="YOUR_API_KEY_HERE",  # Replace with your key
        openai_model="gpt-4o"
    )
    
    # Create pipeline
    pipeline = TableToKGPipeline(ontology_registry, config)
    
    # Process table
    kg = pipeline.process_table(table_metadata)
    
    # Display results
    print_knowledge_graph_summary(kg)
    print_sample_triplets(kg, num_samples=5)
    
    return kg


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def print_knowledge_graph_summary(kg):
    """Print summary of knowledge graph"""
    print(f"\n{'='*80}")
    print(f"KNOWLEDGE GRAPH SUMMARY")
    print(f"{'='*80}")
    print(f"Table: {kg.table_name}")
    print(f"Nodes: {len(kg.nodes)}")
    print(f"Edges: {len(kg.edges)}")
    print(f"Triplets: {len(kg.triplets)}")
    
    # Show node types
    node_types = {}
    for node in kg.nodes:
        node_types[node.type] = node_types.get(node.type, 0) + 1
    
    print(f"\nNode Types:")
    for node_type, count in node_types.items():
        print(f"  - {node_type}: {count}")
    
    # Show edge types
    edge_types = {}
    for edge in kg.edges:
        edge_types[edge.label] = edge_types.get(edge.label, 0) + 1
    
    print(f"\nEdge Types:")
    for edge_type, count in edge_types.items():
        print(f"  - {edge_type}: {count}")


def print_sample_triplets(kg, num_samples=3):
    """Print sample triplets"""
    print(f"\n{'='*80}")
    print(f"SAMPLE TRIPLETS (first {num_samples}):")
    print(f"{'='*80}")
    
    for i, triplet in enumerate(kg.triplets[:num_samples], 1):
        print(f"\nTriplet {i}:")
        print(f"  Source: {triplet.source.label} (type: {triplet.source.type}, id: {triplet.source.id})")
        print(f"  Edge: {triplet.edge.label}")
        if triplet.edge.properties.properties:
            props = {k: v for k, v in triplet.edge.properties.properties.items() if not k.startswith('_')}
            if props:
                print(f"    Properties: {props}")
        print(f"  Target: {triplet.target.label} (type: {triplet.target.type}, id: {triplet.target.id})")
        
        # Show story
        print(f"  Story: \"{triplet.source.label} {triplet.edge.label.lower().replace('_', ' ')} {triplet.target.label}\"")


def save_knowledge_graph(kg, filename):
    """Save knowledge graph to JSON file"""
    kg_dict = kg.model_dump()
    
    with open(filename, 'w') as f:
        json.dump(kg_dict, f, indent=2, default=str)
    
    print(f"\nKnowledge graph saved to: {filename}")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Run examples
    print("\nRunning Table-to-KG Pipeline Examples...")
    print("Note: Make sure to set your OpenAI API key in the code!")
    
    # Example 1: Family Relations
    kg1 = example_family_relations()
    save_knowledge_graph(kg1, "family_relations_kg.json")
    
    # Example 2: Customer Purchases
    kg2 = example_customer_purchases()
    save_knowledge_graph(kg2, "customer_purchases_kg.json")
    
    print("\n" + "="*80)
    print("Examples complete!")
    print("="*80)
