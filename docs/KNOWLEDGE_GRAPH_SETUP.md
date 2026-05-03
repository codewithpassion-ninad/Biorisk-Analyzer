# Knowledge Graph Setup and Execution Guide

## Overview

This guide provides step-by-step instructions to set up Neo4j and build the Clinical Safety Knowledge Graph from your CSV data files.

---

## Prerequisites

### 1. Install Neo4j Desktop

**Download Neo4j Desktop:**
- Visit: https://neo4j.com/download/
- Download Neo4j Desktop for Windows
- Install and launch Neo4j Desktop

**OR Use Neo4j Docker (Alternative):**
```bash
docker run \
    --name neo4j \
    -p7474:7474 -p7687:7687 \
    -d \
    -v $HOME/neo4j/data:/data \
    -v $HOME/neo4j/logs:/logs \
    -v $HOME/neo4j/import:/var/lib/neo4j/import \
    -v $HOME/neo4j/plugins:/plugins \
    --env NEO4J_AUTH=neo4j/password \
    neo4j:latest
```

### 2. Install Python Dependencies

```bash
# Install neo4j Python driver
pip install neo4j

# Verify installation
pip list | grep neo4j
```

---

## Step-by-Step Setup

### Step 1: Create Neo4j Database

**Using Neo4j Desktop:**

1. **Launch Neo4j Desktop**
2. **Create a New Project**
   - Click "New" → "Create Project"
   - Name it: "Clinical Safety Platform"

3. **Add a Database**
   - Click "Add" → "Local DBMS"
   - Name: `clinical-safety-db`
   - Password: `password` (or your choice)
   - Version: 5.x (latest)

4. **Start the Database**
   - Click "Start" button
   - Wait for status to show "Active"

5. **Note Connection Details**
   ```
   Bolt URL: bolt://localhost:7687
   Username: neo4j
   Password: password (or what you set)
   ```

### Step 2: Configure Environment Variables

Create or update `.env` file in project root:

```bash
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
NEO4J_DATABASE=neo4j
```

### Step 3: Verify Data Files

Ensure all CSV files are present in `data/raw/`:

```
data/raw/
├── pubchem/
│   └── pubchem_compounds.csv          ✅ (16 drugs)
├── chembl/
│   └── chembl_activities.csv          ✅ (19 activities)
├── faers/
│   └── faers_adverse_events.csv       ✅ (19 events)
├── drugbank/
│   └── drugbank_interactions_sample.csv ✅ (5 interactions)
└── uniprot/
    └── uniprot_drug_enzymes.csv       ✅ (19 proteins)
```

### Step 4: Run the Graph Builder

**Option A: Run Directly**
```bash
cd d:\ibm_2026
python src/knowledge_graph/graph_builder.py
```

**Option B: Run from Python**
```python
from src.knowledge_graph.graph_builder import ClinicalSafetyGraphBuilder

# Initialize builder
builder = ClinicalSafetyGraphBuilder(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="password"
)

# Build the graph
stats = builder.build_complete_graph()

# Export statistics
builder.export_graph_statistics()

# Close connection
builder.close()
```

---

## Expected Output

### Console Output:
```
INFO:__main__:Connected to Neo4j at bolt://localhost:7687
INFO:__main__:Creating constraints and indexes...
INFO:__main__:Created: CREATE CONSTRAINT drug_cid
INFO:__main__:Created: CREATE CONSTRAINT protein_uniprot
INFO:__main__:Constraints and indexes created
INFO:__main__:================================================================================
INFO:__main__:Building Clinical Safety Knowledge Graph
INFO:__main__:================================================================================
INFO:__main__:Loading Drug nodes from data/raw/pubchem/pubchem_compounds.csv
INFO:__main__:Created 16 Drug nodes
INFO:__main__:Loading Protein nodes from data/raw/uniprot/uniprot_drug_enzymes.csv
INFO:__main__:Created 19 Protein nodes
INFO:__main__:Loading Target nodes and relationships from data/raw/chembl/chembl_activities.csv
INFO:__main__:Created Target nodes and HAS_ACTIVITY relationships
INFO:__main__:Loading AdverseEvent nodes and relationships from data/raw/faers/faers_adverse_events.csv
INFO:__main__:Created 19 AdverseEvent nodes and CAUSES relationships
INFO:__main__:Loading Drug-Drug interactions from data/raw/drugbank/drugbank_interactions_sample.csv
INFO:__main__:Created INTERACTS_WITH relationships
INFO:__main__:================================================================================
INFO:__main__:Knowledge Graph Build Complete!
INFO:__main__:Total Nodes Created: 54
INFO:__main__:  - Drugs: 16
INFO:__main__:  - Proteins: 19
INFO:__main__:  - Adverse Events: 19
INFO:__main__:Total Relationships Created: 43
INFO:__main__:================================================================================
INFO:__main__:Graph statistics exported to data/knowledge_graph/graph_stats.json
INFO:__main__:Knowledge graph build successful!
INFO:__main__:Neo4j connection closed
```

