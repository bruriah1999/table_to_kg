# Pipeline Architecture Diagram

## Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TABLE-TO-KG PIPELINE                         │
│                                                                     │
│  Input: TableMetadata + OntologyRegistry + PipelineConfig          │
│  Output: TableKnowledgeGraph (Nodes, Edges, Triplets)             │
└─────────────────────────────────────────────────────────────────────┘
```

## 8-Stage Pipeline Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 1: TABLE ANALYSIS                                             │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Input: TableMetadata                                               │
│                                                                      │
│  ┌────────────────┐    ┌──────────────────┐    ┌─────────────────┐ │
│  │ Ontology       │───▶│ LLM Infer Column │───▶│ LLM Analyze     │ │
│  │ Matching       │    │ Types            │    │ Table Story     │ │
│  └────────────────┘    └──────────────────┘    └─────────────────┘ │
│         │                      │                        │           │
│         │                      │                        │           │
│         ▼                      ▼                        ▼           │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              TableAnalysis Object                            │  │
│  │  • table_semantic_type                                       │  │
│  │  • table_purpose (LLM generated)                            │  │
│  │  • ontology_matches                                          │  │
│  │  • inferred_column_types (LLM inferred)                      │  │
│  │  • strong_id_columns                                         │  │
│  │  • relationship_descriptor_columns                           │  │
│  │  • story_context (domain, entities, patterns)                │  │
│  └──────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 2: COLUMN CLASSIFICATION                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  For each column, determine role:                                   │
│                                                                      │
│  ┌─────────────┐                                                    │
│  │ Column      │──┐                                                 │
│  └─────────────┘  │                                                 │
│                   │                                                 │
│                   ├──▶ NODE_ONTOLOGY (ontology match, identifier)   │
│                   ├──▶ NODE_STRONG_ID (high uniqueness, joinable)   │
│                   ├──▶ NODE_ENTITY (foreign key)                    │
│                   ├──▶ PROPERTY_NODE (descriptive attribute)        │
│                   ├──▶ PROPERTY_EDGE (temporal, relational)         │
│                   └──▶ IGNORED (relationship descriptor)            │
│                                                                      │
│  Output: TableColumnClassification                                  │
│    • node_columns: ["person_name_a", "person_name_b"]              │
│    • property_columns: ["relationship_start_date"]                  │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 3: GRAPH SCHEMA DESIGN                                        │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Create Node Schemas:                                               │
│  ┌────────────────────────────────────────────────────────┐         │
│  │ For each node column:                                  │         │
│  │  • Determine node_type (Person, PhoneNumber, etc.)     │         │
│  │  • Set ID pattern (ontology, strong_id, entity)        │         │
│  │  • Set label pattern (value_only, type_prefix)         │         │
│  │  • Assign property_columns                             │         │
│  └────────────────────────────────────────────────────────┘         │
│                                                                      │
│  Create Edge Schemas (Story-Driven):                                │
│  ┌────────────────────────────────────────────────────────┐         │
│  │ IF relationship_descriptor_columns exist:              │         │
│  │   ┌──────────────────────────────────────────────┐     │         │
│  │   │ LLM: Generate relationship labels            │     │         │
│  │   │                                              │     │         │
│  │   │ Input: descriptor values ["spouse",         │     │         │
│  │   │                          "parent",           │     │         │
│  │   │                          "sibling"]          │     │         │
│  │   │                                              │     │         │
│  │   │ Output: {"spouse": "IS_SPOUSE_OF",          │     │         │
│  │   │          "parent": "IS_PARENT_OF",          │     │         │
│  │   │          "sibling": "IS_SIBLING_OF"}        │     │         │
│  │   └──────────────────────────────────────────────┘     │         │
│  │                                                        │         │
│  │   Create EdgeSchema for each descriptor value         │         │
│  │                                                        │         │
│  │ ELSE:                                                  │         │
│  │   ┌──────────────────────────────────────────────┐     │         │
│  │   │ LLM: Infer relationship label                │     │         │
│  │   │                                              │     │         │
│  │   │ Input: (Person, PhoneNumber) pair           │     │         │
│  │   │                                              │     │         │
│  │   │ Output: "HAS_PHONE"                          │     │         │
│  │   └──────────────────────────────────────────────┘     │         │
│  │                                                        │         │
│  │   Create EdgeSchema with inferred label               │         │
│  └────────────────────────────────────────────────────────┘         │
│                                                                      │
│  Output: GraphSchema                                                │
│    • node_schemas: [NodeSchemaDefinition, ...]                      │
│    • edge_schemas: [EdgeSchemaDefinition, ...]                      │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 4: EXTRACT NODES                                              │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  For each NodeSchemaDefinition:                                     │
│    For each sample_row:                                             │
│      ┌──────────────────────────────────────────────┐               │
│      │ value = row[source_column]                   │               │
│      │                                              │               │
│      │ node_id = generate_node_id(value, schema)   │               │
│      │   Examples:                                  │               │
│      │   • "person:alice"                           │               │
│      │   • "phone:+1234567890"                      │               │
│      │   • "orders:order_id:12345"                  │               │
│      │                                              │               │
│      │ node = Node(                                 │               │
│      │   id=node_id,                                │               │
│      │   value=value,                               │               │
│      │   label=generate_label(value),               │               │
│      │   type=node_type,                            │               │
│      │   properties={...}                           │               │
│      │ )                                            │               │
│      └──────────────────────────────────────────────┘               │
│                                                                      │
│  Deduplication: Same node_id = merge properties                     │
│                                                                      │
│  Output: List[Node]                                                 │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 5: BUILD EDGES                                                │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  For each EdgeSchemaDefinition:                                     │
│    For each sample_row:                                             │
│      ┌──────────────────────────────────────────────┐               │
│      │ source_node = lookup(row[source_column])     │               │
│      │ target_node = lookup(row[target_column])     │               │
│      │                                              │               │
│      │ IF uses_descriptor_column:                   │               │
│      │   descriptor = row[descriptor_column]        │               │
│      │   IF descriptor == edge_schema.value:        │               │
│      │     Create edge with specific label          │               │
│      │                                              │               │
│      │ edge = Edge(                                 │               │
│      │   source_node_id=source_node.id,             │               │
│      │   target_node_id=target_node.id,             │               │
│      │   label="IS_SPOUSE_OF",  # Story-driven!     │               │
│      │   properties={...}                           │               │
│      │ )                                            │               │
│      └──────────────────────────────────────────────┘               │
│                                                                      │
│  Deduplication: Same (source, target, label) = skip                 │
│                                                                      │
│  Output: List[Edge]                                                 │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 6: ATTACH PROPERTIES                                          │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Enrich nodes and edges with metadata:                              │
│                                                                      │
│  Node properties:                                                   │
│    • _provenance: {source_table, source_column, extracted_at}       │
│    • _data_type: column data type                                   │
│    • _ontology: matched ontology name                               │
│                                                                      │
│  Edge properties:                                                   │
│    • _provenance: {source_table, created_from, extracted_at}        │
│    • Temporal attributes (dates, timestamps)                        │
│    • Relational metadata                                            │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 7: BUILD TRIPLETS                                             │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  For each edge:                                                     │
│    ┌──────────────────────────────────────────────┐                 │
│    │ source_node = find_by_id(edge.source_id)     │                 │
│    │ target_node = find_by_id(edge.target_id)     │                 │
│    │                                              │                 │
│    │ triplet = Triplet(                           │                 │
│    │   source=source_node,                        │                 │
│    │   edge=edge,                                 │                 │
│    │   target=target_node                         │                 │
│    │ )                                            │                 │
│    └──────────────────────────────────────────────┘                 │
│                                                                      │
│  Output: List[Triplet]                                              │
│                                                                      │
│  Example Triplet:                                                   │
│    Alice --[IS_SPOUSE_OF]--> Bob                                    │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 8: VALIDATION                                                 │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Checks:                                                            │
│    ✓ Node ID uniqueness                                            │
│    ✓ Edge references valid nodes                                   │
│    ✓ No orphaned edges                                             │
│    ✓ Minimal graph size (nodes > 0)                                │
│                                                                      │
│  Output: TableKnowledgeGraph (validated)                            │
└──────────────────────────────────────────────────────────────────────┘
```

