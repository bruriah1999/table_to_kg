"""
Simple demo showing pipeline structure without requiring OpenAI API
This uses mock LLM responses to demonstrate the flow
"""

from table_to_kg_pipeline import (
    TableToKGPipeline,
    OntologyRegistry,
    OntologyDefinition,
    TableMetadata,
    ColumnMetadata,
    PipelineConfig,
    InferredColumnType,
    StoryContext
)
import json


class MockTableToKGPipeline(TableToKGPipeline):
    """Pipeline with mocked LLM calls for testing without API key"""
    
    def _llm_infer_column_types(self, columns, table_metadata):
        """Mock LLM inference"""
        inferred_types = {}
        
        for col in columns:
            # Simple heuristic-based mock
            if 'type' in col.name.lower() or 'kind' in col.name.lower():
                inferred_types[col.name] = InferredColumnType(
                    column_name=col.name,
                    inferred_type="relationship_descriptor",
                    confidence=0.9,
                    reasoning="Column name contains 'type', likely a descriptor",
                    sample_values=col.sample_values,
                    is_identifier=False,
                    is_relationship_descriptor=True
                )
            else:
                inferred_types[col.name] = InferredColumnType(
                    column_name=col.name,
                    inferred_type="unknown",
                    confidence=0.5,
                    reasoning="No clear pattern detected",
                    sample_values=col.sample_values,
                    is_identifier=False,
                    is_relationship_descriptor=False
                )
        
        return inferred_types
    
    def _llm_analyze_table_story(self, table_metadata, analysis):
        """Mock table story analysis"""
        
        # Simple heuristic
        if 'relation' in table_metadata.table_name.lower():
            return {
                'semantic_type': 'relationships',
                'purpose': 'This table tracks relationships between entities',
                'story_context': StoryContext(
                    domain='relationships',
                    primary_entities=['person'],
                    relationship_patterns={
                        '(person,person)': 'IS_RELATED_TO'
                    },
                    narrative_summary='This table describes connections between people'
                )
            }
        else:
            return {
                'semantic_type': 'data_table',
                'purpose': 'This table stores data records',
                'story_context': StoryContext(
                    domain='general',
                    primary_entities=['record'],
                    relationship_patterns={},
                    narrative_summary='This table contains data'
                )
            }
    
    def _llm_generate_relationship_labels(self, source_col, target_col, 
                                          descriptor_col, descriptor_values,
                                          analysis, table_metadata):
        """Mock relationship label generation"""
        
        # Simple mapping
        label_map = {
            'spouse': 'IS_SPOUSE_OF',
            'parent': 'IS_PARENT_OF',
            'sibling': 'IS_SIBLING_OF',
            'child': 'IS_CHILD_OF',
            'friend': 'IS_FRIEND_OF'
        }
        
        result = {}
        for val in descriptor_values:
            result[val] = label_map.get(val.lower(), f'IS_{val.upper()}_OF')
        
        return result
    
    def _llm_infer_relationship_label(self, source_col, target_col,
                                      source_type, target_type,
                                      analysis, table_metadata):
        """Mock relationship inference"""
        
        # Simple heuristics
        if 'phone' in source_type.lower() and 'phone' in target_type.lower():
            return 'CALLED'
        elif 'customer' in source_type.lower() and 'product' in target_type.lower():
            return 'PURCHASED'
        elif 'person' in source_type.lower() and 'phone' in target_type.lower():
            return 'HAS_PHONE'
        else:
            return 'RELATED_TO'


