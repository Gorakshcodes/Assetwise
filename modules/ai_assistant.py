import json
import os
from openai import OpenAI
import streamlit as st
from typing import Dict, Any, List

class AIAssistant:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        # Use configurable model with fallback chain
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")  # Fallback to widely available model
        self.fallback_models = ["gpt-4o", "gpt-4o-mini", "gpt-4", "gpt-3.5-turbo"]
        self.client = None
        self.ai_enabled = False
        self.active_model = None
        
        if self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
                # Test model availability
                self.active_model = self._test_model_availability()
                if self.active_model:
                    self.ai_enabled = True
                    print(f"INFO: AI features enabled with model: {self.active_model}")
                else:
                    self.ai_enabled = False
                    print("Warning: No compatible OpenAI models available")
            except Exception as e:
                self.ai_enabled = False
                print(f"Warning: Failed to initialize OpenAI client: {e}")
        else:
            print("Warning: OPENAI_API_KEY not set. AI features will be disabled.")
    
    def _test_model_availability(self) -> str:
        """Test which models are available and return the first working one"""
        models_to_test = [self.model] + [m for m in self.fallback_models if m != self.model]
        
        for model in models_to_test:
            try:
                # Simple test call to verify model availability
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": "Test"}],
                    max_tokens=5,
                    timeout=10
                )
                if response.choices:
                    print(f"INFO: Model {model} is available and working")
                    return model
            except Exception as e:
                print(f"INFO: Model {model} unavailable: {str(e)[:100]}")
                continue
        
        return None
    
    def process_query(self, query: str, db_manager) -> str:
        """Process user query and provide AI-powered response"""
        if not self.ai_enabled:
            return """I'm sorry, but AI features are currently unavailable because the OpenAI API key is not configured. 

To enable AI-powered analysis and recommendations, please:
1. Obtain an OpenAI API key from https://platform.openai.com/
2. Set the OPENAI_API_KEY environment variable
3. Restart the application

In the meantime, you can use all other APM features including:
- FMEA Generator (manual mode)
- Equipment Criticality Analysis
- Preventive Maintenance Optimization
- Bad Actor Analysis
- Root Cause Analysis
- Data Management and Excel Import/Export
- Reports & Analytics"""
        
        try:
            # Analyze query intent
            intent = self._analyze_intent(query)
            
            # Route to appropriate handler based on intent
            if intent.get('category') == 'fmea_generation':
                return self._handle_fmea_request(query, intent, db_manager)
            elif intent.get('category') == 'equipment_analysis':
                return self._handle_equipment_analysis(query, intent, db_manager)
            elif intent.get('category') == 'failure_mode_info':
                return self._handle_failure_mode_query(query, intent, db_manager)
            elif intent.get('category') == 'maintenance_optimization':
                return self._handle_maintenance_query(query, intent, db_manager)
            else:
                return self._handle_general_query(query, db_manager)
                
        except Exception as e:
            return f"I apologize, but I encountered an error processing your request: {str(e)}"
    
    def _analyze_intent(self, query: str) -> Dict[str, Any]:
        """Analyze user query to determine intent"""
        try:
            prompt = f"""
            Analyze the following user query for Asset Performance Management and categorize it:
            
            Query: "{query}"
            
            Categorize into one of these categories:
            - fmea_generation: User wants to create FMEA for equipment
            - equipment_analysis: User wants to analyze specific equipment
            - failure_mode_info: User asking about failure modes
            - maintenance_optimization: User asking about maintenance strategies
            - general_apm: General APM questions
            
            Also extract any mentioned:
            - Equipment types (pump, compressor, turbine, etc.)
            - Equipment tags or identifiers
            - Specific parameters or conditions
            
            Respond in JSON format with: category, equipment_type, equipment_tag, parameters, confidence
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            return {"category": "general_apm", "confidence": 0.5, "error": str(e)}
    
    def _handle_fmea_request(self, query: str, intent: Dict, db_manager) -> str:
        """Handle FMEA generation requests"""
        try:
            equipment_type = intent.get('equipment_type', 'generic equipment')
            
            # Get relevant failure modes from database
            failure_modes = db_manager.fetch_data(
                "SELECT code, name, description, typical_causes FROM failure_modes"
            )
            
            prompt = f"""
            Generate a comprehensive FMEA (Failure Mode and Effects Analysis) for {equipment_type} based on OREDA standards.
            
            User request: {query}
            
            Available failure modes from OREDA database:
            {json.dumps(failure_modes[:10], indent=2)}
            
            Provide a detailed FMEA including:
            1. Equipment function description
            2. Potential failure modes (use OREDA codes where applicable)
            3. Effects of failure (local and system level)
            4. Severity ratings (1-10 scale)
            5. Potential causes
            6. Occurrence probability (1-10 scale)
            7. Detection methods
            8. Detection rating (1-10 scale)
            9. Risk Priority Numbers (RPN = Severity × Occurrence × Detection)
            10. Recommended actions
            
            Format as structured text with clear sections.
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error generating FMEA: {str(e)}"
    
    def _handle_equipment_analysis(self, query: str, intent: Dict, db_manager) -> str:
        """Handle equipment analysis requests"""
        try:
            # Get equipment data from database if specific tag mentioned
            equipment_tag = intent.get('equipment_tag')
            equipment_data = None
            
            if equipment_tag:
                equipment_data = db_manager.fetch_data(
                    "SELECT * FROM equipment WHERE tag_number = %s",
                    (equipment_tag,)
                )
            
            prompt = f"""
            Analyze equipment performance and provide recommendations based on:
            
            User query: {query}
            Equipment data: {json.dumps(equipment_data, indent=2) if equipment_data else "No specific equipment data available"}
            
            Provide analysis covering:
            1. Equipment reliability assessment
            2. Critical failure modes to monitor
            3. Maintenance strategy recommendations
            4. Performance optimization opportunities
            5. Risk assessment and mitigation strategies
            
            Base recommendations on industry best practices and OREDA reliability data.
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error analyzing equipment: {str(e)}"
    
    def _handle_failure_mode_query(self, query: str, intent: Dict, db_manager) -> str:
        """Handle failure mode information queries"""
        try:
            # Search for relevant failure modes
            search_results = db_manager.fetch_data(
                """SELECT code, name, description, category, typical_causes, detection_methods 
                   FROM failure_modes 
                   WHERE name ILIKE %s OR description ILIKE %s 
                   ORDER BY name LIMIT 10""",
                (f"%{query}%", f"%{query}%")
            )
            
            if search_results:
                response_text = "Here's what I found about failure modes:\n\n"
                for fm in search_results:
                    response_text += f"**{fm['code']} - {fm['name']}**\n"
                    response_text += f"Category: {fm['category']}\n"
                    response_text += f"Description: {fm['description']}\n"
                    response_text += f"Typical Causes: {fm['typical_causes']}\n"
                    response_text += f"Detection Methods: {fm['detection_methods']}\n\n"
                
                return response_text
            else:
                return "I couldn't find specific failure modes matching your query. Could you provide more details or try different keywords?"
                
        except Exception as e:
            return f"Error searching failure modes: {str(e)}"
    
    def _handle_maintenance_query(self, query: str, intent: Dict, db_manager) -> str:
        """Handle maintenance optimization queries"""
        try:
            prompt = f"""
            Provide maintenance optimization recommendations based on:
            
            User query: {query}
            
            Cover these aspects:
            1. Preventive maintenance interval optimization
            2. Condition-based maintenance strategies
            3. Reliability-centered maintenance (RCM) approach
            4. Cost-benefit analysis considerations
            5. Implementation recommendations
            
            Base recommendations on industry best practices for oil, gas, and petrochemical equipment.
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error providing maintenance recommendations: {str(e)}"
    
    def _handle_general_query(self, query: str, db_manager) -> str:
        """Handle general APM queries"""
        try:
            prompt = f"""
            You are an expert Asset Performance Management consultant specializing in oil, gas, and petrochemical industries.
            
            User query: {query}
            
            Provide comprehensive advice covering relevant aspects such as:
            - Equipment reliability and maintenance strategies
            - Risk assessment and management
            - Performance optimization
            - Industry best practices
            - Regulatory compliance considerations
            
            Keep the response practical and actionable.
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error processing query: {str(e)}"
    
    def generate_recommendations(self, analysis_type: str, data: Dict) -> Dict[str, Any]:
        """Generate AI-powered recommendations for various analysis types"""
        if not self.ai_enabled:
            return {
                "ai_disabled": True,
                "message": "AI-powered recommendations are currently unavailable. Please configure OPENAI_API_KEY to enable AI features.",
                "priority_actions": ["Configure OpenAI API key", "Review analysis results manually"],
                "medium_priority_actions": ["Set up automated analysis once AI is enabled"],
                "long_term_recommendations": ["Implement AI-powered predictive maintenance strategies"],
                "estimated_benefits": "Enhanced analysis capabilities with AI integration",
                "implementation_timeline": "Immediate after API key configuration",
                "resources_required": "OpenAI API key and minimal configuration"
            }
        
        try:
            prompt = f"""
            Generate specific recommendations for {analysis_type} analysis based on the following data:
            
            {json.dumps(data, indent=2)}
            
            Provide structured recommendations in JSON format with:
            - priority_actions: List of high priority actions
            - medium_priority_actions: List of medium priority actions
            - long_term_recommendations: List of strategic recommendations
            - estimated_benefits: Expected benefits of implementation
            - implementation_timeline: Suggested timeline for actions
            - resources_required: Resources needed for implementation
            
            Base recommendations on industry standards and best practices.
            """
            
            response = self.client.chat.completions.create(
                model=self.active_model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            return {"error": f"Failed to generate recommendations: {str(e)}"}
