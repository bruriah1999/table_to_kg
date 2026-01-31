"""
Table-to-Knowledge Graph Pipeline
Complete Python Implementation with LLM-powered Story-Driven Edge Generation
"""

import re
import json
from typing import Any, Dict, List, Optional, Tuple, Set
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field
import openai


# ============================================================================
# CORE PYDANTIC MODELS
# ============================================================================

class OntologyDefinition(BaseModel):
    """Definition of an organizational ontology"""
    name: str
    description: str
    data_type: str
    patterns: Optional[List[str]] = None
    examples: List[str]
    is_identifier: bool
    synonyms: List[str] = Field(default_factory=list)


class OntologyRegistry(BaseModel):
    """Registry of all organizational ontologies"""
    ontologies: Dict[str, OntologyDefinition]
    
    def match_column(
        self, 
        column_name: str, 
        column_type: str, 
        sample_values: List[Any]
    ) -> Optional[OntologyDefinition]:
        """Match a column to an ontology using name, type, and value patterns"""
        column_lower = column_name.lower()
        
        for onto_name, onto_def in self.ontologies.items():
            # Check synonyms and name match
            if column_lower == onto_name.lower():
                return onto_def
            
            for synonym in onto_def.synonyms:
                if synonym.lower() in column_lower:
                    return onto_def
            
            # Check patterns if available
            if onto_def.patterns:
                for pattern in onto_def.patterns:
                    if re.search(pattern, column_name, re.IGNORECASE):
                        # Verify with sample values if possible
                        if self._validate_with_samples(onto_def, sample_values):
                            return onto_def
        
        return None
    
    def _validate_with_samples(
        self, 
        ontology: OntologyDefinition, 
        sample_values: List[Any]
    ) -> bool:
        """Validate ontology match using sample values"""
        if not sample_values or not ontology.patterns:
            return True
        
        # Check if at least 50% of samples match the pattern
        matches = 0
        for value in sample_values[:10]:  # Check first 10
            if value is None:
                continue
            value_str = str(value)
            for pattern in ontology.patterns:
                if re.search(pattern, value_str):
                    matches += 1
                    break
        
        return matches >= len([v for v in sample_values[:10] if v is not None]) * 0.5


class ColumnMetadata(BaseModel):
    """Metadata about a single column"""
    name: str
    data_type: str
    nullable: bool = True
    unique_count: Optional[int] = None
    total_count: Optional[int] = None
    sample_values: List[Any] = Field(default_factory=list)
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    matched_ontology: Optional[str] = None
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_references: Optional[str] = None


class TableMetadata(BaseModel):
    """Complete metadata about a table"""
    table_name: str
    schema_name: Optional[str] = None
    columns: List[ColumnMetadata]
    row_count: int
    sample_rows: List[Dict[str, Any]]
    primary_keys: List[str] = Field(default_factory=list)
    foreign_keys: Dict[str, str] = Field(default_factory=dict)
    indexes: List[str] = Field(default_factory=list)
    description: Optional[str] = None


class NodeProperties(BaseModel):
    """Properties attached to a node"""
    properties: Dict[str, Any] = Field(default_factory=dict)


class Node(BaseModel):
    """A node in the knowledge graph"""
    id: str
    value: Any
    label: str
    type: str
    properties: NodeProperties
    source_table: str
    source_column: Optional[str] = None


class EdgeProperties(BaseModel):
    """Properties attached to an edge"""
    properties: Dict[str, Any] = Field(default_factory=dict)


class Edge(BaseModel):
    """An edge in the knowledge graph"""
    source_node_id: str
    target_node_id: str
    label: str
    type: str
    properties: EdgeProperties
    source_table: str


class Triplet(BaseModel):
    """A single knowledge graph triplet"""
    source: Node
    edge: Edge
    target: Node


class TableKnowledgeGraph(BaseModel):
    """The complete knowledge graph for a table"""
    table_name: str
    nodes: List[Node]
    edges: List[Edge]
    triplets: List[Triplet]
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# ANALYSIS MODELS
# ============================================================================

class InferredColumnType(BaseModel):
    """Inferred semantic type of a column based on values"""
    column_name: str
    inferred_type: str
    confidence: float
    reasoning: str
    sample_values: List[Any]
    is_identifier: bool
    is_relationship_descriptor: bool


class StoryContext(BaseModel):
    """Narrative context for generating meaningful relationships"""
    domain: str
    primary_entities: List[str]
    relationship_patterns: Dict[str, str]
    narrative_summary: str


class TableAnalysis(BaseModel):
    """Results of deep table analysis"""
    table_semantic_type: str
    table_purpose: str
    ontology_matches: Dict[str, OntologyDefinition]
    inferred_column_types: Dict[str, InferredColumnType]
    strong_id_columns: List[str]
    relationship_descriptor_columns: List[str]
    story_context: StoryContext


class ColumnRole(str, Enum):
    """Role a column plays in the knowledge graph"""
    NODE_ONTOLOGY = "node_ontology"
    NODE_STRONG_ID = "node_strong_id"
    NODE_ENTITY = "node_entity"
    PROPERTY_NODE = "property_node"
    PROPERTY_EDGE = "property_edge"
    IGNORED = "ignored"


class ColumnClassification(BaseModel):
    """Classification of a single column"""
    column_name: str
    role: ColumnRole
    reasoning: str
    attached_to: Optional[str] = None


class TableColumnClassification(BaseModel):
    """Complete column classification for a table"""
    classifications: Dict[str, ColumnClassification]
    node_columns: List[str]
    property_columns: List[str]


class NodeSchemaDefinition(BaseModel):
    """Schema for a type of node to be created"""
    node_type: str
    source_column: str
    id_pattern: str
    label_pattern: str
    property_columns: List[str]


class EdgeSchemaDefinition(BaseModel):
    """Schema for a type of edge to be created"""
    edge_type: str
    source_node_column: str
    target_node_column: str
    relationship_label: str
    uses_descriptor_column: bool
    descriptor_column: Optional[str] = None
    descriptor_value: Optional[str] = None  # Specific value for this edge
    property_columns: List[str]
    is_story_edge: bool = True


