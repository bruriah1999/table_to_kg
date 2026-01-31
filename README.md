# Table-to-Knowledge Graph Pipeline

A sophisticated Python pipeline that converts database tables into story-driven knowledge graphs using LLM intelligence.

## Features

- **Story-Driven Edges**: Generates meaningful relationship verbs (e.g., "CALLED", "PURCHASED", "IS_SPOUSE_OF") instead of generic connections
- **LLM-Powered Intelligence**: Uses OpenAI GPT-4 to:
  - Infer semantic types from column values
  - Understand table narratives and purposes
  - Generate contextual relationship labels
  - Map descriptor values to specific edge types
- **Ontology Matching**: Matches columns to organizational ontologies
- **Relationship Descriptors**: Automatically detects columns like "relation_type" and converts values into distinct edge labels
- **Entity Resolution**: Stable node IDs enable cross-table entity linking
- **Flexible Configuration**: Highly customizable via Pydantic models

## Installation

```bash
pip install -r requirements.txt
```

### Requirements

- Python 3.8+
- openai
- pydantic

## Quick Start

### 1. Define Your Ontologies

```python
from table_to_kg_pipeline import OntologyRegistry, OntologyDefinition

ontology_registry = OntologyRegistry(
    ontologies={
        "person_name": OntologyDefinition(
            name="person_name",
            description="Name of a person",
            data_type="string",
            patterns=[r'^[A-Z][a-z]+'],
            examples=["Alice", "Bob"],
            is_identifier=True,
            synonyms=["name", "full_name"]
        ),
        "phone": OntologyDefinition(
            name="phone",
            description="Phone number",
            data_type="string",
            patterns=[r'^\+?\d{10,}$'],
            examples=["+1234567890"],
            is_identifier=True,
            synonyms=["phone_number", "mobile"]
        )
    }
)
```

### 2. Prepare Table Metadata

```python
from table_to_kg_pipeline import TableMetadata, ColumnMetadata

table_metadata = TableMetadata(
    table_name="family_relations",
    columns=[
        ColumnMetadata(
            name="person_name_a",
            data_type="varchar",
            sample_values=["Alice", "Bob", "Carol"],
            unique_count=3,
            total_count=5
        ),
        ColumnMetadata(
            name="person_name_b",
            data_type="varchar",
            sample_values=["Bob", "Carol", "David"],
            unique_count=3,
            total_count=5
        ),
        ColumnMetadata(
            name="relation_type",
            data_type="varchar",
            sample_values=["spouse", "parent", "sibling"],
            unique_count=3,
            total_count=5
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
        # ... more rows
    ]
)
```

### 3. Configure and Run Pipeline

```python
from table_to_kg_pipeline import TableToKGPipeline, PipelineConfig

# Configure
config = PipelineConfig(
    openai_api_key="your-openai-api-key",
    openai_model="gpt-4o"
)

# Create pipeline
pipeline = TableToKGPipeline(ontology_registry, config)

# Process table
kg = pipeline.process_table(table_metadata)

# Access results
print(f"Nodes: {len(kg.nodes)}")
print(f"Edges: {len(kg.edges)}")
print(f"Triplets: {len(kg.triplets)}")
```

### 4. Explore Results

```python
# View triplets
for triplet in kg.triplets[:5]:
    print(f"{triplet.source.label} --[{triplet.edge.label}]--> {triplet.target.label}")

# Example output:
# Alice --[IS_SPOUSE_OF]--> Bob
# Alice --[IS_PARENT_OF]--> Carol
# Bob --[IS_PARENT_OF]--> Carol
```

## How It Works

### Pipeline Stages

1. **Analysis**: LLM examines table structure and infers semantic types
2. **Classification**: Determines which columns become nodes vs properties
3. **Schema Design**: Creates graph schema with story-driven edge labels
4. **Node Extraction**: Creates nodes with stable IDs for cross-table linking
5. **Edge Building**: Generates edges with meaningful relationship verbs
6. **Property Attachment**: Enriches nodes and edges with metadata
7. **Triplet Building**: Combines into (source, edge, target) triplets
8. **Validation**: Ensures graph integrity

### Key Concepts

#### Story-Driven Edges

Traditional approaches create generic edges like "RELATED_TO" or "HAS_CONNECTION". This pipeline generates meaningful verbs:

```
❌ Bad: person --[RELATED_TO]--> phone
✅ Good: person --[HAS_PHONE]--> phone

❌ Bad: person --[CONNECTED_TO]--> person
✅ Good: person --[IS_SPOUSE_OF]--> person
```

#### Relationship Descriptors

