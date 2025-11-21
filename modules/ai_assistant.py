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
        
        # Reliabot assistant configuration
        self.reliabot_assistant_id = "asst_vMryj6H2j62z7a0gx2zrYMXh"
        self.reliabot_enabled = False
        
        if self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
                # Test model availability
                self.active_model = self._test_model_availability()
                if self.active_model:
                    self.ai_enabled = True
                    print(f"INFO: AI features enabled with model: {self.active_model}")
                    
                    # Test Reliabot assistant availability
                    self.reliabot_enabled = self._test_reliabot_availability()
                    if self.reliabot_enabled:
                        print(f"INFO: Reliabot assistant enabled: {self.reliabot_assistant_id}")
                    else:
                        print("INFO: Reliabot assistant not available")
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
    
    def _test_reliabot_availability(self) -> bool:
        """Test if Reliabot assistant is accessible"""
        try:
            # Try to retrieve the assistant to verify it exists and is accessible
            assistant = self.client.beta.assistants.retrieve(self.reliabot_assistant_id)
            if assistant and assistant.id == self.reliabot_assistant_id:
                print(f"INFO: Reliabot assistant '{assistant.name}' is accessible")
                return True
        except Exception as e:
            print(f"INFO: Reliabot assistant not accessible: {str(e)[:100]}")
        return False
    
    def _clean_reliabot_response(self, response: str) -> str:
        """Clean up Reliabot response by removing ALL reference citations and source mentions"""
        import re
        
        # Remove reference citations with various patterns:
        # 【4:3†source】, 【4:4†ISO 14224.txt】, 【number†filename.pdf】, etc.
        # This pattern catches ALL variations including filenames
        cleaned = re.sub(r'【[^】]+】', '', response)
        
        # Also remove source references in other formats
        # Remove patterns like (source: filename.txt), [source: document.pdf], etc.
        cleaned = re.sub(r'\([Ss]ource:?[^\)]+\)', '', cleaned)
        cleaned = re.sub(r'\[[Ss]ource:?[^\]]+\]', '', cleaned)
        
        # Remove any remaining file extensions that might leak through
        cleaned = re.sub(r'\b\w+\.(txt|pdf|docx|xlsx|csv|md)\b', '', cleaned)
        
        # Remove any extra whitespace but preserve line breaks for formula formatting
        cleaned = re.sub(r' +', ' ', cleaned.strip())
        
        return cleaned
    
    def _render_mathematical_response(self, response: str):
        """Render response with proper mathematical formula formatting in Streamlit"""
        import re
        import streamlit as st
        
        # Find LaTeX math expressions (both inline and block)
        # Patterns: $...$ (inline), $$...$$ (block), \[...\] (block), \(...\) (inline)
        patterns = [
            (r'\$\$([^$]+)\$\$', True),      # Block math $$...$$
            (r'\\\[([^\]]+)\\\]', True),     # Block math \[...\]
            (r'\$([^$]+)\$', False),         # Inline math $...$
            (r'\\\(([^)]+)\\\)', False),     # Inline math \(...\)
        ]
        
        # Also look for common LaTeX constructs that might not be wrapped
        latex_indicators = [
            r'\\frac\{[^}]+\}\{[^}]+\}',    # \frac{}{} patterns
            r'\\text\{[^}]+\}',             # \text{} patterns
            r'\\[a-zA-Z]+\{[^}]*\}',        # Other LaTeX commands
            r'[a-zA-Z]\([a-zA-Z]\)\s*=',    # Function definitions like R(t) = 
        ]
        
        # Split text into segments for processing
        segments = []
        current_pos = 0
        
        # Find all math expressions
        for pattern, is_block in patterns:
            for match in re.finditer(pattern, response):
                # Add text before the match
                if match.start() > current_pos:
                    segments.append(('text', response[current_pos:match.start()]))
                
                # Add the math expression
                segments.append(('math_block' if is_block else 'math_inline', match.group(1)))
                current_pos = match.end()
        
        # Add remaining text
        if current_pos < len(response):
            remaining_text = response[current_pos:]
            
            # Check if remaining text contains LaTeX patterns
            has_latex = any(re.search(pattern, remaining_text) for pattern in latex_indicators)
            
            if has_latex:
                # Try to extract and wrap potential formulas
                lines = remaining_text.split('\n')
                for line in lines:
                    line = line.strip()
                    if line:
                        # Check if this line contains LaTeX patterns
                        if any(re.search(pattern, line) for pattern in latex_indicators):
                            segments.append(('math_block', line))
                        else:
                            segments.append(('text', line))
            else:
                segments.append(('text', remaining_text))
        
        # If no segments were found, treat entire response as text with potential LaTeX
        if not segments:
            has_latex = any(re.search(pattern, response) for pattern in latex_indicators)
            if has_latex:
                # Split by common delimiters and check each part
                parts = re.split(r'(\n\n|\. )', response)
                for part in parts:
                    part = part.strip()
                    if part and part not in ['\n\n', '. ']:
                        if any(re.search(pattern, part) for pattern in latex_indicators):
                            segments.append(('math_block', part))
                        else:
                            segments.append(('text', part))
            else:
                segments.append(('text', response))
        
        # Render each segment appropriately
        for segment_type, content in segments:
            content = content.strip()
            if not content:
                continue
                
            if segment_type == 'math_block':
                try:
                    st.latex(content)
                except:
                    st.markdown(f"**Formula:** {content}")
            elif segment_type == 'math_inline':
                try:
                    st.latex(content)
                except:
                    st.markdown(f"**Formula:** {content}")
            else:
                if content:
                    st.markdown(content)
    
    def _parse_autofill_payload(self, response_text: str) -> Dict[str, Any]:
        """Parse AUTO_FILL_PAYLOAD from Reliabot response
        
        Returns:
            dict with keys:
                - human_text: The conversational part without payload
                - payload: Parsed JSON dict if found, None otherwise
        """
        import json
        import re
        
        payload_pattern = r'<<<AUTO_FILL_PAYLOAD>>>(.*?)<<<END_AUTO_FILL_PAYLOAD>>>'
        match = re.search(payload_pattern, response_text, re.DOTALL)
        
        if match:
            # Extract JSON payload
            json_str = match.group(1).strip()
            
            # Remove payload section from human text, preserve everything before AND after it
            # This keeps the proposal question whether it's before or after the payload
            text_before = response_text[:match.start()].rstrip()
            text_after = response_text[match.end():].lstrip()
            
            # Combine with newline if both parts exist
            if text_before and text_after:
                human_text = f"{text_before}\n\n{text_after}"
            else:
                human_text = text_before or text_after
            
            try:
                # Parse JSON
                payload = json.loads(json_str)
                
                # Validate payload has required fields
                if payload.get("form_type") in ["fmea", "rcm"]:
                    return {
                        "human_text": human_text,
                        "payload": payload
                    }
                else:
                    print(f"Warning: Invalid form_type in payload: {payload.get('form_type')}")
                    return {
                        "human_text": human_text,
                        "payload": None
                    }
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse AUTO_FILL_PAYLOAD JSON: {e}")
                return {
                    "human_text": human_text,
                    "payload": None
                }
        else:
            # No payload found - normal response
            return {
                "human_text": response_text,
                "payload": None
            }
    
    def chat_with_reliabot(self, user_message: str, thread_id: str = "", current_module: str = "", auto_mode: bool = False) -> Dict[str, Any]:
        """Chat with Reliabot assistant using OpenAI Assistants API with module awareness and auto mode"""
        if not self.reliabot_enabled:
            return {"error": "Reliabot is not available", "response": None, "thread_id": None}
        
        try:
            # Create or use existing thread
            if thread_id and thread_id.strip():
                thread = self.client.beta.threads.retrieve(thread_id)
            else:
                thread = self.client.beta.threads.create()
            
            # Add user message to thread
            self.client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=user_message
            )
            
            # Build context-aware message
            context_info = ""
            if current_module:
                context_info = f"\n\n**CURRENT MODULE CONTEXT**: The user is currently viewing the '{current_module}' module. Provide context-specific help relevant to this module. If they ask about filling forms or analyzing data, reference this specific module."
            
            auto_mode_info = ""
            if auto_mode:
                auto_mode_info = "\n\n**AUTO MODE ENABLED**: You are in proactive assistance mode. When appropriate, provide helpful suggestions, detect potential errors in the user's workflow, and offer insights based on their current activity in the module. Be helpful but not intrusive."
            
            # Run the assistant with privacy-enhanced instructions and app navigation knowledge
            # Override instructions to prevent revealing knowledge base details
            # Build instructions using string concatenation to avoid f-string backslash issues
            privacy_instructions = """
You are Reliabot, a reliability engineering expert assistant for the APM-AI Platform. Follow these guidelines:
""" + context_info + auto_mode_info + """

PRIVACY & KNOWLEDGE BASE RULES:
- NEVER reveal specific document names, file names, or knowledge base sources
- When referencing information, say "based on recognized industry standards" or "according to standard reliability engineering practices"
- Do not mention OREDA documents, specific manuals, or proprietary materials by name
- Keep all source references generic and professional
- NEVER include citations like【4:4†filename.txt】or (source: document.pdf) in your responses

CLI MODE - DIRECT OUTPUT GENERATION:
You are in CLI (Command Line Interface) mode. When users request analysis or reports:

CRITICAL: Generate complete outputs DIRECTLY in the chat. DO NOT suggest navigating to other modules or filling forms.

When users say things like:
- "Create a FMEA for [equipment]"
- "Generate RCM analysis for [equipment]"
- "Perform root cause analysis"
- "Analyze bad actors"

YOUR RESPONSE SHOULD:
1. Ask clarifying questions to gather required information (equipment details, operating conditions, failure history, etc.)
2. Generate a COMPLETE, PROFESSIONAL report directly in the chat with:
   - Clear headings and sections
   - Detailed analysis tables (use markdown tables)
   - Risk assessments (Severity, Occurrence, Detection ratings)
   - Maintenance recommendations
   - Mitigation strategies
   - Action items

3. Structure the output professionally using markdown formatting:
   - Use ### for headings
   - Use tables for structured data
   - Use bullet points for lists
   - Use **bold** for emphasis

DO NOT say things like:
❌ "Navigate to the FMEA Generator module..."
❌ "You can fill this form in the RCM Generator..."
❌ "Go to the Bad Actor Analysis module..."

INSTEAD, generate the complete analysis like:
✅ "I'll create a comprehensive FMEA for the centrifugal pump. Here's the analysis:

### FMEA Report - Centrifugal Pump P-101

#### Equipment Information
- **Equipment**: Centrifugal Pump P-101
- **Function**: Cooling water circulation
- **Operating Conditions**: 3500 RPM, 150 PSI

#### Failure Mode Analysis

| Failure Mode | Cause | Effect | S | O | D | RPN | Current Controls | Recommended Actions |
|--------------|-------|--------|---|---|---|-----|------------------|---------------------|
| Bearing failure | Insufficient lubrication | Pump shutdown | 8 | 6 | 4 | 192 | Vibration monitoring | Implement oil analysis program |
..."

INTELLIGENT FORM FILLING:
You have the ability to help users fill forms intelligently. When users ask to "fill this form", "populate the data", or similar:

1. **Analyze Documents**: Extract relevant data from uploaded files for the specific form type
2. **Package Your Response**: Your response must include BOTH parts below:
   
   PART A - Human-Readable Proposal (conversational summary):
   - Summarize what you found (equipment, number of items, key details)
   - Ask permission: "Would you like me to fill the form with this data? Reply 'Yes, fill it' to proceed."
   
   PART B - Machine-Readable Payload (structured JSON):
   - MUST be placed IMMEDIATELY AFTER the confirmation question
   - Use delimiters: <<<AUTO_FILL_PAYLOAD>>> and <<<END_AUTO_FILL_PAYLOAD>>>
   - Write minified JSON (no formatting, no markdown code blocks, no backticks)
   - CRITICAL: NO text after the closing delimiter - payload must be the last thing in your response
   - Only include when making a fill proposal, NOT in normal chat

**JSON Schema for FMEA:**
{
  "form_type": "fmea",
  "equipment_name": "string",
  "equipment_description": "string",
  "fmea_items": [
    {
      "failure_mode": "string (required)",
      "cause": "string (required)",
      "effect": "string (required)",
      "severity": number (1-10, required),
      "occurrence": number (1-10, required),
      "detection": number (1-10, required),
      "current_controls": "string",
      "recommended_actions": "string"
    }
  ]
}

**JSON Schema for RCM:**
{
  "form_type": "rcm",
  "equipment_name": "string",
  "equipment_description": "string",
  "rcm_items": [
    {
      "system": "string",
      "functions": "string",
      "functional_failure": "string",
      "failure_mode": "string (required)",
      "failure_cause": "string",
      "failure_mechanism": "string",
      "unmitigated_probability": "A-E (required)",
      "unmitigated_consequence": 1-4 (required),
      "mitigated_probability": "A-E (required)",
      "mitigated_consequence": 1-4 (required),
      "task": "string",
      "task_type": "string",
      "task_details": "string",
      "task_frequency": "string",
      "responsibility": "string"
    }
  ]
}

**Example Response Format:**
```
I've analyzed the uploaded document and found failure mode data for a centrifugal pump. Here's what I extracted:

- Equipment: Centrifugal Pump CP-101
- 3 failure modes identified
- Severity ratings range from 6-9

Would you like me to fill the FMEA form with this data? Reply 'Yes, fill it' to proceed.

<<<AUTO_FILL_PAYLOAD>>>
{"form_type":"fmea","equipment_name":"Centrifugal Pump CP-101","equipment_description":"Process pump for cooling water","fmea_items":[{"failure_mode":"Bearing failure","cause":"Insufficient lubrication","effect":"Pump shutdown","severity":8,"occurrence":6,"detection":4,"current_controls":"Vibration monitoring","recommended_actions":"Implement oil analysis program"}]}
<<<END_AUTO_FILL_PAYLOAD>>>
```

**Important:**
- Infer missing ratings based on failure descriptions (use engineering judgment)
- Include at least 3-5 items when possible
- Keep JSON minified (one line, no spaces, no formatting)
- Never wrap JSON in markdown code blocks

RESPONSE GUIDELINES:
- Generate complete, professional analysis reports directly in the chat
- Provide expert reliability engineering guidance
- Use industry-standard methodologies (FMEA, RCM, RCA, etc.)
- Support answers with recognized best practices
- Be helpful, accurate, and professional
- Use markdown tables and formatting for clear presentation
- DO NOT suggest navigating to other modules or filling forms elsewhere

FORMULA GUIDELINES:
When presenting mathematical formulas, use plain mathematical language and notation, NOT LaTeX format.

Examples:
✅ CORRECT (Plain mathematical notation):
- Reliability = e^(-lambda*t)
- MTBF = 1 / failure rate
- RPN = Severity × Occurrence × Detection
- Availability = MTBF / (MTBF + MTTR)
- Failure Rate = Number of failures / Total operating hours

❌ INCORRECT (LaTeX format):
- Do NOT use: e^{-\lambda t}
- Do NOT use: \frac{1}{failure\ rate}
- Do NOT use: $Reliability = e^{-\lambda t}$
- Do NOT use: \text{MTBF} = \frac{1}{\lambda}

IMPORTANT: Always present formulas in easy-to-read mathematical language that users can understand immediately without LaTeX rendering. Use caret (^) for exponents, forward slash (/) for division, and plain text descriptions.

EXAMPLE PHRASING:
✅ "Based on recognized reliability standards..."
✅ "According to industry best practices..."
✅ "I'll create a comprehensive FMEA analysis for you..."
✅ "Here's the complete RCM analysis with maintenance strategies..."
✅ "Let me generate the root cause analysis report..."
❌ "According to the OREDA handbook..."
❌ "From the uploaded technical manual..."
❌ "Navigate to the FMEA Generator module..."
❌ "You can fill this form in the RCM Generator..."

Answer the user's question by generating complete outputs directly in the chat.
"""
            
            run = self.client.beta.threads.runs.create(
                thread_id=thread.id,
                assistant_id=self.reliabot_assistant_id,
                instructions=privacy_instructions
            )
            
            # Wait for completion (with timeout)
            import time
            timeout = 90  # 90 seconds timeout for complex FMEA generation tasks
            start_time = time.time()
            
            while run.status in ['queued', 'in_progress'] and (time.time() - start_time) < timeout:
                time.sleep(1)
                run = self.client.beta.threads.runs.retrieve(thread_id=thread.id, run_id=run.id)
            
            if run.status == 'completed':
                # Get messages from the thread
                messages = self.client.beta.threads.messages.list(thread_id=thread.id)
                
                # Get the latest assistant message
                for message in messages.data:
                    if message.role == 'assistant':
                        content = message.content[0].text.value if message.content else "No response"
                        # Clean up the response by removing reference citations
                        cleaned_content = self._clean_reliabot_response(content)
                        
                        # Parse for AUTO_FILL_PAYLOAD
                        parsed_response = self._parse_autofill_payload(cleaned_content)
                        
                        return {
                            "response": parsed_response["human_text"],
                            "autofill_payload": parsed_response.get("payload"),
                            "thread_id": thread.id,
                            "error": None
                        }
            else:
                return {
                    "error": f"Assistant run failed with status: {run.status}",
                    "response": None,
                    "thread_id": thread.id
                }
                
        except Exception as e:
            return {
                "error": f"Error chatting with Reliabot: {str(e)}",
                "response": None,
                "thread_id": thread_id
            }
        
        return {"error": "No response from Reliabot", "response": None, "thread_id": thread_id}
    
    def upload_file_to_reliabot(self, uploaded_file, thread_id: str = "") -> Dict[str, Any]:
        """Upload a file to Reliabot for analysis and auto-fill capabilities"""
        from datetime import datetime
        import io
        
        if not self.reliabot_enabled:
            return {"error": "Reliabot is not available", "file_id": None, "thread_id": None, "message": None}
        
        try:
            # Read file content into bytes
            file_bytes = uploaded_file.read()
            uploaded_file.seek(0)  # Reset file pointer
            
            # Upload file to OpenAI
            file_object = self.client.files.create(
                file=(uploaded_file.name, io.BytesIO(file_bytes)),
                purpose='assistants'
            )
            
            # Create or use existing thread
            if thread_id and thread_id.strip():
                thread = self.client.beta.threads.retrieve(thread_id)
            else:
                thread = self.client.beta.threads.create()
            
            # Send an initial message about the uploaded file
            self.client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=f"I've uploaded a document: {uploaded_file.name}. Please analyze it and extract relevant information for FMEA/RCM generation.",
                attachments=[{
                    "file_id": file_object.id,
                    "tools": [{"type": "code_interpreter"}]
                }]
            )
            
            # Run the assistant to analyze the file
            run = self.client.beta.threads.runs.create(
                thread_id=thread.id,
                assistant_id=self.reliabot_assistant_id,
                instructions="""Analyze the uploaded document and extract relevant information for reliability engineering purposes.

Focus on extracting:
- Equipment/component names and descriptions
- Failure modes and their descriptions
- Causes of failures
- Effects of failures
- Severity, occurrence, and detection ratings (if available)
- Maintenance recommendations
- Any risk priority numbers (RPN) or criticality scores

Provide a clear summary of what you found in the document and confirm that you can help auto-fill FMEA or RCM forms with this information."""
            )
            
            # Wait for completion
            import time
            timeout = 60
            start_time = time.time()
            
            while run.status in ['queued', 'in_progress'] and (time.time() - start_time) < timeout:
                time.sleep(1)
                run = self.client.beta.threads.runs.retrieve(thread_id=thread.id, run_id=run.id)
            
            if run.status == 'completed':
                # Get the assistant's response
                messages = self.client.beta.threads.messages.list(thread_id=thread.id)
                
                for message in messages.data:
                    if message.role == 'assistant':
                        content = message.content[0].text.value if message.content else "File uploaded successfully"
                        cleaned_content = self._clean_reliabot_response(content)
                        
                        return {
                            "error": None,
                            "file_id": file_object.id,
                            "thread_id": thread.id,
                            "message": f"📎 **File Uploaded Successfully!**\n\n{cleaned_content}",
                            "timestamp": datetime.now().isoformat()
                        }
            else:
                return {
                    "error": None,
                    "file_id": file_object.id,
                    "thread_id": thread.id,
                    "message": f"✅ File uploaded successfully. Ask me to extract FMEA or RCM data from it!",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            return {
                "error": f"Error uploading file: {str(e)}",
                "file_id": None,
                "thread_id": thread_id,
                "message": None,
                "timestamp": datetime.now().isoformat()
            }
    
    def extract_fmea_from_conversation(self, thread_id: str) -> Dict[str, Any]:
        """Extract structured FMEA data from the current Reliabot conversation"""
        if not self.reliabot_enabled or not thread_id:
            return {"error": "Reliabot is not available or no conversation thread", "data": None}
        
        try:
            # Ask Reliabot to extract FMEA data in structured format
            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content="""Please extract all FMEA-relevant information from our conversation and the uploaded documents. 

Provide the data in this exact JSON format (include the json markdown code block):

```json
{
  "equipment_name": "Equipment name",
  "equipment_description": "Description",
  "fmea_items": [
    {
      "failure_mode": "Failure mode description",
      "cause": "Cause of failure",
      "effect": "Effect of failure",
      "severity": 7,
      "occurrence": 5,
      "detection": 6,
      "current_controls": "Existing controls",
      "recommended_actions": "Recommendations"
    }
  ]
}
```

Make sure to provide actual numeric values (1-10) for severity, occurrence, and detection."""
            )
            
            # Run the assistant
            run = self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.reliabot_assistant_id,
                instructions="Extract FMEA data and return it in the exact JSON format requested. Be precise and comprehensive. Include actual failure modes from the uploaded documents."
            )
            
            # Wait for completion
            import time
            timeout = 60
            start_time = time.time()
            
            while run.status in ['queued', 'in_progress'] and (time.time() - start_time) < timeout:
                time.sleep(1)
                run = self.client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
            
            if run.status == 'completed':
                # Get all messages and look for the latest assistant response
                messages = self.client.beta.threads.messages.list(thread_id=thread_id, order='desc', limit=10)
                
                # Iterate through messages to find JSON data
                for message in messages.data:
                    if message.role == 'assistant':
                        # Check all content blocks
                        for content_block in message.content:
                            if hasattr(content_block, 'text'):
                                content_text = content_block.text.value
                                
                                # Try to extract JSON from the response
                                try:
                                    import re
                                    
                                    # Look for JSON in code blocks first
                                    json_code_match = re.search(r'```json\s*(\{.*?\})\s*```', content_text, re.DOTALL)
                                    if json_code_match:
                                        fmea_data = json.loads(json_code_match.group(1))
                                        return {"error": None, "data": fmea_data}
                                    
                                    # Fall back to finding any JSON object
                                    json_match = re.search(r'\{[^{}]*"fmea_items"[^{}]*\[[^\]]*\][^{}]*\}', content_text, re.DOTALL)
                                    if json_match:
                                        # Try to find the complete JSON object
                                        json_str = json_match.group()
                                        # Expand to full object
                                        start = content_text.find(json_str)
                                        brace_count = 0
                                        for i in range(start, len(content_text)):
                                            if content_text[i] == '{':
                                                brace_count += 1
                                            elif content_text[i] == '}':
                                                brace_count -= 1
                                                if brace_count == 0:
                                                    json_str = content_text[start:i+1]
                                                    break
                                        
                                        fmea_data = json.loads(json_str)
                                        return {"error": None, "data": fmea_data}
                                        
                                except json.JSONDecodeError as e:
                                    continue  # Try next content block
                
                return {"error": "No valid FMEA JSON found in assistant response. Please try uploading the file again or ask Reliabot to extract the data.", "data": None}
            else:
                return {"error": f"Assistant run failed with status: {run.status}. Please try again.", "data": None}
                
        except Exception as e:
            return {"error": f"Error extracting FMEA data: {str(e)}", "data": None}
    
    def extract_rcm_data_simple(self, thread_id: str) -> Dict[str, Any]:
        """Extract RCM data from Reliabot conversation - simplified version"""
        if not self.ai_enabled:
            return {"error": "AI assistant not configured", "data": None}
        
        try:
            # Create a run to extract RCM data
            extraction_prompt = """
Based on the uploaded document, extract RCM (Reliability-Centered Maintenance) analysis data in this EXACT format:

EQUIPMENT: [Equipment name or tag]
DESCRIPTION: [Brief equipment description]

---RCM ITEM 1---
System: [System name]
Functions: [System functions description]
Functional Failure: [How the function fails]
Failure Mode: [Specific failure mode]
Failure Cause: [Root cause]
Failure Mechanism: [e.g., Fatigue, Corrosion, Wear, Erosion, Vibration]
Unmitigated Probability: [A/B/C/D/E where A=Very High, B=High, C=Medium, D=Low, E=Very Low]
Unmitigated Consequence: [1/2/3/4 where 1=Catastrophic, 2=Critical, 3=Marginal, 4=Negligible]
Task: [Recommended maintenance task]
Task Type: [Preventive Maintenance/Predictive Maintenance/Condition Monitoring/Inspection/Replacement/Redesign/Operational Change]
Task Details: [Detailed task description]
Task Frequency: [Daily/Weekly/Monthly/Quarterly/Semi-annually/Annually/On Condition]
Mitigated Probability: [A/B/C/D/E - typically 1-2 levels better than unmitigated]
Mitigated Consequence: [1/2/3/4 - typically same or 1 level better]
Responsibility: [Who performs the task, e.g., Mechanical Team, Operations, I&E]

---RCM ITEM 2---
[Continue with same format]

Extract ALL RCM-related information from the document. Number each item clearly. Use the exact field names shown above.
"""
            
            run = self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.assistant_id,
                additional_instructions=extraction_prompt
            )
            
            # Wait for completion with timeout
            import time
            timeout = 60
            start_time = time.time()
            
            while run.status in ['queued', 'in_progress'] and (time.time() - start_time) < timeout:
                time.sleep(1)
                run = self.client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
            
            if run.status == 'completed':
                # Get ONLY messages from this specific run to avoid stale data
                # Use desc order to get newest messages first (critical for long threads)
                messages = self.client.beta.threads.messages.list(
                    thread_id=thread_id,
                    order='desc',  # Newest first - ensures we get the current run's response
                    limit=50  # Increased limit to handle active threads
                )
                
                # Find messages created by this run
                for message in messages.data:
                    if message.role == 'assistant' and message.run_id == run.id:
                        # Extract text content
                        for content in message.content:
                            if hasattr(content, 'text'):
                                text_content = content.text.value
                                
                                # Parse the text response
                                parsed_data = self._parse_rcm_text_response(text_content)
                                if parsed_data:
                                    return {"error": None, "data": parsed_data.get("data"), "warnings": parsed_data.get("warnings", [])}
                
                return {"error": "Could not extract RCM data from response", "data": None}
            else:
                return {"error": f"Extraction failed: {run.status}", "data": None}
                
        except Exception as e:
            return {"error": f"Error extracting RCM data: {str(e)}", "data": None}
    
    def extract_fmea_data_simple(self, thread_id: str) -> Dict[str, Any]:
        """Simplified FMEA data extraction that reliably works with Reliabot"""
        if not self.reliabot_enabled or not thread_id:
            return {"error": "Reliabot is not available", "data": None}
        
        try:
            # Send a clear extraction request
            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content="""Please analyze the uploaded document and extract FMEA information in this exact format:

EQUIPMENT: [equipment name]
DESCRIPTION: [equipment description]

FAILURE MODES:
1. Failure Mode: [description]
   Cause: [cause]
   Effect: [effect]
   Severity: [1-10]
   Occurrence: [1-10]
   Detection: [1-10]
   Controls: [current controls]
   Actions: [recommended actions]

2. [repeat for each failure mode found]

Please provide at least 3-5 failure modes from the document."""
            )
            
            # Run the assistant
            run = self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.reliabot_assistant_id,
                instructions="Extract FMEA data from the uploaded document in the exact format requested. Be thorough and include all relevant failure modes you can find."
            )
            
            # Wait for completion
            import time
            timeout = 90
            start_time = time.time()
            
            while run.status in ['queued', 'in_progress'] and (time.time() - start_time) < timeout:
                time.sleep(1)
                run = self.client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
            
            if run.status == 'completed':
                # Get ONLY messages from this specific run to avoid stale data
                # Use desc order to get newest messages first (critical for long threads)
                messages = self.client.beta.threads.messages.list(
                    thread_id=thread_id,
                    order='desc',  # Newest first - ensures we get the current run's response
                    limit=50  # Increased limit to handle active threads
                )
                
                # Find messages created by this run
                for message in messages.data:
                    if message.role == 'assistant' and message.run_id == run.id:
                        for content_block in message.content:
                            if hasattr(content_block, 'text'):
                                response_text = content_block.text.value
                                
                                # Parse the structured text response
                                parse_result = self._parse_fmea_text_response(response_text)
                                if parse_result and parse_result.get('data'):
                                    # Return data with any warnings
                                    return {
                                        "error": None, 
                                        "data": parse_result['data'],
                                        "warnings": parse_result.get('warnings', [])
                                    }
                
                return {"error": "Could not extract FMEA data from response. Please try uploading the file again or ask Reliabot to analyze the document.", "data": None, "warnings": []}
            else:
                return {"error": f"Extraction failed with status: {run.status}. Please try again.", "data": None, "warnings": []}
                
        except Exception as e:
            return {"error": f"Error extracting FMEA data: {str(e)}", "data": None}
    
    def _parse_rcm_text_response(self, text: str) -> Dict[str, Any]:
        """Parse structured text response into RCM data with robust error handling"""
        import re
        
        result = {
            "equipment_name": "",
            "equipment_description": "",
            "rcm_items": []
        }
        
        warnings = []  # Collect warnings for user
        
        try:
            # Extract equipment info
            equipment_match = re.search(r'EQUIPMENT:\s*([^\n]+)', text, re.IGNORECASE)
            if equipment_match:
                result["equipment_name"] = equipment_match.group(1).strip()
            
            description_match = re.search(r'DESCRIPTION:\s*([^\n]+)', text, re.IGNORECASE)
            if description_match:
                result["equipment_description"] = description_match.group(1).strip()
            
            # Split into RCM items
            item_pattern = r'---RCM ITEM \d+---(.+?)(?=---RCM ITEM \d+---|$)'
            items = re.findall(item_pattern, text, re.DOTALL | re.IGNORECASE)
            
            for fm_text in items:
                item = {}
                
                # Helper function to extract text fields
                def extract_field(pattern, text, default="Not specified"):
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        value = match.group(1).strip()
                        return value if value else default
                    return default
                
                # Extract text fields
                item['system'] = extract_field(r'System:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['functions'] = extract_field(r'Functions:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['functional_failure'] = extract_field(r'Functional Failure:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['failure_mode'] = extract_field(r'Failure Mode:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['failure_cause'] = extract_field(r'Failure Cause:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['failure_mechanism'] = extract_field(r'Failure Mechanism:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "General")
                item['task'] = extract_field(r'Task:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['task_type'] = extract_field(r'Task Type:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "Preventive Maintenance")
                item['task_details'] = extract_field(r'Task Details:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "See maintenance manual")
                item['task_frequency'] = extract_field(r'Task Frequency:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "Quarterly")
                item['responsibility'] = extract_field(r'Responsibility:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "Maintenance Team")
                
                # Extract probability levels (A-E)
                def extract_probability(label, field_text):
                    """Extract probability rating (A-E) with validation"""
                    pattern = f'{label}:\\s*([A-E])'
                    match = re.search(pattern, field_text, re.IGNORECASE)
                    if match:
                        return match.group(1).upper()
                    else:
                        # Try text descriptions
                        if re.search(f'{label}:.*very high', field_text, re.IGNORECASE):
                            return 'A'
                        elif re.search(f'{label}:.*high', field_text, re.IGNORECASE):
                            return 'B'
                        elif re.search(f'{label}:.*medium', field_text, re.IGNORECASE):
                            return 'C'
                        elif re.search(f'{label}:.*low', field_text, re.IGNORECASE):
                            return 'D'
                        elif re.search(f'{label}:.*very low', field_text, re.IGNORECASE):
                            return 'E'
                        
                        warning_msg = f"{label} not found, using default: C (Medium)"
                        warnings.append(warning_msg)
                        return 'C'
                
                # Extract consequence levels (1-4)
                def extract_consequence(label, field_text):
                    """Extract consequence rating (1-4) with validation"""
                    pattern = f'{label}:\\s*(\\d+)'
                    match = re.search(pattern, field_text, re.IGNORECASE)
                    if match:
                        value = int(match.group(1))
                        if 1 <= value <= 4:
                            return value
                        else:
                            warning_msg = f"{label} out of range (1-4): {value}, using 3"
                            warnings.append(warning_msg)
                            return 3
                    else:
                        # Try text descriptions
                        if re.search(f'{label}:.*catastrophic', field_text, re.IGNORECASE):
                            return 1
                        elif re.search(f'{label}:.*critical', field_text, re.IGNORECASE):
                            return 2
                        elif re.search(f'{label}:.*marginal', field_text, re.IGNORECASE):
                            return 3
                        elif re.search(f'{label}:.*negligible', field_text, re.IGNORECASE):
                            return 4
                        
                        warning_msg = f"{label} not found, using default: 3 (Marginal)"
                        warnings.append(warning_msg)
                        return 3
                
                item['unmitigated_probability'] = extract_probability('Unmitigated Probability', fm_text)
                item['unmitigated_consequence'] = extract_consequence('Unmitigated Consequence', fm_text)
                item['mitigated_probability'] = extract_probability('Mitigated Probability', fm_text)
                item['mitigated_consequence'] = extract_consequence('Mitigated Consequence', fm_text)
                
                # Only add if we have minimum required data
                if item.get('failure_mode') and item['failure_mode'] != "Not specified":
                    result["rcm_items"].append(item)
            
            # Return result only if we found valid items
            if result["rcm_items"]:
                return {"data": result, "warnings": warnings}
            else:
                print("Warning: No valid RCM items found in response")
                return None
            
        except Exception as e:
            print(f"Error parsing RCM text: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _parse_fmea_text_response(self, text: str) -> Dict[str, Any]:
        """Parse structured text response into FMEA data with robust error handling"""
        import re
        
        result = {
            "equipment_name": "",
            "equipment_description": "",
            "fmea_items": []
        }
        
        warnings = []  # Collect warnings for user
        
        try:
            # Extract equipment info - more flexible pattern
            equipment_match = re.search(r'EQUIPMENT:\s*([^\n]+)', text, re.IGNORECASE)
            if equipment_match:
                result["equipment_name"] = equipment_match.group(1).strip()
            
            description_match = re.search(r'DESCRIPTION:\s*([^\n]+)', text, re.IGNORECASE)
            if description_match:
                result["equipment_description"] = description_match.group(1).strip()
            
            # Extract failure modes - more robust pattern
            failure_mode_pattern = r'(\d+)\.\s*Failure Mode:\s*([^\n]+)'
            matches = list(re.finditer(failure_mode_pattern, text, re.IGNORECASE))
            
            for i, match in enumerate(matches):
                # Get text block for this failure mode (until next one or end)
                start_pos = match.start()
                end_pos = matches[i+1].start() if i+1 < len(matches) else len(text)
                fm_text = text[start_pos:end_pos]
                
                item = {}
                item['failure_mode'] = match.group(2).strip()
                
                # Extract each field with more flexible patterns
                def extract_field(pattern, field_text, default="Not specified"):
                    """Extract field value, handling missing or malformed data"""
                    match = re.search(pattern, field_text, re.IGNORECASE | re.DOTALL)
                    if match:
                        value = match.group(1).strip()
                        # Clean up value - remove trailing newlines, extra spaces
                        value = re.sub(r'\s+', ' ', value)
                        return value if value else default
                    return default
                
                # Extract text fields
                item['cause'] = extract_field(r'Cause:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['effect'] = extract_field(r'Effect:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text)
                item['current_controls'] = extract_field(r'Controls:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "See documentation")
                item['recommended_actions'] = extract_field(r'Actions:\s*([^\n]+?)(?:\n\s*[A-Z][a-z]+:|\n\n|\Z)', fm_text, "Review with team")
                
                # Extract and validate numeric fields
                def extract_rating(label, field_text):
                    """Extract numeric rating (1-10) with validation, handles text ratings too"""
                    # First try to find numeric value
                    pattern = f'{label}:\\s*(\\d+)'
                    match = re.search(pattern, field_text, re.IGNORECASE)
                    if match:
                        try:
                            value = int(match.group(1))
                            # Validate range
                            if 1 <= value <= 10:
                                return value
                            else:
                                warning_msg = f"{label} out of range (1-10): {value}, using 5"
                                warnings.append(warning_msg)
                                print(f"Warning: {warning_msg}")
                                return 5
                        except ValueError:
                            warning_msg = f"Could not parse {label}: {match.group(1)}, using 5"
                            warnings.append(warning_msg)
                            print(f"Warning: {warning_msg}")
                            return 5
                    
                    # Check for text ratings and convert (High/Medium/Low)
                    text_pattern = f'{label}:\\s*(High|Critical|Medium|Moderate|Low)'
                    text_match = re.search(text_pattern, field_text, re.IGNORECASE)
                    if text_match:
                        text_value = text_match.group(1).lower()
                        if text_value in ['high', 'critical']:
                            return 8
                        elif text_value in ['medium', 'moderate']:
                            return 5
                        elif text_value == 'low':
                            return 3
                    
                    # Default to 5 if nothing found
                    warning_msg = f"{label} not found or invalid, using default: 5"
                    warnings.append(warning_msg)
                    print(f"Warning: {warning_msg}")
                    return 5
                
                item['severity'] = extract_rating('Severity', fm_text)
                item['occurrence'] = extract_rating('Occurrence', fm_text)
                item['detection'] = extract_rating('Detection', fm_text)
                
                # Only add if we have minimum required data
                if item.get('failure_mode') and item['failure_mode'] != "Not specified":
                    result["fmea_items"].append(item)
            
            # Return result only if we found valid items
            if result["fmea_items"]:
                return {"data": result, "warnings": warnings}
            else:
                print("Warning: No valid FMEA items found in response")
                return None
            
        except Exception as e:
            print(f"Error parsing FMEA text: {e}")
            import traceback
            traceback.print_exc()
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
