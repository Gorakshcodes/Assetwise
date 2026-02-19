"""Anthropic Claude Report Service for APM-AI Platform
Uses Claude for generating high-quality report content, analysis narratives,
and structured outputs for Excel/Word/PDF reports.
OpenAI handles thinking/assistant tasks, Claude handles report generation.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from anthropic import Anthropic

# The newest Anthropic model is "claude-sonnet-4-20250514"
DEFAULT_MODEL = "claude-sonnet-4-20250514"


class AnthropicReportService:
    """Service for generating professional reports using Claude"""

    def __init__(self):
        self.api_key = os.environ.get('ANTHROPIC_API_KEY')
        self.client = None
        self.enabled = False
        self.model = DEFAULT_MODEL

        if self.api_key:
            try:
                self.client = Anthropic(api_key=self.api_key)
                self.enabled = True
                print(f"INFO: Anthropic Report Service enabled with model: {self.model}")
            except Exception as e:
                self.enabled = False
                print(f"Warning: Failed to initialize Anthropic client: {e}")
        else:
            print("Warning: ANTHROPIC_API_KEY not set. Claude report features disabled.")

    def _call_claude(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> Optional[str]:
        """Make a call to Claude API with error handling"""
        if not self.enabled:
            return None

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            if message.content and len(message.content) > 0:
                return message.content[0].text
            return None
        except Exception as e:
            print(f"Warning: Claude API call failed: {e}")
            return None

    def generate_fmea_report_content(self, equipment_name: str, equipment_type: str,
                                      failure_modes: List[Dict], operating_context: str = "") -> Optional[str]:
        """Generate professional FMEA report as structured JSON following IEC 60812 / SAE J1739 format"""
        system_prompt = """You are a senior reliability engineer specializing in Failure Mode and Effects Analysis (FMEA) 
following IEC 60812 / SAE J1739 standards with OREDA failure mode data. You MUST return ONLY a valid JSON object with no extra text, no markdown fences, no explanation. Return pure JSON only.

The JSON must follow this exact structure:
{
  "header": {
    "title": "FAILURE MODE AND EFFECTS ANALYSIS (FMEA)",
    "equipment_name": "Full equipment description",
    "doc_no": "FMEA-XX-001",
    "revision": "Rev 0",
    "date": "DD Month YYYY",
    "prepared_by": "Reliability Engineering (ReliaBot)",
    "equipment_type_detail": "Equipment classification per API/ISO standard",
    "standard": "IEC 60812 / SAE J1739"
  },
  "fmea_items": [
    {
      "number": 1,
      "system_subsystem": "System / Subsystem name",
      "component": "Component name",
      "function": "Detailed function description with design parameters",
      "functional_failure": "How the function fails",
      "failure_mode": "Specific failure mechanism",
      "failure_effect": "Local: ... System: ... Plant: ...",
      "severity": 8,
      "occurrence": 4,
      "detection": 5,
      "rpn": 160,
      "recommended_action": "Specific maintenance/monitoring recommendation"
    }
  ],
  "notes": [
    "Note 1 about FMEA applicability",
    "Note 2 about rating basis"
  ]
}

CRITICAL RULES:
- Generate 10-14 realistic failure mode items covering ALL major equipment subsystems
- Each failure_effect MUST follow format: "Local: [effect]. System: [effect]. Plant: [effect]."
- Severity (S), Occurrence (O), Detection (D) ratings 1-10 per IEC 60812
- RPN = S × O × D (calculate correctly)
- Include specific quantitative values in functions (pressures, flows, temperatures)
- Recommended actions must specify task type (on-condition, scheduled discard, failure-finding, etc.)
- Notes should reference applicable standards (IEC 60812, SAE J1739, ISO 14224, RCM2)
- Return ONLY the JSON object, nothing else"""

        user_prompt = f"""Generate a complete FMEA analysis in JSON format for:

Equipment: {equipment_name}
Type: {equipment_type}
Operating Context: {operating_context or 'Standard industrial application - Oil & Gas / Petrochemical service'}

Generate comprehensive failure modes covering ALL major subsystems of this equipment type. Include subsystems like casing/housing, rotating elements, bearings, seals, lubrication, coupling/driver interface, instrumentation/protection, baseplate/foundation as applicable.