Columns that describe relationships (like "relation_type" with values ["spouse", "parent", "sibling"]) are automatically detected and converted into specific edge types:

```python
# Input table row:
{"person_a": "Alice", "person_b": "Bob", "relation_type": "spouse"}

# Output edge:
Alice --[IS_SPOUSE_OF]--> Bob
```

#### Stable Node IDs

Nodes use semantic IDs that remain consistent across tables:

```python
# Person nodes always use pattern: "person:normalized_name"
"person:alice"  # Same ID in family_relations, phone_records, etc.

# Enables cross-table entity resolution
```

## Examples

See `example_usage.py` for complete working examples:

1. **Family Relations**: Demonstrates descriptor-based edges
2. **Customer Purchases**: Demonstrates simple relationship inference

Run examples:

```bash
python example_usage.py
```

## Configuration Options

```python
config = PipelineConfig(
    # OpenAI settings
    openai_api_key="your-key",
    openai_model="gpt-4o",
    
    # Node creation thresholds
    min_unique_ratio_for_node=0.8,
    business_id_columns=[],  # Force specific columns to be nodes
    
    # Property limits
    max_properties_per_node=20,
    include_technical_metadata=False,
    
    # Edge settings
    create_implicit_edges=True,
    max_edges_per_node=100,
    
    # Sampling
    sample_size=1000,
    
    # Output
    include_provenance=True,
    include_metadata=True
)
```

## Output Format

The pipeline produces a `TableKnowledgeGraph` with:

```python
{
    "table_name": "family_relations",
    "nodes": [
        {
            "id": "person:alice",
            "value": "Alice",
            "label": "Alice",
            "type": "Person",
            "properties": {...}
        }
    ],
    "edges": [
        {
            "source_node_id": "person:alice",
            "target_node_id": "person:bob",
            "label": "IS_SPOUSE_OF",
            "type": "IS_SPOUSE_OF",
            "properties": {
                "relationship_start_date": "2015-06-20"
            }
        }
    ],
    "triplets": [
        {
            "source": {...},
            "edge": {...},
            "target": {...}
        }
    ]
}
```

## Best Practices

### 1. Provide Rich Sample Data

Include diverse sample values for better type inference:

```python
sample_values=["New York", "London", "Tokyo", "Paris"]  # Good
sample_values=["A", "B", "C"]  # Not enough context
```

### 2. Define Comprehensive Ontologies

Cover your domain's key entities:

```python
ontologies = {
    "person_name": ...,
    "phone": ...,
    "email": ...,
    "address": ...,
    "organization": ...,
    # etc.
}
```

### 3. Set Appropriate Thresholds

Adjust uniqueness ratio based on your data:

```python
# Strict - fewer nodes, more properties
config = PipelineConfig(min_unique_ratio_for_node=0.9)

# Lenient - more nodes, fewer properties
config = PipelineConfig(min_unique_ratio_for_node=0.6)
```

### 4. Validate Results

Always check the generated graph:

```python
# Inspect edge labels
for edge in kg.edges:
    print(edge.label)

# Verify they're meaningful, not generic
```

## Extending the Pipeline

### Custom Node ID Generation

Override `_generate_node_id` to customize ID patterns:

```python
def _generate_node_id(self, value, node_schema, table_name):
    # Custom logic
    return f"custom_prefix:{value}"
```

### Custom Edge Label Generation

Provide domain-specific templates:

```python
def _llm_generate_relationship_labels(self, ...):
    # Add custom logic before calling LLM
    custom_mappings = {
        "manager": "MANAGES",
        "employee": "WORKS_FOR"
    }
    # ...
```

## Troubleshooting

### LLM API Errors

If OpenAI API calls fail, the pipeline falls back to heuristics:

```python
# You'll see warnings:
Warning: LLM column type inference failed: <error>
# Pipeline continues with rule-based classification
```

### No Edges Created

Check if nodes were created from different columns:

```python
if len(kg.edges) == 0:
    print("Node columns:", classification.node_columns)
    # Need at least 2 node columns for edges
```

### Unexpected Edge Labels

Review the LLM prompts and adjust temperature:

```python
config = PipelineConfig(
    openai_model="gpt-4o",
    # Lower temperature = more consistent
)
```

## License

MIT

## Contributing

Contributions welcome! Please submit PRs or open issues.

## Roadmap

- [ ] Support for multi-table graph merging
- [ ] Neo4j export functionality
- [ ] Visualization tools
- [ ] Entity deduplication across tables
- [ ] Support for additional LLM providers (Anthropic Claude, etc.)
