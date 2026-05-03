"""
Clinical Safety Platform - Model Demonstration
Complete example showing all three prediction models in action.
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.models import ClinicalSafetyPlatform
from src.models.toxicity import ToxicityPredictor
from src.models.adr import ADRPredictor
from src.models.ddi import DDIPredictor
import json


def print_section(title):
    """Print formatted section header."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")


def demo_toxicity_prediction():
    """Demonstrate toxicity prediction."""
    print_section("1. TOXICITY PREDICTION DEMO")
    
    # Initialize predictor
    predictor = ToxicityPredictor()
    
    # Example drugs
    drugs = [
        {
            'name': 'Aspirin',
            'smiles': 'CC(=O)OC1=CC=CC=C1C(=O)O',
            'description': 'Common NSAID pain reliever'
        },
        {
            'name': 'Acetaminophen',
            'smiles': 'CC(=O)NC1=CC=C(C=C1)O',
            'description': 'Common pain reliever and fever reducer'
        }
    ]
    
    for drug in drugs:
        print(f"Drug: {drug['name']} ({drug['description']})")
        print(f"SMILES: {drug['smiles']}")
        print("-" * 80)
        
        # Predict toxicity
        result = predictor.predict(
            drug_name=drug['name'],
            smiles=drug['smiles'],
            use_rag=False  # Disable RAG for demo
        )
        
        # Display results
        if 'error' in result:
            print(f"❌ Error: {result['error']}\n")
            continue
        
        print(f"Overall Risk: {result.get('overall_risk', 'Unknown')}")
        print("\nOrgan-Specific Toxicity:")
        
        tox_preds = result.get('toxicity_predictions', {})
        for organ, pred in tox_preds.items():
            score = pred.get('score', 0)
            risk_level = pred.get('risk_level', 'Unknown')
            confidence = pred.get('confidence', 0)
            
            # Color code by risk level
            risk_emoji = {
                'Low': '✅',
                'Moderate': '⚠️',
                'High': '🔴',
                'Very High': '🚨'
            }.get(risk_level, '❓')
            
            print(f"  {risk_emoji} {organ.title():<20} Score: {score:.2f} | Risk: {risk_level:<12} | Confidence: {confidence:.2f}")
        
        # Risk factors
        risk_factors = result.get('risk_factors', [])
        if risk_factors:
            print("\nRisk Factors:")
            for factor in risk_factors:
                print(f"  • {factor}")
        
        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            print("\nRecommendations:")
            for rec in recommendations:
                print(f"  • {rec}")
        
        print("\n")


def demo_adr_prediction():
    """Demonstrate ADR prediction."""
    print_section("2. ADVERSE DRUG REACTION (ADR) PREDICTION DEMO")
    
    # Initialize predictor
    predictor = ADRPredictor()
    
    # Example patient profiles
    patients = [
        {
            'profile': {
                'age': 65,
                'gender': 'Male',
                'weight': 80,
                'conditions': ['Hypertension', 'Type 2 Diabetes'],
                'medications': ['Metformin', 'Lisinopril']
            },
            'description': 'Elderly male with comorbidities'
        },
        {
            'profile': {
                'age': 35,
                'gender': 'Female',
                'weight': 60,
                'conditions': [],
                'medications': []
            },
            'description': 'Healthy young female'
        }
    ]
    
    drug = {
        'name': 'Aspirin',
        'smiles': 'CC(=O)OC1=CC=CC=C1C(=O)O'
    }
    
    for patient in patients:
        print(f"Patient: {patient['description']}")
        print(f"Profile: Age {patient['profile']['age']}, {patient['profile']['gender']}, {patient['profile']['weight']}kg")
        print(f"Conditions: {', '.join(patient['profile']['conditions']) if patient['profile']['conditions'] else 'None'}")
        print(f"Medications: {', '.join(patient['profile']['medications']) if patient['profile']['medications'] else 'None'}")
        print(f"\nDrug: {drug['name']}")
        print("-" * 80)
        
        # Predict ADRs
        result = predictor.predict(
            drug_name=drug['name'],
            smiles=drug['smiles'],
            patient_profile=patient['profile'],
            use_rag=False  # Disable RAG for demo
        )
        
        # Display results
        if 'error' in result:
            print(f"❌ Error: {result['error']}\n")
            continue
        
        overall_risk = result.get('overall_risk_score', 0)
        print(f"Overall Risk Score: {overall_risk:.2f}")
        
        # Risk level indicator
        if overall_risk < 0.3:
            risk_indicator = "✅ Low Risk"
        elif overall_risk < 0.6:
            risk_indicator = "⚠️ Moderate Risk"
        elif overall_risk < 0.8:
            risk_indicator = "🔴 High Risk"
        else:
            risk_indicator = "🚨 Very High Risk"
        
        print(f"Risk Level: {risk_indicator}")
        
        print("\nTop Predicted ADRs:")
        adr_preds = result.get('adr_predictions', [])
        for i, adr in enumerate(adr_preds[:5], 1):
            reaction = adr.get('reaction', 'Unknown')
            probability = adr.get('probability', 0)
            severity = adr.get('severity', 'Unknown')
            onset = adr.get('onset_time', 'Unknown')
            
            # Severity emoji
            severity_emoji = {
                'Mild': '💚',
                'Moderate': '💛',
                'Serious': '🧡',
                'Life-threatening': '❤️',
                'Fatal': '🖤'
            }.get(severity, '❓')
            
            print(f"  {i}. {severity_emoji} {reaction}")
            print(f"     Probability: {probability:.2f} | Severity: {severity} | Onset: {onset}")
        
        # Patient risk factors
        patient_risk_factors = result.get('patient_risk_factors', [])
        if patient_risk_factors:
            print("\nPatient-Specific Risk Factors:")
            for factor in patient_risk_factors:
                print(f"  • {factor}")
        
        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            print("\nRecommendations:")
            for rec in recommendations:
                print(f"  • {rec}")
        
        print("\n")