Each item must have realistic S/O/D ratings with properly calculated RPN values. Failure effects must detail Local, System, and Plant level consequences. Recommended actions must specify concrete maintenance strategies.

Return ONLY valid JSON."""

        result = self._call_claude(system_prompt, user_prompt, max_tokens=8000)
        if result:
            try:
                clean = result.strip()
                if clean.startswith("```"):
                    clean = clean.split("\n", 1)[1] if "\n" in clean else clean
                    clean = clean.rsplit("```", 1)[0].strip()
                parsed = json.loads(clean)
                if "fmea_items" in parsed and len(parsed["fmea_items"]) > 0:
                    required_fields = ["component", "failure_mode", "severity", "occurrence", "detection"]
                    valid_items = []
                    for item in parsed["fmea_items"]:
                        if all(item.get(f) for f in required_fields):
                            s = max(1, min(10, int(item.get("severity", 5))))
                            o = max(1, min(10, int(item.get("occurrence", 5))))
                            d = max(1, min(10, int(item.get("detection", 5))))
                            item["severity"] = s
                            item["occurrence"] = o
                            item["detection"] = d
                            item["rpn"] = s * o * d
                            if not item.get("system_subsystem"):
                                item["system_subsystem"] = "General"
                            if not item.get("function"):
                                item["function"] = "Primary function"
                            if not item.get("functional_failure"):
                                item["functional_failure"] = "Loss of function"
                            if not item.get("failure_effect"):
                                item["failure_effect"] = "Local: Component degradation. System: Performance loss. Plant: Operational impact."
                            if not item.get("recommended_action"):
                                item["recommended_action"] = "Condition monitoring and periodic inspection recommended."
                            valid_items.append(item)
                    if valid_items:
                        parsed["fmea_items"] = valid_items
                        for i, item in enumerate(valid_items, 1):
                            item["number"] = i
                        if "header" not in parsed:
                            parsed["header"] = {
                                "title": "FAILURE MODE AND EFFECTS ANALYSIS (FMEA)",
                                "equipment_name": equipment_name,
                                "doc_no": "FMEA-001",
                                "revision": "Rev 0",
                                "date": datetime.now().strftime("%d %B %Y"),
                                "prepared_by": "Reliability Engineering (ReliaBot)",
                                "equipment_type_detail": equipment_type,
                                "standard": "IEC 60812 / SAE J1739"
                            }
                        if "notes" not in parsed:
                            parsed["notes"] = [
                                "This FMEA applies to the specified equipment type. Adapt failure modes to specific model and operating context.",
                                "S/O/D ratings based on typical industry experience per IEC 60812. Review for site-specific conditions.",
                                "RPN values used for prioritisation. All failure modes with S >= 8 should be addressed regardless of RPN."
                            ]
                        return parsed
            except (json.JSONDecodeError, Exception) as e:
                print(f"Warning: Failed to parse FMEA JSON, returning raw: {e}")
                return result
        return None

    def generate_rcm_report_content(self, equipment_name: str, rcm_items: List[Dict],
                                     operating_context: str = "") -> Optional[str]:
        """Generate professional RCM analysis report using Claude"""
        system_prompt = """You are a senior reliability engineer specializing in Reliability-Centered Maintenance (RCM) 
analysis following SAE JA1011/JA1012 standards and MSG-3 methodology. Generate professional RCM report content 
that evaluates failure consequences, identifies optimal maintenance strategies, and provides cost-effective 
recommendations. Format output in clean Markdown."""

        items_summary = json.dumps(rcm_items[:20], indent=2, default=str) if rcm_items else "No RCM items provided"

        user_prompt = f"""Generate a comprehensive RCM analysis report for:

Equipment: {equipment_name}
Operating Context: {operating_context or 'Standard industrial application'}

RCM Analysis Items:
{items_summary}

Include these sections:
1. Executive Summary
2. RCM Methodology Applied (SAE JA1011 compliance)
3. System Functions and Functional Failures
4. Failure Consequences Analysis (Safety, Environmental, Operational, Non-operational)
5. Maintenance Task Selection (RCM Decision Logic)
6. Recommended Maintenance Program
7. Task Intervals and Justification
8. Implementation Plan
9. Cost-Benefit Summary