## LLM Integration Points

```
┌────────────────────────────────────────────────────────────────┐
│                    LLM CALLS IN PIPELINE                       │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ 1. Column Type Inference (Stage 1)                            │
│    ┌──────────────────────────────────────────────────────┐   │
│    │ Input: Column name, type, sample values              │   │
│    │ Prompt: "What semantic type is this?"                │   │
│    │ Output: {semantic_type, is_identifier,               │   │
│    │          is_relationship_descriptor, ...}            │   │
│    └──────────────────────────────────────────────────────┘   │
│                                                                │
│ 2. Table Story Analysis (Stage 1)                             │
│    ┌──────────────────────────────────────────────────────┐   │
│    │ Input: Table structure, sample rows                  │   │
│    │ Prompt: "What story does this table tell?"           │   │
│    │ Output: {semantic_type, purpose, domain,             │   │
│    │          primary_entities, relationship_patterns}    │   │
│    └──────────────────────────────────────────────────────┘   │
│                                                                │
│ 3. Descriptor-Based Relationship Labels (Stage 3)             │
│    ┌──────────────────────────────────────────────────────┐   │
│    │ Input: Descriptor values ["spouse", "parent"]        │   │
│    │ Prompt: "Generate edge labels for these"             │   │
│    │ Output: {"spouse": "IS_SPOUSE_OF",                   │   │
│    │          "parent": "IS_PARENT_OF"}                   │   │
│    └──────────────────────────────────────────────────────┘   │
│                                                                │
│ 4. Simple Relationship Inference (Stage 3)                    │
│    ┌──────────────────────────────────────────────────────┐   │
│    │ Input: (Person, PhoneNumber) entity pair             │   │
│    │ Prompt: "What's the natural relationship?"           │   │
│    │ Output: "HAS_PHONE"                                   │   │
│    └──────────────────────────────────────────────────────┘   │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

## Example Transformation

```
INPUT TABLE: family_relations
┌────────────┬────────────┬──────────────┐
│ person_a   │ person_b   │ relation_type│
├────────────┼────────────┼──────────────┤
│ Alice      │ Bob        │ spouse       │
│ Alice      │ Carol      │ parent       │
│ Bob        │ Carol      │ parent       │
└────────────┴────────────┴──────────────┘

                    ▼ PIPELINE ▼

