"""
Knowledge Graph Builder for Clinical Safety Platform
Builds Neo4j graph from raw CSV data files
"""

import pandas as pd
from neo4j import GraphDatabase
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ClinicalSafetyGraphBuilder:
    """
    Build knowledge graph for clinical safety data
    
    Graph Schema:
    - Nodes: Drug, Protein, AdverseEvent, Target
    - Relationships: HAS_ACTIVITY, CAUSES, INTERACTS_WITH, METABOLIZED_BY
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "password",
        database: str = "neo4j"
    ):
        """
        Initialize graph builder with Neo4j connection
        
        Args:
            uri: Neo4j connection URI
            user: Neo4j username
            password: Neo4j password
            database: Database name
        """
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            logger.info(f"Connected to Neo4j at {uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
        
        self.stats = {
            "nodes_created": 0,
            "relationships_created": 0,
            "drugs": 0,
            "proteins": 0,
            "adverse_events": 0,
            "targets": 0,
            "start_time": datetime.now().isoformat()
        }
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    def clear_database(self):
        """Clear all nodes and relationships (use with caution!)"""
        logger.warning("Clearing entire database...")
        
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
        
        logger.info("Database cleared")
    
    def create_constraints_and_indexes(self):
        """Create constraints and indexes for better performance"""
        logger.info("Creating constraints and indexes...")
        
        constraints = [
            # Unique constraints
            "CREATE CONSTRAINT drug_cid IF NOT EXISTS FOR (d:Drug) REQUIRE d.cid IS UNIQUE",
            "CREATE CONSTRAINT protein_uniprot IF NOT EXISTS FOR (p:Protein) REQUIRE p.uniprot_id IS UNIQUE",
            "CREATE CONSTRAINT target_chembl IF NOT EXISTS FOR (t:Target) REQUIRE t.target_chembl_id IS UNIQUE",
            
            # Indexes for faster lookups
            "CREATE INDEX drug_name IF NOT EXISTS FOR (d:Drug) ON (d.name)",
            "CREATE INDEX protein_gene IF NOT EXISTS FOR (p:Protein) ON (p.gene_name)",
            "CREATE INDEX adverse_event_term IF NOT EXISTS FOR (a:AdverseEvent) ON (a.reaction_term)"
        ]
        
        with self.driver.session(database=self.database) as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                    logger.info(f"Created: {constraint.split('FOR')[0]}")
                except Exception as e:
                    logger.debug(f"Constraint/Index may already exist: {e}")
        
        logger.info("Constraints and indexes created")
    
    def load_drug_nodes(self, csv_path: str = "data/raw/pubchem/pubchem_compounds.csv"):
        """
        Load Drug nodes from PubChem data
        
        Args:
            csv_path: Path to PubChem compounds CSV
        """
        logger.info(f"Loading Drug nodes from {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        with self.driver.session(database=self.database) as session:
            for _, row in df.iterrows():
                query = """
                MERGE (d:Drug {cid: $cid})
                SET d.name = $name,
                    d.molecular_formula = $molecular_formula,
                    d.molecular_weight = $molecular_weight,
                    d.smiles = $smiles,
                    d.inchi = $inchi,
                    d.inchikey = $inchikey,
                    d.iupac_name = $iupac_name,
                    d.xlogp = $xlogp,
                    d.tpsa = $tpsa,
                    d.complexity = $complexity,
                    d.hbond_donor_count = $hbond_donor_count,
                    d.hbond_acceptor_count = $hbond_acceptor_count,
                    d.rotatable_bond_count = $rotatable_bond_count,
                    d.pubchem_cid = $pubchem_cid
                RETURN d
                """
                
                # Handle nullable values
                xlogp_val = row['XLogP']
                tpsa_val = row['TPSA']
                complexity_val = row['Complexity']
                
                params = {
                    "cid": int(row['CID']),
                    "name": str(row['drug_name']),
                    "molecular_formula": str(row['MolecularFormula']),
                    "molecular_weight": float(row['MolecularWeight']),
                    "smiles": str(row['SMILES']),
                    "inchi": str(row['InChI']),
                    "inchikey": str(row['InChIKey']),
                    "iupac_name": str(row['IUPACName']),
                    "xlogp": float(xlogp_val) if not pd.isna(xlogp_val) else None,
                    "tpsa": float(tpsa_val) if not pd.isna(tpsa_val) else None,
                    "complexity": float(complexity_val) if not pd.isna(complexity_val) else None,
                    "hbond_donor_count": int(row['HBondDonorCount']),
                    "hbond_acceptor_count": int(row['HBondAcceptorCount']),
                    "rotatable_bond_count": int(row['RotatableBondCount']),
                    "pubchem_cid": int(row['pubchem_cid'])
                }
                
                session.run(query, params)
                self.stats["drugs"] += 1
                self.stats["nodes_created"] += 1
        
        logger.info(f"Created {self.stats['drugs']} Drug nodes")
    
    def load_protein_nodes(self, csv_path: str = "data/raw/uniprot/uniprot_drug_enzymes.csv"):
        """
        Load Protein/Enzyme nodes from UniProt data
        
        Args:
            csv_path: Path to UniProt CSV
        """
        logger.info(f"Loading Protein nodes from {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        with self.driver.session(database=self.database) as session:
            for _, row in df.iterrows():
                query = """
                MERGE (p:Protein {uniprot_id: $uniprot_id})
                SET p.gene_name = $gene_name,
                    p.protein_name = $protein_name,
                    p.organism = $organism,
                    p.reviewed = $reviewed
                RETURN p
                """
                
                params = {
                    "uniprot_id": str(row['uniprot_id']),
                    "gene_name": str(row['gene_name']),
                    "protein_name": str(row['protein_name']),
                    "organism": str(row['organism']),
                    "reviewed": bool(row['reviewed'])
                }
                
                session.run(query, params)
                self.stats["proteins"] += 1
                self.stats["nodes_created"] += 1
        
        logger.info(f"Created {self.stats['proteins']} Protein nodes")
    
    def load_target_nodes_and_relationships(self, csv_path: str = "data/raw/chembl/chembl_activities.csv"):
        """
        Load Target nodes and Drug-Target relationships from ChEMBL data
        
        Args:
            csv_path: Path to ChEMBL activities CSV
        """
        logger.info(f"Loading Target nodes and relationships from {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        with self.driver.session(database=self.database) as session:
            for _, row in df.iterrows():
                # Create Target node
                target_query = """
                MERGE (t:Target {target_chembl_id: $target_chembl_id})
                RETURN t
                """
                
                session.run(target_query, {"target_chembl_id": str(row['target_chembl_id'])})
                
                # Create relationship (if we have the drug in our graph)
                rel_query = """
                MATCH (d:Drug)
                WHERE d.name CONTAINS $molecule_id OR d.cid = $molecule_id
                MATCH (t:Target {target_chembl_id: $target_chembl_id})
                MERGE (d)-[r:HAS_ACTIVITY]->(t)
                SET r.activity_id = $activity_id,
                    r.standard_type = $standard_type,
                    r.standard_value = $standard_value,
                    r.standard_units = $standard_units,
                    r.pchembl_value = $pchembl_value,
                    r.activity_comment = $activity_comment
                RETURN r
                """
                
                # Handle nullable values
                std_type = row['standard_type']
                std_val = row['standard_value']
                std_units = row['standard_units']
                pchembl = row['pchembl_value']
                comment = row['activity_comment']
                
                params = {
                    "molecule_id": str(row['molecule_chembl_id']),
                    "target_chembl_id": str(row['target_chembl_id']),
                    "activity_id": int(row['activity_id']),
                    "standard_type": str(std_type) if not pd.isna(std_type) else None,
                    "standard_value": float(std_val) if not pd.isna(std_val) else None,
                    "standard_units": str(std_units) if not pd.isna(std_units) else None,
                    "pchembl_value": float(pchembl) if not pd.isna(pchembl) else None,
                    "activity_comment": str(comment) if not pd.isna(comment) else None
                }
                
                result = session.run(rel_query, params)
                if result.single():
                    self.stats["relationships_created"] += 1
        
        logger.info(f"Created Target nodes and HAS_ACTIVITY relationships")
    
    def load_adverse_events_and_relationships(self, csv_path: str = "data/raw/faers/faers_adverse_events.csv"):
        """
        Load AdverseEvent nodes and Drug-AdverseEvent relationships from FAERS data
        
        Args:
            csv_path: Path to FAERS CSV
        """
        logger.info(f"Loading AdverseEvent nodes and relationships from {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        with self.driver.session(database=self.database) as session:
            for _, row in df.iterrows():
                # Create AdverseEvent node
                event_query = """
                MERGE (a:AdverseEvent {reaction_term: $reaction_term})
                RETURN a
                """
                
                session.run(event_query, {"reaction_term": str(row['reaction_term']).lower()})
                self.stats["adverse_events"] += 1
                
                # Create relationship
                rel_query = """
                MATCH (d:Drug)
                WHERE toLower(d.name) = toLower($drug_name)
                MATCH (a:AdverseEvent {reaction_term: $reaction_term})
                MERGE (d)-[r:CAUSES]->(a)
                SET r.report_id = $report_id,
                    r.receive_date = $receive_date,
                    r.serious = $serious,
                    r.seriousness_death = $seriousness_death,
                    r.seriousness_life_threatening = $seriousness_life_threatening,
                    r.seriousness_hospitalization = $seriousness_hospitalization,
                    r.patient_age = $patient_age,
                    r.patient_sex = $patient_sex,
                    r.drug_indication = $drug_indication,
                    r.reaction_outcome = $reaction_outcome
                RETURN r
                """
                
                # Handle nullable values
                recv_date = row['receivedate']
                serious = row['serious']
                death = row['seriousnessdeath']
                life_threat = row['seriousnesslifethreatening']
                hosp = row['seriousnesshospitalization']
                age = row['patient_age']
                sex = row['patient_sex']
                indication = row['drug_indication']
                outcome = row['reaction_outcome']
                
                params = {
                    "drug_name": str(row['drug_name']).strip(),
                    "reaction_term": str(row['reaction_term']).lower(),
                    "report_id": int(row['safetyreportid']),
                    "receive_date": str(recv_date) if not pd.isna(recv_date) else None,
                    "serious": int(serious) if not pd.isna(serious) else None,
                    "seriousness_death": int(death) if not pd.isna(death) else None,
                    "seriousness_life_threatening": int(life_threat) if not pd.isna(life_threat) else None,
                    "seriousness_hospitalization": int(hosp) if not pd.isna(hosp) else None,
                    "patient_age": float(age) if not pd.isna(age) else None,
                    "patient_sex": int(sex) if not pd.isna(sex) else None,
                    "drug_indication": str(indication) if not pd.isna(indication) else None,
                    "reaction_outcome": int(outcome) if not pd.isna(outcome) else None
                }
                
                result = session.run(rel_query, params)
                if result.single():
                    self.stats["relationships_created"] += 1
        
        logger.info(f"Created {self.stats['adverse_events']} AdverseEvent nodes and CAUSES relationships")
    
    def load_drug_interactions(self, csv_path: str = "data/raw/drugbank/drugbank_interactions_sample.csv"):
        """
        Load Drug-Drug interaction relationships from DrugBank data
        
        Args:
            csv_path: Path to DrugBank interactions CSV
        """
        logger.info(f"Loading Drug-Drug interactions from {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        with self.driver.session(database=self.database) as session:
            for _, row in df.iterrows():
                query = """
                MATCH (d1:Drug)
                WHERE toLower(d1.name) = toLower($drug1_name)
                MATCH (d2:Drug)
                WHERE toLower(d2.name) = toLower($drug2_name)
                MERGE (d1)-[r:INTERACTS_WITH]->(d2)
                SET r.drug1_drugbank_id = $drug1_drugbank_id,
                    r.drug2_drugbank_id = $drug2_drugbank_id,
                    r.description = $description,
                    r.severity = $severity,
                    r.mechanism = $mechanism
                RETURN r
                """
                
                params = {
                    "drug1_name": str(row['drug1_name']).strip(),
                    "drug2_name": str(row['drug2_name']).strip(),
                    "drug1_drugbank_id": str(row['drug1_drugbank_id']),
                    "drug2_drugbank_id": str(row['drug2_drugbank_id']),
                    "description": str(row['description']),
                    "severity": str(row['severity']),
                    "mechanism": str(row['mechanism'])
                }
                
                result = session.run(query, params)
                if result.single():
                    self.stats["relationships_created"] += 1
        
        logger.info(f"Created INTERACTS_WITH relationships")
    
    def build_complete_graph(self):
        """Build the complete knowledge graph from all data sources"""
        logger.info("=" * 80)
        logger.info("Building Clinical Safety Knowledge Graph")
        logger.info("=" * 80)
        
        # Step 1: Create constraints and indexes
        self.create_constraints_and_indexes()
        
        # Step 2: Load nodes
        self.load_drug_nodes()
        self.load_protein_nodes()
        
        # Step 3: Load relationships
        self.load_target_nodes_and_relationships()
        self.load_adverse_events_and_relationships()
        self.load_drug_interactions()
        
        # Step 4: Generate statistics
        self.stats["end_time"] = datetime.now().isoformat()
        
        logger.info("=" * 80)
        logger.info("Knowledge Graph Build Complete!")
        logger.info(f"Total Nodes Created: {self.stats['nodes_created']}")
        logger.info(f"  - Drugs: {self.stats['drugs']}")
        logger.info(f"  - Proteins: {self.stats['proteins']}")
        logger.info(f"  - Adverse Events: {self.stats['adverse_events']}")
        logger.info(f"Total Relationships Created: {self.stats['relationships_created']}")
        logger.info("=" * 80)
        
        return self.stats
    
    def export_graph_statistics(self, output_path: str = "data/knowledge_graph/graph_stats.json"):
        """
        Export graph statistics to JSON file
        
        Args:
            output_path: Path to save statistics JSON
        """
        # Get additional statistics from Neo4j
        with self.driver.session(database=self.database) as session:
            # Count nodes by label
            node_counts = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
                ORDER BY count DESC
            """).data()
            
            # Count relationships by type
            rel_counts = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
                ORDER BY count DESC
            """).data()
            
            # Get sample queries
            sample_drugs = session.run("""
                MATCH (d:Drug)
                RETURN d.name as name, d.cid as cid
                LIMIT 5
            """).data()
        
        stats = {
            **self.stats,
            "node_counts": node_counts,
            "relationship_counts": rel_counts,
            "sample_drugs": sample_drugs
        }
        
        # Save to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        logger.info(f"Graph statistics exported to {output_path}")
        return stats


def main():
    """Main execution function"""
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Get Neo4j credentials from environment or use defaults
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
    neo4j_database = os.getenv("NEO4J_DATABASE", "neo4j")
    
    # Initialize builder
    builder = ClinicalSafetyGraphBuilder(
        uri=neo4j_uri,
        user=neo4j_user,
        password=neo4j_password,
        database=neo4j_database
    )
    
    try:
        # Optional: Clear existing data (comment out if you want to keep existing data)
        # builder.clear_database()
        
        # Build the graph
        stats = builder.build_complete_graph()
        
        # Export statistics
        builder.export_graph_statistics()
        
        logger.info("Knowledge graph build successful!")
        
    except Exception as e:
        logger.error(f"Error building knowledge graph: {e}")
        raise
    finally:
        builder.close()


if __name__ == "__main__":
    main()

# Made with Bob