def demo_ddi_prediction():
    """Demonstrate DDI prediction."""
    print_section("3. DRUG-DRUG INTERACTION (DDI) PREDICTION DEMO")
    
    # Initialize predictor
    predictor = DDIPredictor()
    
    # Example drug pairs
    drug_pairs = [
        {
            'drug_a': {
                'name': 'Warfarin',
                'smiles': 'CC(=O)CC(C1=CC=CC=C1)C2=C(C3=CC=CC=C3OC2=O)O',
                'description': 'Anticoagulant'
            },
            'drug_b': {
                'name': 'Aspirin',
                'smiles': 'CC(=O)OC1=CC=CC=C1C(=O)O',
                'description': 'NSAID antiplatelet'
            },
            'expected': 'Major interaction expected'
        },
        {
            'drug_a': {
                'name': 'Metformin',
                'smiles': 'CN(C)C(=N)NC(=N)N',
                'description': 'Antidiabetic'
            },
            'drug_b': {
                'name': 'Lisinopril',
                'smiles': 'CCCCCC(C(=O)N1CCCC1C(=O)O)NC(C)C(=O)N2CCCC2C(=O)O',
                'description': 'ACE inhibitor'
            },
            'expected': 'Minor or no interaction expected'
        }
    ]
    
    for pair in drug_pairs:
        print(f"Drug A: {pair['drug_a']['name']} ({pair['drug_a']['description']})")
        print(f"Drug B: {pair['drug_b']['name']} ({pair['drug_b']['description']})")
        print(f"Expected: {pair['expected']}")
        print("-" * 80)
        
        # Predict interaction
        result = predictor.predict(
            drug_a_name=pair['drug_a']['name'],
            drug_a_smiles=pair['drug_a']['smiles'],
            drug_b_name=pair['drug_b']['name'],
            drug_b_smiles=pair['drug_b']['smiles'],
            use_rag=False  # Disable RAG for demo
        )
        
        # Display results
        if 'error' in result:
            print(f"❌ Error: {result['error']}\n")
            continue
        
        interaction_detected = result.get('interaction_detected', False)
        severity = result.get('severity', 'Unknown')
        confidence = result.get('confidence', 0)
        
        # Interaction indicator
        if interaction_detected:
            severity_emoji = {
                'None': '✅',
                'Minor': '💚',
                'Moderate': '💛',
                'Major': '🔴',
                'Contraindicated': '🚨'
            }.get(severity, '❓')
            print(f"{severity_emoji} Interaction Detected: YES")
        else:
            print(f"✅ Interaction Detected: NO")
        
        print(f"Severity: {severity}")
        print(f"Confidence: {confidence:.2f}")
        
        # Mechanisms
        mechanisms = result.get('mechanisms', [])
        if mechanisms:
            print("\nInteraction Mechanisms:")
            for mech in mechanisms:
                mech_type = mech.get('type', 'Unknown')
                description = mech.get('description', 'N/A')
                impact = mech.get('impact', 'N/A')
                print(f"  • Type: {mech_type}")
                print(f"    Description: {description}")
                print(f"    Impact: {impact}")
        
        # Clinical effects
        clinical_effects = result.get('clinical_effects', [])
        if clinical_effects:
            print("\nClinical Effects:")
            for effect in clinical_effects:
                effect_desc = effect.get('effect', 'Unknown')
                probability = effect.get('probability', 0)
                effect_severity = effect.get('severity', 'Unknown')
                print(f"  • {effect_desc}")
                print(f"    Probability: {probability:.2f} | Severity: {effect_severity}")
        
        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            print("\nRecommendations:")
            for rec in recommendations:
                print(f"  • {rec}")
        
        # Alternative drugs
        alternatives = result.get('alternative_drugs', [])
        if alternatives:
            print("\nAlternative Drugs:")
            for alt in alternatives:
                alt_drug = alt.get('drug', 'Unknown')
                alt_severity = alt.get('interaction_severity', 'Unknown')
                rationale = alt.get('rationale', 'N/A')
                print(f"  • {alt_drug} (Interaction: {alt_severity})")
                print(f"    Rationale: {rationale}")
        
        print("\n")


