import streamlit as st
import pandas as pd
import json
from datetime import datetime
from typing import Dict, List, Any
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

class EnhancedFMEAGenerator:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Enhanced FMEA Generator interface"""
        st.title("⚠️ Enhanced FMEA Generator")
        st.markdown("Comprehensive Failure Mode and Effects Analysis with AI assistance and approval workflow")
        
        # Initialize session state for FMEA process
        if 'fmea_step' not in st.session_state:
            st.session_state.fmea_step = 'mode_selection'
        if 'fmea_primary_details' not in st.session_state:
            st.session_state.fmea_primary_details = {}
        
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
                    ["", "Rotating Equipment", "Static Equipment", "Electrical", "Instrumentation", "Safety Systems"],
                    index=0 if not st.session_state.fmea_primary_details.get('equipment_class') else 
                    ["", "Rotating Equipment", "Static Equipment", "Electrical", "Instrumentation", "Safety Systems"].index(st.session_state.fmea_primary_details.get('equipment_class', ''))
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
            
            submitted = st.form_submit_button("Next: Proceed to FMEA Analysis", type="primary")
            
            if submitted:
                # Validate required fields
                if not all([plant, functional_location, equipment_tag, equipment_class, analyst_name, fmea_title]):
                    st.error("Please fill in all required fields marked with *")
                else:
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
                
                task_type = st.selectbox(
                    "Task Type",
                    ["", "Preventive Maintenance", "Condition Monitoring", "Inspection", "Overhaul", "Replacement"],
                    index=0 if not fm.get('task_type') else ["", "Preventive Maintenance", "Condition Monitoring", "Inspection", "Overhaul", "Replacement"].index(fm.get('task_type', '')),
                    key=f"task_type_{idx}"
                )
                
                task_discipline = st.selectbox(
                    "Task Discipline",
                    ["", "Mechanical", "Electrical", "Instrumentation", "Operations", "Inspection"],
                    index=0 if not fm.get('task_discipline') else ["", "Mechanical", "Electrical", "Instrumentation", "Operations", "Inspection"].index(fm.get('task_discipline', '')),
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
            
            # Calculate and display RPN
            unmitigated_rpn = severity_overall * occurrence * detection
            
            # Color code RPN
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
                'task_frequency': task_frequency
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
                        
                        if st.button(f"📄 Export Excel", key=f"export_{fmea['id']}"):
                            self._export_fmea_to_excel(fmea['id'])
                        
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
        """Generate failure modes using AI"""
        try:
            primary_details = st.session_state.fmea_primary_details
            
            prompt = f"""
            Generate {num_failure_modes} comprehensive failure modes for FMEA analysis based on the following equipment details:
            
            Equipment Information:
            - Plant: {primary_details.get('plant')}
            - Functional Location: {primary_details.get('functional_location')}
            - Equipment Tag: {primary_details.get('equipment_tag')}
            - Equipment Class: {primary_details.get('equipment_class')}
            - Production Loss: ${primary_details.get('production_loss_per_hour')}/hr
            - Average MTTR: {primary_details.get('average_mttr')} hours
            - Operating Environment: {primary_details.get('operating_environment')}
            
            Analysis Requirements:
            - Detail Level: {detail_level}
            - Focus Areas: {', '.join(focus_areas)}
            - Include Tasks: {include_tasks}
            - Include Causes: {include_causes}
            
            For each failure mode, provide the following information in JSON format:
            {{
                "component": "Specific component that fails",
                "failure_mode": "Description of the failure mode",
                "failure_mode_type": "Critical/Degraded/Incipient",
                "failure_effect": "Detailed description of failure effects",
                "failure_cause": "Root causes of the failure",
                "severity_safety": "1-10 scale for safety impact",
                "severity_environment": "1-10 scale for environmental impact", 
                "severity_production": "1-10 scale for production impact",
                "occurrence": "1-10 scale for likelihood of occurrence",
                "detection": "1-10 scale for difficulty of detection",
                "task_type": "Recommended maintenance task type",
                "task_discipline": "Required discipline (Mechanical/Electrical/etc)",
                "task_detail": "Detailed task description",
                "task_frequency": "Recommended frequency"
            }}
            
            Return only a JSON array of failure modes, no additional text.
            Consider industry standards and OREDA failure mode data for {primary_details.get('equipment_class')} equipment.
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.choices[0].message.content.strip()
            
            # Try to parse JSON response
            try:
                failure_modes = json.loads(content)
                
                # Calculate overall severity and RPN for each failure mode
                for fm in failure_modes:
                    fm['severity_overall'] = max(
                        int(fm.get('severity_safety', 1)),
                        int(fm.get('severity_environment', 1)),
                        int(fm.get('severity_production', 1))
                    )
                    fm['unmitigated_rpn'] = (
                        fm['severity_overall'] * 
                        int(fm.get('occurrence', 1)) * 
                        int(fm.get('detection', 1))
                    )
                
                return failure_modes
                
            except json.JSONDecodeError:
                st.error("Failed to parse AI response. Please try again.")
                return []
                
        except Exception as e:
            st.error(f"Error generating AI failure modes: {str(e)}")
            return []
    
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
                        task_discipline, task_detail, task_frequency
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    self.db_manager.execute_query(fm_query, (
                        fmea_id, fm.get('component'), fm.get('failure_mode'),
                        fm.get('failure_mode_type'), fm.get('failure_effect'),
                        fm.get('failure_cause'), fm.get('severity_safety'),
                        fm.get('severity_environment'), fm.get('severity_production'),
                        fm.get('severity_overall'), fm.get('occurrence'),
                        fm.get('detection'), fm.get('unmitigated_rpn'),
                        fm.get('task_type'), fm.get('task_discipline'),
                        fm.get('task_detail'), fm.get('task_frequency')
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
                    'Task Frequency': fm.get('task_frequency', '')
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
                    'Task Frequency': fm.get('task_frequency', '')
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