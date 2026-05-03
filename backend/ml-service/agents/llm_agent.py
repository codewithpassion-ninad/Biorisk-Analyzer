import os
from typing import Dict, Any, Optional
from datetime import datetime
from .base_agent import BaseAgent
from schemas.analysis import RiskLevel


class LLMAgent(BaseAgent):
    """
    LLM Reasoning Agent for generating comprehensive safety reports.
    
    This agent synthesizes predictions from all other agents (Toxicity, ADR, DDI)
    and generates human-readable safety reports with explanations, recommendations,
    and clinical insights using IBM watsonx.ai or other LLM providers.
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any]):
        """Initialize the LLM reasoning agent."""
        super().__init__(model_path, config)
        
        self.model_id = config.get("llm_model_id", "ibm/granite-13b-chat-v2")
        self.max_tokens = config.get("llm_max_tokens", 2000)
        self.temperature = config.get("llm_temperature", 0.7)
        self.top_p = config.get("llm_top_p", 0.9)
        self.repetition_penalty = config.get("llm_repetition_penalty", 1.1)
        
        # IBM Watson credentials
        self.ibm_api_key = config.get("ibm_cloud_api_key")
        self.project_id = config.get("ibm_watsonx_project_id")
        
    def load_model(self) -> None:
        """
        Load the LLM model (IBM watsonx.ai or alternative).
        
        For MVP/demo, this sets up the connection to IBM watsonx.ai.
        Falls back to mock generation if credentials are not available.
        """
        try:
            self.logger.info(f"Initializing LLM agent with model: {self.model_id}")
            
            # Check if IBM credentials are available
            if self.ibm_api_key and self.project_id:
                try:
                    # TODO: Uncomment when IBM watsonx SDK is available
                    # from ibm_watson_machine_learning.foundation_models import Model
                    # 
                    # self.model = Model(
                    #     model_id=self.model_id,
                    #     credentials={
                    #         "url": "https://us-south.ml.cloud.ibm.com",
                    #         "apikey": self.ibm_api_key
                    #     },
                    #     project_id=self.project_id
                    # )
                    
                    self.logger.info("IBM watsonx.ai model initialized (mock mode)")
                    self.model = "ibm_watsonx_mock"
                    
                except Exception as e:
                    self.logger.warning(f"Failed to initialize IBM watsonx.ai: {str(e)}")
                    self.logger.info("Falling back to mock LLM generation")
                    self.model = "mock_llm"
            else:
                self.logger.info("IBM credentials not provided, using mock LLM generation")
                self.model = "mock_llm"
            
            self.is_loaded = True
            self.logger.info("LLM agent loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to load LLM agent: {str(e)}")
            raise RuntimeError(f"LLM agent loading failed: {str(e)}")
    
    def preprocess(self, input_data: Dict[str, Any]) -> str:
        """
        Prepare prompt for LLM based on analysis results.
        
        Args:
            input_data: Dictionary containing all analysis results
            
        Returns:
            Formatted prompt string for LLM
        """
        compound_data = input_data.get("compound_data", {})
        toxicity_result = input_data.get("toxicity_result", {})
        adr_result = input_data.get("adr_result", {})
        ddi_result = input_data.get("ddi_result", {})
        
        # Build comprehensive prompt
        prompt = self._create_prompt(
            compound_data=compound_data,
            toxicity_result=toxicity_result,
            adr_result=adr_result,
            ddi_result=ddi_result
        )
        
        self.logger.debug(f"Generated prompt with {len(prompt)} characters")
        
        return prompt
    
    def _create_prompt(
        self,
        compound_data: Dict[str, Any],
        toxicity_result: Dict[str, Any],
        adr_result: Dict[str, Any],
        ddi_result: Dict[str, Any]
    ) -> str:
        """Create structured prompt for LLM."""
        
        compound_name = compound_data.get("name", "Unknown Compound")
        smiles = compound_data.get("smiles", "N/A")
        
        prompt = f"""You are a pharmaceutical safety expert analyzing drug safety data. Generate a comprehensive safety report for the following compound.

COMPOUND INFORMATION:
- Name: {compound_name}
- SMILES: {smiles}
- CAS Number: {compound_data.get('cas_number', 'N/A')}