### Generated Files:
```
data/knowledge_graph/
└── graph_stats.json    ✅ Graph statistics and metadata
```

---

## Verify the Graph

### Method 1: Neo4j Browser

1. **Open Neo4j Browser**
   - In Neo4j Desktop, click "Open" → "Neo4j Browser"
   - Or visit: http://localhost:7474

2. **Run Verification Queries**

**Count all nodes:**
```cypher
MATCH (n)
RETURN labels(n)[0] as NodeType, count(n) as Count
ORDER BY Count DESC
```

**Count all relationships:**
```cypher
MATCH ()-[r]->()
RETURN type(r) as RelationType, count(r) as Count
ORDER BY Count DESC
```

**View sample drugs:**
```cypher
MATCH (d:Drug)
RETURN d.name, d.cid, d.molecular_weight
LIMIT 10
```

**View drug with adverse events:**
```cypher
MATCH (d:Drug)-[r:CAUSES]->(a:AdverseEvent)
RETURN d.name, a.reaction_term, r.serious
LIMIT 10
```

**View drug interactions:**
```cypher
MATCH (d1:Drug)-[r:INTERACTS_WITH]->(d2:Drug)
RETURN d1.name, d2.name, r.severity, r.mechanism
```

**View drug-target activities:**
```cypher
MATCH (d:Drug)-[r:HAS_ACTIVITY]->(t:Target)
RETURN d.name, t.target_chembl_id, r.standard_type, r.standard_value
LIMIT 10
```

### Method 2: Python Verification

```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))

with driver.session() as session:
    # Count nodes
    result = session.run("MATCH (n) RETURN count(n) as total")
    print(f"Total nodes: {result.single()['total']}")
    
    # Count relationships
    result = session.run("MATCH ()-[r]->() RETURN count(r) as total")
    print(f"Total relationships: {result.single()['total']}")

driver.close()
```

---

## Graph Schema

### Node Types:

```
🔵 Drug
   Properties:
   - cid (unique)
   - name
   - smiles
   - inchi, inchikey
   - molecular_weight
   - xlogp, tpsa, complexity
   - hbond_donor_count, hbond_acceptor_count
   - rotatable_bond_count

🟢 Protein
   Properties:
   - uniprot_id (unique)
   - gene_name
   - protein_name
   - organism
   - reviewed

🟡 AdverseEvent
   Properties:
   - reaction_term (unique)

🟣 Target
   Properties:
   - target_chembl_id (unique)
```

### Relationship Types:

```
Drug -[HAS_ACTIVITY]-> Target
   Properties:
   - activity_id
   - standard_type (IC50, Ki, etc.)
   - standard_value
   - standard_units
   - pchembl_value

Drug -[CAUSES]-> AdverseEvent
   Properties:
   - report_id
   - receive_date
   - serious, seriousness_death, etc.
   - patient_age, patient_sex
   - reaction_outcome

Drug -[INTERACTS_WITH]-> Drug
   Properties:
   - drug1_drugbank_id, drug2_drugbank_id
   - description
   - severity (Major, Moderate)
   - mechanism

Drug -[METABOLIZED_BY]-> Protein
   (To be implemented in future)
```

---

## Troubleshooting

