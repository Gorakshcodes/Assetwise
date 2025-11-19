import streamlit as st
import pandas as pd
import json
from datetime import datetime
from typing import Dict, List, Any
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
from modules.document_parser import DocumentParser
from modules.pdf_generator import PDFReportGenerator

class EnhancedFMEAGenerator:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Enhanced FMEA Generator interface"""
        st.title("⚠️ Enhanced FMEA Generator")
        st.markdown("Comprehensive Failure Mode and Effects Analysis with AI assistance and approval workflow")
        
        # Check for auto-fill data from Reliabot
        if 'autofill_payloads' in st.session_state and 'fmea' in st.session_state.autofill_payloads:
            payload = st.session_state.autofill_payloads['fmea']
            
            # Show auto-fill banner
            with st.container():
                st.success("🤖 **Auto-fill Available from Reliabot!**")
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    st.caption(f"📅 Extracted: {payload.get('timestamp', 'Unknown')[:19]}")
                    st.caption(f"📊 Source: {payload.get('source', 'Reliabot')}")
                
                with col2:
                    if st.button("👁️ Preview Data", key="preview_autofill_fmea"):
                        st.session_state.show_fmea_preview = True
                
                with col3:
                    if st.button("✅ Apply Auto-fill", key="apply_autofill_fmea"):
                        self._apply_autofill_data(payload['data'])
                        st.session_state.fmea_step = 'manual_fmea'
                        st.success("✅ Data auto-filled! Review and edit as needed.")
                        st.rerun()
                
                # Show preview if requested
                if st.session_state.get('show_fmea_preview', False):
                    with st.expander("📋 Preview Extracted Data", expanded=True):
                        data = payload.get('data', {})
                        st.json(data)
                        
                        if st.button("❌ Close Preview"):
                            st.session_state.show_fmea_preview = False
                            st.rerun()
                
                # Dismiss button
                if st.button("🗑️ Dismiss Auto-fill", key="dismiss_autofill_fmea"):
                    if 'fmea' in st.session_state.autofill_payloads:
                        del st.session_state.autofill_payloads['fmea']
                    st.rerun()
                
                st.markdown("---")
        
        # Initialize session state for FMEA process
        if 'fmea_step' not in st.session_state:
            st.session_state.fmea_step = 'mode_selection'
        if 'fmea_primary_details' not in st.session_state:
            st.session_state.fmea_primary_details = {}
        if 'fmea_items' not in st.session_state:
            st.session_state.fmea_items = []
        
        # Mode selection
        if st.session_state.fmea_step == 'mode_selection':
            self._render_mode_selection()
        elif st.session_state.fmea_step == 'primary_details':
            self._render_primary_details_form()
        elif st.session_state.fmea_step == 'manual_fmea':
            self._render_manual_fmea()
        elif st.session_state.fmea_step == 'ai_assisted_fmea':
            self._render_ai_assisted_fmea()
        elif st.session_state.fmea_step == 'fmea_repository':
            self._render_fmea_repository()
        elif st.session_state.fmea_step == 'approval_workflow':
            self._render_approval_workflow()
    
    def _render_mode_selection(self):
        """Render FMEA mode selection"""
        st.subheader("Select FMEA Mode")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📝 Manual FMEA Entry", use_container_width=True):
                st.session_state.fmea_step = 'primary_details'
                st.session_state.fmea_mode = 'manual'
                st.rerun()
            st.markdown("Complete FMEA manually with full control over all fields")
        
        with col2:
            if st.button("🤖 AI-Assisted FMEA", use_container_width=True):
                st.session_state.fmea_step = 'primary_details'
                st.session_state.fmea_mode = 'ai_assisted'
                st.rerun()
            st.markdown("Get AI assistance for failure modes, effects, and RPN calculations")
        
        with col3:
            if st.button("📊 FMEA Repository", use_container_width=True):
                st.session_state.fmea_step = 'fmea_repository'
                st.rerun()
            st.markdown("View, search, and manage existing FMEAs")
        
        # Reset button
        st.markdown("---")
        if st.button("🔄 Reset Workflow"):
            for key in list(st.session_state.keys()):
                if str(key).startswith('fmea_'):
                    del st.session_state[key]
            st.rerun()
    
    def _apply_autofill_data(self, data: Dict[str, Any]):
        """Apply auto-fill data from Reliabot to FMEA form"""
        try:
            # Map payload fields to form fields (overwrite existing values including empty strings)
            # Equipment details from payload
            if 'equipment_name' in data:
                st.session_state.fmea_primary_details['equipment_tag'] = data['equipment_name']
                # Also use equipment_name for FMEA title if not provided
                if 'fmea_title' not in data:
                    st.session_state.fmea_primary_details['fmea_title'] = f"FMEA - {data['equipment_name']}"
            
            if 'equipment_description' in data:
                st.session_state.fmea_primary_details['equipment_description'] = data['equipment_description']
            
            if 'fmea_title' in data:
                st.session_state.fmea_primary_details['fmea_title'] = data['fmea_title']
            
            # Set smart defaults for required fields (ALWAYS overwrite empty values)
            # Plant: default if not provided or empty
            if not st.session_state.fmea_primary_details.get('plant', '').strip():
                st.session_state.fmea_primary_details['plant'] = 'Auto-filled from Reliabot'
            
            # Functional Location: default if not provided or empty
            if not st.session_state.fmea_primary_details.get('functional_location', '').strip():
                st.session_state.fmea_primary_details['functional_location'] = 'To be determined'
            
            # Equipment Class: infer from equipment name if possible
            # Valid options: ["", "Centrifugal pump", "Motor", "Compressor", "Turbine", "Transmitter"]
            if 'equipment_name' in data and not st.session_state.fmea_primary_details.get('equipment_class'):
                equipment_lower = data['equipment_name'].lower()
                if 'pump' in equipment_lower and 'centrifugal' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Centrifugal pump'
                elif 'pump' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Centrifugal pump'
                elif 'motor' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Motor'
                elif 'compressor' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Compressor'
                elif 'turbine' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Turbine'
                elif 'transmitter' in equipment_lower:
                    st.session_state.fmea_primary_details['equipment_class'] = 'Transmitter'
                else:
                    # Default to Centrifugal pump if unclear
                    st.session_state.fmea_primary_details['equipment_class'] = 'Centrifugal pump'
            
            # Production loss: default value
            if not st.session_state.fmea_primary_details.get('production_loss'):
                st.session_state.fmea_primary_details['production_loss'] = 1000
            
            # Analyst details: default if not provided or empty
            if not st.session_state.fmea_primary_details.get('analyst_name', '').strip():
                st.session_state.fmea_primary_details['analyst_name'] = 'Reliabot Assistant'
            
            if not st.session_state.fmea_primary_details.get('analysis_date'):
                st.session_state.fmea_primary_details['analysis_date'] = datetime.now().strftime('%Y-%m-%d')
            
            # Extract FMEA items
            if 'fmea_items' in data and isinstance(data['fmea_items'], list):
                st.session_state.fmea_items = []
                
                for item in data['fmea_items']:
                    fmea_item = {
                        'failure_mode': item.get('failure_mode', ''),
                        'cause': item.get('cause', ''),
                        'effect': item.get('effect', ''),
                        'severity': int(item.get('severity', 5)),
                        'occurrence': int(item.get('occurrence', 5)),
                        'detection': int(item.get('detection', 5)),
                        'current_controls': item.get('current_controls', ''),
                        'recommended_actions': item.get('recommended_actions', '')
                    }
                    # Calculate RPN
                    fmea_item['rpn'] = fmea_item['severity'] * fmea_item['occurrence'] * fmea_item['detection']
                    
                    st.session_state.fmea_items.append(fmea_item)
            
            # Set mode to manual for review
            st.session_state.fmea_mode = 'manual'
            
            # Trigger rerun to refresh form with new values
            st.rerun()
            
        except Exception as e:
            st.error(f"Error applying auto-fill data: {str(e)}")
    
    def _render_primary_details_form(self):
        """Render primary details collection form"""
        st.subheader("📋 Primary FMEA Details")
        st.markdown("Please provide the essential information before proceeding to the main FMEA analysis.")
        
        with st.form("primary_details_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                plant = st.text_input(
                    "Plant *", 
                    value=st.session_state.fmea_primary_details.get('plant', ''),
                    placeholder="e.g., Refinery Unit 1"
                )
                
                functional_location = st.text_input(
                    "Functional Location *", 
                    value=st.session_state.fmea_primary_details.get('functional_location', ''),
                    placeholder="e.g., Process Area 100"
                )
                
                equipment_tag = st.text_input(
                    "Equipment Tag *", 
                    value=st.session_state.fmea_primary_details.get('equipment_tag', ''),
                    placeholder="e.g., P-101A"
                )
            
            with col2:
                equipment_class = st.selectbox(
                    "Equipment Class *",
                    ["", "Centrifugal pump", "Motor", "Compressor", "Turbine", "Transmitter"],
                    index=0 if not st.session_state.fmea_primary_details.get('equipment_class') else 
                    ["", "Centrifugal pump", "Motor", "Compressor", "Turbine", "Transmitter"].index(st.session_state.fmea_primary_details.get('equipment_class', ''))
                )
                
                production_loss_per_hour = st.number_input(
                    "Production Loss ($/hr) *", 
                    min_value=0.0, 
                    value=float(st.session_state.fmea_primary_details.get('production_loss_per_hour', 0)),
                    placeholder="0.0"
                )
                
                average_mttr = st.number_input(
                    "Average MTTR (hours) *", 
                    min_value=0.0, 
                    value=float(st.session_state.fmea_primary_details.get('average_mttr', 0)),
                    placeholder="0.0"
                )
            
            # Additional details
            st.markdown("**Additional Information**")
            col3, col4 = st.columns(2)
            
            with col3:
                analyst_name = st.text_input(
                    "Analyst Name *", 
                    value=st.session_state.fmea_primary_details.get('analyst_name', ''),
                    placeholder="Your name"
                )
                
                analysis_date = st.date_input(
                    "Analysis Date", 
                    value=datetime.strptime(st.session_state.fmea_primary_details.get('analysis_date', datetime.now().strftime('%Y-%m-%d')), '%Y-%m-%d').date()
                )
            
            with col4:
                fmea_title = st.text_input(
                    "FMEA Title *", 
                    value=st.session_state.fmea_primary_details.get('fmea_title', ''),
                    placeholder="Descriptive title for this FMEA"
                )
                
                operating_environment = st.text_input(
                    "Operating Environment", 
                    value=st.session_state.fmea_primary_details.get('operating_environment', ''),
                    placeholder="e.g., High temperature, Corrosive"
                )
            
            # Document upload section
            st.markdown("---")
            st.markdown("**📄 Upload Failure History or Related Documents (Optional)**")
            st.markdown("Upload existing failure records, maintenance logs, or related documents. Reliabot will analyze them to extract relevant failure modes and insights.")
            
            uploaded_file = st.file_uploader(
                "Choose a file", 
                type=['txt', 'pdf', 'docx', 'doc', 'xlsx', 'xls', 'csv'],
                help="Supported formats: Text, PDF, Word, Excel, CSV"
            )
            
            submitted = st.form_submit_button("Next: Proceed to FMEA Analysis", type="primary")
            
            if submitted:
                # Validate required fields
                if not all([plant, functional_location, equipment_tag, equipment_class, analyst_name, fmea_title]):
                    st.error("Please fill in all required fields marked with *")
                else:
                    # Process uploaded document if provided
                    extracted_data = None
                    if uploaded_file is not None:
                        with st.spinner("📄 Parsing document and analyzing failure history..."):
                            parsed_doc = DocumentParser.parse_file(uploaded_file)
                            
                            if parsed_doc and parsed_doc.get('content'):
                                st.success(f"✅ Document parsed successfully: {parsed_doc.get('file_name')}")
                                
                                with st.spinner("🤖 Reliabot is analyzing the document for failure modes..."):
                                    extracted_data = DocumentParser.analyze_failure_history(
                                        content=parsed_doc['content'],
                                        ai_assistant=self.ai_assistant,
                                        equipment_class=equipment_class,
                                        context="FMEA"
                                    )
                                    
                                    if extracted_data:
                                        st.success(f"✅ Extracted {len(extracted_data.get('failure_modes', []))} failure modes from document")
                            else:
                                st.warning(f"⚠️ Could not parse document: {parsed_doc.get('error', 'Unknown error')}")
                    
                    # Store primary details
                    st.session_state.fmea_primary_details = {
                        'plant': plant,
                        'functional_location': functional_location,
                        'equipment_tag': equipment_tag,
                        'equipment_class': equipment_class,
                        'production_loss_per_hour': production_loss_per_hour,
                        'average_mttr': average_mttr,
                        'analyst_name': analyst_name,
                        'analysis_date': analysis_date.strftime('%Y-%m-%d'),
                        'fmea_title': fmea_title,
                        'operating_environment': operating_environment
                    }
                    
                    # Store extracted data for use in next step
                    if extracted_data:
                        st.session_state.fmea_extracted_data = extracted_data
                    
                    # Proceed to next step based on mode
                    if st.session_state.fmea_mode == 'manual':
                        st.session_state.fmea_step = 'manual_fmea'
                    else:
                        st.session_state.fmea_step = 'ai_assisted_fmea'
                    st.rerun()
        
        # Back button
        if st.button("← Back to Mode Selection"):
            st.session_state.fmea_step = 'mode_selection'
            st.rerun()
    
    def _render_manual_fmea(self):
        """Render manual FMEA entry interface"""
        st.subheader("📝 Manual FMEA Entry")
        
        # Display primary details
        self._display_primary_details_summary()
        
        # Display extracted failure modes if available
        if 'fmea_extracted_data' in st.session_state and st.session_state.fmea_extracted_data:
            self._display_extracted_failure_modes()
        
        # Initialize failure modes in session state
        if 'failure_modes' not in st.session_state:
            st.session_state.failure_modes = [self._get_empty_failure_mode()]
        
        st.markdown("### Failure Modes Analysis")
        
        # Add/Remove failure modes
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("➕ Add Failure Mode"):
                st.session_state.failure_modes.append(self._get_empty_failure_mode())
                st.rerun()
        
        with col2:
            if len(st.session_state.failure_modes) > 1 and st.button("➖ Remove Last"):
                st.session_state.failure_modes.pop()
                st.rerun()
        
        # Render failure modes
        for idx, fm in enumerate(st.session_state.failure_modes):
            self._render_failure_mode_form(idx, fm)
        
        # Save FMEA
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("💾 Save as Draft", type="secondary"):
                self._save_fmea('Draft')
        
        with col2:
            if st.button("✅ Save & Submit for Review", type="primary"):
                self._save_fmea('Under Review')
        
        with col3:
            if st.button("📊 Preview Excel Format"):
                self._preview_excel_export()
        
        # Navigation
        st.markdown("---")
        if st.button("← Back to Primary Details"):
            st.session_state.fmea_step = 'primary_details'
            st.rerun()
    
    def _render_failure_mode_form(self, idx: int, fm: Dict):
        """Render individual failure mode form"""
        with st.expander(f"🔧 Failure Mode {idx + 1}: {fm.get('component', 'New Failure Mode')}", expanded=True):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**Component & Failure Information**")
                
                component = st.text_input(
                    "Component", 
                    value=fm.get('component', ''), 
                    key=f"component_{idx}",
                    placeholder="e.g., Impeller, Bearing, Seal"
                )
                
                failure_mode = st.text_input(
                    "Failure Mode", 
                    value=fm.get('failure_mode', ''), 
                    key=f"failure_mode_{idx}",
                    placeholder="e.g., Excessive vibration, Leakage"
                )
                
                failure_mode_type = st.selectbox(
                    "Failure Mode Type",
                    ["", "Degraded", "Critical", "Incipient"],
                    index=0 if not fm.get('failure_mode_type') else ["", "Degraded", "Critical", "Incipient"].index(fm.get('failure_mode_type', '')),
                    key=f"failure_mode_type_{idx}"
                )
                
                failure_effect = st.text_area(
                    "Failure Effect", 
                    value=fm.get('failure_effect', ''), 
                    key=f"failure_effect_{idx}",
                    height=80,
                    placeholder="Describe the consequences of this failure"
                )
            
            with col2:
                st.markdown("**Severity & Risk Assessment**")
                
                severity_safety = st.slider(
                    "Severity (Safety)", 1, 10, 
                    value=fm.get('severity_safety', 1), 
                    key=f"severity_safety_{idx}",
                    help="1=No safety impact, 10=Catastrophic safety risk"
                )
                
                severity_environment = st.slider(
                    "Severity (Environment)", 1, 10, 
                    value=fm.get('severity_environment', 1), 
                    key=f"severity_environment_{idx}",
                    help="1=No environmental impact, 10=Major environmental damage"
                )
                
                severity_production = st.slider(
                    "Severity (Production)", 1, 10, 
                    value=fm.get('severity_production', 1), 
                    key=f"severity_production_{idx}",
                    help="1=No production impact, 10=Complete production loss"
                )
                
                # Calculate overall severity (max of the three)
                severity_overall = max(severity_safety, severity_environment, severity_production)
                st.metric("Overall Severity (SEV)", severity_overall)
                
                occurrence = st.slider(
                    "Occurrence (OCC)", 1, 10, 
                    value=fm.get('occurrence', 1), 
                    key=f"occurrence_{idx}",
                    help="1=Very unlikely, 10=Very frequent"
                )
                
                detection = st.slider(
                    "Detection (DET)", 1, 10, 
                    value=fm.get('detection', 1), 
                    key=f"detection_{idx}",
                    help="1=Very easy to detect, 10=Very difficult to detect"
                )
            
            with col3:
                st.markdown("**Causes & Tasks**")
                
                failure_cause = st.text_area(
                    "Failure Cause", 
                    value=fm.get('failure_cause', ''), 
                    key=f"failure_cause_{idx}",
                    height=80,
                    placeholder="Root causes of this failure mode"
                )
                
                # Dynamic task type list that includes Reliabot suggestions
                standard_task_types = ["", "Preventive Maintenance", "Predictive Maintenance", "Condition Monitoring", "Inspection", "Overhaul", "Replacement", "Corrective Maintenance", "Reliability Improvement"]
                current_task_type = fm.get('task_type', '')
                
                # Add the current value to the list if it's not already there (for Reliabot suggestions)
                if current_task_type and current_task_type not in standard_task_types:
                    standard_task_types.append(current_task_type)
                
                task_type_index = 0
                if current_task_type:
                    try:
                        task_type_index = standard_task_types.index(current_task_type)
                    except ValueError:
                        task_type_index = 0
                
                task_type = st.selectbox(
                    "Task Type",
                    standard_task_types,
                    index=task_type_index,
                    key=f"task_type_{idx}"
                )
                
                # Dynamic task discipline list that includes Reliabot suggestions
                standard_disciplines = ["", "Mechanical", "Electrical", "Instrumentation", "Operations", "Inspection", "Maintenance", "Engineering", "Safety", "Process"]
                current_discipline = fm.get('task_discipline', '')
                
                # Add the current value to the list if it's not already there (for Reliabot suggestions)
                if current_discipline and current_discipline not in standard_disciplines:
                    standard_disciplines.append(current_discipline)
                
                discipline_index = 0
                if current_discipline:
                    try:
                        discipline_index = standard_disciplines.index(current_discipline)
                    except ValueError:
                        discipline_index = 0
                
                task_discipline = st.selectbox(
                    "Task Discipline",
                    standard_disciplines,
                    index=discipline_index,
                    key=f"task_discipline_{idx}"
                )
                
                task_detail = st.text_area(
                    "Task Detail", 
                    value=fm.get('task_detail', ''), 
                    key=f"task_detail_{idx}",
                    height=60,
                    placeholder="Detailed task description"
                )
                
                task_frequency = st.text_input(
                    "Task Frequency", 
                    value=fm.get('task_frequency', ''), 
                    key=f"task_frequency_{idx}",
                    placeholder="e.g., Monthly, Quarterly, Annually"
                )
            
            # Calculate and display unmitigated RPN
            unmitigated_rpn = severity_overall * occurrence * detection
            
            # Color code unmitigated RPN
            if unmitigated_rpn >= 200:
                rpn_color = "🔴"
                risk_level = "HIGH RISK"
            elif unmitigated_rpn >= 100:
                rpn_color = "🟡"
                risk_level = "MEDIUM RISK"
            else:
                rpn_color = "🟢"
                risk_level = "LOW RISK"
            
            st.markdown(f"### {rpn_color} Unmitigated RPN: **{unmitigated_rpn}** ({risk_level})")
            
            # Mitigated Risk Assessment Section
            st.markdown("---")
            st.markdown("**🛡️ Mitigated Risk Assessment** (After implementing recommended tasks)")
            
            col_mit1, col_mit2 = st.columns(2)
            
            with col_mit1:
                mitigated_severity_production = st.slider(
                    "Mitigated Severity (Production)", 1, 10, 
                    value=fm.get('mitigated_severity_production', max(1, severity_production - 2)), 
                    key=f"mitigated_severity_production_{idx}",
                    help="Production impact after implementing mitigation tasks"
                )
                
                mitigated_occurrence = st.slider(
                    "Mitigated Occurrence (OCC)", 1, 10, 
                    value=fm.get('mitigated_occurrence', max(1, occurrence - 1)), 
                    key=f"mitigated_occurrence_{idx}",
                    help="Likelihood after implementing mitigation tasks"
                )
            
            with col_mit2:
                mitigated_detection = st.slider(
                    "Mitigated Detection (DET)", 1, 10, 
                    value=fm.get('mitigated_detection', max(1, detection - 1)), 
                    key=f"mitigated_detection_{idx}",
                    help="Detection difficulty after implementing monitoring/inspection tasks"
                )
                
                # Calculate mitigated overall severity (using production severity as primary for mitigation)
                mitigated_severity_overall = mitigated_severity_production
                st.metric("Mitigated Severity (SEV)", mitigated_severity_overall)
            
            # Calculate and display mitigated RPN
            mitigated_rpn = mitigated_severity_overall * mitigated_occurrence * mitigated_detection
            
            # Color code mitigated RPN
            if mitigated_rpn >= 200:
                mit_rpn_color = "🔴"
                mit_risk_level = "HIGH RISK"
            elif mitigated_rpn >= 100:
                mit_rpn_color = "🟡"
                mit_risk_level = "MEDIUM RISK"
            else:
                mit_rpn_color = "🟢"
                mit_risk_level = "LOW RISK"
            
            # Show improvement
            risk_reduction = unmitigated_rpn - mitigated_rpn
            improvement_pct = round((risk_reduction / unmitigated_rpn * 100), 1) if unmitigated_rpn > 0 else 0
            
            st.markdown(f"### {mit_rpn_color} Mitigated RPN: **{mitigated_rpn}** ({mit_risk_level})")
            
            if risk_reduction > 0:
                st.success(f"🎯 **Risk Reduction:** {risk_reduction} points ({improvement_pct}% improvement)")
            elif risk_reduction < 0:
                st.warning(f"⚠️ **Risk Increase:** {abs(risk_reduction)} points (review mitigation strategy)")
            else:
                st.info("🔄 **No Change:** Consider additional mitigation measures")
            
            # Update session state
            st.session_state.failure_modes[idx] = {
                'component': component,
                'failure_mode': failure_mode,
                'failure_mode_type': failure_mode_type,
                'failure_effect': failure_effect,
                'failure_cause': failure_cause,
                'severity_safety': severity_safety,
                'severity_environment': severity_environment,
                'severity_production': severity_production,
                'severity_overall': severity_overall,
                'occurrence': occurrence,
                'detection': detection,
                'unmitigated_rpn': unmitigated_rpn,
                'task_type': task_type,
                'task_discipline': task_discipline,
                'task_detail': task_detail,
                'task_frequency': task_frequency,
                # Mitigated risk assessment
                'mitigated_severity_production': mitigated_severity_production,
                'mitigated_severity_overall': mitigated_severity_overall,
                'mitigated_occurrence': mitigated_occurrence,
                'mitigated_detection': mitigated_detection,
                'mitigated_rpn': mitigated_rpn
            }
    
    def _render_ai_assisted_fmea(self):
        """Render AI-assisted FMEA interface"""
        st.subheader("🤖 AI-Assisted FMEA Generation")
        
        # Display primary details
        self._display_primary_details_summary()
        
        # AI generation options
        with st.expander("🔧 AI Generation Settings", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                detail_level = st.selectbox(
                    "Detail Level",
                    ["Basic", "Comprehensive", "Expert Level"],
                    index=1
                )
                
                num_failure_modes = st.slider(
                    "Number of Failure Modes to Generate", 
                    1, 15, 5,
                    help="AI will generate this many failure modes"
                )
            
            with col2:
                include_tasks = st.checkbox("Include Task Recommendations", value=True)
                include_causes = st.checkbox("Include Failure Causes", value=True)
                
                focus_areas = st.multiselect(
                    "Focus Areas",
                    ["Safety Critical", "Environmental Impact", "Production Loss", "Maintenance Intensive"],
                    default=["Safety Critical", "Production Loss"]
                )
        
        # Generate AI FMEA
        if st.button("🚀 Generate AI-Assisted FMEA", type="primary", use_container_width=True):
            with st.spinner("AI is analyzing equipment and generating FMEA..."):
                ai_failure_modes = self._generate_ai_failure_modes(
                    detail_level, num_failure_modes, include_tasks, include_causes, focus_areas
                )
                
                if ai_failure_modes:
                    st.session_state.failure_modes = ai_failure_modes
                    st.success(f"✅ Generated {len(ai_failure_modes)} failure modes!")
                    st.rerun()
                else:
                    st.error("Failed to generate FMEA. Please try again.")
        
        # Display and edit generated failure modes
        if 'failure_modes' in st.session_state and st.session_state.failure_modes:
            st.markdown("### 📝 Review and Edit Generated Failure Modes")
            st.info("AI has generated the failure modes below. You can edit any fields before saving.")
            
            for idx, fm in enumerate(st.session_state.failure_modes):
                self._render_failure_mode_form(idx, fm)
            
            # Save options
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("💾 Save as Draft", type="secondary"):
                    self._save_fmea('Draft')
            
            with col2:
                if st.button("✅ Save & Submit for Review", type="primary"):
                    self._save_fmea('Under Review')
            
            with col3:
                if st.button("📊 Preview Excel Format"):
                    self._preview_excel_export()
        
        # Navigation
        st.markdown("---")
        if st.button("← Back to Primary Details"):
            st.session_state.fmea_step = 'primary_details'
            st.rerun()
    
    def _render_fmea_repository(self):
        """Render FMEA repository with search capabilities"""
        st.subheader("📊 FMEA Repository")
        
        # Search filters
        with st.expander("🔍 Search & Filter", expanded=True):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                search_tag = st.text_input("Equipment Tag", placeholder="e.g., P-101A")
                search_location = st.text_input("Functional Location", placeholder="e.g., Process Area 100")
            
            with col2:
                search_plant = st.text_input("Plant", placeholder="e.g., Refinery Unit 1")
                search_class = st.selectbox("Equipment Class", ["", "Rotating Equipment", "Static Equipment", "Electrical", "Instrumentation", "Safety Systems"])
            
            with col3:
                search_status = st.selectbox("Status", ["", "Draft", "Under Review", "Approved", "Rejected"])
                search_analyst = st.text_input("Analyst", placeholder="Analyst name")
        
        # Get filtered FMEAs
        fmeas = self._get_filtered_fmeas(search_tag, search_location, search_plant, search_class, search_status, search_analyst)
        
        if fmeas:
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total FMEAs", len(fmeas))
            
            with col2:
                approved = len([f for f in fmeas if f.get('status') == 'Approved'])
                st.metric("Approved", approved)
            
            with col3:
                under_review = len([f for f in fmeas if f.get('status') == 'Under Review'])
                st.metric("Under Review", under_review)
            
            with col4:
                ai_generated = len([f for f in fmeas if f.get('ai_generated')])
                st.metric("AI Generated", ai_generated)
            
            # FMEA list
            st.markdown("### 📋 FMEA List")
            
            for fmea in fmeas:
                with st.expander(f"🔍 {fmea['title']} - {fmea.get('equipment_tag', 'N/A')}", expanded=False):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Plant:** {fmea.get('plant', 'N/A')}")
                        st.write(f"**Functional Location:** {fmea.get('functional_location', 'N/A')}")
                        st.write(f"**Equipment Tag:** {fmea.get('equipment_tag', 'N/A')}")
                        st.write(f"**Equipment Class:** {fmea.get('equipment_class', 'N/A')}")
                        st.write(f"**Analyst:** {fmea.get('analyst', 'N/A')}")
                        st.write(f"**Date:** {fmea.get('analysis_date', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Status:** {fmea.get('status', 'N/A')}")
                        st.write(f"**Approval Status:** {fmea.get('approval_status', 'N/A')}")
                        if fmea.get('ai_generated'):
                            st.info("🤖 AI Generated")
                        
                        if fmea.get('production_loss_per_hour'):
                            st.write(f"**Production Loss:** ${fmea['production_loss_per_hour']}/hr")
                        if fmea.get('average_mttr'):
                            st.write(f"**Average MTTR:** {fmea['average_mttr']} hrs")
                    
                    with col3:
                        if st.button(f"👀 View Details", key=f"view_{fmea['id']}"):
                            self._display_fmea_details(fmea['id'])
                        
                        col_exp1, col_exp2 = st.columns(2)
                        with col_exp1:
                            if st.button(f"📄 Excel", key=f"export_excel_{fmea['id']}", use_container_width=True):
                                self._export_fmea_to_excel(fmea['id'])
                        with col_exp2:
                            if st.button(f"📑 PDF", key=f"export_pdf_{fmea['id']}", use_container_width=True):
                                self._export_fmea_to_pdf(fmea['id'])
                        
                        if fmea.get('status') == 'Under Review':
                            if st.button(f"✅ Approve", key=f"approve_{fmea['id']}"):
                                st.session_state.selected_fmea_id = fmea['id']
                                st.session_state.fmea_step = 'approval_workflow'
                                st.rerun()
        else:
            st.info("No FMEAs found matching your search criteria.")
        
        # Navigation
        st.markdown("---")
        if st.button("← Back to Mode Selection"):
            st.session_state.fmea_step = 'mode_selection'
            st.rerun()
    
    def _render_approval_workflow(self):
        """Render approval workflow interface"""
        st.subheader("✅ FMEA Approval Workflow")
        
        fmea_id = st.session_state.get('selected_fmea_id')
        if not fmea_id:
            st.error("No FMEA selected for approval")
            return
        
        # Get FMEA details
        fmea = self._get_fmea_by_id(fmea_id)
        if not fmea:
            st.error("FMEA not found")
            return
        
        # Display FMEA summary
        st.markdown("### 📋 FMEA Summary")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**Title:** {fmea['title']}")
            st.write(f"**Equipment Tag:** {fmea.get('equipment_tag', 'N/A')}")
            st.write(f"**Plant:** {fmea.get('plant', 'N/A')}")
            st.write(f"**Analyst:** {fmea.get('analyst', 'N/A')}")
        
        with col2:
            st.write(f"**Status:** {fmea.get('status', 'N/A')}")
            st.write(f"**Analysis Date:** {fmea.get('analysis_date', 'N/A')}")
            st.write(f"**Functional Location:** {fmea.get('functional_location', 'N/A')}")
            st.write(f"**Equipment Class:** {fmea.get('equipment_class', 'N/A')}")
        
        # Approval workflow
        st.markdown("### 🔄 Approval Workflow")
        
        approvals = [
            ("Discipline Lead", "discipline_lead"),
            ("Operation Lead", "operation_lead"),
            ("Maintenance Lead", "maintenance_lead"),
            ("Operation Head", "operation_head")
        ]
        
        current_user_role = st.selectbox(
            "Your Role",
            ["Discipline Lead", "Operation Lead", "Maintenance Lead", "Operation Head"]
        )
        
        # Display approval status
        for role_name, role_key in approvals:
            approval_status = fmea.get(f'{role_key}_approval', 'Pending')
            approved_by = fmea.get(f'{role_key}_approved_by', '')
            approved_at = fmea.get(f'{role_key}_approved_at', '')
            
            if approval_status == 'Approved':
                st.success(f"✅ {role_name}: Approved by {approved_by} at {approved_at}")
            elif approval_status == 'Rejected':
                st.error(f"❌ {role_name}: Rejected by {approved_by} at {approved_at}")
            else:
                st.warning(f"⏳ {role_name}: Pending approval")
        
        # Approval action
        if current_user_role:
            role_key = current_user_role.lower().replace(' ', '_')
            current_status = fmea.get(f'{role_key}_approval', 'Pending')
            
            if current_status == 'Pending':
                st.markdown(f"### 🎯 {current_user_role} Action")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    approver_name = st.text_input("Your Name", placeholder="Enter your name")
                    comments = st.text_area("Comments (Optional)", placeholder="Any comments or feedback")
                
                with col2:
                    if st.button("✅ Approve", type="primary"):
                        if approver_name:
                            self._update_approval_status(fmea_id, role_key, 'Approved', approver_name, comments)
                            st.success(f"FMEA approved by {current_user_role}")
                            st.rerun()
                        else:
                            st.error("Please enter your name")
                    
                    if st.button("❌ Reject", type="secondary"):
                        if approver_name and comments:
                            self._update_approval_status(fmea_id, role_key, 'Rejected', approver_name, comments)
                            st.error(f"FMEA rejected by {current_user_role}")
                            st.rerun()
                        else:
                            st.error("Please enter your name and rejection reason")
            else:
                st.info(f"You have already {current_status.lower()} this FMEA")
        
        # Navigation
        st.markdown("---")
        if st.button("← Back to Repository"):
            st.session_state.fmea_step = 'fmea_repository'
            if 'selected_fmea_id' in st.session_state:
                del st.session_state.selected_fmea_id
            st.rerun()
    
    def _display_primary_details_summary(self):
        """Display summary of primary details"""
        details = st.session_state.fmea_primary_details
        
        with st.expander("📋 Primary Details Summary", expanded=False):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**Plant:** {details.get('plant', 'N/A')}")
                st.write(f"**Functional Location:** {details.get('functional_location', 'N/A')}")
                st.write(f"**Equipment Tag:** {details.get('equipment_tag', 'N/A')}")
            
            with col2:
                st.write(f"**Equipment Class:** {details.get('equipment_class', 'N/A')}")
                st.write(f"**Production Loss:** ${details.get('production_loss_per_hour', 0)}/hr")
                st.write(f"**Average MTTR:** {details.get('average_mttr', 0)} hrs")
            
            with col3:
                st.write(f"**Analyst:** {details.get('analyst_name', 'N/A')}")
                st.write(f"**Analysis Date:** {details.get('analysis_date', 'N/A')}")
                st.write(f"**Title:** {details.get('fmea_title', 'N/A')}")
    
    def _display_extracted_failure_modes(self):
        """Display extracted failure modes from uploaded document for validation"""
        extracted_data = st.session_state.fmea_extracted_data
        
        with st.expander("📄 Extracted Failure Modes from Document", expanded=True):
            st.markdown("### Review and Select Failure Modes")
            st.markdown("Reliabot has analyzed your uploaded document and extracted the following failure modes. Review and select the ones you want to use in your FMEA.")
            
            # Display data quality assessment
            if extracted_data.get('data_quality'):
                st.info(f"**Data Quality Assessment:** {extracted_data['data_quality']}")
            
            # Display key insights
            if extracted_data.get('key_insights'):
                st.markdown("**🔍 Key Insights:**")
                for insight in extracted_data['key_insights']:
                    st.write(f"• {insight}")
            
            # Display maintenance recommendations
            if extracted_data.get('maintenance_recommendations'):
                st.markdown("**🔧 Maintenance Recommendations:**")
                for rec in extracted_data['maintenance_recommendations']:
                    st.write(f"• {rec}")
            
            st.markdown("---")
            st.markdown("### 📋 Extracted Failure Modes")
            
            # Display and allow selection of failure modes
            failure_modes = extracted_data.get('failure_modes', [])
            
            if not failure_modes:
                st.warning("No failure modes were extracted from the document.")
                return
            
            # Initialize selected modes in session state
            if 'selected_extracted_modes' not in st.session_state:
                st.session_state.selected_extracted_modes = []
            
            for idx, fm in enumerate(failure_modes):
                with st.container():
                    col1, col2 = st.columns([1, 5])
                    
                    with col1:
                        selected = st.checkbox(
                            "Use", 
                            key=f"select_fm_{idx}",
                            value=idx in st.session_state.selected_extracted_modes
                        )
                        
                        if selected and idx not in st.session_state.selected_extracted_modes:
                            st.session_state.selected_extracted_modes.append(idx)
                        elif not selected and idx in st.session_state.selected_extracted_modes:
                            st.session_state.selected_extracted_modes.remove(idx)
                    
                    with col2:
                        confidence_color = "🟢" if fm.get('confidence') == 'high' else "🟡" if fm.get('confidence') == 'medium' else "🔴"
                        st.markdown(f"**Failure Mode {idx + 1}** {confidence_color} *({fm.get('confidence', 'unknown')} confidence)*")
                        
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.write(f"**Failure Mode:** {fm.get('failure_mode', 'N/A')}")
                            st.write(f"**Component:** {fm.get('equipment_component', 'N/A')}")
                            st.write(f"**Cause:** {fm.get('cause', 'N/A')}")
                        
                        with col_b:
                            st.write(f"**Effect:** {fm.get('effect', 'N/A')}")
                            st.write(f"**Frequency:** {fm.get('frequency', 'N/A')}")
                            st.write(f"**Severity:** {fm.get('severity', 'N/A')}")
                        
                        if fm.get('detection_method'):
                            st.write(f"**Detection:** {fm.get('detection_method')}")
                        if fm.get('corrective_action'):
                            st.write(f"**Corrective Action:** {fm.get('corrective_action')}")
                    
                    st.markdown("---")
            
            # Button to add selected modes to analysis
            if st.session_state.selected_extracted_modes:
                col1, col2 = st.columns([1, 3])
                with col1:
                    if st.button("✅ Add Selected to Analysis", type="primary"):
                        self._add_extracted_modes_to_analysis()
                        st.success(f"Added {len(st.session_state.selected_extracted_modes)} failure modes to your analysis")
                        st.rerun()
                
                with col2:
                    st.info(f"{len(st.session_state.selected_extracted_modes)} failure mode(s) selected")
            else:
                st.info("Select failure modes to add them to your FMEA analysis")
    
    def _add_extracted_modes_to_analysis(self):
        """Add selected extracted failure modes to the FMEA analysis"""
        extracted_data = st.session_state.fmea_extracted_data
        failure_modes = extracted_data.get('failure_modes', [])
        
        # Get selected modes
        selected_indices = st.session_state.selected_extracted_modes
        
        # Initialize failure_modes if not exists
        if 'failure_modes' not in st.session_state:
            st.session_state.failure_modes = []
        
        # Add selected modes to failure_modes
        for idx in selected_indices:
            if idx < len(failure_modes):
                fm = failure_modes[idx]
                
                # Map extracted data to FMEA format
                fmea_mode = {
                    'component': fm.get('equipment_component', ''),
                    'failure_mode': fm.get('failure_mode', ''),
                    'failure_mode_type': 'Critical' if fm.get('severity', '').lower() in ['high', 'critical', 'catastrophic'] else 'Degraded',
                    'failure_effect': fm.get('effect', ''),
                    'failure_cause': fm.get('cause', ''),
                    'severity_safety': 7 if fm.get('severity', '').lower() in ['high', 'critical'] else 5,
                    'severity_environment': 5,
                    'severity_production': 7 if fm.get('severity', '').lower() in ['high', 'critical'] else 5,
                    'severity_overall': 7 if fm.get('severity', '').lower() in ['high', 'critical'] else 5,
                    'occurrence': 6 if fm.get('frequency', '').lower() in ['frequent', 'high', 'common'] else 4,
                    'detection': 5,
                    'unmitigated_rpn': 210,
                    'task_type': fm.get('corrective_action', '') if fm.get('corrective_action') else '',
                    'task_discipline': '',
                    'task_detail': fm.get('corrective_action', '') if fm.get('corrective_action') else '',
                    'task_frequency': '',
                    'from_document': True
                }
                
                st.session_state.failure_modes.append(fmea_mode)
        
        # Clear selected modes
        st.session_state.selected_extracted_modes = []
        
        # Clear extracted data to avoid re-display
        if 'fmea_extracted_data' in st.session_state:
            del st.session_state.fmea_extracted_data
    
    def _get_empty_failure_mode(self) -> Dict:
        """Get empty failure mode template"""
        return {
            'component': '',
            'failure_mode': '',
            'failure_mode_type': '',
            'failure_effect': '',
            'failure_cause': '',
            'severity_safety': 1,
            'severity_environment': 1,
            'severity_production': 1,
            'severity_overall': 1,
            'occurrence': 1,
            'detection': 1,
            'unmitigated_rpn': 1,
            'task_type': '',
            'task_discipline': '',
            'task_detail': '',
            'task_frequency': ''
        }
    
    def _generate_ai_failure_modes(self, detail_level: str, num_failure_modes: int, 
                                  include_tasks: bool, include_causes: bool, focus_areas: List[str]) -> List[Dict]:
        """Generate failure modes using Reliabot assistant"""
        try:
            primary_details = st.session_state.fmea_primary_details
            
            # Create a specialized prompt for Reliabot
            prompt = f"""
            I need you to generate {num_failure_modes} comprehensive failure modes for FMEA analysis. Please use your reliability engineering knowledge and OREDA standards to provide accurate failure mode analysis.

            EQUIPMENT DETAILS:
            - Plant: {primary_details.get('plant')}
            - Functional Location: {primary_details.get('functional_location')}
            - Equipment Tag: {primary_details.get('equipment_tag')}
            - Equipment Class: {primary_details.get('equipment_class')}
            - Production Loss Impact: ${primary_details.get('production_loss_per_hour', 0)}/hour
            - Average MTTR: {primary_details.get('average_mttr', 0)} hours

            ANALYSIS REQUIREMENTS:
            - Detail Level: {detail_level}
            - Focus Areas: {', '.join(focus_areas)}
            - Include Maintenance Tasks: {include_tasks}
            - Include Root Causes: {include_causes}

            Please provide a JSON array with {num_failure_modes} failure modes. For each failure mode, include:
            1. component: The specific component that fails
            2. failure_mode: Clear description of the failure mode
            3. failure_mode_type: Select from "Critical", "Degraded", or "Incipient"
            4. failure_effect: Detailed impact description
            5. failure_cause: Root causes (if requested)
            6. severity_safety: Safety impact score (1-10, where 10 is catastrophic)
            7. severity_environment: Environmental impact score (1-10)
            8. severity_production: Production impact score (1-10)
            9. occurrence: Probability score (1-10, where 10 is very frequent)
            10. detection: Detection difficulty score (1-10, where 10 is very difficult to detect)
            11. task_type: Maintenance task type (if requested)
            12. task_discipline: Required discipline (Mechanical/Electrical/Instrumentation/Operations)
            13. task_detail: Detailed task description (if requested)
            14. task_frequency: Recommended frequency (Monthly/Quarterly/Annually/etc)
            
            MITIGATED RISK ASSESSMENT (after implementing recommended tasks):
            15. mitigated_severity_production: Production impact score after mitigation (1-10, typically 1-3 points lower)
            16. mitigated_occurrence: Likelihood score after mitigation (1-10, typically 1-2 points lower with proper maintenance)
            17. mitigated_detection: Detection difficulty after mitigation (1-10, typically 1-2 points lower with monitoring/inspection)
            
            Note: Calculate mitigated_severity_overall as same as mitigated_severity_production, and mitigated_rpn as mitigated_severity_overall × mitigated_occurrence × mitigated_detection

            Please respond with ONLY the JSON array, no additional text or explanation. Base your analysis on industry standards and OREDA reliability data for {primary_details.get('equipment_class')} equipment.
            """
            
            # Use Reliabot for FMEA generation
            with st.spinner("🤖 Reliabot is analyzing equipment and generating comprehensive FMEA... This may take up to 90 seconds."):
                reliabot_response = self.ai_assistant.chat_with_reliabot(prompt)
            
            if reliabot_response.get('error'):
                st.error(f"Reliabot error: {reliabot_response['error']}")
                return []
            
            response_content = reliabot_response.get('response', '').strip()
            
            if not response_content:
                st.error("No response from Reliabot. Please try again.")
                return []
                
            # Extract JSON from the response
            try:
                # Look for JSON array in the response
                import re
                json_match = re.search(r'\[.*\]', response_content, re.DOTALL)
                
                if json_match:
                    json_str = json_match.group(0)
                    failure_modes = json.loads(json_str)
                else:
                    # Try to parse the entire response as JSON
                    failure_modes = json.loads(response_content)
                
                # Ensure we have a list
                if not isinstance(failure_modes, list):
                    failure_modes = [failure_modes]
                
                # Calculate overall severity and RPN for each failure mode
                for fm in failure_modes:
                    try:
                        # Convert strings to integers where needed - Unmitigated values
                        safety = int(fm.get('severity_safety', 1))
                        environment = int(fm.get('severity_environment', 1))
                        production = int(fm.get('severity_production', 1))
                        occurrence = int(fm.get('occurrence', 1))
                        detection = int(fm.get('detection', 1))
                        
                        fm['severity_overall'] = max(safety, environment, production)
                        fm['unmitigated_rpn'] = fm['severity_overall'] * occurrence * detection
                        
                        # Process Mitigated risk values with input validation (clamp to 1-10 range)
                        mitigated_production = max(1, min(10, int(fm.get('mitigated_severity_production', max(1, production - 2)))))
                        mitigated_occurrence = max(1, min(10, int(fm.get('mitigated_occurrence', max(1, occurrence - 1)))))
                        mitigated_detection = max(1, min(10, int(fm.get('mitigated_detection', max(1, detection - 1)))))
                        
                        # Calculate mitigated overall severity (same as production severity for mitigation)
                        fm['mitigated_severity_overall'] = mitigated_production
                        fm['mitigated_rpn'] = mitigated_production * mitigated_occurrence * mitigated_detection
                        
                        # Ensure all required fields have default values
                        defaults = {
                            'component': 'Unknown Component',
                            'failure_mode': 'Unknown Failure Mode',
                            'failure_mode_type': 'Degraded',
                            'failure_effect': 'Equipment performance degradation',
                            'failure_cause': 'Various causes',
                            'task_type': 'Preventive Maintenance',
                            'task_discipline': 'Mechanical',
                            'task_detail': 'Regular inspection and maintenance',
                            'task_frequency': 'Quarterly'
                        }
                        
                        for key, default_value in defaults.items():
                            if not fm.get(key):
                                fm[key] = default_value
                                
                    except (ValueError, TypeError) as e:
                        st.warning(f"Error processing failure mode data: {e}")
                        continue
                
                st.success(f"Reliabot generated {len(failure_modes)} failure modes successfully!")
                return failure_modes
                
            except json.JSONDecodeError as e:
                st.error(f"Failed to parse Reliabot response as JSON. Response: {response_content[:500]}...")
                
                # Try to manually extract structured data from the response
                fallback_modes = self._parse_fmea_from_text(response_content, num_failure_modes)
                if fallback_modes:
                    st.info(f"Extracted {len(fallback_modes)} failure modes using text parsing.")
                    return fallback_modes
                    
                return []
                
        except Exception as e:
            st.error(f"Error generating AI failure modes with Reliabot: {str(e)}")
            return []
    
    def _parse_fmea_from_text(self, response_text: str, num_failure_modes: int) -> List[Dict]:
        """Parse FMEA failure modes from text response when JSON parsing fails"""
        try:
            failure_modes = []
            
            # Split response into sections and try to extract structured data
            lines = response_text.split('\n')
            current_mode = {}
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Look for key-value patterns
                if ':' in line and any(key in line.lower() for key in ['component', 'failure', 'severity', 'occurrence', 'detection']):
                    key_val = line.split(':', 1)
                    if len(key_val) == 2:
                        key = key_val[0].strip().lower()
                        value = key_val[1].strip()
                        
                        # Map common patterns to our structure
                        if 'component' in key:
                            current_mode['component'] = value
                        elif 'failure mode' in key or 'failure_mode' in key:
                            current_mode['failure_mode'] = value
                        elif 'effect' in key:
                            current_mode['failure_effect'] = value
                        elif 'cause' in key:
                            current_mode['failure_cause'] = value
                        elif 'safety' in key and 'severity' in key:
                            current_mode['severity_safety'] = self._extract_number(value, 5)
                        elif 'environment' in key and 'severity' in key:
                            current_mode['severity_environment'] = self._extract_number(value, 3)
                        elif 'production' in key and 'severity' in key:
                            current_mode['severity_production'] = self._extract_number(value, 7)
                        elif 'occurrence' in key:
                            current_mode['occurrence'] = self._extract_number(value, 4)
                        elif 'detection' in key:
                            current_mode['detection'] = self._extract_number(value, 6)
                
                # Check if we have enough data for a complete failure mode
                if len(current_mode) >= 5 and current_mode not in failure_modes:
                    # Fill in defaults for missing fields
                    defaults = {
                        'component': 'Component',
                        'failure_mode': 'Equipment failure',
                        'failure_mode_type': 'Degraded',
                        'failure_effect': 'Equipment performance impact',
                        'failure_cause': 'Various operational causes',
                        'severity_safety': 5,
                        'severity_environment': 3,
                        'severity_production': 7,
                        'occurrence': 4,
                        'detection': 6,
                        'task_type': 'Preventive Maintenance',
                        'task_discipline': 'Mechanical',
                        'task_detail': 'Regular inspection and maintenance',
                        'task_frequency': 'Quarterly'
                    }
                    
                    for key, default_val in defaults.items():
                        if key not in current_mode:
                            current_mode[key] = default_val
                    
                    # Calculate derived values
                    current_mode['severity_overall'] = max(
                        current_mode['severity_safety'],
                        current_mode['severity_environment'],
                        current_mode['severity_production']
                    )
                    current_mode['unmitigated_rpn'] = (
                        current_mode['severity_overall'] * 
                        current_mode['occurrence'] * 
                        current_mode['detection']
                    )
                    
                    failure_modes.append(current_mode.copy())
                    current_mode = {}
                    
                    if len(failure_modes) >= num_failure_modes:
                        break
            
            # If we didn't extract enough modes, create generic ones
            while len(failure_modes) < num_failure_modes:
                generic_mode = {
                    'component': f'Component {len(failure_modes) + 1}',
                    'failure_mode': 'Equipment degradation',
                    'failure_mode_type': 'Degraded',
                    'failure_effect': 'Reduced equipment performance and reliability',
                    'failure_cause': 'Normal wear and operational stress',
                    'severity_safety': 5,
                    'severity_environment': 3,
                    'severity_production': 7,
                    'occurrence': 4,
                    'detection': 6,
                    'task_type': 'Preventive Maintenance',
                    'task_discipline': 'Mechanical',
                    'task_detail': 'Regular inspection and maintenance',
                    'task_frequency': 'Quarterly'
                }
                generic_mode['severity_overall'] = 7
                generic_mode['unmitigated_rpn'] = 7 * 4 * 6  # 168
                failure_modes.append(generic_mode)
            
            return failure_modes[:num_failure_modes]
            
        except Exception as e:
            st.warning(f"Error parsing text response: {e}")
            return []
    
    def _extract_number(self, text: str, default: int) -> int:
        """Extract a number from text, return default if not found"""
        import re
        numbers = re.findall(r'\d+', text)
        if numbers:
            try:
                num = int(numbers[0])
                return max(1, min(10, num))  # Ensure it's between 1-10
            except ValueError:
                pass
        return default
    
    def _save_fmea(self, status: str):
        """Save FMEA to database"""
        try:
            primary_details = st.session_state.fmea_primary_details
            failure_modes = st.session_state.get('failure_modes', [])
            
            # Find or create equipment
            equipment_id = self._get_or_create_equipment(primary_details)
            
            # Insert FMEA
            fmea_query = """
            INSERT INTO fmeas (
                equipment_id, title, analysis_date, analyst, plant, functional_location,
                equipment_tag, equipment_class, production_loss_per_hour, average_mttr,
                status, ai_generated, approval_status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """
            
            fmea_result = self.db_manager.execute_query(fmea_query, (
                equipment_id,
                primary_details['fmea_title'],
                datetime.strptime(primary_details['analysis_date'], '%Y-%m-%d'),
                primary_details['analyst_name'],
                primary_details['plant'],
                primary_details['functional_location'],
                primary_details['equipment_tag'],
                primary_details['equipment_class'],
                primary_details['production_loss_per_hour'],
                primary_details['average_mttr'],
                status,
                st.session_state.fmea_mode == 'ai_assisted',
                'Pending'
            ), return_result=True)
            
            if fmea_result:
                fmea_id = fmea_result[0]['id']
                
                # Insert failure modes
                for fm in failure_modes:
                    fm_query = """
                    INSERT INTO fmea_failure_modes (
                        fmea_id, component, failure_mode, failure_mode_type,
                        failure_effect, failure_cause, severity_safety,
                        severity_environment, severity_production, severity_overall,
                        occurrence, detection, unmitigated_rpn, task_type,
                        task_discipline, task_detail, task_frequency,
                        mitigated_severity_production, mitigated_severity_overall,
                        mitigated_occurrence, mitigated_detection, mitigated_rpn
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    self.db_manager.execute_query(fm_query, (
                        fmea_id, fm.get('component'), fm.get('failure_mode'),
                        fm.get('failure_mode_type'), fm.get('failure_effect'),
                        fm.get('failure_cause'), fm.get('severity_safety'),
                        fm.get('severity_environment'), fm.get('severity_production'),
                        fm.get('severity_overall'), fm.get('occurrence'),
                        fm.get('detection'), fm.get('unmitigated_rpn'),
                        fm.get('task_type'), fm.get('task_discipline'),
                        fm.get('task_detail'), fm.get('task_frequency'),
                        # Mitigated risk assessment values
                        fm.get('mitigated_severity_production', fm.get('severity_production')),
                        fm.get('mitigated_severity_overall', fm.get('severity_overall')),
                        fm.get('mitigated_occurrence', fm.get('occurrence')),
                        fm.get('mitigated_detection', fm.get('detection')),
                        fm.get('mitigated_rpn', fm.get('unmitigated_rpn'))
                    ))
                
                st.success(f"✅ FMEA saved successfully! FMEA ID: {fmea_id}")
                st.success(f"Status: {status}")
                
                # Reset session state
                for key in list(st.session_state.keys()):
                    if str(key).startswith('fmea_'):
                        del st.session_state[key]
                
                st.session_state.fmea_step = 'mode_selection'
                st.rerun()
            else:
                st.error("Failed to save FMEA")
                
        except Exception as e:
            st.error(f"Error saving FMEA: {str(e)}")
    
    def _get_or_create_equipment(self, primary_details: Dict) -> int:
        """Get existing equipment or create new one"""
        try:
            # Check if equipment exists
            existing_query = "SELECT id FROM equipment WHERE tag_number = %s"
            result = self.db_manager.fetch_data(existing_query, (primary_details['equipment_tag'],))
            
            if result:
                return result[0]['id']
            else:
                # Create new equipment
                insert_query = """
                INSERT INTO equipment (tag_number, equipment_type, location, status)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """
                
                result = self.db_manager.execute_query(insert_query, (
                    primary_details['equipment_tag'],
                    primary_details['equipment_class'],
                    primary_details['functional_location'],
                    'Active'
                ), return_result=True)
                
                return result[0]['id']
                
        except Exception as e:
            st.error(f"Error managing equipment: {str(e)}")
            return 0
    
    def _get_filtered_fmeas(self, search_tag: str, search_location: str, search_plant: str,
                           search_class: str, search_status: str, search_analyst: str) -> List[Dict]:
        """Get filtered FMEAs from database"""
        try:
            query = """
            SELECT f.*, e.tag_number as equipment_tag_db, e.equipment_type
            FROM fmeas f
            LEFT JOIN equipment e ON f.equipment_id = e.id
            WHERE 1=1
            """
            params = []
            
            if search_tag:
                query += " AND f.equipment_tag ILIKE %s"
                params.append(f"%{search_tag}%")
            
            if search_location:
                query += " AND f.functional_location ILIKE %s"
                params.append(f"%{search_location}%")
            
            if search_plant:
                query += " AND f.plant ILIKE %s"
                params.append(f"%{search_plant}%")
            
            if search_class:
                query += " AND f.equipment_class = %s"
                params.append(search_class)
            
            if search_status:
                query += " AND f.status = %s"
                params.append(search_status)
            
            if search_analyst:
                query += " AND f.analyst ILIKE %s"
                params.append(f"%{search_analyst}%")
            
            query += " ORDER BY f.analysis_date DESC"
            
            return self.db_manager.fetch_data(query, params)
            
        except Exception as e:
            st.error(f"Error fetching FMEAs: {str(e)}")
            return []
    
    def _get_fmea_by_id(self, fmea_id: int) -> Dict:
        """Get FMEA by ID"""
        try:
            query = """
            SELECT f.*, e.tag_number as equipment_tag_db, e.equipment_type
            FROM fmeas f
            LEFT JOIN equipment e ON f.equipment_id = e.id
            WHERE f.id = %s
            """
            
            result = self.db_manager.fetch_data(query, (fmea_id,))
            return result[0] if result else {}
            
        except Exception as e:
            st.error(f"Error fetching FMEA: {str(e)}")
            return {}
    
    def _update_approval_status(self, fmea_id: int, role_key: str, status: str, approver_name: str, comments: str):
        """Update approval status for FMEA"""
        try:
            query = f"""
            UPDATE fmeas SET 
                {role_key}_approval = %s,
                {role_key}_approved_by = %s,
                {role_key}_approved_at = %s
            WHERE id = %s
            """
            
            self.db_manager.execute_query(query, (
                status, approver_name, datetime.now(), fmea_id
            ))
            
            # Check if all approvals are complete
            self._check_final_approval_status(fmea_id)
            
        except Exception as e:
            st.error(f"Error updating approval status: {str(e)}")
    
    def _check_final_approval_status(self, fmea_id: int):
        """Check and update final approval status"""
        try:
            query = """
            SELECT discipline_lead_approval, operation_lead_approval,
                   maintenance_lead_approval, operation_head_approval
            FROM fmeas WHERE id = %s
            """
            
            result = self.db_manager.fetch_data(query, (fmea_id,))
            
            if result:
                approvals = result[0]
                
                # Check if all are approved
                if all(approval == 'Approved' for approval in approvals.values()):
                    final_status = 'Fully Approved'
                elif any(approval == 'Rejected' for approval in approvals.values()):
                    final_status = 'Rejected'
                else:
                    final_status = 'Under Review'
                
                # Update final approval status
                update_query = "UPDATE fmeas SET approval_status = %s WHERE id = %s"
                self.db_manager.execute_query(update_query, (final_status, fmea_id))
                
        except Exception as e:
            st.error(f"Error checking final approval: {str(e)}")
    
    def _preview_excel_export(self):
        """Preview Excel export format"""
        try:
            failure_modes = st.session_state.get('failure_modes', [])
            primary_details = st.session_state.fmea_primary_details
            
            if not failure_modes:
                st.warning("No failure modes to preview")
                return
            
            # Create DataFrame matching Excel format
            export_data = []
            
            for fm in failure_modes:
                export_data.append({
                    'Component': fm.get('component', ''),
                    'Failure mode': fm.get('failure_mode', ''),
                    'Failure mode Type': fm.get('failure_mode_type', ''),
                    'Failure Effect': fm.get('failure_effect', ''),
                    'Severity( Safety )': fm.get('severity_safety', 1),
                    'Severity(Environment)': fm.get('severity_environment', 1),
                    'Severity (Production)': fm.get('severity_production', 1),
                    'Severity(SEV)': fm.get('severity_overall', 1),
                    'Occurrence(OCC)': fm.get('occurrence', 1),
                    'Detection(DET)': fm.get('detection', 1),
                    'Failure Cause': fm.get('failure_cause', ''),
                    'Failure Effect.1': fm.get('failure_effect', ''),  # Duplicate as per Excel format
                    'Unmitigated RPN(Risk Priority Number)': fm.get('unmitigated_rpn', 1),
                    'Task Type': fm.get('task_type', ''),
                    'Task Discipline': fm.get('task_discipline', ''),
                    'Task Detail': fm.get('task_detail', ''),
                    'Task Frequency': fm.get('task_frequency', ''),
                    # Mitigated Risk Assessment columns
                    'Mitigated Severity (Production)': fm.get('mitigated_severity_production', fm.get('severity_production', 1)),
                    'Mitigated Severity(SEV)': fm.get('mitigated_severity_overall', fm.get('severity_overall', 1)),
                    'Mitigated Occurrence(OCC)': fm.get('mitigated_occurrence', fm.get('occurrence', 1)),
                    'Mitigated Detection(DET)': fm.get('mitigated_detection', fm.get('detection', 1)),
                    'Mitigated RPN(Risk Priority Number)': fm.get('mitigated_rpn', fm.get('unmitigated_rpn', 1))
                })
            
            df = pd.DataFrame(export_data)
            
            # Display preview
            st.markdown("### 📊 Excel Export Preview")
            st.dataframe(df, use_container_width=True)
            
            # Add FMEA metadata
            st.markdown("### 📋 FMEA Metadata")
            metadata_df = pd.DataFrame([
                ['Plant', primary_details.get('plant', '')],
                ['Functional Location', primary_details.get('functional_location', '')],
                ['Equipment Tag', primary_details.get('equipment_tag', '')],
                ['Equipment Class', primary_details.get('equipment_class', '')],
                ['Production Loss ($/hr)', primary_details.get('production_loss_per_hour', 0)],
                ['Average MTTR (hrs)', primary_details.get('average_mttr', 0)],
                ['Analyst', primary_details.get('analyst_name', '')],
                ['Analysis Date', primary_details.get('analysis_date', '')]
            ])
            metadata_df.columns = ['Field', 'Value']
            
            st.dataframe(metadata_df, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error creating preview: {str(e)}")
    
    def _export_fmea_to_excel(self, fmea_id: int):
        """Export FMEA to Excel format"""
        try:
            # Get FMEA data
            fmea = self._get_fmea_by_id(fmea_id)
            
            # Get failure modes
            fm_query = "SELECT * FROM fmea_failure_modes WHERE fmea_id = %s ORDER BY id"
            failure_modes = self.db_manager.fetch_data(fm_query, (fmea_id,))
            
            if not failure_modes:
                st.warning("No failure modes found for this FMEA")
                return
            
            # Create Excel data
            export_data = []
            
            for fm in failure_modes:
                export_data.append({
                    'Component': fm.get('component', ''),
                    'Failure mode': fm.get('failure_mode', ''),
                    'Failure mode Type': fm.get('failure_mode_type', ''),
                    'Failure Effect': fm.get('failure_effect', ''),
                    'Severity( Safety )': fm.get('severity_safety', 1),
                    'Severity(Environment)': fm.get('severity_environment', 1),
                    'Severity (Production)': fm.get('severity_production', 1),
                    'Severity(SEV)': fm.get('severity_overall', 1),
                    'Occurrence(OCC)': fm.get('occurrence', 1),
                    'Detection(DET)': fm.get('detection', 1),
                    'Failure Cause': fm.get('failure_cause', ''),
                    'Failure Effect.1': fm.get('failure_effect', ''),
                    'Unmitigated RPN(Risk Priority Number)': fm.get('unmitigated_rpn', 1),
                    'Task Type': fm.get('task_type', ''),
                    'Task Discipline': fm.get('task_discipline', ''),
                    'Task Detail': fm.get('task_detail', ''),
                    'Task Frequency': fm.get('task_frequency', ''),
                    # Mitigated Risk Assessment columns
                    'Mitigated Severity (Production)': fm.get('mitigated_severity_production', fm.get('severity_production', 1)),
                    'Mitigated Severity(SEV)': fm.get('mitigated_severity_overall', fm.get('severity_overall', 1)),
                    'Mitigated Occurrence(OCC)': fm.get('mitigated_occurrence', fm.get('occurrence', 1)),
                    'Mitigated Detection(DET)': fm.get('mitigated_detection', fm.get('detection', 1)),
                    'Mitigated RPN(Risk Priority Number)': fm.get('mitigated_rpn', fm.get('unmitigated_rpn', 1))
                })
            
            df = pd.DataFrame(export_data)
            
            # Create Excel file in memory
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl', mode='wb') as writer:
                # Write main FMEA data
                df.to_excel(writer, sheet_name='FMEA_Analysis', index=False)
                
                # Write metadata sheet
                metadata = pd.DataFrame([
                    ['FMEA Title', fmea.get('title', '')],
                    ['Plant', fmea.get('plant', '')],
                    ['Functional Location', fmea.get('functional_location', '')],
                    ['Equipment Tag', fmea.get('equipment_tag', '')],
                    ['Equipment Class', fmea.get('equipment_class', '')],
                    ['Production Loss ($/hr)', fmea.get('production_loss_per_hour', 0)],
                    ['Average MTTR (hrs)', fmea.get('average_mttr', 0)],
                    ['Analyst', fmea.get('analyst', '')],
                    ['Analysis Date', fmea.get('analysis_date', '')],
                    ['Status', fmea.get('status', '')],
                    ['Approval Status', fmea.get('approval_status', '')]
                ])
                metadata.columns = ['Field', 'Value']
                
                metadata.to_excel(writer, sheet_name='FMEA_Metadata', index=False)
            
            # Provide download
            filename = f"FMEA_{fmea.get('equipment_tag', 'Unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            st.download_button(
                label="📥 Download Excel File",
                data=output.getvalue(),
                file_name=filename,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            st.success(f"✅ Excel file ready for download: {filename}")
            
        except Exception as e:
            st.error(f"Error exporting to Excel: {str(e)}")
    
    def _export_fmea_to_pdf(self, fmea_id: int):
        """Export FMEA to PDF format with comprehensive details"""
        try:
            # Get FMEA data
            fmea = self._get_fmea_by_id(fmea_id)
            
            if not fmea:
                st.warning("FMEA not found")
                return
            
            # Get failure modes
            fm_query = "SELECT * FROM fmea_failure_modes WHERE fmea_id = %s ORDER BY id"
            failure_modes = self.db_manager.fetch_data(fm_query, (fmea_id,))
            
            if not failure_modes:
                st.warning("No failure modes found for this FMEA")
                return
            
            # Generate PDF using PDF generator
            pdf_generator = PDFReportGenerator()
            pdf_buffer = pdf_generator.generate_fmea_report(fmea, failure_modes)
            
            # Provide download
            filename = f"FMEA_Report_{fmea.get('equipment_tag', 'Unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            st.download_button(
                label="📥 Download PDF Report",
                data=pdf_buffer.getvalue(),
                file_name=filename,
                mime="application/pdf"
            )
            
            st.success(f"✅ PDF report ready for download: {filename}")
            
        except Exception as e:
            st.error(f"Error exporting to PDF: {str(e)}")
            import traceback
            st.error(traceback.format_exc())
    
    def _display_fmea_details(self, fmea_id: int):
        """Display detailed FMEA information"""
        try:
            fmea = self._get_fmea_by_id(fmea_id)
            
            # Get failure modes
            fm_query = "SELECT * FROM fmea_failure_modes WHERE fmea_id = %s ORDER BY id"
            failure_modes = self.db_manager.fetch_data(fm_query, (fmea_id,))
            
            # Display in modal-like expander
            with st.expander(f"📋 Detailed View: {fmea['title']}", expanded=True):
                
                # FMEA Summary
                st.markdown("### 📊 FMEA Summary")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Title:** {fmea['title']}")
                    st.write(f"**Plant:** {fmea.get('plant', 'N/A')}")
                    st.write(f"**Equipment Tag:** {fmea.get('equipment_tag', 'N/A')}")
                    st.write(f"**Equipment Class:** {fmea.get('equipment_class', 'N/A')}")
                
                with col2:
                    st.write(f"**Functional Location:** {fmea.get('functional_location', 'N/A')}")
                    st.write(f"**Analyst:** {fmea.get('analyst', 'N/A')}")
                    st.write(f"**Analysis Date:** {fmea.get('analysis_date', 'N/A')}")
                    st.write(f"**Status:** {fmea.get('status', 'N/A')}")
                
                with col3:
                    st.write(f"**Production Loss:** ${fmea.get('production_loss_per_hour', 0)}/hr")
                    st.write(f"**Average MTTR:** {fmea.get('average_mttr', 0)} hrs")
                    st.write(f"**Approval Status:** {fmea.get('approval_status', 'N/A')}")
                    if fmea.get('ai_generated'):
                        st.write("**Type:** 🤖 AI Generated")
                    else:
                        st.write("**Type:** 📝 Manual Entry")
                
                # Failure Modes Details
                if failure_modes:
                    st.markdown("### 🔧 Failure Modes Analysis")
                    
                    for idx, fm in enumerate(failure_modes):
                        with st.expander(f"Failure Mode {idx + 1}: {fm.get('failure_mode', 'N/A')}", expanded=False):
                            col1, col2, col3 = st.columns(3)
                            
                            with col1:
                                st.write(f"**Component:** {fm.get('component', 'N/A')}")
                                st.write(f"**Failure Mode Type:** {fm.get('failure_mode_type', 'N/A')}")
                                st.write(f"**Failure Effect:**")
                                st.text_area("", value=fm.get('failure_effect', 'N/A'), height=60, disabled=True, key=f"effect_detail_{idx}")
                            
                            with col2:
                                st.write(f"**Severity (Safety):** {fm.get('severity_safety', 'N/A')}")
                                st.write(f"**Severity (Environment):** {fm.get('severity_environment', 'N/A')}")
                                st.write(f"**Severity (Production):** {fm.get('severity_production', 'N/A')}")
                                st.write(f"**Overall Severity:** {fm.get('severity_overall', 'N/A')}")
                                st.write(f"**Occurrence:** {fm.get('occurrence', 'N/A')}")
                                st.write(f"**Detection:** {fm.get('detection', 'N/A')}")
                                
                                # RPN with color coding
                                rpn = fm.get('unmitigated_rpn', 0)
                                if rpn >= 200:
                                    st.error(f"**RPN:** {rpn} (HIGH RISK)")
                                elif rpn >= 100:
                                    st.warning(f"**RPN:** {rpn} (MEDIUM RISK)")
                                else:
                                    st.success(f"**RPN:** {rpn} (LOW RISK)")
                            
                            with col3:
                                st.write(f"**Failure Cause:**")
                                st.text_area("", value=fm.get('failure_cause', 'N/A'), height=60, disabled=True, key=f"cause_detail_{idx}")
                                st.write(f"**Task Type:** {fm.get('task_type', 'N/A')}")
                                st.write(f"**Task Discipline:** {fm.get('task_discipline', 'N/A')}")
                                st.write(f"**Task Detail:**")
                                st.text_area("", value=fm.get('task_detail', 'N/A'), height=60, disabled=True, key=f"task_detail_{idx}")
                                st.write(f"**Task Frequency:** {fm.get('task_frequency', 'N/A')}")
                else:
                    st.warning("No failure modes found for this FMEA")
                
        except Exception as e:
            st.error(f"Error displaying FMEA details: {str(e)}")