Ensure each maintenance task recommendation is justified with clear rationale tied to the failure consequence category."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=6000)

    def generate_weibull_report_narrative(self, metrics: Dict) -> Optional[str]:
        """Generate enhanced Weibull analysis narrative using Claude"""
        system_prompt = """You are a senior reliability engineer and statistical analyst specializing in Weibull 
reliability analysis and life data analysis. Generate professional Weibull analysis narratives following 
OREDA methodology and industry best practices. Provide insightful interpretation of parameters, 
actionable maintenance recommendations, and clear risk assessments. Format output in clean Markdown."""

        user_prompt = f"""Generate a professional narrative analysis section for a Weibull reliability study with these parameters:

- Shape Parameter (β): {metrics.get('beta', 2.0)}
- Scale Parameter (η): {metrics.get('eta', 1000)} hours
- Current Operating Hours: {metrics.get('operating_hours', 800)}
- Current Reliability R(t): {metrics.get('reliability', 0.85) * 100:.2f}%
- Failure Probability F(t): {metrics.get('failure_prob', 0.15) * 100:.2f}%
- Hazard Rate h(t): {metrics.get('hazard_rate', 0.001):.6f} failures/hour
- B10 Life: {metrics.get('B10', 500):.0f} hours
- B50 Life: {metrics.get('B50', 800):.0f} hours
- Remaining Useful Life (RUL): {metrics.get('RUL', 200):.0f} hours
- Failure Behavior: {metrics.get('failure_behavior', 'Wear-Out')}

Provide:
1. Expert Interpretation - What the β and η values tell us about this equipment's reliability characteristics
2. Risk Assessment - Current state assessment with clear risk categorization
3. Comparison to Industry Benchmarks - How these parameters compare to typical industrial equipment
4. Maintenance Strategy Recommendations - Specific, actionable strategies based on the failure pattern
5. Life Extension Opportunities - What can be done to extend useful life
6. Data Collection Recommendations - What additional data would improve the analysis

Be specific, quantitative, and actionable. Reference industry standards where appropriate."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=4000)

    def generate_rca_report_content(self, rca_data: Dict, methodology: str = "5-Why") -> Optional[str]:
        """Generate professional Root Cause Analysis report using Claude"""
        system_prompt = """You are a senior reliability engineer specializing in Root Cause Analysis (RCA) 
following industry methodologies (5-Why, Fishbone/Ishikawa, Fault Tree, Barrier Analysis). Generate thorough, 
professional RCA reports that identify true root causes, not just symptoms, and provide corrective/preventive 
actions with clear ownership and timelines. Format output in clean Markdown."""

        rca_summary = json.dumps(rca_data, indent=2, default=str) if rca_data else "No RCA data provided"

        user_prompt = f"""Generate a comprehensive Root Cause Analysis report using {methodology} methodology:

RCA Data:
{rca_summary}

Include these sections:
1. Incident Summary and Timeline
2. Investigation Methodology ({methodology})
3. Contributing Factors Analysis
4. Root Cause Identification (distinguish between physical, human, and organizational causes)
5. Corrective Actions - Immediate containment actions
6. Preventive Actions - Long-term systemic improvements
7. Lessons Learned
8. Verification and Effectiveness Monitoring Plan

Ensure root causes are identified at the systemic level, not just immediate causes."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=5000)

    def generate_bad_actor_report_content(self, bad_actors: List[Dict],
                                           analysis_period: str = "") -> Optional[str]:
        """Generate professional Bad Actor analysis report using Claude"""
        system_prompt = """You are a senior reliability engineer specializing in Bad Actor analysis and 
equipment performance ranking. Generate professional reports that identify chronic equipment problems, 
quantify financial impact, and prioritize improvement actions. Use Pareto analysis principles and 
provide data-driven recommendations. Format output in clean Markdown."""

        actors_summary = json.dumps(bad_actors[:20], indent=2, default=str) if bad_actors else "No bad actor data"

        user_prompt = f"""Generate a comprehensive Bad Actor Analysis report:

Analysis Period: {analysis_period or 'Last 12 months'}

Bad Actor Equipment Data:
{actors_summary}

Include these sections:
1. Executive Summary - top bad actors and total financial impact
2. Methodology - ranking criteria, data sources
3. Pareto Analysis - 80/20 rule application
4. Individual Bad Actor Profiles (top 10) - failure patterns, root causes, costs
5. Damage and Cause Code Analysis
6. Recommended Actions by Priority (Criticality/Strategy/RCA/Others)
7. Expected Savings from Improvements
8. Implementation Roadmap

Quantify everything possible - costs, frequencies, expected improvements."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=5000)

    def enhance_chat_report_output(self, topic: str, data_context: str,
                                    report_type: str = "analysis") -> Optional[str]:
        """Generate enhanced analysis output for Reliabot chat responses"""
        system_prompt = """You are Reliabot, an expert AI reliability engineering assistant for the APM-AI platform.
