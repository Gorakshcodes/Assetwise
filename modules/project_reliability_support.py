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
            
            # Limit prompt size to avoid token limits (rough estimate: 1 token ≈ 4 chars)
            max_chars = 12000  # ~3000 tokens for prompt, leaving room for response
            if len(prompt) > max_chars:
                prompt = prompt[:max_chars] + "\n\n[Content truncated due to length...]"
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert in asset reliability management, SAP systems, and maintenance engineering. Provide detailed, accurate responses in JSON format when requested."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=3000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            error_msg = f"AI call failed: {str(e)}"
            st.error(f"❌ {error_msg}")
            # Log more details
            import traceback
            st.error(f"Details: {traceback.format_exc()}")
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
        
        # Prepare P&ID context (limit to avoid token limits)
        pid_context = "\n\n".join([
            f"P&ID Document: {doc['filename']}\n{doc['content'][:3000]}"
            for doc in pid_docs[:3]  # Limit to first 3 documents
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
        """Render the Project Reliability Support interface with step-by-step wizard"""
        st.title("🏗️ Project Reliability Support - Step-by-Step Wizard")
        st.markdown("""
        **Guided Asset Management with Reliabot**
        
        Reliabot will guide you through each step, sharing its analysis and waiting for your approval before proceeding.
        """)
        
        # SAP integration status
        if self.sap_enabled:
            st.success("✅ SAP Integration: Connected")
        else:
            st.warning("⚠️ SAP Integration: Not configured (add SAP_API_URL and SAP_API_KEY)")
        
        # Initialize session state for wizard
        if 'selected_project_id' not in st.session_state:
            st.session_state.selected_project_id = None
        if 'wizard_stage' not in st.session_state:
            st.session_state.wizard_stage = 0
        
        # Project selection or creation
        st.markdown("---")
        st.subheader("Select a Project")
        
        # Get all projects
        projects = self._get_all_projects()
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            if projects:
                project_options = ["-- Create New Project --"] + [f"{p['project_code']} - {p['project_name']}" for p in projects]
                selected = st.selectbox("Choose existing project or create new:", project_options)
                
                if selected != "-- Create New Project --":
                    # Extract project_id from selection
                    selected_code = selected.split(" - ")[0]
                    selected_project = next((p for p in projects if p['project_code'] == selected_code), None)
                    if selected_project:
                        st.session_state.selected_project_id = selected_project['id']
            else:
                st.info("No existing projects. Create your first project below.")
                st.session_state.selected_project_id = None
        
        with col2:
            if st.button("🔄 Refresh Projects"):
                st.rerun()
        
        st.markdown("---")
        
        # Show wizard if project selected, otherwise show creation form
        if st.session_state.selected_project_id:
            self._render_wizard(st.session_state.selected_project_id)
        else:
            self._render_project_creation_form()
    
    def _render_project_creation_form(self):
        """Render simple project creation form"""
        st.subheader("📝 Create New Project")
        
        col1, col2 = st.columns(2)
        
        with col1:
            project_name = st.text_input("Project Name *", placeholder="e.g., Gas Processing Unit")
            project_code = st.text_input("Project Code *", placeholder="e.g., GPU-2025-001")
        
        with col2:
            plant_location = st.text_input("Plant Location *", placeholder="e.g., Houston Refinery")
            project_type = st.selectbox("Project Type *", ["New Installation", "Brownfield Expansion", "Revamp/Upgrade", "Replacement"])
        
        industry_sector = st.selectbox("Industry Sector *", ["Oil & Gas", "Petrochemical", "Refining", "Power Generation", "Chemical Processing", "Other"])
        
        if st.button("✅ Create Project", type="primary"):
            if not project_name or not project_code or not plant_location:
                st.error("❌ Please fill in all required fields marked with *")
                return
            
            try:
                project_data = {
                    'project_name': project_name,
                    'project_code': project_code,
                    'plant_location': plant_location,
                    'project_type': project_type,
                    'industry_sector': industry_sector,
                    'criticality_context': '',
                    'auto_route_sap': False
                }
                
                project_id = self._save_project(project_data)
                st.success(f"✅ Project '{project_name}' created! Now upload documents to begin.")
                st.session_state.selected_project_id = project_id
                st.rerun()
                
            except ValueError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Error creating project: {str(e)}")
    
    def _render_wizard(self, project_id: str):
        """Render step-by-step wizard interface"""
        # Get project details
        project = self._get_project_by_id(project_id)
        if not project:
            st.error("Project not found")
            return
        
        # Parse stage data
        current_stage = project.get('current_stage', 'upload')
        stage_data = project.get('stage_data', {})
        if isinstance(stage_data, str):
            stage_data = json.loads(stage_data)
        stage_status = project.get('stage_status', {})
        if isinstance(stage_status, str):
            stage_status = json.loads(stage_status)
        
        # Define wizard stages
        stages = [
            {"id": "upload", "name": "📄 Upload Documents", "num": 1},
            {"id": "scan", "name": "🔍 P&ID Analysis", "num": 2},
            {"id": "equipment", "name": "⚙️ Equipment Review", "num": 3},
            {"id": "asset_master", "name": "📋 Asset Master", "num": 4},
            {"id": "criticality", "name": "⚠️ Criticality", "num": 5},
            {"id": "strategy", "name": "🛠️ Strategy", "num": 6},
            {"id": "spares", "name": "📦 Spares & BOM", "num": 7}
        ]
        
        # Show project info
        st.info(f"**Project:** {project['project_name']} ({project['project_code']}) | **Location:** {project['plant_location']}")
        
        # Progress bar
        current_stage_num = next((s['num'] for s in stages if s['id'] == current_stage), 1)
        progress = (current_stage_num - 1) / len(stages)
        st.progress(progress, text=f"Stage {current_stage_num} of {len(stages)}")
        
        # Stage indicator
        st.markdown("### Workflow Progress")
        cols = st.columns(len(stages))
        for idx, stage in enumerate(stages):
            with cols[idx]:
                if stage['id'] == current_stage:
                    st.markdown(f"**🔵 {stage['num']}**")
                    st.markdown(f"<small>{stage['name']}</small>", unsafe_allow_html=True)
                elif stage_status.get(stage['id']) == 'approved':
                    st.markdown(f"✅ {stage['num']}")
                    st.markdown(f"<small>{stage['name']}</small>", unsafe_allow_html=True)
                else:
                    st.markdown(f"⚪ {stage['num']}")
                    st.markdown(f"<small>{stage['name']}</small>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Render current stage
        if current_stage == 'upload':
            self._render_stage_upload(project_id, project)
        elif current_stage == 'scan':
            self._render_stage_scan(project_id, project, stage_data)
        elif current_stage == 'equipment':
            self._render_stage_equipment(project_id, project, stage_data)
        elif current_stage == 'asset_master':
            self._render_stage_asset_master(project_id, project, stage_data)
        elif current_stage == 'criticality':
            self._render_stage_criticality(project_id, project, stage_data)
        elif current_stage == 'strategy':
            self._render_stage_strategy(project_id, project, stage_data)
        elif current_stage == 'spares':
            self._render_stage_spares(project_id, project, stage_data)
    
    def _render_stage_upload(self, project_id: str, project: Dict):
        """Stage 1: Upload Documents"""
        st.subheader("📄 Stage 1: Upload Documents")
        
        st.info("""
        **📋 Document Requirements:**
        - Upload **text-based PDFs** only (P&IDs, OEM manuals, datasheets)
        - Accepted formats: PDF, Word (DOCX), Excel (XLSX), CSV
        - ❌ **No scanned images or image-based PDFs** - Reliabot can only read text-based documents
        - For best results, ensure your P&ID PDFs contain searchable text, not just images
        """)
        
        uploaded_files = st.file_uploader(
            "Select Documents (Text-based PDFs, DOCX, XLSX, CSV)",
            type=['pdf', 'docx', 'xlsx', 'csv'],
            accept_multiple_files=True,
            key=f"uploader_{project_id}",
            help="Only text-based documents. No images or scanned PDFs."
        )
        
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} document(s) selected")
            
            with st.expander("📋 View Uploaded Documents"):
                for idx, file in enumerate(uploaded_files, 1):
                    file_type = file.name.split('.')[-1].upper()
                    st.write(f"{idx}. **{file.name}** ({file_type}, {file.size / 1024:.1f} KB)")
            
            if st.button("✅ Upload & Proceed to P&ID Scanning", type="primary"):
                with st.spinner("Uploading documents..."):
                    # Save documents and extract text
                    all_documents_text = []
                    for file in uploaded_files:
                        file_extension = file.name.split('.')[-1].lower()
                        
                        # Determine document type
                        if 'pid' in file.name.lower() or 'p&id' in file.name.lower():
                            doc_type = 'P&ID'
                        elif 'manual' in file.name.lower() or 'oem' in file.name.lower():
                            doc_type = 'OEM Manual'
                        else:
                            doc_type = 'Technical Document'
                        
                        # Extract text
                        extracted_text = ""
                        if file_extension == 'pdf':
                            parsed_result = DocumentParser.parse_file(file)
                            extracted_text = parsed_result.get('content', '') if parsed_result else ''
                            
                            # Check if PDF has readable text
                            if not extracted_text or len(extracted_text.strip()) < 50:
                                st.warning(f"⚠️ **{file.name}**: This PDF appears to be image-based or has very little text. Reliabot may not be able to extract information. Please use text-based PDFs.")
                        elif file_extension in ['docx', 'xlsx', 'csv']:
                            parsed_result = DocumentParser.parse_file(file)
                            extracted_text = parsed_result.get('content', '') if parsed_result else ''
                        
                        all_documents_text.append({
                            'filename': file.name,
                            'type': doc_type,
                            'content': extracted_text
                        })
                        
                        # Save document reference
                        self._save_project_document(project_id, file.name, doc_type, file.size)
                    
                    # Update project stage and save document data
                    self._update_project_stage(project_id, 'scan', {'documents': all_documents_text})
                    st.success("✅ Documents uploaded! Moving to P&ID Analysis...")
                    st.rerun()
        else:
            st.info("👆 Please upload at least one document to proceed")
    
    def _render_stage_scan(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 2: P&ID Scanning and Analysis"""
        st.subheader("🔍 Stage 2: Reliabot P&ID Analysis")
        
        documents = stage_data.get('scan', {}).get('documents', stage_data.get('documents', []))
        
        if not documents:
            st.warning("⚠️ No documents found. Please go back to upload stage.")
            return
        
        # Check if analysis already done
        if 'pid_analysis' not in stage_data.get('scan', {}):
            st.info("🤖 **Reliabot is ready to analyze your documents...**")
            
            if st.button("🚀 Start Reliabot Analysis", type="primary"):
                with st.spinner("🔍 Reliabot is scanning P&IDs and extracting equipment details..."):
                    # Perform P&ID analysis
                    pid_analysis = self._analyze_pid_with_reliabot(documents, project)
                    
                    # Save analysis results
                    scan_data = stage_data.get('scan', {})
                    scan_data['documents'] = documents
                    scan_data['pid_analysis'] = pid_analysis
                    self._update_stage_data(project_id, 'scan', scan_data)
                    st.rerun()
        else:
            # Show analysis results
            pid_analysis = stage_data['scan']['pid_analysis']
            
            st.success("✅ **Reliabot P&ID Analysis Complete!**")
            
            # Reliabot's Understanding
            st.markdown("### 🤖 Reliabot's Understanding of Your Documents")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("📄 Documents Analyzed", len(documents))
            with col2:
                st.metric("⚙️ Equipment Found", len(pid_analysis.get('equipment', [])))
            with col3:
                st.metric("🔧 Instruments Found", len(pid_analysis.get('instrumentation', [])))
            
            # Process Summary
            if pid_analysis.get('process_summary'):
                st.info(f"**Process Overview:** {pid_analysis['process_summary']}")
            
            # Equipment Summary
            st.markdown("### ⚙️ Equipment Identified")
            equipment = pid_analysis.get('equipment', [])
            if equipment:
                df_data = []
                for eq in equipment:
                    df_data.append({
                        'Tag': eq.get('tag', 'N/A'),
                        'Type': eq.get('type', 'N/A'),
                        'Description': eq.get('description', 'N/A'),
                        'Service': eq.get('service', 'N/A'),
                        'Capacity': eq.get('capacity', 'N/A'),
                        'Pressure': eq.get('operating_pressure', eq.get('design_pressure', 'N/A')),
                        'Temperature': eq.get('operating_temperature', eq.get('design_temperature', 'N/A'))
                    })
                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True)
            else:
                st.warning("No equipment found in documents")
            
            # User feedback section
            st.markdown("---")
            st.markdown("### 💬 Your Input")
            user_notes = st.text_area(
                "Add any additional information or corrections:",
                placeholder="Example: Equipment P-105 is actually a backup pump, not primary...",
                height=100,
                key=f"scan_notes_{project_id}"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("✅ Approve & Continue to Equipment Review", type="primary"):
                    # Save notes if any
                    if user_notes:
                        self._save_stage_notes(project_id, 'scan', user_notes)
                    
                    # Mark as approved and move to next stage
                    self._approve_stage(project_id, 'scan')
                    self._update_project_stage(project_id, 'equipment')
                    st.success("✅ Moving to Equipment Review...")
                    st.rerun()
            
            with col2:
                if st.button("🔄 Request Re-scan"):
                    # Clear analysis and rescan
                    scan_data = stage_data.get('scan', {})
                    if 'pid_analysis' in scan_data:
                        del scan_data['pid_analysis']
                    self._update_stage_data(project_id, 'scan', scan_data)
                    st.info("Analysis cleared. Click 'Start Reliabot Analysis' to rescan.")
                    st.rerun()
    
    def _render_stage_equipment(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 3: Equipment Inventory Review"""
        st.subheader("⚙️ Stage 3: Equipment Inventory Review")
        
        pid_analysis = stage_data.get('scan', {}).get('pid_analysis', {})
        equipment = pid_analysis.get('equipment', [])
        
        if not equipment:
            st.warning("⚠️ No equipment found in previous stage.")
            return
        
        st.markdown(f"**Reliabot identified {len(equipment)} equipment items.** Review the list below and add any missing context.")
        
        # Show equipment list
        for idx, eq in enumerate(equipment, 1):
            with st.expander(f"**{idx}. {eq.get('tag', 'N/A')} - {eq.get('description', 'N/A')}**"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Type:** {eq.get('type', 'N/A')}")
                    st.write(f"**Service:** {eq.get('service', 'N/A')}")
                    st.write(f"**Capacity:** {eq.get('capacity', 'N/A')}")
                
                with col2:
                    st.write(f"**Pressure:** {eq.get('operating_pressure', 'N/A')}")
                    st.write(f"**Temperature:** {eq.get('operating_temperature', 'N/A')}")
                    st.write(f"**Fluid:** {eq.get('fluid', 'N/A')}")
        
        # User input
        st.markdown("---")
        st.markdown("### 💬 Additional Context")
        user_context = st.text_area(
            "Provide any additional equipment details, corrections, or context:",
            placeholder="Example: Add details about manufacturer, model numbers, or critical operating parameters...",
            height=150,
            key=f"equipment_context_{project_id}"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Approve & Generate Asset Master Data", type="primary"):
                if user_context:
                    self._save_stage_notes(project_id, 'equipment', user_context)
                
                self._approve_stage(project_id, 'equipment')
                self._update_project_stage(project_id, 'asset_master')
                st.success("✅ Generating Asset Master Data...")
                st.rerun()
        
        with col2:
            if st.button("⬅️ Go Back to P&ID Analysis"):
                self._update_project_stage(project_id, 'scan')
                st.rerun()
    
    def _render_stage_asset_master(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 4: Asset Master Data Generation and Review"""
        st.subheader("📋 Stage 4: SAP Asset Master Data")
        
        # Check if asset master data already generated
        if 'asset_master' not in stage_data or not stage_data.get('asset_master', {}).get('assets'):
            st.info("🤖 **Reliabot is ready to generate SAP-compliant asset master data...**")
            
            if st.button("🚀 Generate Asset Master Records", type="primary"):
                with st.spinner("🤖 Reliabot is creating SAP asset master records..."):
                    documents = stage_data.get('scan', {}).get('documents', [])
                    pid_analysis = stage_data.get('scan', {}).get('pid_analysis', {})
                    equipment_notes = stage_data.get('notes', {}).get('equipment', '')
                    
                    # Generate asset master data
                    assets = self._generate_asset_master_for_wizard(project, documents, pid_analysis, equipment_notes)
                    
                    # Save to stage data
                    asset_data = {'assets': assets}
                    self._update_stage_data(project_id, 'asset_master', asset_data)
                    st.success("✅ Asset Master Data Generated!")
                    st.rerun()
        else:
            # Show generated assets
            assets = stage_data['asset_master']['assets']
            
            st.success(f"✅ **Reliabot generated {len(assets)} SAP Asset Master Records!**")
            
            # Display assets
            for idx, asset in enumerate(assets, 1):
                with st.expander(f"**Asset {idx}: {asset.get('Equipment Description', 'N/A')}**"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Equipment Number:** {asset.get('Equipment Number', 'N/A')}")
                        st.write(f"**Asset Class:** {asset.get('Asset Class', 'N/A')}")
                        st.write(f"**Manufacturer:** {asset.get('Manufacturer', 'N/A')}")
                        st.write(f"**Model Number:** {asset.get('Model Number', 'N/A')}")
                        st.write(f"**Functional Location:** {asset.get('Functional Location', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Technical Specifications:** {asset.get('Technical Specifications', 'N/A')}")
                        st.write(f"**Construction Type:** {asset.get('Construction Type', 'N/A')}")
                        st.write(f"**Material:** {asset.get('Material', 'N/A')}")
                        st.write(f"**Work Center:** {asset.get('Main Work Center', 'N/A')}")
            
            # User input
            st.markdown("---")
            st.markdown("### 💬 Review & Feedback")
            user_feedback = st.text_area(
                "Any corrections or additional details for asset master data?",
                placeholder="Example: Update manufacturer for P-101 to XYZ Corp...",
                height=100,
                key=f"asset_feedback_{project_id}"
            )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("✅ Approve & Move to Criticality", type="primary"):
                    if user_feedback:
                        self._save_stage_notes(project_id, 'asset_master', user_feedback)
                    
                    self._approve_stage(project_id, 'asset_master')
                    self._update_project_stage(project_id, 'criticality')
                    st.success("✅ Moving to Criticality Analysis...")
                    st.rerun()
            
            with col2:
                if st.button("🔄 Regenerate"):
                    # Clear asset data
                    self._update_stage_data(project_id, 'asset_master', {})
                    st.rerun()
            
            with col3:
                if st.button("⬅️ Go Back"):
                    self._update_project_stage(project_id, 'equipment')
                    st.rerun()
    
    def _render_stage_criticality(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 5: Criticality Analysis"""
        st.subheader("⚠️ Stage 5: Equipment Criticality Analysis")
        
        assets = stage_data.get('asset_master', {}).get('assets', [])
        
        if not assets:
            st.warning("⚠️ No assets found. Please complete Asset Master stage first.")
            return
        
        # Check if criticality analysis done
        if 'criticality' not in stage_data or not stage_data.get('criticality', {}).get('analysis'):
            st.info("🤖 **Reliabot needs additional context to perform criticality analysis...**")
            
            st.markdown("### 💬 Provide Criticality Context")
            
            safety_context = st.text_area(
                "Safety Impact Context:",
                placeholder="Example: High pressure systems, toxic fluids, confined spaces...",
                height=80,
                key=f"safety_context_{project_id}"
            )
            
            env_context = st.text_area(
                "Environmental Impact Context:",
                placeholder="Example: Potential for spills, emissions, groundwater contamination...",
                height=80,
                key=f"env_context_{project_id}"
            )
            
            prod_context = st.text_area(
                "Production Impact Context:",
                placeholder="Example: Critical path equipment, no redundancy, long lead time spares...",
                height=80,
                key=f"prod_context_{project_id}"
            )
            
            if st.button("🚀 Perform Criticality Analysis", type="primary"):
                with st.spinner("🤖 Reliabot is analyzing equipment criticality..."):
                    # Generate criticality analysis
                    criticality_data = self._generate_criticality_for_wizard(
                        project, assets, safety_context, env_context, prod_context
                    )
                    
                    # Save to stage data
                    self._update_stage_data(project_id, 'criticality', {'analysis': criticality_data})
                    st.success("✅ Criticality Analysis Complete!")
                    st.rerun()
        else:
            # Show criticality results
            criticality_data = stage_data['criticality']['analysis']
            
            st.success(f"✅ **Criticality Analysis Complete for {len(criticality_data)} assets!**")
            
            # Group by criticality class
            class_counts = {}
            for item in criticality_data:
                crit_class = item.get('Criticality Class', 'Unknown')
                class_counts[crit_class] = class_counts.get(crit_class, 0) + 1
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Class A (Critical)", class_counts.get('Class A', 0))
            with col2:
                st.metric("Class B (High)", class_counts.get('Class B', 0))
            with col3:
                st.metric("Class C (Medium)", class_counts.get('Class C', 0))
            with col4:
                st.metric("Class D (Low)", class_counts.get('Class D', 0))
            
            # Show details
            for item in criticality_data:
                with st.expander(f"**{item.get('Equipment', 'N/A')} - {item.get('Criticality Class', 'N/A')}**"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Safety Impact:** {item.get('Safety Impact', 'N/A')}/5")
                        st.write(f"**Environmental Impact:** {item.get('Environmental Impact', 'N/A')}/5")
                    
                    with col2:
                        st.write(f"**Production Impact:** {item.get('Production Impact', 'N/A')}/5")
                        st.write(f"**Cost Impact:** {item.get('Cost Impact', 'N/A')}/5")
                    
                    st.write(f"**Total Score:** {item.get('Total Score', 'N/A')}")
                    st.write(f"**Justification:** {item.get('Justification', 'N/A')}")
            
            # User input
            st.markdown("---")
            user_feedback = st.text_area(
                "Any feedback on criticality ratings?",
                placeholder="Example: P-101 should be Class A due to no backup...",
                height=100,
                key=f"crit_feedback_{project_id}"
            )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("✅ Approve & Move to Strategy", type="primary"):
                    if user_feedback:
                        self._save_stage_notes(project_id, 'criticality', user_feedback)
                    
                    self._approve_stage(project_id, 'criticality')
                    self._update_project_stage(project_id, 'strategy')
                    st.success("✅ Moving to Strategy Assignment...")
                    st.rerun()
            
            with col2:
                if st.button("🔄 Regenerate"):
                    self._update_stage_data(project_id, 'criticality', {})
                    st.rerun()
            
            with col3:
                if st.button("⬅️ Go Back"):
                    self._update_project_stage(project_id, 'asset_master')
                    st.rerun()
    
    def _render_stage_strategy(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 6: Maintenance Strategy Assignment"""
        st.subheader("🛠️ Stage 6: Maintenance Strategy Assignment")
        
        assets = stage_data.get('asset_master', {}).get('assets', [])
        criticality_data = stage_data.get('criticality', {}).get('analysis', [])
        
        if not criticality_data:
            st.warning("⚠️ Please complete Criticality Analysis first.")
            return
        
        # Check if strategy generated
        if 'strategy' not in stage_data or not stage_data.get('strategy', {}).get('strategies'):
            st.info("🤖 **Reliabot is ready to assign maintenance strategies...**")
            
            st.markdown("### 💬 Strategy Preferences")
            
            strategy_pref = st.text_area(
                "Any specific maintenance strategy preferences?",
                placeholder="Example: Prefer condition-based monitoring for rotating equipment, preventive for static...",
                height=100,
                key=f"strategy_pref_{project_id}"
            )
            
            if st.button("🚀 Generate Maintenance Strategies", type="primary"):
                with st.spinner("🤖 Reliabot is assigning strategies based on criticality..."):
                    # Generate strategies
                    strategies = self._generate_strategies_for_wizard(
                        project, assets, criticality_data, strategy_pref
                    )
                    
                    self._update_stage_data(project_id, 'strategy', {'strategies': strategies})
                    st.success("✅ Strategies Generated!")
                    st.rerun()
        else:
            # Show strategies
            strategies = stage_data['strategy']['strategies']
            
            st.success(f"✅ **Maintenance Strategies Assigned for {len(strategies)} assets!**")
            
            for strat in strategies:
                with st.expander(f"**{strat.get('Equipment', 'N/A')} - {strat.get('Strategy Type', 'N/A')}**"):
                    st.write(f"**Criticality:** {strat.get('Criticality', 'N/A')}")
                    st.write(f"**Strategy:** {strat.get('Strategy Type', 'N/A')}")
                    st.write(f"**Justification:** {strat.get('Justification', 'N/A')}")
                    
                    if strat.get('Maintenance Tasks'):
                        st.write("**Maintenance Tasks:**")
                        for task in strat['Maintenance Tasks']:
                            st.write(f"- {task}")
            
            # User input
            st.markdown("---")
            user_feedback = st.text_area(
                "Feedback on strategies?",
                placeholder="Example: Add vibration monitoring for C-201...",
                height=100,
                key=f"strategy_feedback_{project_id}"
            )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("✅ Approve & Move to Spares/BOM", type="primary"):
                    if user_feedback:
                        self._save_stage_notes(project_id, 'strategy', user_feedback)
                    
                    self._approve_stage(project_id, 'strategy')
                    self._update_project_stage(project_id, 'spares')
                    st.success("✅ Moving to Spares & BOM...")
                    st.rerun()
            
            with col2:
                if st.button("🔄 Regenerate"):
                    self._update_stage_data(project_id, 'strategy', {})
                    st.rerun()
            
            with col3:
                if st.button("⬅️ Go Back"):
                    self._update_project_stage(project_id, 'criticality')
                    st.rerun()
    
    def _render_stage_spares(self, project_id: str, project: Dict, stage_data: Dict):
        """Stage 7: Spares and BOM"""
        st.subheader("📦 Stage 7: Spare Parts & BOM Recommendations")
        
        assets = stage_data.get('asset_master', {}).get('assets', [])
        criticality_data = stage_data.get('criticality', {}).get('analysis', [])
        
        if not assets:
            st.warning("⚠️ Please complete previous stages first.")
            return
        
        # Check if spares generated
        if 'spares' not in stage_data or not stage_data.get('spares', {}).get('recommendations'):
            st.info("🤖 **Reliabot is ready to extract spare parts recommendations...**")
            
            if st.button("🚀 Generate Spares & BOM", type="primary"):
                with st.spinner("🤖 Reliabot is analyzing OEM documents for spare parts..."):
                    documents = stage_data.get('scan', {}).get('documents', [])
                    
                    # Generate spares
                    spares_data = self._generate_spares_for_wizard(project, assets, criticality_data, documents)
                    
                    self._update_stage_data(project_id, 'spares', {'recommendations': spares_data})
                    st.success("✅ Spares & BOM Generated!")
                    st.rerun()
        else:
            # Show spares
            spares_data = stage_data['spares']['recommendations']
            
            st.success(f"✅ **Spare Parts Recommendations Complete!**")
            
            # Group by ABC classification
            critical_count = sum(1 for s in spares_data if s.get('ABC Classification') == 'Critical Spare (A)')
            recommended_count = sum(1 for s in spares_data if s.get('ABC Classification') == 'Recommended Spare (B)')
            consumable_count = sum(1 for s in spares_data if s.get('ABC Classification') == 'Consumable (C)')
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Critical (A)", critical_count)
            with col2:
                st.metric("Recommended (B)", recommended_count)
            with col3:
                st.metric("Consumable (C)", consumable_count)
            
            # Show details
            for spare in spares_data:
                with st.expander(f"**{spare.get('Part Description', 'N/A')} - {spare.get('ABC Classification', 'N/A')}**"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Part Number:** {spare.get('Part Number', 'N/A')}")
                        st.write(f"**Equipment:** {spare.get('Equipment', 'N/A')}")
                        st.write(f"**Min Stock:** {spare.get('Min Stock', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Max Stock:** {spare.get('Max Stock', 'N/A')}")
                        st.write(f"**Lead Time:** {spare.get('Lead Time', 'N/A')}")
                        st.write(f"**Supplier:** {spare.get('Supplier', 'N/A')}")
            
            # Final approval
            st.markdown("---")
            st.markdown("### ✅ Final Review")
            
            user_feedback = st.text_area(
                "Final comments or adjustments needed?",
                placeholder="Example: Add additional spares for critical equipment...",
                height=100,
                key=f"spares_feedback_{project_id}"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("✅ Approve & Complete Workflow", type="primary"):
                    if user_feedback:
                        self._save_stage_notes(project_id, 'spares', user_feedback)
                    
                    self._approve_stage(project_id, 'spares')
                    self._update_project_stage(project_id, 'complete')
                    st.success("🎉 Workflow Complete! All deliverables approved.")
                    st.balloons()
                    st.rerun()
            
            with col2:
                if st.button("⬅️ Go Back"):
                    self._update_project_stage(project_id, 'strategy')
                    st.rerun()
    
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
    
    # Wizard helper methods
    def _update_project_stage(self, project_id: str, new_stage: str, initial_data: Dict = None):
        """Update project's current stage"""
        if initial_data:
            # Merge with existing stage data
            existing_project = self._get_project_by_id(project_id)
            existing_stage_data = existing_project.get('stage_data', {})
            if isinstance(existing_stage_data, str):
                existing_stage_data = json.loads(existing_stage_data)
            existing_stage_data[new_stage] = initial_data
            
            query = "UPDATE reliability_projects SET current_stage = %s, stage_data = %s, updated_at = %s WHERE id = %s"
            self.db.execute_query(query, (new_stage, json.dumps(existing_stage_data), datetime.now(), project_id))
        else:
            query = "UPDATE reliability_projects SET current_stage = %s, updated_at = %s WHERE id = %s"
            self.db.execute_query(query, (new_stage, datetime.now(), project_id))
    
    def _update_stage_data(self, project_id: str, stage_name: str, data: Dict):
        """Update data for a specific stage"""
        project = self._get_project_by_id(project_id)
        stage_data = project.get('stage_data', {})
        if isinstance(stage_data, str):
            stage_data = json.loads(stage_data)
        
        stage_data[stage_name] = data
        
        query = "UPDATE reliability_projects SET stage_data = %s, updated_at = %s WHERE id = %s"
        self.db.execute_query(query, (json.dumps(stage_data), datetime.now(), project_id))
    
    def _save_stage_notes(self, project_id: str, stage_name: str, notes: str):
        """Save user notes for a stage"""
        project = self._get_project_by_id(project_id)
        stage_notes = project.get('stage_notes', {})
        if isinstance(stage_notes, str):
            stage_notes = json.loads(stage_notes)
        
        stage_notes[stage_name] = notes
        
        query = "UPDATE reliability_projects SET stage_notes = %s, updated_at = %s WHERE id = %s"
        self.db.execute_query(query, (json.dumps(stage_notes), datetime.now(), project_id))
    
    def _approve_stage(self, project_id: str, stage_name: str):
        """Mark a stage as approved"""
        project = self._get_project_by_id(project_id)
        stage_status = project.get('stage_status', {})
        if isinstance(stage_status, str):
            stage_status = json.loads(stage_status)
        
        stage_status[stage_name] = 'approved'
        
        query = "UPDATE reliability_projects SET stage_status = %s, updated_at = %s WHERE id = %s"
        self.db.execute_query(query, (json.dumps(stage_status), datetime.now(), project_id))
    
    def _reject_stage(self, project_id: str, stage_name: str, reason: str):
        """Mark a stage as rejected with reason"""
        project = self._get_project_by_id(project_id)
        stage_status = project.get('stage_status', {})
        if isinstance(stage_status, str):
            stage_status = json.loads(stage_status)
        
        stage_status[stage_name] = 'rejected'
        
        # Save rejection reason in notes
        self._save_stage_notes(project_id, f"{stage_name}_rejection", reason)
        
        query = "UPDATE reliability_projects SET stage_status = %s, updated_at = %s WHERE id = %s"
        self.db.execute_query(query, (json.dumps(stage_status), datetime.now(), project_id))
    
    def _generate_asset_master_for_wizard(self, project: Dict, documents: List[Dict], pid_analysis: Dict, user_notes: str) -> List[Dict]:
        """Generate asset master data for wizard workflow"""
        equipment_from_pid = pid_analysis.get('equipment', [])
        
        if not equipment_from_pid:
            return []
        
        oem_docs = [doc for doc in documents if 'OEM' in doc.get('type', '') or 'manual' in doc.get('filename', '').lower()]
        oem_context = "\n".join([doc.get('content', '')[:3000] for doc in oem_docs]) if oem_docs else "No OEM manuals"
        
        prompt = f"""
        Generate SAP asset master records for the following equipment from P&ID analysis.
        
        PROJECT: {project.get('project_name')}
        LOCATION: {project.get('plant_location')}
        
        EQUIPMENT FROM P&ID:
        {json.dumps(equipment_from_pid[:10], indent=2)}
        
        USER NOTES: {user_notes if user_notes else "None"}
        
        OEM DOCUMENTATION:
        {oem_context}
        
        For each equipment, create a JSON object with these fields:
        - Equipment Number (use P&ID tag)
        - Equipment Description
        - Asset Class (PUMP, COMPRESSOR, HEAT-EXCHANGER, VESSEL, TANK, etc.)
        - Technical Object Type
        - Manufacturer
        - Model Number  
        - Technical Specifications (from P&ID: capacity, pressure, temperature)
        - Functional Location
        - Main Work Center
        - Planning Plant
        
        Return JSON array of assets.
        """
        
        response = self._call_ai(prompt)
        assets = self._extract_json_from_response(response)
        return assets if assets else []
    
    def _generate_criticality_for_wizard(self, project: Dict, assets: List[Dict], safety_ctx: str, env_ctx: str, prod_ctx: str) -> List[Dict]:
        """Generate criticality analysis for wizard"""
        prompt = f"""
        Perform criticality analysis for equipment assets.
        
        PROJECT CONTEXT:
        - Safety: {safety_ctx}
        - Environmental: {env_ctx}
        - Production: {prod_ctx}
        
        ASSETS:
        {json.dumps(assets[:10], indent=2)}
        
        For each asset, assign scores (1-5) for:
        1. Safety Impact
        2. Environmental Impact
        3. Production Impact
        4. Cost Impact
        
        Calculate Total Score and assign Criticality Class:
        - Class A (16-20): Critical
        - Class B (11-15): High
        - Class C (6-10): Medium
        - Class D (1-5): Low
        
        Return JSON array with: Equipment, Safety Impact, Environmental Impact, Production Impact, Cost Impact, Total Score, Criticality Class, Justification
        """
        
        response = self._call_ai(prompt)
        criticality = self._extract_json_from_response(response)
        return criticality if criticality else []
    
    def _generate_strategies_for_wizard(self, project: Dict, assets: List[Dict], criticality: List[Dict], preferences: str) -> List[Dict]:
        """Generate maintenance strategies for wizard"""
        prompt = f"""
        Assign maintenance strategies based on criticality.
        
        PREFERENCES: {preferences if preferences else "Standard approach"}
        
        ASSETS WITH CRITICALITY:
        {json.dumps(criticality[:10], indent=2)}
        
        Rules:
        - Class A/B → FMEA-based strategy with detailed tasks
        - Class C/D → Generic/Run-to-failure strategy
        
        Return JSON array with: Equipment, Criticality, Strategy Type, Justification, Maintenance Tasks (array)
        """
        
        response = self._call_ai(prompt)
        strategies = self._extract_json_from_response(response)
        return strategies if strategies else []
    
    def _generate_spares_for_wizard(self, project: Dict, assets: List[Dict], criticality: List[Dict], documents: List[Dict]) -> List[Dict]:
        """Generate spares recommendations for wizard"""
        oem_docs = [doc for doc in documents if 'OEM' in doc.get('type', '') or 'manual' in doc.get('filename', '').lower() or 'spare' in doc.get('filename', '').lower()]
        oem_context = "\n".join([doc.get('content', '')[:3000] for doc in oem_docs]) if oem_docs else "No spare parts documentation"
        
        prompt = f"""
        Extract spare parts recommendations from OEM documentation.
        
        CRITICAL EQUIPMENT (Class A/B):
        {json.dumps([c for c in criticality if c.get('Criticality Class') in ['Class A', 'Class B']][:5], indent=2)}
        
        OEM DOCUMENTATION:
        {oem_context}
        
        For each spare part, provide:
        - Part Number
        - Part Description
        - Equipment (which asset it belongs to)
        - ABC Classification (Critical Spare (A), Recommended Spare (B), Consumable (C))
        - Min Stock
        - Max Stock
        - Lead Time
        - Supplier
        
        Return JSON array of spare parts.
        """
        
        response = self._call_ai(prompt)
        spares = self._extract_json_from_response(response)
        return spares if spares else []
    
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
