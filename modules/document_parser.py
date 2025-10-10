import io
import os
from typing import Optional, Dict
import pandas as pd
from PyPDF2 import PdfReader
from docx import Document
import openai
import json


class DocumentParser:
    """Parse text content from various document formats"""
    
    @staticmethod
    def parse_file(uploaded_file) -> Optional[Dict[str, str]]:
        """
        Parse uploaded file and extract text content
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            Dict with 'content' and 'file_type' or None if parsing fails
        """
        try:
            file_name = uploaded_file.name
            file_extension = os.path.splitext(file_name)[1].lower()
            
            if file_extension in ['.txt', '.text']:
                return DocumentParser._parse_text(uploaded_file)
            elif file_extension in ['.pdf']:
                return DocumentParser._parse_pdf(uploaded_file)
            elif file_extension in ['.docx', '.doc']:
                return DocumentParser._parse_word(uploaded_file)
            elif file_extension in ['.xlsx', '.xls', '.csv']:
                return DocumentParser._parse_excel(uploaded_file)
            else:
                return {
                    'content': '',
                    'file_type': 'unsupported',
                    'error': f'Unsupported file type: {file_extension}'
                }
                
        except Exception as e:
            return {
                'content': '',
                'file_type': 'error',
                'error': str(e)
            }
    
    @staticmethod
    def _parse_text(uploaded_file) -> Dict[str, str]:
        """Parse text file"""
        try:
            content = uploaded_file.read().decode('utf-8')
            return {
                'content': content,
                'file_type': 'text',
                'file_name': uploaded_file.name
            }
        except UnicodeDecodeError:
            content = uploaded_file.read().decode('latin-1')
            return {
                'content': content,
                'file_type': 'text',
                'file_name': uploaded_file.name
            }
    
    @staticmethod
    def _parse_pdf(uploaded_file) -> Dict[str, str]:
        """Parse PDF file"""
        pdf_reader = PdfReader(uploaded_file)
        content = ""
        
        for page in pdf_reader.pages:
            content += page.extract_text() + "\n"
        
        return {
            'content': content.strip(),
            'file_type': 'pdf',
            'file_name': uploaded_file.name,
            'num_pages': len(pdf_reader.pages)
        }
    
    @staticmethod
    def _parse_word(uploaded_file) -> Dict[str, str]:
        """Parse Word document"""
        doc = Document(uploaded_file)
        content = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                content.append(paragraph.text)
        
        for table in doc.tables:
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                content.append(" | ".join(row_data))
        
        return {
            'content': "\n".join(content),
            'file_type': 'word',
            'file_name': uploaded_file.name,
            'num_paragraphs': len(doc.paragraphs),
            'num_tables': len(doc.tables)
        }
    
    @staticmethod
    def _parse_excel(uploaded_file) -> Dict[str, str]:
        """Parse Excel file"""
        file_extension = os.path.splitext(uploaded_file.name)[1].lower()
        
        if file_extension == '.csv':
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file, sheet_name=None)
            
            if isinstance(df, dict):
                content = []
                for sheet_name, sheet_df in df.items():
                    content.append(f"\n--- Sheet: {sheet_name} ---")
                    content.append(sheet_df.to_string())
                
                return {
                    'content': "\n".join(content),
                    'file_type': 'excel',
                    'file_name': uploaded_file.name,
                    'num_sheets': len(df)
                }
            else:
                df = df
        
        return {
            'content': df.to_string(),
            'file_type': 'excel/csv',
            'file_name': uploaded_file.name,
            'num_rows': len(df),
            'num_columns': len(df.columns)
        }
    
    @staticmethod
    def analyze_failure_history(content: str, ai_assistant, equipment_class: str = "", context: str = "") -> Optional[Dict]:
        """
        Use AI to analyze failure history document and extract failure modes
        
        Args:
            content: Document text content
            ai_assistant: AIAssistant instance (not used, kept for compatibility)
            equipment_class: Equipment class for context
            context: Additional context (FMEA or RCM)
            
        Returns:
            Dict with extracted failure modes and analysis
        """
        try:
            # Initialize OpenAI client
            client = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            
            analysis_prompt = f"""
You are analyzing a failure history document to extract relevant information for {context} analysis.

Equipment Class: {equipment_class if equipment_class else 'General'}

Document Content:
{content[:8000]}

Please analyze this document and extract the following information in JSON format:

{{
    "failure_modes": [
        {{
            "failure_mode": "Specific failure mode identified",
            "cause": "Root cause or contributing factors",
            "effect": "Effect or consequence of the failure",
            "frequency": "How often this occurs (if mentioned)",
            "severity": "Severity level (if mentioned)",
            "detection_method": "How it was detected (if mentioned)",
            "corrective_action": "Action taken (if mentioned)",
            "equipment_component": "Specific component affected",
            "confidence": "high/medium/low - your confidence in this extraction"
        }}
    ],
    "maintenance_recommendations": [
        "List of maintenance recommendations from the document"
    ],
    "key_insights": [
        "Important insights about reliability or failures"
    ],
    "data_quality": "Assessment of the document quality and completeness"
}}

Focus on:
1. Identifying specific failure modes and their characteristics
2. Root causes and contributing factors
3. Consequences and impacts
4. Patterns and trends in failures
5. Existing maintenance or mitigation strategies
6. Any OREDA or industry-standard failure mode references

Return ONLY the JSON object, no additional text.
"""
            
            # Call OpenAI API
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert reliability engineer analyzing failure history documents. Always return valid JSON."},
                    {"role": "user", "content": analysis_prompt}
                ],
                temperature=0.7
            )
            
            response_text = response.choices[0].message.content
            
            # Parse JSON response
            try:
                analysis = json.loads(response_text)
                return analysis
            except json.JSONDecodeError:
                # Try to extract JSON from response
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}') + 1
                if start_idx != -1 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    analysis = json.loads(json_str)
                    return analysis
                else:
                    print(f"Could not parse JSON from AI response: {response_text}")
                    return None
                    
        except Exception as e:
            print(f"Error analyzing failure history: {str(e)}")
            return None