OUTPUT KNOWLEDGE GRAPH:

Nodes:
  • person:alice (type: Person, label: "Alice")
  • person:bob (type: Person, label: "Bob")
  • person:carol (type: Person, label: "Carol")

Edges (Story-Driven):
  • person:alice --[IS_SPOUSE_OF]--> person:bob
  • person:alice --[IS_PARENT_OF]--> person:carol
  • person:bob --[IS_PARENT_OF]--> person:carol

Triplets:
  1. Alice IS_SPOUSE_OF Bob
  2. Alice IS_PARENT_OF Carol
  3. Bob IS_PARENT_OF Carol

Story Path:
  Alice → Bob → Carol
  "Alice is spouse of Bob, and both are parents of Carol"
```

## Key Design Principles

### 1. Story-Driven Edges
```
❌ Generic:  person --[RELATED_TO]--> phone
✅ Specific: person --[HAS_PHONE]--> phone

❌ Generic:  person --[CONNECTED]--> person
✅ Specific: person --[IS_SPOUSE_OF]--> person
```

### 2. Stable Node IDs
```
Same entity across tables = Same ID

Table 1 (family_relations):
  Node: person:alice

Table 2 (phone_records):
  Node: person:alice  ← Same ID!

Enables: Cross-table entity resolution
```

### 3. Relationship Descriptors → Edge Labels
```
Column: relation_type
Values: ["spouse", "parent", "sibling"]

Traditional: All rows → RELATED_TO edge
Pipeline:    "spouse"  → IS_SPOUSE_OF edge
             "parent"  → IS_PARENT_OF edge
             "sibling" → IS_SIBLING_OF edge
```

### 4. LLM Intelligence
```
Without LLM:
  • Rule-based type detection
  • Generic edge labels
  • Limited context understanding

With LLM:
  • Semantic type inference from values
  • Domain-aware relationship labels
  • Story-driven graph design
```