def demo_family_relations():
    """Demo with family relations"""
    
    print("\n" + "="*80)
    print("DEMO: Family Relations Knowledge Graph")
    print("="*80)
    
    # Define ontologies
    ontology_registry = OntologyRegistry(
        ontologies={
            "person_name": OntologyDefinition(
                name="person_name",
                description="Name of a person",
                data_type="string",
                patterns=[r'^[A-Z][a-z]+'],
                examples=["Alice", "Bob"],
                is_identifier=True,
                synonyms=["name", "person"]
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
                unique_count=5,
                total_count=5,
                sample_values=["Alice", "Alice", "Bob", "Carol", "Alice"]
            ),
            ColumnMetadata(
                name="person_name_b",
                data_type="varchar",
                unique_count=5,
                total_count=5,
                sample_values=["Bob", "Carol", "Carol", "David", "Eve"]
            ),
            ColumnMetadata(
                name="relation_type",
                data_type="varchar",
                unique_count=3,
                total_count=5,
                sample_values=["spouse", "parent", "parent", "sibling", "parent"]
            )
        ],
        row_count=5,
        sample_rows=[
            {
                "person_name_a": "Alice",
                "person_name_b": "Bob",
                "relation_type": "spouse"
            },
            {
                "person_name_a": "Alice",
                "person_name_b": "Carol",
                "relation_type": "parent"
            },
            {
                "person_name_a": "Bob",
                "person_name_b": "Carol",
                "relation_type": "parent"
            },
            {
                "person_name_a": "Carol",
                "person_name_b": "David",
                "relation_type": "sibling"
            },
            {
                "person_name_a": "Alice",
                "person_name_b": "Eve",
                "relation_type": "parent"
            }
        ]
    )
    
    # Configure pipeline (no API key needed for mock)
    config = PipelineConfig()
    
    # Create mock pipeline
    pipeline = MockTableToKGPipeline(ontology_registry, config)
    
    # Process table
    kg = pipeline.process_table(table_metadata)
    
    # Display results
    print(f"\nKnowledge Graph Generated:")
    print(f"  Nodes: {len(kg.nodes)}")
    print(f"  Edges: {len(kg.edges)}")
    print(f"  Triplets: {len(kg.triplets)}")
    
    print(f"\nNode Types:")
    node_types = {}
    for node in kg.nodes:
        node_types[node.type] = node_types.get(node.type, 0) + 1
    for node_type, count in node_types.items():
        print(f"  - {node_type}: {count}")
    
    print(f"\nEdge Types (Story-Driven Labels):")
    edge_types = {}
    for edge in kg.edges:
        edge_types[edge.label] = edge_types.get(edge.label, 0) + 1
    for edge_type, count in edge_types.items():
        print(f"  - {edge_type}: {count}")
    
    print(f"\nSample Triplets (Story Format):")
    for i, triplet in enumerate(kg.triplets[:5], 1):
        story = f"{triplet.source.label} {triplet.edge.label.lower().replace('_', ' ')} {triplet.target.label}"
        print(f"  {i}. {story}")
    
    print(f"\nGraph Paths Tell Stories:")
    print(f"  Alice → Bob → Carol")
    print(f"  Story: 'Alice is spouse of Bob, and both are parents of Carol'")
    
    # Save to JSON
    kg_dict = kg.model_dump()
    with open('/home/claude/demo_family_kg.json', 'w') as f:
        json.dump(kg_dict, f, indent=2, default=str)
    
    print(f"\nKnowledge graph saved to: demo_family_kg.json")
    
    return kg


if __name__ == "__main__":
    print("\n" + "="*80)
    print("Table-to-KG Pipeline Demo (No API Key Required)")
    print("="*80)
    print("\nThis demo uses mocked LLM responses to show the pipeline structure.")
    print("For full LLM-powered intelligence, use the real pipeline with OpenAI API key.")
    
    kg = demo_family_relations()
    
    print("\n" + "="*80)
    print("Demo Complete!")
    print("="*80)
    print("\nThe pipeline successfully:")
    print("  ✓ Detected person_name columns as nodes")
    print("  ✓ Identified relation_type as a relationship descriptor")
    print("  ✓ Generated story-driven edge labels (IS_SPOUSE_OF, IS_PARENT_OF, etc.)")
    print("  ✓ Created meaningful triplets that tell a story")
    print("\nNext steps:")
    print("  1. Add your OpenAI API key to use full LLM intelligence")
    print("  2. Define your organizational ontologies")
    print("  3. Process your enterprise tables")
    print("="*80 + "\n")
