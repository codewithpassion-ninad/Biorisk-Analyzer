"""
Molecular Feature Extraction Module
Extracts chemical and biological features from molecular structures.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from rdkit import Chem
from rdkit.Chem import Descriptors, AllChem, Lipinski, Crippen, MolSurf
from rdkit.Chem import rdMolDescriptors
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MolecularFeatureExtractor:
    """
    Extract comprehensive molecular features for drug safety prediction.
    
    Features include:
    - Basic molecular properties (MW, LogP, etc.)
    - Structural fingerprints (Morgan, MACCS)
    - Lipinski's Rule of Five
    - Topological descriptors
    - Electronic properties
    """
    
    def __init__(self):
        """Initialize the feature extractor."""
        self.feature_names = []
        logger.info("MolecularFeatureExtractor initialized")

    def _safe_calc_fraction_csp3(self, mol) -> float:
        """
        Safely calculate fraction of sp3 carbons with fallback.
        
        Args:
            mol: RDKit molecule object
            
        Returns:
            Fraction of sp3 carbons (0.0 if calculation fails)
        """
        try:
            # Try the correct method name
            if hasattr(rdMolDescriptors, 'CalcFractionCSP3'):
                return rdMolDescriptors.CalcFractionCSP3(mol)
            elif hasattr(rdMolDescriptors, 'CalcFractionCsp3'):
                return rdMolDescriptors.CalcFractionCsp3(mol)
            else:
                # Fallback: calculate manually
                num_sp3 = sum(1 for atom in mol.GetAtoms() 
                             if atom.GetHybridization() == Chem.HybridizationType.SP3)
                num_carbons = sum(1 for atom in mol.GetAtoms() if atom.GetSymbol() == 'C')
                return num_sp3 / num_carbons if num_carbons > 0 else 0.0
        except Exception as e:
            self.logger.warning(f"Error calculating fraction CSP3: {e}")
            return 0.0
    
    def smiles_to_mol(self, smiles: str) -> Optional[Chem.Mol]:
        """
        Convert SMILES string to RDKit molecule object.
        
        Args:
            smiles: SMILES notation of molecule
            
        Returns:
            RDKit Mol object or None if invalid
        """
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                logger.warning(f"Invalid SMILES: {smiles}")
                return None
            return mol
        except Exception as e:
            logger.error(f"Error converting SMILES {smiles}: {e}")
            return None
    
    def extract_basic_properties(self, mol: Chem.Mol) -> Dict[str, float]:
        """
        Extract basic molecular properties.
        
        Args:
            mol: RDKit Mol object
            
        Returns:
            Dictionary of basic properties
        """
        try:
            properties = {
                # Molecular weight
                'molecular_weight': Descriptors.MolWt(mol),
                
                # Lipophilicity
                'logp': Crippen.MolLogP(mol),
                
                # Hydrogen bond donors/acceptors
                'h_bond_donors': Lipinski.NumHDonors(mol),
                'h_bond_acceptors': Lipinski.NumHAcceptors(mol),
                
                # Rotatable bonds
                'rotatable_bonds': Lipinski.NumRotatableBonds(mol),
                
                # Aromatic rings
                'aromatic_rings': Lipinski.NumAromaticRings(mol),
                
                # Topological polar surface area
                'tpsa': MolSurf.TPSA(mol),
                
                # Number of atoms
                'num_atoms': mol.GetNumAtoms(),
                'num_heavy_atoms': Lipinski.HeavyAtomCount(mol),
                
                # Number of rings
                'num_rings': Lipinski.RingCount(mol),
                
                # Fraction of sp3 carbons (use rdMolDescriptors instead of Lipinski)
                'fraction_csp3': self._safe_calc_fraction_csp3(mol),
                
                # Molar refractivity
                'molar_refractivity': Crippen.MolMR(mol),
                
                # Complexity
                'complexity': rdMolDescriptors.CalcNumBridgeheadAtoms(mol),
            }
            
            return properties
            
        except Exception as e:
            logger.error(f"Error extracting basic properties: {e}")
            return {}
    
    def extract_lipinski_features(self, mol: Chem.Mol) -> Dict[str, int]:
        """
        Extract Lipinski's Rule of Five features.
        
        Args:
            mol: RDKit Mol object
            
        Returns:
            Dictionary of Lipinski features
        """
        try:
            mw = Descriptors.MolWt(mol)
            logp = Crippen.MolLogP(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            
            # Check violations
            violations = 0
            if mw > 500:
                violations += 1
            if logp > 5:
                violations += 1
            if hbd > 5:
                violations += 1
            if hba > 10:
                violations += 1
            
            return {
                'lipinski_violations': violations,
                'lipinski_pass': int(violations <= 1)  # Allow 1 violation
            }
            
        except Exception as e:
            logger.error(f"Error extracting Lipinski features: {e}")
            return {'lipinski_violations': 0, 'lipinski_pass': 1}
    
    def extract_fingerprint(
        self, 
        mol: Chem.Mol, 
        fp_type: str = 'morgan',
        radius: int = 2,
        n_bits: int = 2048
    ) -> np.ndarray:
        """
        Extract molecular fingerprint.
        
        Args:
            mol: RDKit Mol object
            fp_type: Type of fingerprint ('morgan', 'maccs', 'topological')
            radius: Radius for Morgan fingerprint
            n_bits: Number of bits in fingerprint
            
        Returns:
            Numpy array of fingerprint bits
        """
        try:
            if fp_type == 'morgan':
                fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits)
            elif fp_type == 'maccs':
                fp = AllChem.GetMACCSKeysFingerprint(mol)
            elif fp_type == 'topological':
                fp = Chem.RDKFingerprint(mol, fpSize=n_bits)
            else:
                raise ValueError(f"Unknown fingerprint type: {fp_type}")
            
            return np.array(fp)
            
        except Exception as e:
            logger.error(f"Error extracting {fp_type} fingerprint: {e}")
            return np.zeros(n_bits)
    
    def extract_structural_alerts(self, mol: Chem.Mol) -> Dict[str, int]:
        """
        Extract structural alerts for toxicity.
        
        Args:
            mol: RDKit Mol object
            
        Returns:
            Dictionary of structural alert flags
        """
        try:
            # Define SMARTS patterns for common toxicophores
            toxicophores = {
                'nitro_group': '[N+](=O)[O-]',
                'aromatic_amine': 'c[NH2]',
                'halogen': '[F,Cl,Br,I]',
                'aldehyde': '[CH]=O',
                'epoxide': 'C1OC1',
                'quinone': 'O=C1C=CC(=O)C=C1',
                'michael_acceptor': 'C=CC(=O)',
                'thiocarbonyl': 'C=S',
                'azide': 'N=[N+]=[N-]',
                'peroxide': 'OO',
            }
            
            alerts = {}
            for name, smarts in toxicophores.items():
                pattern = Chem.MolFromSmarts(smarts)
                if pattern:
                    matches = mol.GetSubstructMatches(pattern)
                    alerts[f'alert_{name}'] = len(matches)
                else:
                    alerts[f'alert_{name}'] = 0
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error extracting structural alerts: {e}")
            return {}
    
    def extract_all_features(
        self, 
        smiles: str,
        include_fingerprint: bool = True,
        fp_type: str = 'morgan'
    ) -> Dict[str, any]:
        """
        Extract all molecular features from SMILES.
        
        Args:
            smiles: SMILES notation
            include_fingerprint: Whether to include fingerprint
            fp_type: Type of fingerprint to extract
            
        Returns:
            Dictionary of all features
        """
        # Convert SMILES to molecule
        mol = self.smiles_to_mol(smiles)
        if mol is None:
            logger.warning(f"Could not process SMILES: {smiles}")
            return {}
        
        # Extract all feature types
        features = {}
        
        # Basic properties
        features.update(self.extract_basic_properties(mol))
        
        # Lipinski features
        features.update(self.extract_lipinski_features(mol))
        
        # Structural alerts
        features.update(self.extract_structural_alerts(mol))
        
        # Fingerprint (optional)
        if include_fingerprint:
            fp = self.extract_fingerprint(mol, fp_type=fp_type)
            # Add fingerprint as separate key
            features['fingerprint'] = fp
        
        return features
    
    def extract_batch_features(
        self,
        smiles_list: List[str],
        include_fingerprint: bool = True,
        fp_type: str = 'morgan'
    ) -> pd.DataFrame:
        """
        Extract features for multiple molecules.
        
        Args:
            smiles_list: List of SMILES strings
            include_fingerprint: Whether to include fingerprints
            fp_type: Type of fingerprint
            
        Returns:
            DataFrame with features for all molecules
        """
        logger.info(f"Extracting features for {len(smiles_list)} molecules...")
        
        all_features = []
        fingerprints = []
        
        for i, smiles in enumerate(smiles_list):
            if i % 100 == 0:
                logger.info(f"Processed {i}/{len(smiles_list)} molecules")
            
            features = self.extract_all_features(
                smiles, 
                include_fingerprint=include_fingerprint,
                fp_type=fp_type
            )
            
            if features:
                # Separate fingerprint from other features
                if 'fingerprint' in features:
                    fingerprints.append(features.pop('fingerprint'))
                else:
                    fingerprints.append(None)
                
                features['smiles'] = smiles
                all_features.append(features)
            else:
                all_features.append({'smiles': smiles})
                fingerprints.append(None)
        
        # Create DataFrame
        df = pd.DataFrame(all_features)
        
        # Add fingerprints as separate columns if included
        if include_fingerprint and fingerprints and fingerprints[0] is not None:
            fp_array = np.array(fingerprints)
            fp_df = pd.DataFrame(
                fp_array,
                columns=[f'fp_{i}' for i in range(fp_array.shape[1])]
            )
            df = pd.concat([df, fp_df], axis=1)
        
        logger.info(f"Feature extraction complete. Shape: {df.shape}")
        return df
    
    def get_feature_names(self, include_fingerprint: bool = True, n_bits: int = 2048) -> List[str]:
        """
        Get list of all feature names.
        
        Args:
            include_fingerprint: Whether fingerprint features are included
            n_bits: Number of fingerprint bits
            
        Returns:
            List of feature names
        """
        # Basic property names
        basic_features = [
            'molecular_weight', 'logp', 'h_bond_donors', 'h_bond_acceptors',
            'rotatable_bonds', 'aromatic_rings', 'tpsa', 'num_atoms',
            'num_heavy_atoms', 'num_rings', 'fraction_csp3', 
            'molar_refractivity', 'complexity'
        ]
        
        # Lipinski features
        lipinski_features = ['lipinski_violations', 'lipinski_pass']
        
        # Structural alert features
        alert_features = [
            'alert_nitro_group', 'alert_aromatic_amine', 'alert_halogen',
            'alert_aldehyde', 'alert_epoxide', 'alert_quinone',
            'alert_michael_acceptor', 'alert_thiocarbonyl', 
            'alert_azide', 'alert_peroxide'
        ]
        
        all_features = basic_features + lipinski_features + alert_features
        
        # Add fingerprint features if included
        if include_fingerprint:
            all_features += [f'fp_{i}' for i in range(n_bits)]
        
        return all_features


# Example usage
if __name__ == "__main__":
    # Initialize extractor
    extractor = MolecularFeatureExtractor()
    
    # Example SMILES (Aspirin)
    smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    
    # Extract features
    features = extractor.extract_all_features(smiles, include_fingerprint=False)
    
    print("\n" + "="*80)
    print("Molecular Feature Extraction Example")
    print("="*80)
    print(f"\nSMILES: {smiles}")
    print(f"\nExtracted Features:")
    for key, value in features.items():
        if key != 'fingerprint':
            print(f"  {key}: {value}")
    
    print("\n" + "="*80)
    print("Feature extraction module ready!")
    print("="*80)

# Made with Bob