### Issue 1: Connection Refused

**Error:** `ServiceUnavailable: Failed to establish connection`

**Solution:**
1. Verify Neo4j is running (check Neo4j Desktop)
2. Check port 7687 is not blocked
3. Verify credentials in `.env` file

### Issue 2: Authentication Failed

**Error:** `AuthError: The client is unauthorized`

**Solution:**
1. Reset Neo4j password in Neo4j Desktop
2. Update `.env` file with correct password
3. Restart the script

### Issue 3: No Relationships Created

**Error:** Nodes created but relationships = 0

**Solution:**
1. Check drug names match between files (case-sensitive)
2. Verify CSV files have correct column names
3. Run with debug logging:
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

### Issue 4: Import Error

**Error:** `ModuleNotFoundError: No module named 'neo4j'`

**Solution:**
```bash
pip install neo4j
```

---

## Advanced Usage

### Clear and Rebuild Graph

```python
from src.knowledge_graph.graph_builder import ClinicalSafetyGraphBuilder

builder = ClinicalSafetyGraphBuilder()

# Clear existing data
builder.clear_database()

# Rebuild from scratch
builder.build_complete_graph()

builder.close()
```

### Custom Data Paths

```python
builder = ClinicalSafetyGraphBuilder()

# Load from custom paths
builder.load_drug_nodes("path/to/custom/drugs.csv")
builder.load_protein_nodes("path/to/custom/proteins.csv")

builder.close()
```

### Export Graph Statistics

```python
builder = ClinicalSafetyGraphBuilder()
builder.build_complete_graph()

# Export to custom location
builder.export_graph_statistics("output/my_stats.json")

builder.close()
```

---

## Next Steps

After successfully building the knowledge graph:

1. ✅ **Verify graph structure** using Neo4j Browser
2. ➡️ **Integrate with RAG system** for semantic search
3. ➡️ **Build query interface** for drug safety analysis
4. ➡️ **Add graph algorithms** (PageRank, community detection)
5. ➡️ **Deploy to production** with proper security

---

## Sample Queries for Analysis

### Find drugs with most adverse events:
```cypher
MATCH (d:Drug)-[r:CAUSES]->(a:AdverseEvent)
RETURN d.name, count(a) as adverse_event_count
ORDER BY adverse_event_count DESC
LIMIT 10
```

### Find dangerous drug interactions:
```cypher
MATCH (d1:Drug)-[r:INTERACTS_WITH]->(d2:Drug)
WHERE r.severity = 'Major'
RETURN d1.name, d2.name, r.description, r.mechanism
```

### Find drugs targeting specific proteins:
```cypher
MATCH (d:Drug)-[r:HAS_ACTIVITY]->(t:Target)
WHERE r.pchembl_value > 6.0
RETURN d.name, t.target_chembl_id, r.pchembl_value
ORDER BY r.pchembl_value DESC
```

### Find drugs with similar properties:
```cypher
MATCH (d:Drug)
WHERE d.molecular_weight > 300 AND d.molecular_weight < 500
  AND d.xlogp > 0 AND d.xlogp < 3
RETURN d.name, d.molecular_weight, d.xlogp
ORDER BY d.molecular_weight
```

---

## Performance Tips

1. **Use indexes** - Already created by the script
2. **Batch operations** - Script uses MERGE for efficiency
3. **Monitor memory** - Check Neo4j Desktop metrics
4. **Optimize queries** - Use EXPLAIN and PROFILE in Neo4j Browser

---

## Support

For issues or questions:
- Check Neo4j logs in Neo4j Desktop
- Review `data/knowledge_graph/graph_stats.json`
- Enable DEBUG logging in the script
- Consult Neo4j documentation: https://neo4j.com/docs/

---

## Summary

✅ Install Neo4j Desktop or Docker
✅ Configure `.env` with credentials
✅ Run `python src/knowledge_graph/graph_builder.py`
✅ Verify in Neo4j Browser
✅ Ready for RAG integration!

**Estimated Time:** 10-15 minutes
**Graph Size:** ~100 nodes, ~150 relationships
**Status:** Production-ready for demo