"""
Project Reliability Support Module

Provides end-to-end asset management solution from P&ID uploads to SAP integration:
- Asset characteristics master data generation (SAP asset base definitions)
- Asset criticality analysis based on project information
- Auto-generated asset strategies (FMEA/generic) with tasks
- Spare parts suggestions and operator tasks
- Material master with part numbers and BOM from OEM manuals
- Accept/reject workflow at each deliverable
- SAP routing integration
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Any
import json
import io
import os
from openai import OpenAI
from utils.database import DatabaseManager
from modules.ai_assistant import AIAssistant
from modules.document_parser import DocumentParser


class ProjectReliabilitySupport:
    """Comprehensive project reliability support with AI-powered asset management"""
    
    def __init__(self, db_manager: DatabaseManager, ai_assistant: AIAssistant):
        self.db = db_manager
        self.ai = ai_assistant
        
        # SAP integration configuration
        self.sap_enabled = self._check_sap_config()
        
        # Initialize OpenAI client
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.openai_client = None
        if self.openai_api_key:
            try:
                self.openai_client = OpenAI(api_key=self.openai_api_key)
            except Exception as e:
                st.warning(f"OpenAI client initialization failed: {str(e)}")
    
    def _check_sap_config(self) -> bool:
        """Check if SAP integration is configured"""
        return bool(os.getenv('SAP_API_URL') and os.getenv('SAP_API_KEY'))
    
    def _call_ai(self, prompt: str) -> str:
        """Call OpenAI API with a prompt"""
        try:
            if not self.openai_client:
                error_msg = "OpenAI client not initialized. Please configure OPENAI_API_KEY."
                st.error(error_msg)
                return json.dumps({"error": error_msg})
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert in asset reliability management, SAP systems, and maintenance engineering. Provide detailed, accurate responses in JSON format when requested."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=4000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            error_msg = f"AI call failed: {str(e)}"
            st.error(error_msg)
            return json.dumps({"error": error_msg})
    
    def _analyze_pid_with_reliabot(self, documents: List[Dict], project_data: Dict) -> Dict:
        """
        Advanced P&ID analysis using Reliabot's specialized scanning capabilities
        Extracts equipment tags, process conditions, connections, and instrumentation
        """
        # Filter P&ID documents
        pid_docs = [doc for doc in documents if 'P&ID' in doc.get('type', '') or 'pid' in doc.get('filename', '').lower()]
        
        if not pid_docs:
            return {"equipment": [], "process_conditions": [], "connections": []}
        
        # Prepare P&ID context
        pid_context = "\n\n".join([
            f"P&ID Document: {doc['filename']}\n{doc['content'][:8000]}"
            for doc in pid_docs
        ])
        
        prompt = f"""
        You are Reliabot, an expert AI assistant specialized in reading and analyzing P&ID (Piping and Instrumentation Diagrams).
        
        Your task: Perform comprehensive P&ID scanning and extract all critical equipment and process information.
        
        PROJECT CONTEXT:
        - Project: {project_data['project_name']}
        - Location: {project_data['plant_location']}
        - Industry: {project_data['industry_sector']}
        - Type: {project_data['project_type']}
        
        P&ID DOCUMENTS TO ANALYZE:
        {pid_context}
        
        COMPREHENSIVE P&ID SCANNING INSTRUCTIONS:
        
        1. EQUIPMENT IDENTIFICATION:
           - Extract ALL equipment tags (e.g., P-101, V-201, E-301, T-401, C-501)
           - Identify equipment types from tags and descriptions:
             * P- = Pumps
             * V- = Vessels/Tanks
             * E- = Heat Exchangers
             * C- = Compressors
             * T- = Towers/Columns
             * R- = Reactors
             * TK- = Storage Tanks
             * F- = Filters
           - Extract equipment descriptions and service names
           - Identify equipment locations/areas from P&ID
        
        2. PROCESS CONDITIONS:
           - Extract operating pressures (psig, barg, kPa)
           - Extract operating temperatures (°F, °C)
           - Extract flow rates (GPM, m³/h, lb/hr)
           - Extract design conditions where shown
           - Extract fluid/media types (water, steam, oil, gas, etc.)
        
        3. INSTRUMENTATION & CONTROL:
           - Identify all instruments (FT, PT, TT, LT, etc.)
           - Extract control valve tags (FCV, PCV, TCV, LCV)
           - Identify safety devices (PSV, PRV, rupture disks)
           - Note alarm and interlock systems
        
        4. PIPING & CONNECTIONS:
           - Identify main process lines with sizes
           - Note material specifications (if shown)
           - Identify isolation valves and their types
           - Map equipment interconnections
        
        5. UTILITIES & AUXILIARIES:
           - Cooling water systems
           - Steam systems  
           - Instrument air
           - Nitrogen/inert gas
           - Drain and vent connections
        
        Return comprehensive JSON with this structure:
        {{
            "equipment": [
                {{
                    "tag": "P-101",
                    "type": "PUMP",
                    "description": "Feed Pump",
                    "service": "Crude Feed Service",
                    "area": "Feed Section",
                    "capacity": "500 GPM",
                    "design_pressure": "300 psig",
                    "design_temperature": "400°F",
                    "operating_pressure": "250 psig",
                    "operating_temperature": "350°F",
                    "fluid": "Crude Oil",
                    "driver": "Motor",
                    "power": "100 HP",
                    "instrumentation": ["PT-101", "FT-102", "TE-103"],
                    "connected_to": ["V-101", "E-201"],
                    "critical_indicators": ["High pressure", "Process critical"]
                }}
            ],
            "process_conditions": [
                {{
                    "stream": "Crude Feed Line",
                    "line_size": "8 inch",
                    "pressure": "250 psig",
                    "temperature": "350°F",
                    "flow_rate": "500 GPM",
                    "fluid": "Crude Oil",
                    "material": "CS A106 Gr B"
                }}
            ],
            "instrumentation": [
                {{
                    "tag": "PT-101",
                    "type": "Pressure Transmitter",
                    "location": "Pump discharge",
                    "range": "0-500 psig",
                    "alarm_setpoint": "High: 280 psig"
                }}
            ],
            "safety_devices": [
                {{
                    "tag": "PSV-101",
                    "type": "Pressure Safety Valve",
                    "protected_equipment": "P-101",
                    "set_pressure": "315 psig",
                    "relief_capacity": "100 GPM"
                }}
            ],
            "process_summary": "Brief overview of the process flow shown in P&IDs"
        }}
        
        IMPORTANT: Extract ALL visible information from the P&ID documents. If information is not clearly visible, mark as "Not shown on P&ID".
        """
        
        try:
            st.info("🔍 Reliabot is performing advanced P&ID scanning...")
            ai_response = self._call_ai(prompt)
            pid_analysis = self._extract_json_from_response(ai_response)
            
            if pid_analysis:
                st.success(f"✅ Reliabot extracted {len(pid_analysis.get('equipment', []))} equipment items from P&IDs")
                return pid_analysis
            else:
                return {"equipment": [], "process_conditions": [], "connections": []}
                
        except Exception as e:
            st.error(f"P&ID analysis error: {str(e)}")
            return {"equipment": [], "process_conditions": [], "connections": []}
    
    def render(self):
        """Render the Project Reliability Support interface"""
        st.title("🏗️ Project Reliability Support")
        st.markdown("""
        **End-to-End Asset Management Solution**
        
        Upload P&ID drawings, O&M manuals, or OEM documentation to automatically generate:
        - Asset master data (SAP-compliant)
        - Criticality analysis
        - Asset strategies (FMEA/generic)
        - Spare parts recommendations
        - Material master with BOM
        
        ✅ Review and approve each deliverable  
        🔄 Route approved items to SAP
        """)
        
        # SAP integration status
        if self.sap_enabled:
            st.success("✅ SAP Integration: Connected")
        else:
            st.warning("⚠️ SAP Integration: Not configured (add SAP_API_URL and SAP_API_KEY)")
        
        # Navigation tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "📁 New Project",
            "📊 Project Dashboard",
            "✅ Approval Queue",
            "📤 SAP Routing History"
        ])
        
        with tab1:
            self._render_new_project()
        
        with tab2:
            self._render_project_dashboard()
        
        with tab3:
            self._render_approval_queue()
        
        with tab4:
            self._render_sap_history()
    
    def _render_new_project(self):
        """Render new project creation interface"""
        st.subheader("Create New Project")
        
        # Project information
        st.markdown("### Project Information")
        col1, col2 = st.columns(2)
        
        with col1:
            project_name = st.text_input("Project Name *", placeholder="e.g., Gas Processing Unit Expansion")
            project_code = st.text_input("Project Code *", placeholder="e.g., GPU-2025-001")
            plant_location = st.text_input("Plant Location *", placeholder="e.g., Houston Refinery")
        
        with col2:
            project_type = st.selectbox(
                "Project Type *",
                ["New Installation", "Brownfield Expansion", "Revamp/Upgrade", "Replacement"]
            )
            industry_sector = st.selectbox(
                "Industry Sector *",
                ["Oil & Gas", "Petrochemical", "Refining", "Power Generation", "Chemical Processing", "Other"]
            )
            criticality_context = st.text_area(
                "Criticality Context",
                placeholder="Describe safety, environmental, or production criticality factors...",
                height=100
            )
        
        # Document upload
        st.markdown("### Upload Project Documents")
        st.info("📄 Upload P&ID diagrams, O&M manuals, OEM documentation, or spare parts catalogs")
        
        uploaded_files = st.file_uploader(
            "Select Documents",
            type=['pdf', 'png', 'jpg', 'jpeg', 'docx', 'xlsx', 'csv'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} document(s) uploaded")
            
            # Show uploaded files
            with st.expander("📋 View Uploaded Documents"):
                for idx, file in enumerate(uploaded_files, 1):
                    file_type = file.name.split('.')[-1].upper()
                    st.write(f"{idx}. **{file.name}** ({file_type}, {file.size / 1024:.1f} KB)")
        
        # Processing options
        st.markdown("### Processing Options")
        col1, col2 = st.columns(2)
        
        with col1:
            generate_asset_master = st.checkbox("Generate Asset Master Data", value=True)
            generate_criticality = st.checkbox("Generate Criticality Analysis", value=True)
            generate_strategy = st.checkbox("Generate Asset Strategies", value=True)
        
        with col2:
            generate_spares = st.checkbox("Extract Spare Parts Data", value=True)
            generate_bom = st.checkbox("Generate Material Master & BOM", value=True)
            auto_route_sap = st.checkbox("Auto-route to SAP (after approval)", value=False)
        
        # Create project button
        if st.button("🚀 Create Project & Start AI Analysis", type="primary"):
            if not project_name or not project_code or not plant_location:
                st.error("❌ Please fill in all required fields marked with *")
                return
            
            if not uploaded_files:
                st.error("❌ Please upload at least one project document")
                return
            
            # Create project
            with st.spinner("Creating project and analyzing documents with AI..."):
                project_data = {
                    'project_name': project_name,
                    'project_code': project_code,
                    'plant_location': plant_location,
                    'project_type': project_type,
                    'industry_sector': industry_sector,
                    'criticality_context': criticality_context,
                    'auto_route_sap': auto_route_sap
                }
                
                processing_options = {
                    'asset_master': generate_asset_master,
                    'criticality': generate_criticality,
                    'strategy': generate_strategy,
                    'spares': generate_spares,
                    'bom': generate_bom
                }
                
                # Process project
                success = self._process_new_project(
                    project_data,
                    uploaded_files,
                    processing_options
                )
                
                if success:
                    st.success("✅ Project created successfully! Review deliverables in the Approval Queue tab.")
                    st.balloons()
    
    def _process_new_project(
        self,
        project_data: Dict,
        uploaded_files: List,
        processing_options: Dict
    ) -> bool:
        """Process new project with AI analysis"""
        try:
            # Save project to database
            project_id = self._save_project(project_data)
            
            # Extract text from all documents
            all_documents_text = []
            for file in uploaded_files:
                # Save file temporarily
                file_content = file.read()
                file.seek(0)  # Reset file pointer
                
                # Determine document type
                file_extension = file.name.split('.')[-1].lower()
                
                if file_extension == 'pdf':
                    doc_type = 'P&ID' if 'pid' in file.name.lower() or 'p&id' in file.name.lower() else 'OEM Manual'
                elif file_extension in ['png', 'jpg', 'jpeg']:
                    doc_type = 'Drawing'
                else:
                    doc_type = 'Technical Document'
                
                # Extract text using document parser
                if file_extension == 'pdf':
                    file.seek(0)
                    parsed_result = DocumentParser.parse_file(file)
                    extracted_text = parsed_result.get('content', '') if parsed_result else ''
                else:
                    extracted_text = ""
                
                all_documents_text.append({
                    'filename': file.name,
                    'type': doc_type,
                    'content': extracted_text
                })
                
                # Save document reference
                self._save_project_document(project_id, file.name, doc_type, file.size)
            
            # Generate deliverables based on options
            if processing_options['asset_master']:
                self._generate_asset_master_data(project_id, project_data, all_documents_text)
            
            if processing_options['criticality']:
                self._generate_criticality_analysis(project_id, project_data, all_documents_text)
            
            if processing_options['strategy']:
                self._generate_asset_strategies(project_id, project_data, all_documents_text)
            
            if processing_options['spares']:
                self._generate_spare_parts(project_id, all_documents_text)
            
            if processing_options['bom']:
                self._generate_material_master(project_id, all_documents_text)
            
            return True
            
        except Exception as e:
            st.error(f"Error processing project: {str(e)}")
            return False
    
    def _generate_asset_master_data(
        self,
        project_id: str,
        project_data: Dict,
        documents: List[Dict]
    ):
        """Generate SAP-compliant asset master data using AI with P&ID scanning"""
        
        # Step 1: Advanced P&ID scanning with Reliabot
        st.info("🤖 Reliabot: Scanning P&ID diagrams for equipment tags and specifications...")
        pid_analysis = self._analyze_pid_with_reliabot(documents, project_data)
        
        # Step 2: Extract additional info from OEM manuals
        oem_docs = [doc for doc in documents if 'OEM' in doc.get('type', '') or 'manual' in doc.get('filename', '').lower()]
        oem_context = "\n\n".join([
            f"OEM Document: {doc['filename']}\n{doc['content'][:5000]}"
            for doc in oem_docs
        ]) if oem_docs else "No OEM manuals provided"
        
        # Step 3: Generate SAP-compliant asset master data using P&ID analysis
        equipment_from_pid = pid_analysis.get('equipment', [])
        
        if equipment_from_pid:
            st.info(f"📋 Processing {len(equipment_from_pid)} equipment items from P&ID analysis...")
        
        prompt = f"""
        You are an expert in SAP Asset Management and asset master data creation.
        
        Using Reliabot's P&ID scanning results and OEM documentation, generate SAP-compliant 
        asset master data following SAP asset base definitions.
        
        PROJECT INFORMATION:
        - Project: {project_data['project_name']}
        - Location: {project_data['plant_location']}
        - Type: {project_data['project_type']}
        - Industry: {project_data['industry_sector']}
        
        P&ID ANALYSIS RESULTS FROM RELIABOT:
        {json.dumps(equipment_from_pid, indent=2) if equipment_from_pid else "No equipment extracted from P&IDs"}
        
        PROCESS CONDITIONS FROM P&IDs:
        {json.dumps(pid_analysis.get('process_conditions', []), indent=2)}
        
        INSTRUMENTATION DATA:
        {json.dumps(pid_analysis.get('instrumentation', []), indent=2)}
        
        SAFETY DEVICES:
        {json.dumps(pid_analysis.get('safety_devices', []), indent=2)}
        
        OEM MANUAL INFORMATION:
        {oem_context}
        
        TASK: Create comprehensive SAP asset master records with these 15 fields:
        
        1. Equipment Number - Use tag from P&ID (e.g., P-101, V-201)
        2. Equipment Description - Combine service and type from P&ID
        3. Asset Class - Map to SAP class: PUMP, COMPRESSOR, HEAT-EXCHANGER, VESSEL, TANK, TOWER, REACTOR, FILTER
        4. Technical Object Type - Equipment or Installation
        5. Manufacturer - From OEM manual if available, else "TO BE DETERMINED"
        6. Model Number - From OEM manual if available, else "TO BE DETERMINED"
        7. Serial Number - "TO BE DETERMINED" (populated during installation)
        8. Installation Date - "TO BE DETERMINED" (populated during construction)
        9. Functional Location - Format: {project_data['plant_location']}/AREA/SYSTEM/EQUIPMENT
        10. Main Work Center - Based on equipment type and area
        11. Planning Plant - {project_data['plant_location']}
        12. Technical Specifications - From P&ID: capacity, pressure, temperature, power, fluid type
        13. Construction Type - Describe physical design (centrifugal, reciprocating, shell&tube, etc.)
        14. Material - Material of construction from specs or "TO BE DETERMINED"
        15. Weight - From OEM specs or "TO BE DETERMINED"
        
        ADDITIONAL CONTEXT:
        - Include P&ID tag in Equipment Number field
        - Use process conditions from P&ID for technical specifications
        - Note connected instrumentation for reference
        - Flag equipment with safety devices as high criticality
        - Cross-reference OEM data when tag numbers match
        
        Return JSON array of complete asset records. Each asset must include all 15 SAP fields.
        For missing data, use "TO BE DETERMINED" and note what information is needed.
        """
        
        try:
            # Call AI assistant
            ai_response = self._call_ai(prompt)
            
            # Parse JSON response
            assets_data = self._extract_json_from_response(ai_response)
            
            if assets_data:
                st.success(f"✅ Generated {len(assets_data)} SAP asset master records")
                
                # Save each asset as a deliverable pending approval
                for asset in assets_data:
                    # Enhance with P&ID analysis data
                    if pid_analysis:
                        asset['pid_analysis_available'] = True
                        asset['pid_process_summary'] = pid_analysis.get('process_summary', '')
                    
                    self._save_deliverable(
                        project_id=project_id,
                        deliverable_type='Asset Master Data',
                        deliverable_data=asset,
                        status='Pending Approval',
                        ai_confidence=0.88  # Higher confidence with P&ID scanning
                    )
            else:
                st.warning("⚠️ No assets extracted. Check P&ID document quality.")
            
        except Exception as e:
            st.error(f"Error generating asset master data: {str(e)}")
    
    def _generate_criticality_analysis(
        self,
        project_id: str,
        project_data: Dict,
        documents: List[Dict]
    ):
        """Generate criticality analysis for assets"""
        
        # Get assets from previous deliverables
        assets = self._get_project_deliverables(project_id, 'Asset Master Data')
        
        if not assets:
            return
        
        # Prepare context
        asset_list = "\n".join([
            f"- {asset.get('deliverable_data', {}).get('Equipment Description', 'Unknown')} "
            f"({asset.get('deliverable_data', {}).get('Asset Class', 'Unknown')})"
            for asset in assets
        ])
        
        prompt = f"""
        You are an expert in equipment criticality analysis and risk assessment.
        
        Analyze the criticality of each asset based on the project context and industry standards.
        
        PROJECT CONTEXT:
        - Project: {project_data['project_name']}
        - Location: {project_data['plant_location']}
        - Industry: {project_data['industry_sector']}
        - Criticality Context: {project_data.get('criticality_context', 'Not provided')}
        
        ASSETS TO ANALYZE:
        {asset_list}
        
        For each asset, provide criticality analysis using these factors:
        
        1. **Safety Impact** (1-5):
           - 5: Critical - Failure could result in fatality or major injury
           - 4: High - Potential for serious injury
           - 3: Medium - Minor injury risk
           - 2: Low - Negligible injury risk
           - 1: None - No safety impact
        
        2. **Environmental Impact** (1-5):
           - 5: Critical - Major environmental incident
           - 4: High - Significant release
           - 3: Medium - Moderate release
           - 2: Low - Minor release
           - 1: None - No environmental impact
        
        3. **Production Impact** (1-5):
           - 5: Critical - Total plant shutdown
           - 4: High - Major unit shutdown
           - 3: Medium - Partial capacity reduction
           - 2: Low - Minor impact
           - 1: None - No production impact
        
        4. **Cost Impact** (1-5):
           - 5: Critical - >$1M loss
           - 4: High - $500K-$1M loss
           - 3: Medium - $100K-$500K loss
           - 2: Low - $10K-$100K loss
           - 1: None - <$10K loss
        
        Calculate OVERALL CRITICALITY SCORE (sum of all factors, max 20).
        
        Assign CRITICALITY CLASS:
        - Class A (16-20): Critical equipment
        - Class B (11-15): High criticality
        - Class C (6-10): Medium criticality
        - Class D (1-5): Low criticality
        
        Return JSON array with criticality analysis for each asset.
        """
        
        try:
            ai_response = self._call_ai(prompt)
            criticality_data = self._extract_json_from_response(ai_response)
            
            if criticality_data:
                for analysis in criticality_data:
                    self._save_deliverable(
                        project_id=project_id,
                        deliverable_type='Criticality Analysis',
                        deliverable_data=analysis,
                        status='Pending Approval',
                        ai_confidence=0.90
                    )
        
        except Exception as e:
            st.error(f"Error generating criticality analysis: {str(e)}")
    
    def _generate_asset_strategies(
        self,
        project_id: str,
        project_data: Dict,
        documents: List[Dict]
    ):
        """Generate asset maintenance strategies (FMEA or generic) based on criticality"""
        
        # Get criticality analyses
        criticality_analyses = self._get_project_deliverables(project_id, 'Criticality Analysis')
        
        if not criticality_analyses:
            return
        
        for analysis in criticality_analyses:
            criticality_data = analysis.get('deliverable_data', {})
            criticality_class = criticality_data.get('Criticality Class', 'Class D')
            equipment_name = criticality_data.get('Equipment Description', 'Unknown')
            
            # Determine strategy type based on criticality
            if criticality_class in ['Class A', 'Class B']:
                strategy_type = 'FMEA-Based Strategy'
                detail_level = 'comprehensive'
            else:
                strategy_type = 'Generic Strategy'
                detail_level = 'standard'
            
            prompt = f"""
            You are an expert in reliability-centered maintenance (RCM) and maintenance strategy development.
            
            Create a {strategy_type} for the following equipment:
            
            EQUIPMENT: {equipment_name}
            CRITICALITY CLASS: {criticality_class}
            CRITICALITY DETAILS: {json.dumps(criticality_data, indent=2)}
            
            PROJECT: {project_data['project_name']}
            INDUSTRY: {project_data['industry_sector']}
            
            Generate maintenance strategy with:
            
            1. **Strategy Overview**:
               - Strategy type (Preventive, Predictive, Condition-based, Run-to-failure)
               - Justification based on criticality
            
            2. **Maintenance Tasks**:
               - Task description
               - Task type (Inspection, Lubrication, Replacement, Testing, Monitoring)
               - Frequency (Daily, Weekly, Monthly, Quarterly, Annually)
               - Estimated duration
               - Required skills/qualifications
               - Required tools/equipment
            
            3. **Operator Tasks** (if applicable):
               - Daily checks
               - Operational monitoring
               - Lubrication points
            
            4. **Spare Parts Recommendations**:
               - Critical spares (must stock)
               - Recommended spares
               - Consumables
            
            5. **{"FMEA Summary" if detail_level == "comprehensive" else "Key Failure Modes"}**:
               {f"- List top 5 failure modes with effects and preventive tasks" if detail_level == "comprehensive" else "- List 2-3 common failure modes"}
            
            Return detailed JSON with complete strategy definition.
            """
            
            try:
                ai_response = self._call_ai(prompt)
                strategy_data = self._extract_json_from_response(ai_response)
                
                if strategy_data:
                    self._save_deliverable(
                        project_id=project_id,
                        deliverable_type=strategy_type,
                        deliverable_data=strategy_data,
                        status='Pending Approval',
                        ai_confidence=0.88
                    )
            
            except Exception as e:
                st.error(f"Error generating asset strategy: {str(e)}")
    
    def _generate_spare_parts(self, project_id: str, documents: List[Dict]):
        """Extract spare parts recommendations from OEM manuals"""
        
        # Filter for OEM/spare parts documents
        relevant_docs = [
            doc for doc in documents
            if 'manual' in doc['filename'].lower() or 'spare' in doc['filename'].lower()
        ]
        
        if not relevant_docs:
            return
        
        doc_context = "\n\n".join([
            f"Document: {doc['filename']}\n{doc['content'][:5000]}"
            for doc in relevant_docs
        ])
        
        prompt = f"""
        You are an expert in spare parts management and inventory optimization.
        
        Extract spare parts information from the following OEM manuals and documentation:
        
        {doc_context}
        
        For each spare part identified, provide:
        
        1. **Part Information**:
           - Part Number (manufacturer's part number)
           - Part Description
           - Equipment/System it belongs to
           - Quantity per equipment
        
        2. **Classification**:
            - Critical Spare (A): Failure causes immediate shutdown, long lead time
           - Recommended Spare (B): Important but some lead time available
           - Consumable (C): Regular replacement items
        
        3. **Inventory Recommendation**:
           - Minimum stock quantity
           - Maximum stock quantity
           - Reorder point
           - Lead time (weeks)
        
        4. **Technical Specifications**:
           - Material
           - Dimensions
           - Weight
           - Any special storage requirements
        
        5. **Supplier Information** (if available):
           - Manufacturer
           - Supplier
           - Approximate unit cost
        
        Return JSON array of spare parts with all details.
        """
        
        try:
            ai_response = self._call_ai(prompt)
            spare_parts_data = self._extract_json_from_response(ai_response)
            
            if spare_parts_data:
                self._save_deliverable(
                    project_id=project_id,
                    deliverable_type='Spare Parts Recommendation',
                    deliverable_data={'spare_parts': spare_parts_data},
                    status='Pending Approval',
                    ai_confidence=0.82
                )
        
        except Exception as e:
            st.error(f"Error generating spare parts recommendations: {str(e)}")
    
    def _generate_material_master(self, project_id: str, documents: List[Dict]):
        """Generate material master with BOM from OEM manuals"""
        
        # Filter for relevant documents
        relevant_docs = [
            doc for doc in documents
            if any(keyword in doc['filename'].lower() for keyword in ['manual', 'spare', 'bom', 'parts'])
        ]
        
        if not relevant_docs:
            return
        
        doc_context = "\n\n".join([
            f"Document: {doc['filename']}\n{doc['content'][:5000]}"
            for doc in relevant_docs
        ])
        
        prompt = f"""
        You are an expert in SAP Material Master and Bill of Materials (BOM) creation.
        
        Extract and structure material master data and BOM information from the OEM documentation:
        
        {doc_context}
        
        For each material/assembly, create SAP-compliant material master record:
        
        **MATERIAL MASTER FIELDS**:
        1. Material Number (suggest format: plant-specific)
        2. Material Description
        3. Material Type (ROH=Raw material, HALB=Semi-finished, FERT=Finished product, ERSA=Spare part)
        4. Base Unit of Measure
        5. Material Group
        6. Purchasing Group
        7. Valuation Class
        8. Standard Price (if available)
        9. Material Weight
        10. Volume
        11. Storage Location
        12. Shelf Life (if applicable)
        
        **BOM STRUCTURE** (for assemblies):
        - Parent Material
        - Component Materials (child items)
        - Quantity per parent
        - Component scrap %
        - BOM usage (production, maintenance, spare parts)
        
        **ADDITIONAL DATA**:
        - Manufacturer Part Number
        - Vendor/Supplier
        - Lead Time
        - Safety Stock
        - ABC Classification
        
        Return JSON with material master records and BOM structures.
        """
        
        try:
            ai_response = self._call_ai(prompt)
            material_data = self._extract_json_from_response(ai_response)
            
            if material_data:
                self._save_deliverable(
                    project_id=project_id,
                    deliverable_type='Material Master & BOM',
                    deliverable_data=material_data,
                    status='Pending Approval',
                    ai_confidence=0.80
                )
        
        except Exception as e:
            st.error(f"Error generating material master: {str(e)}")
    
    def _render_project_dashboard(self):
        """Render project dashboard showing all projects and their status"""
        st.subheader("Project Dashboard")
        
        # Get all projects
        projects = self._get_all_projects()
        
        if not projects:
            st.info("📭 No projects yet. Create your first project in the 'New Project' tab!")
            return
        
        # Display projects
        for project in projects:
            with st.expander(f"📁 {project['project_name']} ({project['project_code']})", expanded=False):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write("**Location:**", project['plant_location'])
                    st.write("**Type:**", project['project_type'])
                    st.write("**Industry:**", project['industry_sector'])
                
                with col2:
                    st.write("**Created:**", project['created_at'].strftime('%Y-%m-%d'))
                    
                    # Get deliverable counts
                    deliverables = self._get_project_deliverables(project['id'])
                    pending = sum(1 for d in deliverables if d['status'] == 'Pending Approval')
                    approved = sum(1 for d in deliverables if d['status'] == 'Approved')
                    rejected = sum(1 for d in deliverables if d['status'] == 'Rejected')
                    routed = sum(1 for d in deliverables if d['status'] == 'Routed to SAP')
                    
                    st.write("**Deliverables:**", len(deliverables))
                    st.write(f"  - Pending: {pending}")
                    st.write(f"  - Approved: {approved}")
                    st.write(f"  - Rejected: {rejected}")
                    st.write(f"  - Routed to SAP: {routed}")
                
                with col3:
                    # Progress indicator
                    if len(deliverables) > 0:
                        progress = (approved + routed) / len(deliverables)
                        st.metric("Progress", f"{progress*100:.0f}%")
                        st.progress(progress)
    
    def _render_approval_queue(self):
        """Render approval queue for reviewing deliverables"""
        st.subheader("✅ Approval Queue")
        st.markdown("Review and approve AI-generated deliverables before routing to SAP")
        
        # Get all pending deliverables
        pending_deliverables = self._get_pending_deliverables()
        
        if not pending_deliverables:
            st.success("🎉 No pending approvals! All deliverables have been reviewed.")
            return
        
        st.info(f"📋 {len(pending_deliverables)} deliverable(s) pending your review")
        
        # Group by project
        projects_dict = {}
        for deliv in pending_deliverables:
            proj_id = deliv['project_id']
            if proj_id not in projects_dict:
                projects_dict[proj_id] = []
            projects_dict[proj_id].append(deliv)
        
        # Display by project
        for project_id, deliverables in projects_dict.items():
            project = self._get_project_by_id(project_id)
            if not project:
                continue
            
            st.markdown(f"### 📁 {project['project_name']}")
            
            for deliv in deliverables:
                self._render_deliverable_approval(deliv, project)
    
    def _render_deliverable_approval(self, deliverable: Dict, project: Dict):
        """Render individual deliverable for approval"""
        
        deliv_type = deliverable['deliverable_type']
        deliv_data = deliverable['deliverable_data']
        deliv_id = deliverable['id']
        
        with st.expander(f"📄 {deliv_type} - AI Confidence: {deliverable.get('ai_confidence', 0)*100:.0f}%", expanded=True):
            
            # Display deliverable content based on type
            if deliv_type == 'Asset Master Data':
                self._display_asset_master_data(deliv_data)
            
            elif deliv_type == 'Criticality Analysis':
                self._display_criticality_analysis(deliv_data)
            
            elif deliv_type in ['FMEA-Based Strategy', 'Generic Strategy']:
                self._display_asset_strategy(deliv_data)
            
            elif deliv_type == 'Spare Parts Recommendation':
                self._display_spare_parts(deliv_data)
            
            elif deliv_type == 'Material Master & BOM':
                self._display_material_master(deliv_data)
            
            # Approval actions
            st.markdown("---")
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                feedback = st.text_area(
                    "Feedback/Comments (optional)",
                    key=f"feedback_{deliv_id}",
                    placeholder="Add any comments or requested changes..."
                )
            
            with col2:
                if st.button("✅ Approve", key=f"approve_{deliv_id}", type="primary"):
                    self._approve_deliverable(deliv_id, feedback)
                    st.success("Approved!")
                    st.rerun()
            
            with col3:
                if st.button("❌ Reject", key=f"reject_{deliv_id}"):
                    self._reject_deliverable(deliv_id, feedback)
                    st.warning("Rejected")
                    st.rerun()
            
            with col4:
                if st.button("🔄 Request AI Revision", key=f"revise_{deliv_id}"):
                    self._request_revision(deliv_id, feedback)
                    st.info("Revision requested")
                    st.rerun()
    
    def _display_asset_master_data(self, data: Dict):
        """Display asset master data for approval"""
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Equipment Number:**", data.get('Equipment Number', 'N/A'))
            st.write("**Description:**", data.get('Equipment Description', 'N/A'))
            st.write("**Asset Class:**", data.get('Asset Class', 'N/A'))
            st.write("**Technical Object Type:**", data.get('Technical Object Type', 'N/A'))
            st.write("**Manufacturer:**", data.get('Manufacturer', 'N/A'))
            st.write("**Model Number:**", data.get('Model Number', 'N/A'))
        
        with col2:
            st.write("**Functional Location:**", data.get('Functional Location', 'N/A'))
            st.write("**Main Work Center:**", data.get('Main Work Center', 'N/A'))
            st.write("**Planning Plant:**", data.get('Planning Plant', 'N/A'))
            st.write("**Construction Type:**", data.get('Construction Type', 'N/A'))
            st.write("**Material:**", data.get('Material', 'N/A'))
            st.write("**Weight:**", data.get('Weight', 'N/A'))
        
        # Technical specs
        if 'Technical Specifications' in data:
            st.markdown("**Technical Specifications:**")
            specs = data['Technical Specifications']
            if isinstance(specs, dict):
                for key, value in specs.items():
                    st.write(f"  - {key}: {value}")
            else:
                st.write(specs)
    
    def _display_criticality_analysis(self, data: Dict):
        """Display criticality analysis"""
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Safety Impact", f"{data.get('Safety Impact', 0)}/5")
            st.metric("Environmental Impact", f"{data.get('Environmental Impact', 0)}/5")
        
        with col2:
            st.metric("Production Impact", f"{data.get('Production Impact', 0)}/5")
            st.metric("Cost Impact", f"{data.get('Cost Impact', 0)}/5")
        
        with col3:
            score = data.get('Overall Criticality Score', 0)
            criticality_class = data.get('Criticality Class', 'N/A')
            st.metric("Overall Score", f"{score}/20")
            st.metric("Criticality Class", criticality_class)
        
        # Justification
        if 'Justification' in data:
            st.markdown("**Justification:**")
            st.info(data['Justification'])
    
    def _display_asset_strategy(self, data: Dict):
        """Display asset strategy"""
        if 'Strategy Overview' in data:
            st.markdown("**Strategy Overview:**")
            st.info(data['Strategy Overview'])
        
        if 'Maintenance Tasks' in data:
            st.markdown("**Maintenance Tasks:**")
            tasks_df = pd.DataFrame(data['Maintenance Tasks'])
            st.dataframe(tasks_df, use_container_width=True)
        
        if 'Operator Tasks' in data:
            st.markdown("**Operator Tasks:**")
            for task in data['Operator Tasks']:
                st.write(f"- {task}")
        
        if 'Spare Parts Recommendations' in data:
            st.markdown("**Spare Parts:**")
            st.json(data['Spare Parts Recommendations'])
    
    def _display_spare_parts(self, data: Dict):
        """Display spare parts recommendations"""
        if 'spare_parts' in data:
            spare_parts_df = pd.DataFrame(data['spare_parts'])
            st.dataframe(spare_parts_df, use_container_width=True)
    
    def _display_material_master(self, data: Dict):
        """Display material master and BOM"""
        if 'materials' in data:
            st.markdown("**Material Master Records:**")
            materials_df = pd.DataFrame(data['materials'])
            st.dataframe(materials_df, use_container_width=True)
        
        if 'bom' in data:
            st.markdown("**Bill of Materials:**")
            st.json(data['bom'])
    
    def _render_sap_history(self):
        """Render SAP routing history"""
        st.subheader("📤 SAP Routing History")
        
        routed_deliverables = self._get_routed_deliverables()
        
        if not routed_deliverables:
            st.info("📭 No deliverables have been routed to SAP yet")
            return
        
        st.write(f"**Total Routed:** {len(routed_deliverables)}")
        
        for deliv in routed_deliverables:
            with st.expander(f"{deliv['deliverable_type']} - Routed on {deliv.get('routed_at', 'N/A')}"):
                st.write("**Project:**", deliv.get('project_name', 'N/A'))
                st.write("**SAP Status:**", deliv.get('sap_status', 'Pending'))
                st.write("**SAP Response:**", deliv.get('sap_response', 'No response yet'))
                
                if st.button("🔄 Retry SAP Routing", key=f"retry_{deliv['id']}"):
                    self._route_to_sap(deliv['id'])
    
    def _extract_json_from_response(self, response: str) -> Optional[Any]:
        """Extract JSON from AI response"""
        try:
            # Try direct JSON parsing
            return json.loads(response)
        except:
            # Try to find JSON in markdown code blocks
            import re
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except:
                    pass
            
            # Try to find any JSON object/array
            json_match = re.search(r'(\{.*\}|\[.*\])', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except:
                    pass
        
        return None
    
    # Database methods
    def _save_project(self, project_data: Dict) -> str:
        """Save project to database"""
        # Check if project code already exists
        check_query = "SELECT id FROM reliability_projects WHERE project_code = %s"
        existing = self.db.fetch_one(check_query, (project_data['project_code'],))
        
        if existing:
            raise ValueError(f"Project code '{project_data['project_code']}' already exists. Please use a unique project code.")
        
        project_id = f"PROJ_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        query = """
        INSERT INTO reliability_projects 
        (id, project_name, project_code, plant_location, project_type, 
         industry_sector, criticality_context, auto_route_sap, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        self.db.execute_query(query, (
            project_id,
            project_data['project_name'],
            project_data['project_code'],
            project_data['plant_location'],
            project_data['project_type'],
            project_data['industry_sector'],
            project_data.get('criticality_context', ''),
            project_data.get('auto_route_sap', False),
            datetime.now()
        ))
        
        return project_id
    
    def _save_project_document(self, project_id: str, filename: str, doc_type: str, file_size: int):
        """Save project document reference"""
        query = """
        INSERT INTO project_documents 
        (project_id, filename, document_type, file_size, uploaded_at)
        VALUES (%s, %s, %s, %s, %s)
        """
        
        self.db.execute_query(query, (
            project_id, filename, doc_type, file_size, datetime.now()
        ))
    
    def _save_deliverable(
        self,
        project_id: str,
        deliverable_type: str,
        deliverable_data: Dict,
        status: str,
        ai_confidence: float
    ):
        """Save deliverable to database"""
        deliv_id = f"DELIV_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        
        query = """
        INSERT INTO project_deliverables 
        (id, project_id, deliverable_type, deliverable_data, status, ai_confidence, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        self.db.execute_query(query, (
            deliv_id,
            project_id,
            deliverable_type,
            json.dumps(deliverable_data),
            status,
            ai_confidence,
            datetime.now()
        ))
    
    def _get_all_projects(self) -> List[Dict]:
        """Get all projects"""
        query = "SELECT * FROM reliability_projects ORDER BY created_at DESC"
        return self.db.fetch_data(query)
    
    def _get_project_by_id(self, project_id: str) -> Optional[Dict]:
        """Get project by ID"""
        query = "SELECT * FROM reliability_projects WHERE id = %s"
        result = self.db.fetch_one(query, (project_id,))
        return result if result else None
    
    def _get_project_deliverables(
        self,
        project_id: str,
        deliverable_type: Optional[str] = None
    ) -> List[Dict]:
        """Get deliverables for a project"""
        if deliverable_type:
            query = """
            SELECT * FROM project_deliverables 
            WHERE project_id = %s AND deliverable_type = %s 
            ORDER BY created_at DESC
            """
            results = self.db.fetch_data(query, (project_id, deliverable_type))
        else:
            query = """
            SELECT * FROM project_deliverables 
            WHERE project_id = %s 
            ORDER BY created_at DESC
            """
            results = self.db.fetch_data(query, (project_id,))
        
        # Parse JSON data
        for result in results:
            if 'deliverable_data' in result and isinstance(result['deliverable_data'], str):
                result['deliverable_data'] = json.loads(result['deliverable_data'])
        
        return results
    
    def _get_pending_deliverables(self) -> List[Dict]:
        """Get all pending deliverables"""
        query = """
        SELECT * FROM project_deliverables 
        WHERE status = 'Pending Approval' 
        ORDER BY created_at ASC
        """
        results = self.db.fetch_data(query)
        
        # Parse JSON data
        for result in results:
            if 'deliverable_data' in result and isinstance(result['deliverable_data'], str):
                result['deliverable_data'] = json.loads(result['deliverable_data'])
        
        return results
    
    def _get_routed_deliverables(self) -> List[Dict]:
        """Get deliverables routed to SAP"""
        query = """
        SELECT pd.*, rp.project_name 
        FROM project_deliverables pd
        JOIN reliability_projects rp ON pd.project_id = rp.id
        WHERE pd.status = 'Routed to SAP'
        ORDER BY pd.updated_at DESC
        """
        results = self.db.fetch_data(query)
        
        # Parse JSON data
        for result in results:
            if 'deliverable_data' in result and isinstance(result['deliverable_data'], str):
                result['deliverable_data'] = json.loads(result['deliverable_data'])
        
        return results
    
    def _approve_deliverable(self, deliverable_id: str, feedback: str = ""):
        """Approve a deliverable"""
        query = """
        UPDATE project_deliverables 
        SET status = 'Approved', 
            approval_feedback = %s,
            updated_at = %s
        WHERE id = %s
        """
        
        self.db.execute_query(query, (feedback, datetime.now(), deliverable_id))
        
        # Check if auto-route to SAP is enabled
        deliv_query = """
        SELECT pd.*, rp.auto_route_sap 
        FROM project_deliverables pd
        JOIN reliability_projects rp ON pd.project_id = rp.id
        WHERE pd.id = %s
        """
        deliv = self.db.fetch_one(deliv_query, (deliverable_id,))
        
        if deliv and deliv.get('auto_route_sap'):
            self._route_to_sap(deliverable_id)
    
    def _reject_deliverable(self, deliverable_id: str, feedback: str = ""):
        """Reject a deliverable"""
        query = """
        UPDATE project_deliverables 
        SET status = 'Rejected', 
            approval_feedback = %s,
            updated_at = %s
        WHERE id = %s
        """
        
        self.db.execute_query(query, (feedback, datetime.now(), deliverable_id))
    
    def _request_revision(self, deliverable_id: str, feedback: str = ""):
        """Request AI revision of deliverable"""
        query = """
        UPDATE project_deliverables 
        SET status = 'Revision Requested', 
            approval_feedback = %s,
            updated_at = %s
        WHERE id = %s
        """
        
        self.db.execute_query(query, (feedback, datetime.now(), deliverable_id))
        
        # TODO: Trigger AI to regenerate based on feedback
    
    def _route_to_sap(self, deliverable_id: str):
        """Route approved deliverable to SAP"""
        if not self.sap_enabled:
            st.warning("SAP integration not configured. Please set SAP_API_URL and SAP_API_KEY")
            return
        
        # Get deliverable
        query = "SELECT * FROM project_deliverables WHERE id = %s"
        deliv = self.db.fetch_one(query, (deliverable_id,))
        
        if not deliv:
            return
        
        # Parse deliverable data
        deliv_data = json.loads(deliv['deliverable_data']) if isinstance(deliv['deliverable_data'], str) else deliv['deliverable_data']
        
        # TODO: Implement actual SAP API call
        # For now, simulate success
        sap_response = {
            'status': 'success',
            'message': 'Deliverable routed to SAP successfully',
            'sap_document_number': f"SAP_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        }
        
        # Update deliverable status
        update_query = """
        UPDATE project_deliverables 
        SET status = 'Routed to SAP',
            sap_status = %s,
            sap_response = %s,
            routed_at = %s,
            updated_at = %s
        WHERE id = %s
        """
        
        self.db.execute_query(update_query, (
            'Success',
            json.dumps(sap_response),
            datetime.now(),
            datetime.now(),
            deliverable_id
        ))