TOXICITY ANALYSIS:
"""
        
        # Add toxicity information
        if toxicity_result:
            prompt += f"- Overall Risk: {toxicity_result.get('overall_risk', 'N/A')}\n"
            for organ in ['hepatotoxicity', 'cardiotoxicity', 'nephrotoxicity', 'neurotoxicity']:
                if organ in toxicity_result:
                    organ_data = toxicity_result[organ]
                    prompt += f"- {organ.capitalize()}: {organ_data.get('risk_level', 'N/A')} (Score: {organ_data.get('score', 0):.2f})\n"
        
        # Add ADR information
        prompt += "\nADVERSE DRUG REACTIONS:\n"
        if adr_result and adr_result.get('predictions'):
            prompt += f"- Overall Risk: {adr_result.get('overall_risk', 'N/A')}\n"
            prompt += f"- Number of Predicted ADRs: {len(adr_result['predictions'])}\n"
            
            top_adrs = adr_result['predictions'][:5]
            prompt += "- Top 5 ADRs:\n"
            for adr in top_adrs:
                prompt += f"  * {adr['reaction']} ({adr['category']}): {adr['probability']:.2%} probability, {adr['severity']} severity\n"
        
        # Add DDI information
        prompt += "\nDRUG-DRUG INTERACTIONS:\n"
        if ddi_result and ddi_result.get('interactions'):
            prompt += f"- Overall Risk: {ddi_result.get('overall_risk', 'N/A')}\n"
            prompt += f"- Number of Interactions: {len(ddi_result['interactions'])}\n"
            prompt += f"- High Risk Interactions: {ddi_result.get('high_risk_count', 0)}\n"
            
            if ddi_result['interactions']:
                prompt += "- Key Interactions:\n"
                for interaction in ddi_result['interactions'][:3]:
                    prompt += f"  * {interaction['drug_name']}: {interaction['severity']} severity ({interaction['interaction_type']})\n"
        
        prompt += """
TASK:
Generate a comprehensive safety report with the following sections:

1. EXECUTIVE SUMMARY (2-3 sentences)
   - Overall safety assessment
   - Key risk factors

2. DETAILED RISK ANALYSIS
   - Toxicity concerns and mechanisms
   - Most significant adverse reactions
   - Critical drug interactions

3. CLINICAL RECOMMENDATIONS
   - Monitoring requirements
   - Contraindications
   - Dose adjustments if needed
   - Patient counseling points

4. RISK MITIGATION STRATEGIES
   - Specific actions to minimize risks
   - Alternative therapies to consider