def demo_comprehensive_assessment():
    """Demonstrate comprehensive safety assessment."""
    print_section("4. COMPREHENSIVE SAFETY ASSESSMENT DEMO")
    
    # Initialize platform
    platform = ClinicalSafetyPlatform()
    
    print("Scenario: Prescribing Aspirin to an elderly patient on Warfarin")
    print("-" * 80)
    
    # Comprehensive assessment
    result = platform.comprehensive_safety_assessment(
        drug_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        patient_profile={
            'age': 70,
            'gender': 'Male',
            'weight': 75,
            'conditions': ['Atrial Fibrillation', 'Hypertension'],
            'medications': []
        },
        concurrent_medications=[
            {
                'name': 'Warfarin',
                'smiles': 'CC(=O)CC(C1=CC=CC=C1)C2=C(C3=CC=CC=C3OC2=O)O'
            }
        ]
    )
    
    # Display comprehensive results
    print("\n📊 COMPREHENSIVE SAFETY ASSESSMENT RESULTS")
    print("=" * 80)
    
    # Overall assessment
    overall = result.get('overall_assessment', {})
    overall_risk_score = overall.get('overall_risk_score', 0)
    overall_risk_level = overall.get('overall_risk_level', 'Unknown')
    recommendation = overall.get('recommendation', 'N/A')
    
    # Risk level indicator
    risk_emoji = {
        'Low': '✅',
        'Moderate': '⚠️',
        'High': '🔴',
        'Very High': '🚨'
    }.get(overall_risk_level, '❓')
    
    print(f"\n{risk_emoji} Overall Risk Score: {overall_risk_score:.2f}")
    print(f"{risk_emoji} Overall Risk Level: {overall_risk_level}")
    print(f"\n💡 Recommendation: {recommendation}")
    
    # Toxicity summary
    print("\n📋 Toxicity Assessment:")
    tox_result = result.get('toxicity', {})
    tox_risk = tox_result.get('overall_risk', 'Unknown')
    print(f"  Overall Toxicity Risk: {tox_risk}")
    
    # ADR summary
    print("\n📋 ADR Assessment:")
    adr_result = result.get('adr', {})
    adr_score = adr_result.get('overall_risk_score', 0)
    print(f"  Overall ADR Risk Score: {adr_score:.2f}")
    
    top_adrs = adr_result.get('adr_predictions', [])[:3]
    if top_adrs:
        print("  Top 3 ADRs:")
        for adr in top_adrs:
            print(f"    • {adr.get('reaction', 'Unknown')} ({adr.get('probability', 0):.2f})")
    
    # DDI summary
    print("\n📋 DDI Assessment:")
    ddi_results = result.get('ddi', [])
    if ddi_results:
        for ddi in ddi_results:
            drug_pair = ddi.get('drug_pair', {})
            severity = ddi.get('severity', 'Unknown')
            detected = ddi.get('interaction_detected', False)
            
            if detected:
                print(f"  ⚠️ Interaction with {drug_pair.get('drug_b', 'Unknown')}: {severity}")
            else:
                print(f"  ✅ No significant interaction with {drug_pair.get('drug_b', 'Unknown')}")
    
    print("\n" + "=" * 80)
    print("Assessment Complete!")
    print("=" * 80 + "\n")


def main():
    """Run all demonstrations."""
    print("\n" + "="*80)
    print("  CLINICAL SAFETY PLATFORM - MODEL DEMONSTRATION")
    print("  Powered by IBM watsonx.ai")
    print("="*80)
    
    try:
        # Run all demos
        demo_toxicity_prediction()
        demo_adr_prediction()
        demo_ddi_prediction()
        demo_comprehensive_assessment()
        
        print_section("DEMONSTRATION COMPLETE")
        print("✅ All models executed successfully!")
        print("\nNext Steps:")
        print("  1. Review MODEL_EXECUTION_GUIDE.md for detailed usage")
        print("  2. Integrate models into your application")
        print("  3. Configure IBM watsonx.ai credentials for production use")
        print("  4. Enable RAG system for enhanced predictions")
        print("\n")
        
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        print("\nTroubleshooting:")
        print("  1. Ensure all dependencies are installed: pip install -r requirements.txt")
        print("  2. Check that data files exist in data/raw/")
        print("  3. Review MODEL_EXECUTION_GUIDE.md for setup instructions")
        print("\n")


if __name__ == "__main__":
    main()

# Made with Bob