Generate professional, well-structured analysis outputs for display in the chat interface. Use clean Markdown 
formatting with tables, headers, and bullet points. Be thorough but concise. Always provide actionable insights 
and recommendations based on reliability engineering best practices."""

        user_prompt = f"""Generate a professional {report_type} output for the following:

Topic: {topic}
Context/Data:
{data_context}

Provide a well-formatted, comprehensive response with:
- Clear section headers
- Data tables where appropriate
- Key findings highlighted
- Specific, actionable recommendations
- References to industry standards where relevant

Format for display in a chat interface using Markdown."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=4000)

    def generate_excel_summary(self, data_type: str, data_records: List[Dict],
                                analysis_context: str = "") -> Optional[Dict]:
        """Generate summary and analysis content for Excel report sheets"""
        system_prompt = """You are a reliability engineering data analyst. Generate structured summary content 
for Excel reports including executive summaries, key metrics, trend observations, and recommendations. 
Return your response as a JSON object with the following structure:
{
    "executive_summary": "Brief overview paragraph",
    "key_metrics": [{"metric": "name", "value": "value", "interpretation": "meaning"}],
    "observations": ["observation 1", "observation 2"],
    "recommendations": ["recommendation 1", "recommendation 2"],
    "risk_items": [{"item": "description", "severity": "High/Medium/Low", "action": "recommended action"}]
}"""

        records_summary = json.dumps(data_records[:30], indent=2, default=str) if data_records else "No data"

        user_prompt = f"""Analyze this {data_type} data and generate Excel report summary content:

Context: {analysis_context or 'Standard reliability analysis'}

Data Records (sample):
{records_summary}

Total Records: {len(data_records) if data_records else 0}

Provide the analysis as a JSON object with executive_summary, key_metrics, observations, recommendations, and risk_items."""

        result = self._call_claude(system_prompt, user_prompt, max_tokens=3000)
        if result:
            try:
                clean_result = result.strip()
                if clean_result.startswith("```"):
                    clean_result = clean_result.split("\n", 1)[1] if "\n" in clean_result else clean_result
                    clean_result = clean_result.rsplit("```", 1)[0]
                return json.loads(clean_result)
            except json.JSONDecodeError:
                return {"executive_summary": result, "key_metrics": [], "observations": [], "recommendations": [], "risk_items": []}
        return None

    def generate_pm_optimization_report(self, equipment_data: List[Dict]) -> Optional[str]:
        """Generate PM optimization analysis report using Claude"""
        system_prompt = """You are a senior maintenance engineer specializing in Preventive Maintenance optimization. 
Generate professional PM optimization reports that balance reliability requirements with cost efficiency. 
Use reliability-based maintenance interval calculations and total cost of maintenance analysis. 
Format output in clean Markdown."""

        equip_summary = json.dumps(equipment_data[:15], indent=2, default=str) if equipment_data else "No data"

        user_prompt = f"""Generate a PM Optimization analysis report for the following equipment:

Equipment Data:
{equip_summary}

Include:
1. Current PM Program Assessment
2. Reliability-Based Interval Analysis
3. Cost Optimization Opportunities
4. Recommended PM Schedule Changes
5. Expected Reliability Improvements
6. Implementation Priority Matrix

Provide specific interval recommendations with justification."""

        return self._call_claude(system_prompt, user_prompt, max_tokens=4000)