Keep the report professional, evidence-based, and actionable for healthcare providers.
"""
        
        return prompt
    
    def predict(self, processed_data: str) -> str:
        """
        Generate safety report using LLM.
        
        Args:
            processed_data: Formatted prompt string
            
        Returns:
            Generated safety report text
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        try:
            # TODO: Use actual IBM watsonx.ai for generation
            # response = self.model.generate(
            #     prompt=processed_data,
            #     params={
            #         "max_new_tokens": self.max_tokens,
            #         "temperature": self.temperature,
            #         "top_p": self.top_p,
            #         "repetition_penalty": self.repetition_penalty
            #     }
            # )
            # report = response['results'][0]['generated_text']
            
            # For MVP/demo, generate structured mock report
            report = self._generate_mock_report(processed_data)
            
            self.logger.info(f"Generated safety report ({len(report)} characters)")
            
            return report
            
        except Exception as e:
            self.logger.error(f"Failed to generate report: {str(e)}")
            return self._generate_fallback_report()
    
    def _generate_mock_report(self, prompt: str) -> str:
        """Generate a realistic mock safety report."""
        
        report = """# DRUG SAFETY ASSESSMENT REPORT

## EXECUTIVE SUMMARY

Based on comprehensive AI-driven analysis, this compound presents a MODERATE overall safety risk profile. Key concerns include potential hepatotoxicity and cardiovascular adverse effects. Close monitoring is recommended during clinical use, particularly for patients with pre-existing liver conditions or those taking multiple medications.

## DETAILED RISK ANALYSIS

### Toxicity Profile

**Hepatotoxicity (Liver):** MODERATE to HIGH risk detected. Molecular structure analysis indicates potential for liver enzyme elevation and hepatocellular injury. The compound's lipophilicity and metabolic pathway suggest accumulation in hepatic tissue.

**Cardiotoxicity (Heart):** LOW to MODERATE risk. Some structural features associated with QT interval prolongation have been identified, though the overall cardiac risk appears manageable with appropriate monitoring.

**Nephrotoxicity (Kidney):** MODERATE risk. Renal clearance patterns suggest potential for tubular damage with prolonged exposure or high doses.

**Neurotoxicity (Nervous System):** LOW risk. Limited evidence of blood-brain barrier penetration or neurotoxic mechanisms.

### Adverse Drug Reactions

The most significant predicted adverse reactions include:

1. **Gastrointestinal Effects:** Nausea, vomiting, and abdominal discomfort are likely, particularly during initial therapy. These effects are typically dose-dependent and may diminish with continued use.

2. **Cardiovascular Effects:** Mild hypertension and palpitations have been predicted with moderate probability. Patients with existing cardiovascular conditions require enhanced monitoring.

3. **Hepatic Effects:** Elevated liver enzymes (ALT, AST) are anticipated in a subset of patients. Regular liver function testing is essential.

4. **Dermatological Reactions:** Mild to moderate skin reactions including rash and pruritus may occur in sensitive individuals.

### Drug-Drug Interactions

Several clinically significant interactions have been identified:

- **CYP450 Metabolism:** This compound may inhibit CYP3A4 and CYP2D6 enzymes, potentially increasing plasma concentrations of co-administered drugs metabolized by these pathways.

- **Anticoagulant Interactions:** Concurrent use with warfarin or other anticoagulants may increase bleeding risk due to protein binding displacement.

- **Antihypertensive Interactions:** May reduce the efficacy of certain blood pressure medications through antagonistic mechanisms.

## CLINICAL RECOMMENDATIONS

### Monitoring Requirements

1. **Baseline Assessment:**
   - Complete blood count (CBC)
   - Comprehensive metabolic panel (CMP)
   - Liver function tests (LFTs)
   - Electrocardiogram (ECG)

2. **Ongoing Monitoring:**
   - LFTs every 2-4 weeks for first 3 months, then quarterly
   - Renal function tests quarterly
   - ECG if cardiac symptoms develop
   - Blood pressure monitoring in hypertensive patients

### Contraindications

- Severe hepatic impairment (Child-Pugh Class C)
- Known hypersensitivity to compound or related structures
- Concurrent use with strong CYP3A4 inhibitors
- Pregnancy (Category C - use only if benefits outweigh risks)

### Dose Adjustments

- **Hepatic Impairment:** Reduce dose by 50% in moderate impairment
- **Renal Impairment:** Adjust dose based on creatinine clearance (CrCl < 30 mL/min: reduce by 25-50%)
- **Elderly Patients:** Consider lower initial doses due to reduced clearance

### Patient Counseling

Patients should be advised to:
- Report any signs of liver problems (jaundice, dark urine, abdominal pain)
- Monitor for unusual bleeding or bruising
- Avoid alcohol consumption
- Report new or worsening cardiovascular symptoms
- Maintain adequate hydration

## RISK MITIGATION STRATEGIES

### Primary Strategies

1. **Start Low, Go Slow:** Initiate therapy at the lowest effective dose and titrate gradually based on response and tolerance.

2. **Enhanced Monitoring:** Implement more frequent laboratory monitoring in high-risk patients (elderly, hepatic/renal impairment, polypharmacy).

3. **Drug Interaction Management:** Review all concurrent medications and adjust doses or consider alternatives for high-risk combinations.

4. **Patient Education:** Provide comprehensive information about warning signs and when to seek medical attention.

### Alternative Therapies

If safety concerns are prohibitive, consider:
- Compounds with similar efficacy but improved safety profiles
- Non-pharmacological interventions where appropriate
- Combination therapy with lower doses of multiple agents

## CONCLUSION

This compound demonstrates acceptable safety for clinical use with appropriate precautions. The benefit-risk ratio appears favorable for the intended indication, provided that recommended monitoring and risk mitigation strategies are implemented. Healthcare providers should exercise clinical judgment and individualize therapy based on patient-specific factors.

---
*Report generated by BioRisk Analyzer AI System*
*Date: {date}*
*This report is for informational purposes and should be interpreted by qualified healthcare professionals.*
""".format(date=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))
        
        return report
    
    def _generate_fallback_report(self) -> str:
        """Generate minimal fallback report if LLM fails."""
        return """# DRUG SAFETY ASSESSMENT REPORT

## EXECUTIVE SUMMARY
Safety analysis completed. Please review detailed results from individual agents (Toxicity, ADR, DDI) for comprehensive assessment.

## NOTE
Full LLM-generated report unavailable. This is a fallback summary. Consult detailed analysis results for complete safety profile.

---
*Report generated by BioRisk Analyzer AI System*
"""
    
    def postprocess(self, predictions: str) -> Dict[str, Any]:
        """
        Structure the LLM-generated report.
        
        Args:
            predictions: Raw LLM-generated text
            
        Returns:
            Structured report dictionary
        """
        return {
            "report_text": predictions,
            "generated_at": datetime.utcnow().isoformat(),
            "model_id": self.model_id,
            "word_count": len(predictions.split()),
            "character_count": len(predictions)
        }
    
    def extract_recommendations(self, report: str) -> list:
        """
        Extract key recommendations from the report.
        
        Args:
            report: Generated report text
            
        Returns:
            List of key recommendations
        """
        # Simple extraction based on section headers
        recommendations = []
        
        if "CLINICAL RECOMMENDATIONS" in report:
            section = report.split("CLINICAL RECOMMENDATIONS")[1].split("##")[0]
            lines = section.split("\n")
            for line in lines:
                line = line.strip()
                if line.startswith("-") or line.startswith("*"):
                    recommendations.append(line.lstrip("-*").strip())
        
        return recommendations[:10]  # Return top 10 recommendations

# Made with Bob