class GraphSchema(BaseModel):
    """Complete schema for the knowledge graph to be built"""
    node_schemas: List[NodeSchemaDefinition]
    edge_schemas: List[EdgeSchemaDefinition]
    primary_entity: str


class PipelineConfig(BaseModel):
    """Configuration for the pipeline"""
    ontology_match_threshold: float = 0.8
    min_unique_ratio_for_node: float = 0.8
    business_id_columns: List[str] = Field(default_factory=list)
    max_properties_per_node: int = 20
    include_technical_metadata: bool = False
    create_implicit_edges: bool = True
    max_edges_per_node: int = 100
    sample_size: int = 1000
    min_data_quality_score: float = 0.5
    include_provenance: bool = True
    include_metadata: bool = True
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"


# ============================================================================
# MAIN PIPELINE CLASS
# ============================================================================

class TableToKGPipeline:
    """Main pipeline for converting tables to knowledge graphs"""
    
    def __init__(self, ontology_registry: OntologyRegistry, config: PipelineConfig):
        self.ontology_registry = ontology_registry
        self.config = config
        
        # Set OpenAI API key if provided
        if config.openai_api_key:
            openai.api_key = config.openai_api_key
    
    def process_table(self, table_metadata: TableMetadata) -> TableKnowledgeGraph:
        """Main entry point: Convert a table to a knowledge graph"""
        
        print(f"\n{'='*80}")
        print(f"Processing table: {table_metadata.table_name}")
        print(f"{'='*80}\n")
        
        # STAGE 1: Deep Analysis
        print("STAGE 1: Analyzing table...")
        analysis = self._analyze_table(table_metadata)
        print(f"  - Table type: {analysis.table_semantic_type}")
        print(f"  - Purpose: {analysis.table_purpose}")
        print(f"  - Domain: {analysis.story_context.domain}")
        
        # STAGE 2: Column Classification
        print("\nSTAGE 2: Classifying columns...")
        column_classification = self._classify_columns(table_metadata, analysis)
        print(f"  - Node columns: {len(column_classification.node_columns)}")
        print(f"  - Property columns: {len(column_classification.property_columns)}")
        
        # STAGE 3: Design Graph Schema
        print("\nSTAGE 3: Designing graph schema...")
        graph_schema = self._design_graph_schema(
            table_metadata, 
            column_classification, 
            analysis
        )
        print(f"  - Node types: {len(graph_schema.node_schemas)}")
        print(f"  - Edge types: {len(graph_schema.edge_schemas)}")
        
        # STAGE 4: Extract Nodes
        print("\nSTAGE 4: Extracting nodes...")
        nodes = self._extract_nodes(
            table_metadata, 
            column_classification, 
            graph_schema
        )
        print(f"  - Nodes created: {len(nodes)}")
        
        # STAGE 5: Build Edges
        print("\nSTAGE 5: Building edges...")
        edges = self._build_edges(
            table_metadata, 
            nodes, 
            column_classification, 
            graph_schema
        )
        print(f"  - Edges created: {len(edges)}")
        
        # STAGE 6: Attach Properties
        print("\nSTAGE 6: Attaching properties...")
        self._attach_properties(
            nodes, 
            edges, 
            table_metadata, 
            column_classification
        )
        
        # STAGE 7: Build Triplets
        print("\nSTAGE 7: Building triplets...")
        triplets = self._build_triplets(nodes, edges)
        print(f"  - Triplets created: {len(triplets)}")
        
        # STAGE 8: Validate
        print("\nSTAGE 8: Validating graph...")
        kg = TableKnowledgeGraph(
            table_name=table_metadata.table_name,
            nodes=nodes,
            edges=edges,
            triplets=triplets,
            metadata={
                "analysis": analysis.model_dump(),
                "schema": graph_schema.model_dump()
            }
        )
        
        self._validate_graph(kg)
        print("  - Validation passed!")
        
        print(f"\n{'='*80}")
        print(f"Pipeline complete!")
        print(f"{'='*80}\n")
        
        return kg
    
    # ========================================================================
    # STAGE 1: TABLE ANALYSIS
    # ========================================================================
    
    def _analyze_table(self, table_metadata: TableMetadata) -> TableAnalysis:
        """Deep analysis of table structure and content using LLM intelligence"""
        
        analysis = TableAnalysis(
            table_semantic_type="unknown",
            table_purpose="",
            ontology_matches={},
            inferred_column_types={},
            strong_id_columns=[],
            relationship_descriptor_columns=[],
            story_context=StoryContext(
                domain="general",
                primary_entities=[],
                relationship_patterns={},
                narrative_summary=""
            )
        )
        
        # Step 1: Match columns to known ontologies
        for column in table_metadata.columns:
            matched_ontology = self.ontology_registry.match_column(
                column_name=column.name,
                column_type=column.data_type,
                sample_values=column.sample_values
            )
            
            if matched_ontology:
                analysis.ontology_matches[column.name] = matched_ontology
                column.matched_ontology = matched_ontology.name
        
        # Step 2: Use LLM to infer semantic types from values
        unmatched_columns = [
            c for c in table_metadata.columns 
            if c.name not in analysis.ontology_matches
        ]
        
        if unmatched_columns:
            inferred_types = self._llm_infer_column_types(
                unmatched_columns, 
                table_metadata
            )
            analysis.inferred_column_types = inferred_types
        
        # Step 3: Use LLM to understand table's story and purpose
        story_analysis = self._llm_analyze_table_story(table_metadata, analysis)
        analysis.table_semantic_type = story_analysis['semantic_type']
        analysis.table_purpose = story_analysis['purpose']
        analysis.story_context = story_analysis['story_context']
        
        # Step 4: Identify strong ID columns
        for column in table_metadata.columns:
            is_strong_id = self._is_strong_id_column(column, table_metadata, analysis)
            if is_strong_id:
                analysis.strong_id_columns.append(column.name)
        
        # Step 5: Identify relationship descriptor columns
        analysis.relationship_descriptor_columns = self._identify_relationship_descriptors(
            table_metadata, 
            analysis
        )
        
        return analysis
    
    def _llm_infer_column_types(
        self, 
        columns: List[ColumnMetadata], 
        table_metadata: TableMetadata
    ) -> Dict[str, InferredColumnType]:
        """Use LLM to infer semantic types by examining column values"""
        
        inferred_types = {}
        
        # Prepare columns info
        columns_info = []
        for col in columns:
            columns_info.append({
                'column_name': col.name,
                'data_type': col.data_type,
                'sample_values': col.sample_values[:10],
                'unique_count': col.unique_count,
                'total_count': col.total_count
            })
        
        prompt = f"""Analyze these database columns and infer their semantic types based on column names and actual values.

Table: {table_metadata.table_name}

Columns to analyze:
{json.dumps(columns_info, indent=2)}

For each column, determine:
1. semantic_type: What real-world concept does this represent? 
   Examples: "person_name", "location_name", "phone_number", "email", "organization_name", 
   "date_of_birth", "transaction_amount", "product_category", "status_label", 
   "relationship_type", "address", "ip_address", "vehicle_id", etc.

2. is_identifier: Can this column's values uniquely identify an entity? (true/false)

3. is_relationship_descriptor: Does this column describe HOW entities are related?
   Examples: "relation_type" with values ["spouse", "parent", "friend"]
             "connection_type" with values ["called", "emailed", "visited"]
   (true/false)

4. confidence: How confident are you? (0.0 to 1.0)

5. reasoning: Brief explanation of your inference

Return JSON with structure:
{{
  "columns": [
    {{
      "column_name": "...",
      "semantic_type": "...",
      "is_identifier": true/false,
      "is_relationship_descriptor": true/false,
      "confidence": 0.0-1.0,
      "reasoning": "..."
    }}
  ]
}}"""
        
        try:
            response = openai.chat.completions.create(
                model=self.config.openai_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a data semantic analyst. Analyze columns and infer their real-world meaning from names and values. Always return valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            
            llm_results = json.loads(response.choices[0].message.content)
            
            for result in llm_results.get('columns', []):
                col_name = result['column_name']
                col = next((c for c in columns if c.name == col_name), None)
                if col:
                    inferred_types[col_name] = InferredColumnType(
                        column_name=col_name,
                        inferred_type=result['semantic_type'],
                        confidence=result['confidence'],
                        reasoning=result['reasoning'],
                        sample_values=col.sample_values,
                        is_identifier=result['is_identifier'],
                        is_relationship_descriptor=result['is_relationship_descriptor']
                    )
        
        except Exception as e:
            print(f"Warning: LLM column type inference failed: {e}")
            # Fallback to simple heuristics
            for col in columns:
                inferred_types[col.name] = InferredColumnType(
                    column_name=col.name,
                    inferred_type="unknown",
                    confidence=0.5,
                    reasoning="LLM unavailable, using fallback",
                    sample_values=col.sample_values,
                    is_identifier=False,
                    is_relationship_descriptor=False
                )
        
        return inferred_types
    
    def _llm_analyze_table_story(
        self, 
        table_metadata: TableMetadata, 
        analysis: TableAnalysis
    ) -> dict:
        """Use LLM to understand the narrative story this table tells"""
        
        # Prepare comprehensive context
        table_context = {
            'table_name': table_metadata.table_name,
            'columns': [
                {
                    'name': c.name,
                    'type': c.data_type,
                    'ontology': analysis.ontology_matches[c.name].name 
                                if c.name in analysis.ontology_matches else None,
                    'inferred_type': analysis.inferred_column_types[c.name].inferred_type
                                     if c.name in analysis.inferred_column_types else None,
                    'sample_values': c.sample_values[:5]
                }
                for c in table_metadata.columns
            ],
            'sample_rows': table_metadata.sample_rows[:5]
        }
        
        prompt = f"""Analyze this database table and tell me the story it represents.

Table details:
{json.dumps(table_context, indent=2)}

Answer these questions:

1. semantic_type: What type of table is this?
   Examples: "people_registry", "family_relationships", "phone_call_records", 
   "purchase_transactions", "location_visits", "social_connections", 
   "medical_records", "vehicle_registrations", etc.

2. purpose: In 1-2 sentences, what story does this table tell? What real-world events/relationships does it capture?

3. domain: What domain is this? 
   Examples: "social_network", "telecommunications", "commerce", "healthcare", 
   "transportation", "family_relations", "real_estate", etc.

4. primary_entities: What are the main entity types in this table?
   Examples: ["person", "phone_number"], ["customer", "product"], ["patient", "doctor"]

5. relationship_patterns: For each pair of entity types, what's the natural relationship verb?
   Format as dictionary with keys like "(entity_a,entity_b)" and values as relationship verbs.
   
   Examples:
   - For family relations: {{"(person,person)": "IS_RELATED_TO"}}
   - For calls: {{"(phone,phone)": "CALLED"}}
   - For purchases: {{"(customer,product)": "PURCHASED"}}
   
   IMPORTANT: Use verbs that tell a story when you traverse the graph.
   Good: "CALLED", "PURCHASED", "VISITED", "MARRIED_TO", "WORKS_FOR"
   Bad: "HAS_RELATIONSHIP_WITH", "CONNECTED_TO", "ASSOCIATED_WITH"

6. narrative_summary: A brief narrative that explains what paths through this graph would represent.

Return JSON with structure:
{{
  "semantic_type": "...",
  "purpose": "...",
  "domain": "...",
  "primary_entities": [...],
  "relationship_patterns": {{"(entity,entity)": "VERB", ...}},
  "narrative_summary": "..."
}}"""
        
        try:
            response = openai.chat.completions.create(
                model=self.config.openai_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a data storytelling expert. You understand what stories data tells about real-world events and relationships. Always return valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            story_result = json.loads(response.choices[0].message.content)
            
            return {
                'semantic_type': story_result['semantic_type'],
                'purpose': story_result['purpose'],
                'story_context': StoryContext(
                    domain=story_result['domain'],
                    primary_entities=story_result['primary_entities'],
                    relationship_patterns=story_result['relationship_patterns'],
                    narrative_summary=story_result['narrative_summary']
                )
            }
        
        except Exception as e:
            print(f"Warning: LLM table story analysis failed: {e}")
            # Fallback
            return {
                'semantic_type': 'unknown',
                'purpose': 'Data table',
                'story_context': StoryContext(
                    domain='general',
                    primary_entities=['record'],
                    relationship_patterns={},
                    narrative_summary='This table contains data records.'
                )
            }
    
    def _is_strong_id_column(
        self, 
        column: ColumnMetadata, 
        table: TableMetadata, 
        analysis: TableAnalysis
    ) -> bool:
        """Determine if a column is a 'strong ID' - worthy of being a node"""
        
        # Check 1: Ontology-based
        if column.matched_ontology:
            ontology = analysis.ontology_matches.get(column.name)
            if ontology and ontology.is_identifier:
                return True
        
        # Check 2: Database constraints
        if column.is_primary_key or column.is_foreign_key:
            return True
        
        # Check 3: Uniqueness
        if column.unique_count and column.total_count:
            unique_ratio = column.unique_count / column.total_count
            if unique_ratio > self.config.min_unique_ratio_for_node:
                return True
        
        # Check 4: Naming patterns
        id_patterns = [
            r'_id$', r'_code$', r'_number$', r'_key$', r'^id$',
            r'identifier', r'transaction', r'order', r'customer',
            r'product', r'account', r'user'
        ]
        
        column_lower = column.name.lower()
        for pattern in id_patterns:
            if re.search(pattern, column_lower):
                return True
        
        # Check 5: Business logic
        if column.name in self.config.business_id_columns:
            return True
        
        # Check 6: LLM inferred as identifier
        if column.name in analysis.inferred_column_types:
            inferred = analysis.inferred_column_types[column.name]
            if inferred.is_identifier and inferred.confidence > 0.7:
                return True
        
        return False
    
    def _identify_relationship_descriptors(
        self, 
        table_metadata: TableMetadata,
        analysis: TableAnalysis
    ) -> List[str]:
        """Identify columns that describe relationships"""
        
        descriptor_columns = []
        
        # Check inferred types
        for col_name, inferred_type in analysis.inferred_column_types.items():
            if inferred_type.is_relationship_descriptor:
                descriptor_columns.append(col_name)
        
        # Pattern matching on column names
        descriptor_patterns = ['type', 'kind', 'category', 'relation', 'role', 'status']
        for column in table_metadata.columns:
            col_lower = column.name.lower()
            if any(pattern in col_lower for pattern in descriptor_patterns):
                # Check if it has categorical values
                if column.unique_count and column.unique_count < 50:
                    if column.name not in descriptor_columns:
                        descriptor_columns.append(column.name)
        
        return descriptor_columns
    
    # ========================================================================
    # STAGE 2: COLUMN CLASSIFICATION
    # ========================================================================
    
    def _classify_columns(
        self, 
        table_metadata: TableMetadata,
        analysis: TableAnalysis
    ) -> TableColumnClassification:
        """Classify each column into its role in the knowledge graph"""
        
        classification = TableColumnClassification(
            classifications={},
            node_columns=[],
            property_columns=[]
        )
        
        for column in table_metadata.columns:
            role = self._determine_column_role(column, table_metadata, analysis)
            
            col_class = ColumnClassification(
                column_name=column.name,
                role=role,
                reasoning=self._explain_classification(column, role, analysis),
                attached_to=None
            )
            
            classification.classifications[column.name] = col_class
            
            if role in [ColumnRole.NODE_ONTOLOGY, ColumnRole.NODE_STRONG_ID, ColumnRole.NODE_ENTITY]:
                classification.node_columns.append(column.name)
            elif role in [ColumnRole.PROPERTY_NODE, ColumnRole.PROPERTY_EDGE]:
                classification.property_columns.append(column.name)
        
        # Determine what properties attach to
        self._assign_property_attachments(classification, table_metadata, analysis)
        
        return classification
    
    def _determine_column_role(
        self, 
        column: ColumnMetadata, 
        table: TableMetadata,
        analysis: TableAnalysis
    ) -> ColumnRole:
        """Determine the role of a single column"""
        
        # Check if it's a relationship descriptor first
        if column.name in analysis.relationship_descriptor_columns:
            return ColumnRole.IGNORED  # Will become edge labels
        
        # Priority 1: Ontology match
        if column.matched_ontology:
            ontology = analysis.ontology_matches[column.name]
            if ontology.is_identifier:
                return ColumnRole.NODE_ONTOLOGY
            else:
                # Non-identifier ontologies might still be nodes
                if self._ontology_should_be_node(ontology, column):
                    return ColumnRole.NODE_ONTOLOGY
                else:
                    return ColumnRole.PROPERTY_NODE
        
        # Priority 2: LLM inferred type
        if column.name in analysis.inferred_column_types:
            inferred = analysis.inferred_column_types[column.name]
            if inferred.is_identifier and inferred.confidence > 0.7:
                return ColumnRole.NODE_ONTOLOGY
        
        # Priority 3: Strong ID
        if column.name in analysis.strong_id_columns:
            return ColumnRole.NODE_STRONG_ID
        
        # Priority 4: Foreign key
        if column.is_foreign_key:
            return ColumnRole.NODE_ENTITY
        
        # Priority 5: Temporal columns
        if column.data_type in ['date', 'datetime', 'timestamp']:
            return ColumnRole.PROPERTY_EDGE
        
        # Default: property
        return ColumnRole.PROPERTY_NODE
    
    def _explain_classification(
        self, 
        column: ColumnMetadata, 
        role: ColumnRole,
        analysis: TableAnalysis
    ) -> str:
        """Generate explanation for column classification"""
        
        if role == ColumnRole.NODE_ONTOLOGY:
            return f"Matched to ontology: {column.matched_ontology}"
        elif role == ColumnRole.NODE_STRONG_ID:
            return "Identified as strong ID column"
        elif role == ColumnRole.NODE_ENTITY:
            return "Foreign key reference"
        elif role == ColumnRole.IGNORED:
            return "Relationship descriptor - becomes edge label"
        else:
            return "Descriptive attribute"
    
    def _ontology_should_be_node(
        self, 
        ontology: OntologyDefinition, 
        column: ColumnMetadata
    ) -> bool:
        """Determine if an ontology match should become a node"""
        
        node_ontologies = [
            'person_name', 'citizenship_id', 'phone', 
            'email', 'address', 'organization'
        ]
        
        if ontology.name in node_ontologies:
            return True
        
        # High cardinality suggests node
        if column.unique_count and column.total_count:
            if column.unique_count / column.total_count > 0.5:
                return True
        
        return False
    
    def _assign_property_attachments(
        self, 
        classification: TableColumnClassification,
        table: TableMetadata, 
        analysis: TableAnalysis
    ):
        """Determine which node or edge each property should attach to"""
        
        # Find the main entity node
        primary_node = self._identify_primary_node(classification, table, analysis)
        
        for col_name, col_class in classification.classifications.items():
            if col_class.role == ColumnRole.PROPERTY_NODE:
                col_class.attached_to = primary_node
            elif col_class.role == ColumnRole.PROPERTY_EDGE:
                col_class.attached_to = "EDGES"
    
    def _identify_primary_node(
        self, 
        classification: TableColumnClassification,
        table: TableMetadata, 
        analysis: TableAnalysis
    ) -> str:
        """Identify the primary node column"""
        
        if classification.node_columns:
            # Use first node column as primary
            return classification.node_columns[0]
        
        return "NONE"
    
    # ========================================================================
    # STAGE 3: DESIGN GRAPH SCHEMA
    # ========================================================================
    
    def _design_graph_schema(
        self, 
        table_metadata: TableMetadata,
        classification: TableColumnClassification,
        analysis: TableAnalysis
    ) -> GraphSchema:
        """Design the schema for the knowledge graph with story-driven edges"""
        
        schema = GraphSchema(
            node_schemas=[],
            edge_schemas=[],
            primary_entity=analysis.story_context.primary_entities[0] 
                           if analysis.story_context.primary_entities 
                           else "Record"
        )
        
        # Create node schemas
        for col_name in classification.node_columns:
            column = next(c for c in table_metadata.columns if c.name == col_name)
            col_class = classification.classifications[col_name]
            
            node_schema = NodeSchemaDefinition(
                node_type=self._determine_node_type(column, col_class, analysis),
                source_column=col_name,
                id_pattern=self._generate_id_pattern(column, table_metadata),
                label_pattern=self._generate_label_pattern(column, table_metadata),
                property_columns=self._get_attached_properties(col_name, classification)
            )
            
            schema.node_schemas.append(node_schema)
        
        # Create story-driven edge schemas using LLM
        schema.edge_schemas = self._design_story_edges(
            table_metadata,
            classification,
            analysis,
            schema.node_schemas
        )
        
        return schema
    
    def _determine_node_type(
        self, 
        column: ColumnMetadata, 
        col_class: ColumnClassification,
        analysis: TableAnalysis
    ) -> str:
        """Determine the type label for nodes from this column"""
        
        # Priority 1: Ontology match
        if column.matched_ontology:
            ontology = analysis.ontology_matches[column.name]
            return self._ontology_to_node_type(ontology.name)
        
        # Priority 2: LLM-inferred type
        if column.name in analysis.inferred_column_types:
            inferred = analysis.inferred_column_types[column.name]
            return self._semantic_type_to_node_type(inferred.inferred_type)
        
        # Priority 3: Column name
        if col_class.role == ColumnRole.NODE_STRONG_ID:
            return self._column_name_to_node_type(column.name)
        
        # Priority 4: Foreign key
        if column.is_foreign_key and column.foreign_key_references:
            ref_table = column.foreign_key_references.split('.')[0]
            return self._table_name_to_entity_type(ref_table)
        
        return "Entity"
    
    def _generate_id_pattern(self, column: ColumnMetadata, table: TableMetadata) -> str:
        """Generate ID pattern for nodes"""
        if column.matched_ontology:
            return "ontology"
        elif column.is_foreign_key:
            return "entity"
        else:
            return "strong_id"
    
    def _generate_label_pattern(self, column: ColumnMetadata, table: TableMetadata) -> str:
        """Generate label pattern for nodes"""
        if column.matched_ontology:
            return "value_only"
        else:
            return "type_prefix"
    
    def _get_attached_properties(
        self, 
        node_column: str, 
        classification: TableColumnClassification
    ) -> List[str]:
        """Get properties that attach to this node"""
        properties = []
        for col_name, col_class in classification.classifications.items():
            if col_class.attached_to == node_column:
                properties.append(col_name)
        return properties
    
    def _design_story_edges(
        self, 
        table_metadata: TableMetadata,
        classification: TableColumnClassification,
        analysis: TableAnalysis,
        node_schemas: List[NodeSchemaDefinition]
    ) -> List[EdgeSchemaDefinition]:
        """Design edges that tell meaningful stories using LLM intelligence"""
        
        edge_schemas = []
        node_columns = classification.node_columns
        
        # Check if we have relationship descriptors
        has_descriptors = len(analysis.relationship_descriptor_columns) > 0
        
        if has_descriptors:
            edge_schemas = self._design_descriptor_based_edges(
                table_metadata,
                classification,
                analysis,
                node_schemas
            )
        else:
            edge_schemas = self._design_simple_edges(
                table_metadata,
                classification,
                analysis,
                node_schemas
            )
        
        return edge_schemas
    
    def _design_descriptor_based_edges(
        self, 
        table_metadata: TableMetadata,
        classification: TableColumnClassification,
        analysis: TableAnalysis,
        node_schemas: List[NodeSchemaDefinition]
    ) -> List[EdgeSchemaDefinition]:
        """Design edges when relationship descriptor columns exist"""
        
        edge_schemas = []
        node_columns = classification.node_columns
        descriptor_col = analysis.relationship_descriptor_columns[0]
        
        # Get unique descriptor values
        descriptor_values = set()
        for row in table_metadata.sample_rows:
            val = row.get(descriptor_col)
            if val:
                descriptor_values.add(str(val))
        
        # For each pair of node columns
        for i, source_col in enumerate(node_columns):
            for target_col in node_columns[i+1:]:
                
                # Use LLM to generate relationship labels
                relationship_labels = self._llm_generate_relationship_labels(
                    source_col,
                    target_col,
                    descriptor_col,
                    list(descriptor_values),
                    analysis,
                    table_metadata
                )
                
                # Create one edge schema per descriptor value
                for descriptor_val, rel_label in relationship_labels.items():
                    edge_schema = EdgeSchemaDefinition(
                        edge_type=rel_label,
                        source_node_column=source_col,
                        target_node_column=target_col,
                        relationship_label=rel_label,
                        uses_descriptor_column=True,
                        descriptor_column=descriptor_col,
                        descriptor_value=descriptor_val,
                        property_columns=self._get_edge_properties(
                            source_col, target_col, classification
                        ),
                        is_story_edge=True
                    )
                    edge_schemas.append(edge_schema)
        
        return edge_schemas
    
    def _design_simple_edges(
        self, 
        table_metadata: TableMetadata,
        classification: TableColumnClassification,
        analysis: TableAnalysis,
        node_schemas: List[NodeSchemaDefinition]
    ) -> List[EdgeSchemaDefinition]:
        """Design edges when NO relationship descriptor exists"""
        
        edge_schemas = []
        node_columns = classification.node_columns
        
        # Prepare node type map
        node_type_map = {
            ns.source_column: ns.node_type 
            for ns in node_schemas
        }
        
        for i, source_col in enumerate(node_columns):
            for target_col in node_columns[i+1:]:
                
                source_type = node_type_map[source_col]
                target_type = node_type_map[target_col]
                
                # Check story context first
                relationship_key = f"({source_type.lower()},{target_type.lower()})"
                if relationship_key in analysis.story_context.relationship_patterns:
                    relationship_label = analysis.story_context.relationship_patterns[relationship_key]
                else:
                    # Use LLM to infer
                    relationship_label = self._llm_infer_relationship_label(
                        source_col,
                        target_col,
                        source_type,
                        target_type,
                        analysis,
                        table_metadata
                    )
                
                edge_schema = EdgeSchemaDefinition(
                    edge_type=relationship_label,
                    source_node_column=source_col,
                    target_node_column=target_col,
                    relationship_label=relationship_label,
                    uses_descriptor_column=False,
                    descriptor_column=None,
                    property_columns=self._get_edge_properties(
                        source_col, target_col, classification
                    ),
                    is_story_edge=True
                )
                
                edge_schemas.append(edge_schema)
        
        return edge_schemas
    
    def _llm_generate_relationship_labels(
        self, 
        source_col: str, 
        target_col: str,
        descriptor_col: str, 
        descriptor_values: List[str],
        analysis: TableAnalysis,
        table_metadata: TableMetadata
    ) -> Dict[str, str]:
        """Use LLM to generate meaningful relationship labels based on descriptor values"""
        
        prompt = f"""Generate meaningful relationship labels for a knowledge graph.

Context:
- Table: {table_metadata.table_name}
- Table purpose: {analysis.table_purpose}
- Domain: {analysis.story_context.domain}

Connection:
- Source entity: {source_col} (represents a {self._extract_entity_from_column(source_col)})
- Target entity: {target_col} (represents a {self._extract_entity_from_column(target_col)})
- Relationship descriptor column: {descriptor_col}
- Possible relationship types: {descriptor_values}

For each relationship type, create a graph edge label that:
1. Is a verb or verb phrase (e.g., "CALLED", "PURCHASED", "IS_MARRIED_TO")
2. Reads naturally as: [source entity] [EDGE_LABEL] [target entity]
3. Tells a story when you traverse the graph
4. Uses UPPER_CASE_WITH_UNDERSCORES format

Examples of good labels:
- "CALLED", "PURCHASED", "VISITED", "HIRED", "MARRIED_TO", "PARENT_OF", "LIVES_IN"

Examples of bad labels (too generic):
- "RELATED_TO", "CONNECTED_TO", "HAS_RELATIONSHIP_WITH"

Return JSON object mapping each descriptor value to its edge label:
{{
  "descriptor_value1": "EDGE_LABEL1",
  "descriptor_value2": "EDGE_LABEL2"
}}"""
        
        try:
            response = openai.chat.completions.create(
                model=self.config.openai_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a knowledge graph designer. Create meaningful, story-driven relationship labels. Always return valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
        
        except Exception as e:
            print(f"Warning: LLM relationship label generation failed: {e}")
            # Fallback
            return {val: f"RELATED_AS_{val.upper()}" for val in descriptor_values}
    
    def _llm_infer_relationship_label(
        self, 
        source_col: str, 
        target_col: str,
        source_type: str, 
        target_type: str,
        analysis: TableAnalysis,
        table_metadata: TableMetadata
    ) -> str:
        """Use LLM to infer the natural relationship between two entities"""
        
        # Get sample co-occurrences
        sample_pairs = []
        for row in table_metadata.sample_rows[:5]:
            source_val = row.get(source_col)
            target_val = row.get(target_col)
            if source_val and target_val:
                sample_pairs.append((source_val, target_val))
        
        prompt = f"""Infer the natural relationship between two entities in a knowledge graph.

Context:
- Table: {table_metadata.table_name}
- Table purpose: {analysis.table_purpose}
- Domain: {analysis.story_context.domain}

Entities:
- Source: {source_col} (type: {source_type})
- Target: {target_col} (type: {target_type})

Sample co-occurrences:
{json.dumps(sample_pairs, indent=2)}

Question: What is the most natural relationship from {source_type} to {target_type}?

The relationship should:
1. Be a verb or verb phrase that tells a story
2. Read naturally as: [{source_type}] [RELATIONSHIP] [{target_type}]
3. Use UPPER_CASE_WITH_UNDERSCORES format

Examples:
- person → phone: "HAS_PHONE" or "OWNS_PHONE"
- phone → phone: "CALLED" or "CONTACTED"
- customer → product: "PURCHASED"
- person → location: "VISITED" or "LIVES_IN"

Return JSON with single field:
{{"relationship": "YOUR_LABEL"}}"""
        
        try:
            response = openai.chat.completions.create(
                model=self.config.openai_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a knowledge graph designer. Infer natural relationships between entities. Always return valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result['relationship']
        
        except Exception as e:
            print(f"Warning: LLM relationship inference failed: {e}")
            return f"RELATED_TO"
    
    def _get_edge_properties(
        self, 
        source_col: str, 
        target_col: str,
        classification: TableColumnClassification
    ) -> List[str]:
        """Get properties that should attach to edges"""
        properties = []
        for col_name, col_class in classification.classifications.items():
            if col_class.role == ColumnRole.PROPERTY_EDGE:
                properties.append(col_name)
        return properties
    
    # ========================================================================
    # STAGE 4: EXTRACT NODES
    # ========================================================================
    
    def _extract_nodes(
        self, 
        table_metadata: TableMetadata,
        classification: TableColumnClassification,
        graph_schema: GraphSchema
    ) -> List[Node]:
        """Extract all nodes from the table based on the graph schema"""
        
        all_nodes = []
        node_registry = {}  # {node_id: Node} for deduplication
        
        for node_schema in graph_schema.node_schemas:
            source_column = node_schema.source_column
            
            # Extract nodes from sample rows
            for row in table_metadata.sample_rows:
                value = row.get(source_column)
                
                if value is None or value == '':
                    continue
                
                # Generate node ID
                node_id = self._generate_node_id(
                    value, 
                    node_schema, 
                    table_metadata.table_name
                )
                
                # Check if node already exists
                if node_id in node_registry:
                    # Merge properties
                    existing_node = node_registry[node_id]
                    self._merge_node_properties(existing_node, row, node_schema)
                    continue
                
                # Create new node
                node = Node(
                    id=node_id,
                    value=value,
                    label=self._generate_node_label(value, node_schema),
                    type=node_schema.node_type,
                    properties=NodeProperties(properties={}),
                    source_table=table_metadata.table_name,
                    source_column=source_column
                )
                
                # Attach properties
                for prop_col in node_schema.property_columns:
                    prop_value = row.get(prop_col)
                    if prop_value is not None:
                        node.properties.properties[prop_col] = prop_value
                
                # Register node
                node_registry[node_id] = node
                all_nodes.append(node)
        
        return all_nodes
    
    def _generate_node_id(
        self, 
        value: Any, 
        node_schema: NodeSchemaDefinition,
        table_name: str
    ) -> str:
        """Generate unique node ID"""
        
        pattern = node_schema.id_pattern
        
        if pattern == "ontology":
            return f"{node_schema.node_type.lower()}:{self._normalize_value(value)}"
        elif pattern == "strong_id":
            return f"{table_name}:{node_schema.source_column}:{value}"
        elif pattern == "entity":
            return f"{node_schema.node_type.lower()}:{value}"
        else:
            return f"{table_name}:{node_schema.source_column}:{value}"
    
    def _normalize_value(self, value: Any) -> str:
        """Normalize value for use in node ID"""
        value_str = str(value).lower().strip()
        # Remove special characters, keep alphanumeric and underscores
        value_str = re.sub(r'[^a-z0-9_]', '_', value_str)
        return value_str
    
    def _generate_node_label(self, value: Any, node_schema: NodeSchemaDefinition) -> str:
        """Generate human-readable node label"""
        
        label_pattern = node_schema.label_pattern
        
        if label_pattern == "value_only":
            return str(value)
        elif label_pattern == "type_prefix":
            return f"{node_schema.node_type} {value}"
        else:
            return str(value)
    
    def _merge_node_properties(
        self, 
        node: Node, 
        row: Dict[str, Any],
        node_schema: NodeSchemaDefinition
    ):
        """Merge additional properties into existing node"""
        for prop_col in node_schema.property_columns:
            prop_value = row.get(prop_col)
            if prop_value is not None and prop_col not in node.properties.properties:
                node.properties.properties[prop_col] = prop_value
    
    # ========================================================================
    # STAGE 5: BUILD EDGES
    # ========================================================================
    
    def _build_edges(
        self, 
        table_metadata: TableMetadata,
        nodes: List[Node],
        classification: TableColumnClassification,
        graph_schema: GraphSchema
    ) -> List[Edge]:
        """Build edges between nodes based on the graph schema"""
        
        all_edges = []
        edge_registry = set()
        
        # Create node lookup
        node_lookup = self._build_node_lookup(nodes)
        
        for edge_schema in graph_schema.edge_schemas:
            source_col = edge_schema.source_node_column
            target_col = edge_schema.target_node_column
            
            for row in table_metadata.sample_rows:
                source_value = row.get(source_col)
                target_value = row.get(target_col)
                
                if source_value is None or target_value is None:
                    continue
                
                # Find corresponding nodes
                source_node = node_lookup.get((source_col, source_value))
                target_node = node_lookup.get((target_col, target_value))
                
                if not source_node or not target_node:
                    continue
                
                # Check descriptor match if applicable
                if edge_schema.uses_descriptor_column:
                    descriptor_value = str(row.get(edge_schema.descriptor_column))
                    if descriptor_value != edge_schema.descriptor_value:
                        continue
                
                edge_label = edge_schema.relationship_label
                
                # Check for duplicate
                edge_key = (source_node.id, target_node.id, edge_label)
                if edge_key in edge_registry:
                    continue
                
                # Create edge
                edge = Edge(
                    source_node_id=source_node.id,
                    target_node_id=target_node.id,
                    label=edge_label,
                    type=edge_schema.edge_type,
                    properties=EdgeProperties(properties={}),
                    source_table=table_metadata.table_name
                )
                
                # Attach properties
                for prop_col in edge_schema.property_columns:
                    if prop_col == edge_schema.descriptor_column:
                        continue
                    
                    prop_value = row.get(prop_col)
                    if prop_value is not None:
                        edge.properties.properties[prop_col] = prop_value
                
                edge_registry.add(edge_key)
                all_edges.append(edge)
        
        return all_edges
    
    def _build_node_lookup(self, nodes: List[Node]) -> Dict[Tuple[str, Any], Node]:
        """Build lookup table for quick node retrieval"""
        lookup = {}
        
        for node in nodes:
            if node.source_column:
                key = (node.source_column, node.value)
                lookup[key] = node
        
        return lookup
    
    # ========================================================================
    # STAGE 6: ATTACH PROPERTIES
    # ========================================================================
    
    def _attach_properties(
        self, 
        nodes: List[Node], 
        edges: List[Edge],
        table_metadata: TableMetadata,
        classification: TableColumnClassification
    ):
        """Enrich nodes and edges with additional properties"""
        
        if not self.config.include_provenance:
            return
        
        # Enrich nodes
        for node in nodes:
            node.properties.properties['_provenance'] = {
                'source_table': table_metadata.table_name,
                'source_column': node.source_column,
                'extracted_at': datetime.now().isoformat()
            }
            
            if node.source_column:
                source_col = next(
                    (c for c in table_metadata.columns if c.name == node.source_column),
                    None
                )
                if source_col:
                    node.properties.properties['_data_type'] = source_col.data_type
                    
                    if source_col.matched_ontology:
                        node.properties.properties['_ontology'] = source_col.matched_ontology
        
        # Enrich edges
        for edge in edges:
            edge.properties.properties['_provenance'] = {
                'source_table': table_metadata.table_name,
                'created_from': 'row_co_occurrence',
                'extracted_at': datetime.now().isoformat()
            }
    
    # ========================================================================
    # STAGE 7: BUILD TRIPLETS
    # ========================================================================
    
    def _build_triplets(self, nodes: List[Node], edges: List[Edge]) -> List[Triplet]:
        """Combine nodes and edges into complete triplets"""
        
        node_map = {node.id: node for node in nodes}
        triplets = []
        
        for edge in edges:
            source_node = node_map.get(edge.source_node_id)
            target_node = node_map.get(edge.target_node_id)
            
            if not source_node or not target_node:
                continue
            
            triplet = Triplet(
                source=source_node,
                edge=edge,
                target=target_node
            )
            
            triplets.append(triplet)
        
        return triplets
    
    # ========================================================================
    # STAGE 8: VALIDATION
    # ========================================================================
    
    def _validate_graph(self, kg: TableKnowledgeGraph):
        """Validate the generated knowledge graph"""
        
        errors = []
        warnings = []
        
        # Check 1: Node ID uniqueness
        node_ids = [node.id for node in kg.nodes]
        if len(node_ids) != len(set(node_ids)):
            errors.append("Duplicate node IDs detected")
        
        # Check 2: Edge validity
        node_id_set = set(node_ids)
        for edge in kg.edges:
            if edge.source_node_id not in node_id_set:
                errors.append(f"Edge references invalid source: {edge.source_node_id}")
            if edge.target_node_id not in node_id_set:
                errors.append(f"Edge references invalid target: {edge.target_node_id}")
        
        # Check 3: Minimal graph size
        if len(kg.nodes) == 0:
            errors.append("No nodes extracted from table")
        
        if len(kg.edges) == 0:
            warnings.append("No edges created - isolated nodes")
        
        # Log or raise errors
        if errors:
            raise ValueError(f"Graph validation failed: {errors}")
        
        if warnings:
            for warning in warnings:
                print(f"  Warning: {warning}")
    
    # ========================================================================
    # HELPER FUNCTIONS
    # ========================================================================
    
    def _ontology_to_node_type(self, ontology_name: str) -> str:
        """Convert ontology name to node type"""
        mapping = {
            'person_name': 'Person',
            'citizenship_id': 'Citizen',
            'phone': 'PhoneNumber',
            'email': 'EmailAddress',
            'organization': 'Organization',
        }
        
        return mapping.get(ontology_name, ontology_name.replace('_', ' ').title().replace(' ', ''))
    
    def _semantic_type_to_node_type(self, semantic_type: str) -> str:
        """Convert semantic type from LLM to node type"""
        clean = semantic_type.replace('_name', '').replace('_number', '').replace('_id', '')
        return clean.replace('_', ' ').title().replace(' ', '')
    
    def _column_name_to_node_type(self, column_name: str) -> str:
        """Convert column name to node type"""
        clean = column_name.replace('_id', '').replace('_code', '')
        clean = clean.replace('_key', '').replace('_number', '')
        return clean.replace('_', ' ').title().replace(' ', '')
    
    def _table_name_to_entity_type(self, table_name: str) -> str:
        """Convert table name to entity type"""
        clean = table_name.replace('tbl_', '').replace('_table', '')
        if clean.endswith('s'):
            clean = clean[:-1]
        return clean.replace('_', ' ').title().replace(' ', '')
    
    def _extract_entity_from_column(self, column_name: str) -> str:
        """Extract entity type from column name"""
        # Remove common suffixes
        clean = column_name.replace('_id', '').replace('_name', '')
        clean = clean.replace('_code', '').replace('_number', '')
        return clean.replace('_', ' ')
