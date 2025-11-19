import streamlit as st
import json
from datetime import datetime
from typing import List, Dict, Optional
from io import BytesIO
import pandas as pd
from utils.database import DatabaseManager
from modules.ai_assistant import AIAssistant
from modules.document_parser import DocumentParser
from modules.pdf_generator import PDFReportGenerator


class RCMGenerator:
    """RCM (Reliability-Centered Maintenance) Generator with AI assistance"""
    
    # Probability scale definitions
    PROBABILITY_SCALE = {
        'A': {'range': '0.1 to 1', 'midpoint': 0.3, 'description': 'Very High (>10% per year)'},
        'B': {'range': '0.01 to 0.1', 'midpoint': 0.03, 'description': 'High (1-10% per year)'},
        'C': {'range': '0.001 to 0.01', 'midpoint': 0.003, 'description': 'Medium (0.1-1% per year)'},
        'D': {'range': '0.0001 to 0.001', 'midpoint': 0.0003, 'description': 'Low (0.01-0.1% per year)'},
        'E': {'range': '<0.0001', 'midpoint': 0.00003, 'description': 'Very Low (<0.01% per year)'}
    }
    
    # Consequence scale definitions
    CONSEQUENCE_SCALE = {
        1: {'range': '40 million $', 'description': 'Catastrophic (>$40M)'},
        2: {'range': '4M $ to 40M $', 'description': 'Critical ($4M-$40M)'},
        3: {'range': '400K $ to 4M $', 'description': 'Marginal ($400K-$4M)'},
        4: {'range': '400K or less', 'description': 'Negligible (<$400K)'}
    }
    
    def __init__(self, db_manager: DatabaseManager, ai_assistant: AIAssistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
        
        # Initialize session state
        if 'rcm_mode' not in st.session_state:
            st.session_state.rcm_mode = None
        if 'rcm_primary_details' not in st.session_state:
            st.session_state.rcm_primary_details = {}
        if 'rcm_items' not in st.session_state:
            st.session_state.rcm_items = []
    
    def render(self):
        """Main render method for RCM Generator"""
        st.title("🔧 RCM (Reliability-Centered Maintenance) Generator")
        
        # Tab navigation
        tab1, tab2, tab3 = st.tabs(["📝 New RCM Analysis", "📚 RCM Repository", "📊 RCM Analytics"])
        
        with tab1:
            self._render_new_rcm()
        
        with tab2:
            self._render_rcm_repository()
        
        with tab3:
            self._render_rcm_analytics()
    
    def _render_new_rcm(self):
        """Render new RCM analysis interface"""
        st.subheader("Create New RCM Analysis")
        
        # Step 1: Primary Details
        if not st.session_state.rcm_primary_details:
            self._render_primary_details()
        
        # Step 2: Select Mode
        elif not st.session_state.rcm_mode:
            self._render_mode_selection()
        
        # Step 3: RCM Entry (Manual or AI-assisted)
        elif st.session_state.rcm_mode == 'manual':
            self._render_manual_rcm()
        elif st.session_state.rcm_mode == 'ai_assisted':
            self._render_ai_assisted_rcm()
    
    def _render_primary_details(self):
        """Collect primary RCM analysis details"""
        st.markdown("### 📋 Step 1: RCM Analysis Details")
        
        # Check for auto-fill data from Reliabot
        if "autofill_payloads" in st.session_state and "rcm" in st.session_state.autofill_payloads:
            autofill_data = st.session_state.autofill_payloads["rcm"]
            data = autofill_data.get("data", {})
            warnings = autofill_data.get("warnings", [])
            
            st.info(f"🤖 **Reliabot Auto-fill Ready**: {len(data.get('rcm_items', []))} RCM items extracted from uploaded document")
            
            # Show warnings if any
            if warnings:
                with st.expander(f"⚠️ {len(warnings)} Warnings"):
                    for warning in warnings:
                        st.caption(f"• {warning}")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Apply Auto-fill", key="apply_rcm_autofill", use_container_width=True, type="primary"):
                    # Apply the auto-filled data
                    st.session_state.rcm_primary_details = {
                        'title': data.get('equipment_name', 'RCM Analysis'),
                        'plant': "From document",
                        'functional_location': "From document",
                        'equipment_tag': data.get('equipment_name', 'Equipment-001'),
                        'equipment_class': "Centrifugal pump",  # Default, user can change
                        'system_description': data.get('equipment_description', ''),
                        'production_loss_per_day': 0.0,
                        'analyst_name': st.session_state.get('user_name', 'Analyst'),
                        'analysis_date': datetime.now().isoformat()
                    }
                    
                    # Apply RCM items with calculated values
                    PROBABILITY_SCALE = {
                        'A': 0.3, 'B': 0.03, 'C': 0.003, 'D': 0.0003, 'E': 0.00003
                    }
                    
                    rcm_items = []
                    for item in data.get('rcm_items', []):
                        # Calculate probability values
                        unmit_prob = item.get('unmitigated_probability', 'C')
                        unmit_prob_val = PROBABILITY_SCALE.get(unmit_prob, 0.003)
                        
                        mit_prob = item.get('mitigated_probability', 'D')
                        mit_prob_val = PROBABILITY_SCALE.get(mit_prob, 0.0003)
                        
                        # Calculate consequence values (simple defaults)
                        unmit_cons = item.get('unmitigated_consequence', 3)
                        unmit_cons_val = 1000000.0  # $1M default
                        
                        mit_cons = item.get('mitigated_consequence', 3)
                        mit_cons_val = 500000.0  # $500K default
                        
                        # Calculate effects
                        unmit_effect = unmit_prob_val * unmit_cons_val
                        mit_effect = mit_prob_val * mit_cons_val
                        
                        # Calculate BCR
                        task_cost = 10000.0  # $10K default
                        bcr = (unmit_effect - mit_effect) / task_cost if task_cost > 0 else 0
                        
                        rcm_items.append({
                            'system': item.get('system', 'System'),
                            'functions': item.get('functions', 'Functions'),
                            'functional_failure': item.get('functional_failure', 'Failure'),
                            'failure_mode': item.get('failure_mode', 'Failure Mode'),
                            'failure_cause': item.get('failure_cause', 'Cause'),
                            'failure_mechanism': item.get('failure_mechanism', 'General'),
                            'unmitigated_probability': unmit_prob,
                            'unmitigated_probability_value': unmit_prob_val,
                            'unmitigated_consequence': unmit_cons,
                            'unmitigated_consequence_value': unmit_cons_val,
                            'failure_effect': unmit_effect,
                            'task': item.get('task', 'Maintenance Task'),
                            'task_type': item.get('task_type', 'Preventive Maintenance'),
                            'task_cost': task_cost,
                            'task_details': item.get('task_details', 'See manual'),
                            'task_frequency': item.get('task_frequency', 'Quarterly'),
                            'mitigated_probability': mit_prob,
                            'mitigated_probability_value': mit_prob_val,
                            'mitigated_consequence': mit_cons,
                            'mitigated_consequence_value': mit_cons_val,
                            'mitigated_effect': mit_effect,
                            'bcr': bcr,
                            'responsibility': item.get('responsibility', 'Maintenance Team')
                        })
                    
                    st.session_state.rcm_items = rcm_items
                    st.session_state.rcm_mode = 'manual'
                    
                    # Clear the auto-fill payload
                    del st.session_state.autofill_payloads["rcm"]
                    
                    st.success(f"✅ Applied auto-fill! {len(rcm_items)} RCM items loaded.")
                    st.rerun()
            
            with col2:
                if st.button("❌ Discard", key="discard_rcm_autofill", use_container_width=True):
                    del st.session_state.autofill_payloads["rcm"]
                    st.success("Auto-fill data discarded")
                    st.rerun()
            
            st.markdown("---")
        
        with st.form("rcm_primary_details_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                title = st.text_input(
                    "RCM Analysis Title*",
                    placeholder="e.g., Centrifugal Pump P-101 RCM",
                    help="Descriptive title for this RCM analysis"
                )
                
                plant = st.text_input(
                    "Plant*",
                    placeholder="e.g., Refinery Unit 1",
                    help="Plant or facility name"
                )
                
                functional_location = st.text_input(
                    "Functional Location*",
                    placeholder="e.g., Area 100 - Pumping Station",
                    help="Specific functional location"
                )
                
                equipment_tag = st.text_input(
                    "Equipment Tag*",
                    placeholder="e.g., P-101",
                    help="Unique equipment identifier"
                )
            
            with col2:
                equipment_class = st.selectbox(
                    "Equipment Class*",
                    options=["Centrifugal pump", "Motor", "Compressor", "Turbine", "Transmitter"],
                    help="Select equipment classification"
                )
                
                system_description = st.text_area(
                    "System Description",
                    placeholder="Describe the system and its purpose",
                    help="Brief description of system function and criticality"
                )
                
                production_loss_per_day = st.number_input(
                    "Production Loss ($/day)*",
                    min_value=0.0,
                    value=0.0,
                    step=1000.0,
                    help="Financial loss per day when equipment fails"
                )
                
                analyst_name = st.text_input(
                    "Analyst Name*",
                    placeholder="Your name",
                    help="Person conducting the RCM analysis"
                )
                
                analysis_date = st.date_input(
                    "Analysis Date*",
                    value=datetime.now(),
                    help="Date of RCM analysis"
                )
            
            # Document upload section
            st.markdown("---")
            st.markdown("**📄 Upload Failure History or Related Documents (Optional)**")
            st.markdown("Upload existing failure records, maintenance logs, or related documents. Reliabot will analyze them to extract relevant failure modes and maintenance insights for RCM.")
            
            uploaded_file = st.file_uploader(
                "Choose a file", 
                type=['txt', 'pdf', 'docx', 'doc', 'xlsx', 'xls', 'csv'],
                help="Supported formats: Text, PDF, Word, Excel, CSV",
                key="rcm_file_upload"
            )
            
            submitted = st.form_submit_button("📝 Continue to RCM Mode Selection", use_container_width=True)
            
            if submitted:
                if not all([title, plant, functional_location, equipment_tag, analyst_name]):
                    st.error("Please fill in all required fields marked with *")
                else:
                    # Process uploaded document if provided
                    extracted_data = None
                    if uploaded_file is not None:
                        with st.spinner("📄 Parsing document and analyzing failure history..."):
                            parsed_doc = DocumentParser.parse_file(uploaded_file)
                            
                            if parsed_doc and parsed_doc.get('content'):
                                st.success(f"✅ Document parsed successfully: {parsed_doc.get('file_name')}")
                                
                                with st.spinner("🤖 Reliabot is analyzing the document for RCM insights..."):
                                    extracted_data = DocumentParser.analyze_failure_history(
                                        content=parsed_doc['content'],
                                        ai_assistant=self.ai_assistant,
                                        equipment_class=equipment_class,
                                        context="RCM"
                                    )
                                    
                                    if extracted_data:
                                        st.success(f"✅ Extracted {len(extracted_data.get('failure_modes', []))} failure modes and {len(extracted_data.get('maintenance_recommendations', []))} maintenance recommendations from document")
                            else:
                                st.warning(f"⚠️ Could not parse document: {parsed_doc.get('error', 'Unknown error')}")
                    
                    st.session_state.rcm_primary_details = {
                        'title': title,
                        'plant': plant,
                        'functional_location': functional_location,
                        'equipment_tag': equipment_tag,
                        'equipment_class': equipment_class,
                        'system_description': system_description,
                        'production_loss_per_day': production_loss_per_day,
                        'analyst_name': analyst_name,
                        'analysis_date': analysis_date.isoformat()
                    }
                    
                    # Store extracted data for use in next step
                    if extracted_data:
                        st.session_state.rcm_extracted_data = extracted_data
                    
                    st.rerun()
    
    def _render_mode_selection(self):
        """Select RCM entry mode"""
        st.markdown("### 🎯 Step 2: Select RCM Analysis Mode")
        
        # Display primary details summary
        with st.expander("📋 RCM Analysis Details", expanded=True):
            details = st.session_state.rcm_primary_details
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Title:** {details['title']}")
                st.write(f"**Plant:** {details['plant']}")
                st.write(f"**Equipment Tag:** {details['equipment_tag']}")
            with col2:
                st.write(f"**Equipment Class:** {details['equipment_class']}")
                st.write(f"**Production Loss:** ${details['production_loss_per_day']:,.2f}/day")
                st.write(f"**Analyst:** {details['analyst_name']}")
        
        # Display extracted data if available
        if 'rcm_extracted_data' in st.session_state and st.session_state.rcm_extracted_data:
            self._display_extracted_rcm_data()
        
        st.markdown("---")
        
        # Mode selection
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📝 Manual Entry Mode")
            st.info("""
            **Best for:**
            - Detailed custom analysis
            - Specific failure scenarios
            - Expert-driven RCM
            - Full control over all fields
            """)
            
            if st.button("🖊️ Start Manual RCM Entry", use_container_width=True, type="primary"):
                st.session_state.rcm_mode = 'manual'
                st.rerun()
        
        with col2:
            st.markdown("### 🤖 AI-Assisted Mode (Reliabot)")
            st.success("""
            **Best for:**
            - Quick RCM generation
            - OREDA-based analysis
            - Industry best practices
            - Comprehensive coverage
            """)
            
            if st.button("🚀 Start AI-Assisted RCM", use_container_width=True, type="primary"):
                st.session_state.rcm_mode = 'ai_assisted'
                st.rerun()
        
        # Reset button
        st.markdown("---")
        if st.button("🔄 Start Over"):
            st.session_state.rcm_primary_details = {}
            st.session_state.rcm_mode = None
            st.session_state.rcm_items = []
            st.rerun()
    
    def _render_manual_rcm(self):
        """Render manual RCM entry interface"""
        st.subheader("📝 Manual RCM Entry")
        
        # Display analysis details
        with st.expander("📋 Analysis Details"):
            st.json(st.session_state.rcm_primary_details)
        
        # Add RCM items
        st.markdown("### Add RCM Items")
        
        # Display existing items
        if st.session_state.rcm_items:
            st.markdown(f"**Current Items: {len(st.session_state.rcm_items)}**")
            self._display_rcm_items_summary()
        
        # Form to add new item
        self._render_rcm_item_form()
        
        # Save and submit buttons
        if st.session_state.rcm_items:
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("💾 Save as Draft", use_container_width=True):
                    self._save_rcm('Draft')
            
            with col2:
                if st.button("✅ Submit for Review", use_container_width=True, type="primary"):
                    self._save_rcm('Submitted')
            
            with col3:
                if st.button("📊 Preview Excel Format", use_container_width=True):
                    self._preview_excel_export()
    
    def _render_rcm_item_form(self):
        """Render form to add individual RCM item"""
        with st.form("add_rcm_item", clear_on_submit=True):
            st.markdown("#### Add New RCM Item")
            
            col1, col2 = st.columns(2)
            
            with col1:
                system = st.text_input("System*", placeholder="e.g., Pumping System")
                functions = st.text_area("Functions*", placeholder="Describe system functions", height=80)
                functional_failure = st.text_area("Functional Failure*", placeholder="How the function fails", height=80)
                failure_mode = st.text_input("Failure Mode*", placeholder="Specific failure mode")
                failure_cause = st.text_area("Failure Cause*", placeholder="Root cause of failure", height=80)
                failure_mechanism = st.text_input("Failure Mechanism", placeholder="e.g., Fatigue, Corrosion, Wear")
            
            with col2:
                st.markdown("**Unmitigated Risk Assessment**")
                unmitigated_probability = st.selectbox(
                    "Failure Probability*",
                    options=list(self.PROBABILITY_SCALE.keys()),
                    format_func=lambda x: f"{x} - {self.PROBABILITY_SCALE[x]['description']}"
                )
                
                unmitigated_consequence = st.selectbox(
                    "Failure Consequence*",
                    options=list(self.CONSEQUENCE_SCALE.keys()),
                    format_func=lambda x: f"{x} - {self.CONSEQUENCE_SCALE[x]['description']}"
                )
                
                # Calculate unmitigated effect
                unmit_prob_val = self.PROBABILITY_SCALE[unmitigated_probability]['midpoint']
                unmit_cons_val = self._get_consequence_value(unmitigated_consequence)
                unmit_effect = unmit_prob_val * unmit_cons_val
                
                st.metric("Unmitigated Failure Effect", f"${unmit_effect:,.2f}")
            
            st.markdown("---")
            st.markdown("**Maintenance Task & Mitigated Risk**")
            
            col3, col4 = st.columns(2)
            
            with col3:
                task = st.text_area("Recommended Task*", placeholder="Maintenance task to mitigate failure", height=80)
                task_type = st.selectbox(
                    "Task Type*",
                    options=["Preventive Maintenance", "Predictive Maintenance", "Condition Monitoring", 
                            "Inspection", "Replacement", "Redesign", "Operational Change"]
                )
                task_cost = st.number_input("Task Cost ($)*", min_value=0.0, value=0.0, step=100.0)
                task_details = st.text_area("Task Details", placeholder="Detailed task description", height=80)
                task_frequency = st.selectbox(
                    "Task Frequency*",
                    options=["Daily", "Weekly", "Monthly", "Quarterly", "Semi-annually", "Annually", "On Condition"]
                )
                responsibility = st.text_input("Responsibility", placeholder="e.g., Mechanical Team")
            
            with col4:
                st.markdown("**Mitigated Risk (After Task)**")
                mitigated_probability = st.selectbox(
                    "Mitigated Probability*",
                    options=list(self.PROBABILITY_SCALE.keys()),
                    format_func=lambda x: f"{x} - {self.PROBABILITY_SCALE[x]['description']}",
                    index=min(list(self.PROBABILITY_SCALE.keys()).index(unmitigated_probability) + 1, 4)
                )
                
                mitigated_consequence = st.selectbox(
                    "Mitigated Consequence*",
                    options=list(self.CONSEQUENCE_SCALE.keys()),
                    index=min(unmitigated_consequence, 3)
                )
                
                # Calculate mitigated effect
                mit_prob_val = self.PROBABILITY_SCALE[mitigated_probability]['midpoint']
                mit_cons_val = self._get_consequence_value(mitigated_consequence)
                mit_effect = mit_prob_val * mit_cons_val
                
                st.metric("Mitigated Failure Effect", f"${mit_effect:,.2f}")
                
                # Calculate BCR
                if task_cost > 0:
                    bcr = (unmit_effect - mit_effect) / task_cost
                    st.metric("BCR (Benefit-Cost Ratio)", f"{bcr:.2f}", 
                             delta="Good" if bcr > 1 else "Review", delta_color="normal" if bcr > 1 else "inverse")
                else:
                    bcr = 0
                    st.warning("Enter task cost to calculate BCR")
            
            submitted = st.form_submit_button("➕ Add RCM Item", use_container_width=True, type="primary")
            
            if submitted:
                if not all([system, functions, functional_failure, failure_mode, failure_cause, task, task_type]):
                    st.error("Please fill in all required fields marked with *")
                else:
                    # Add item to session state
                    rcm_item = {
                        'system': system,
                        'functions': functions,
                        'functional_failure': functional_failure,
                        'failure_mode': failure_mode,
                        'failure_cause': failure_cause,
                        'failure_mechanism': failure_mechanism,
                        'unmitigated_probability': unmitigated_probability,
                        'unmitigated_probability_value': unmit_prob_val,
                        'unmitigated_consequence': unmitigated_consequence,
                        'unmitigated_consequence_value': unmit_cons_val,
                        'failure_effect': unmit_effect,
                        'task': task,
                        'task_type': task_type,
                        'task_cost': task_cost,
                        'task_details': task_details,
                        'task_frequency': task_frequency,
                        'mitigated_probability': mitigated_probability,
                        'mitigated_probability_value': mit_prob_val,
                        'mitigated_consequence': mitigated_consequence,
                        'mitigated_consequence_value': mit_cons_val,
                        'mitigated_effect': mit_effect,
                        'bcr': bcr,
                        'responsibility': responsibility
                    }
                    
                    st.session_state.rcm_items.append(rcm_item)
                    st.success(f"✅ RCM item added successfully! Total items: {len(st.session_state.rcm_items)}")
                    st.rerun()
    
    def _get_consequence_value(self, consequence_level: int) -> float:
        """Calculate consequence value based on production loss and typical downtime"""
        production_loss_per_day = st.session_state.rcm_primary_details.get('production_loss_per_day', 0)
        
        # Estimate downtime days based on consequence level
        downtime_days = {
            1: 30,   # Catastrophic: ~1 month downtime
            2: 14,   # Critical: ~2 weeks downtime
            3: 7,    # Marginal: ~1 week downtime
            4: 1     # Negligible: ~1 day downtime
        }
        
        return production_loss_per_day * downtime_days.get(consequence_level, 1)
    
    def _display_rcm_items_summary(self):
        """Display summary of RCM items"""
        for idx, item in enumerate(st.session_state.rcm_items):
            with st.expander(f"Item {idx + 1}: {item['system']} - {item['failure_mode']}", expanded=False):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**Function:** {item['functions'][:100]}...")
                    st.write(f"**Probability:** {item['unmitigated_probability']} → {item['mitigated_probability']}")
                with col2:
                    st.write(f"**Task:** {item['task_type']}")
                    st.write(f"**Cost:** ${item['task_cost']:,.2f}")
                with col3:
                    st.write(f"**Effect:** ${item['failure_effect']:,.2f} → ${item['mitigated_effect']:,.2f}")
                    st.write(f"**BCR:** {item['bcr']:.2f}")
                
                if st.button(f"🗑️ Remove Item {idx + 1}", key=f"remove_{idx}"):
                    st.session_state.rcm_items.pop(idx)
                    st.rerun()
    
    def _render_ai_assisted_rcm(self):
        """Render AI-assisted RCM generation interface"""
        st.subheader("🤖 AI-Assisted RCM Generation with Reliabot")
        
        # Display analysis details
        with st.expander("📋 Analysis Details"):
            st.json(st.session_state.rcm_primary_details)
        
        # AI generation controls
        col1, col2 = st.columns(2)
        
        with col1:
            num_items = st.slider(
                "Number of RCM Items to Generate",
                min_value=3,
                max_value=15,
                value=5,
                help="Reliabot will generate this many RCM items"
            )
        
        with col2:
            detail_level = st.selectbox(
                "Detail Level",
                options=["Standard", "Detailed", "Comprehensive"],
                help="Level of detail in RCM analysis"
            )
        
        # Focus areas
        focus_areas = st.multiselect(
            "Focus Areas (Optional)",
            options=["Safety Critical", "Production Critical", "High Maintenance Cost", 
                    "Frequent Failures", "Environmental Impact", "Quality Impact"],
            help="Specific areas to emphasize in RCM analysis"
        )
        
        # Generate button
        if st.button("🚀 Generate AI-Assisted RCM", type="primary", use_container_width=True):
            if not st.session_state.rcm_items:
                ai_rcm_items = self._generate_ai_rcm_items(detail_level, num_items, focus_areas)
                
                if ai_rcm_items:
                    st.session_state.rcm_items = ai_rcm_items
                    st.rerun()
                else:
                    st.error("Failed to generate RCM. Please try again.")
        
        # Display generated items
        if st.session_state.rcm_items:
            st.success(f"✅ Reliabot generated {len(st.session_state.rcm_items)} RCM items")
            st.info("Review and edit the items below before saving.")
            
            self._display_rcm_items_summary()
            
            # Save options
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("💾 Save as Draft", use_container_width=True):
                    self._save_rcm('Draft')
            
            with col2:
                if st.button("✅ Submit for Review", use_container_width=True, type="primary"):
                    self._save_rcm('Submitted')
            
            with col3:
                if st.button("📊 Preview Excel Format", use_container_width=True):
                    self._preview_excel_export()
    
    def _generate_ai_rcm_items(self, detail_level: str, num_items: int, focus_areas: List[str]) -> List[Dict]:
        """Generate RCM items using Reliabot"""
        try:
            primary_details = st.session_state.rcm_primary_details
            
            # Create specialized prompt for Reliabot
            prompt = f"""
            I need you to generate {num_items} comprehensive RCM (Reliability-Centered Maintenance) analysis items based on industry standards and OREDA reliability data.
            
            EQUIPMENT DETAILS:
            - Plant: {primary_details.get('plant')}
            - Functional Location: {primary_details.get('functional_location')}
            - Equipment Tag: {primary_details.get('equipment_tag')}
            - Equipment Class: {primary_details.get('equipment_class')}
            - System Description: {primary_details.get('system_description', 'N/A')}
            - Production Loss: ${primary_details.get('production_loss_per_day', 0)}/day
            
            ANALYSIS REQUIREMENTS:
            - Detail Level: {detail_level}
            - Focus Areas: {', '.join(focus_areas) if focus_areas else 'General comprehensive analysis'}
            - Number of Items: {num_items}
            
            PROBABILITY SCALE (use letter codes):
            - A: Very High (0.1 to 1, ~0.3 midpoint) - >10% per year
            - B: High (0.01 to 0.1, ~0.03 midpoint) - 1-10% per year  
            - C: Medium (0.001 to 0.01, ~0.003 midpoint) - 0.1-1% per year
            - D: Low (0.0001 to 0.001, ~0.0003 midpoint) - 0.01-0.1% per year
            - E: Very Low (<0.0001, ~0.00003 midpoint) - <0.01% per year
            
            CONSEQUENCE SCALE (use numeric codes):
            - 1: Catastrophic (>$40M financial impact)
            - 2: Critical ($4M-$40M financial impact)
            - 3: Marginal ($400K-$4M financial impact)
            - 4: Negligible (<$400K financial impact)
            
            Please provide a JSON array with {num_items} RCM items. For each item, include:
            1. system: The system being analyzed
            2. functions: System functions description
            3. functional_failure: How the function fails
            4. failure_mode: Specific failure mode
            5. failure_cause: Root cause of failure
            6. failure_mechanism: Mechanism (e.g., Fatigue, Corrosion, Wear, etc.)
            7. unmitigated_probability: Letter code (A, B, C, D, or E)
            8. unmitigated_consequence: Numeric code (1, 2, 3, or 4)
            9. task: Recommended maintenance task
            10. task_type: Type from [Preventive Maintenance, Predictive Maintenance, Condition Monitoring, Inspection, Replacement, Redesign, Operational Change]
            11. task_cost: Estimated cost in dollars
            12. task_details: Detailed task description
            13. task_frequency: Frequency [Daily, Weekly, Monthly, Quarterly, Semi-annually, Annually, On Condition]
            14. mitigated_probability: Letter code after task (typically 1-2 levels better)
            15. mitigated_consequence: Numeric code after task (typically same or 1 level better)
            16. responsibility: Who performs the task (e.g., Mechanical Team, Operations, I&E)
            
            Note: System failure effects will be calculated as probability × consequence. BCR (Benefit-Cost Ratio) will be calculated as (unmitigated_effect - mitigated_effect) / task_cost.
            
            Please respond with ONLY the JSON array, no additional text or explanation. Base your analysis on industry standards and OREDA reliability data for {primary_details.get('equipment_class')} equipment.
            """
            
            # Use Reliabot for RCM generation
            with st.spinner("🤖 Reliabot is analyzing equipment and generating comprehensive RCM analysis... This may take up to 90 seconds."):
                reliabot_response = self.ai_assistant.chat_with_reliabot(prompt)
            
            if reliabot_response.get('error'):
                st.error(f"Reliabot error: {reliabot_response['error']}")
                return []
            
            response_content = reliabot_response.get('response', '').strip()
            
            if not response_content:
                st.error("No response from Reliabot. Please try again.")
                return []
            
            # Extract JSON from response
            try:
                import re
                json_match = re.search(r'\[.*\]', response_content, re.DOTALL)
                
                if json_match:
                    json_str = json_match.group(0)
                    rcm_items = json.loads(json_str)
                else:
                    rcm_items = json.loads(response_content)
                
                if not isinstance(rcm_items, list):
                    rcm_items = [rcm_items]
                
                # Process and calculate values for each item
                processed_items = []
                for item in rcm_items:
                    try:
                        # Get probability and consequence values
                        unmit_prob = item.get('unmitigated_probability', 'C').upper()
                        unmit_prob_val = self.PROBABILITY_SCALE.get(unmit_prob, self.PROBABILITY_SCALE['C'])['midpoint']
                        
                        unmit_cons = int(item.get('unmitigated_consequence', 3))
                        unmit_cons_val = self._get_consequence_value(unmit_cons)
                        
                        mit_prob = item.get('mitigated_probability', 'D').upper()
                        mit_prob_val = self.PROBABILITY_SCALE.get(mit_prob, self.PROBABILITY_SCALE['D'])['midpoint']
                        
                        mit_cons = int(item.get('mitigated_consequence', 3))
                        mit_cons_val = self._get_consequence_value(mit_cons)
                        
                        # Calculate effects
                        unmit_effect = unmit_prob_val * unmit_cons_val
                        mit_effect = mit_prob_val * mit_cons_val
                        
                        # Calculate BCR
                        task_cost = float(item.get('task_cost', 1000))
                        bcr = (unmit_effect - mit_effect) / task_cost if task_cost > 0 else 0
                        
                        # Build complete item
                        processed_item = {
                            'system': item.get('system', 'Unknown System'),
                            'functions': item.get('functions', ''),
                            'functional_failure': item.get('functional_failure', ''),
                            'failure_mode': item.get('failure_mode', ''),
                            'failure_cause': item.get('failure_cause', ''),
                            'failure_mechanism': item.get('failure_mechanism', ''),
                            'unmitigated_probability': unmit_prob,
                            'unmitigated_probability_value': unmit_prob_val,
                            'unmitigated_consequence': unmit_cons,
                            'unmitigated_consequence_value': unmit_cons_val,
                            'failure_effect': unmit_effect,
                            'task': item.get('task', ''),
                            'task_type': item.get('task_type', 'Preventive Maintenance'),
                            'task_cost': task_cost,
                            'task_details': item.get('task_details', ''),
                            'task_frequency': item.get('task_frequency', 'Quarterly'),
                            'mitigated_probability': mit_prob,
                            'mitigated_probability_value': mit_prob_val,
                            'mitigated_consequence': mit_cons,
                            'mitigated_consequence_value': mit_cons_val,
                            'mitigated_effect': mit_effect,
                            'bcr': bcr,
                            'responsibility': item.get('responsibility', 'Maintenance Team')
                        }
                        
                        processed_items.append(processed_item)
                        
                    except (ValueError, TypeError, KeyError) as e:
                        st.warning(f"Error processing RCM item: {e}")
                        continue
                
                st.success(f"✅ Reliabot generated {len(processed_items)} RCM items successfully!")
                return processed_items
                
            except json.JSONDecodeError as e:
                st.error(f"Failed to parse Reliabot response as JSON. Error: {e}")
                st.error(f"Response preview: {response_content[:500]}...")
                return []
                
        except Exception as e:
            st.error(f"Error generating AI RCM: {str(e)}")
            return []
    
    def _save_rcm(self, status: str):
        """Save RCM analysis to database"""
        try:
            primary_details = st.session_state.rcm_primary_details
            rcm_items = st.session_state.rcm_items
            
            # Insert RCM analysis
            rcm_query = """
            INSERT INTO rcm_analysis (
                title, plant, functional_location, equipment_tag, equipment_class,
                system_description, production_loss_per_day, analyst, analysis_date,
                status, ai_generated, approval_status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """
            
            rcm_result = self.db_manager.execute_query(rcm_query, (
                primary_details.get('title'),
                primary_details.get('plant'),
                primary_details.get('functional_location'),
                primary_details.get('equipment_tag'),
                primary_details.get('equipment_class'),
                primary_details.get('system_description', ''),
                primary_details.get('production_loss_per_day', 0),
                primary_details.get('analyst_name'),
                primary_details.get('analysis_date'),
                status,
                st.session_state.rcm_mode == 'ai_assisted',
                'Pending'
            ), return_result=True)
            
            if rcm_result:
                rcm_id = rcm_result[0]['id']
                
                # Insert RCM items
                for item in rcm_items:
                    item_query = """
                    INSERT INTO rcm_items (
                        rcm_id, system, functions, functional_failure, failure_mode,
                        failure_cause, failure_mechanism, unmitigated_probability,
                        unmitigated_probability_value, unmitigated_consequence,
                        unmitigated_consequence_value, failure_effect, task, task_type,
                        task_cost, task_details, task_frequency, mitigated_probability,
                        mitigated_probability_value, mitigated_consequence,
                        mitigated_consequence_value, mitigated_effect, bcr, responsibility
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    self.db_manager.execute_query(item_query, (
                        rcm_id, item.get('system'), item.get('functions'),
                        item.get('functional_failure'), item.get('failure_mode'),
                        item.get('failure_cause'), item.get('failure_mechanism'),
                        item.get('unmitigated_probability'), item.get('unmitigated_probability_value'),
                        item.get('unmitigated_consequence'), item.get('unmitigated_consequence_value'),
                        item.get('failure_effect'), item.get('task'), item.get('task_type'),
                        item.get('task_cost'), item.get('task_details'), item.get('task_frequency'),
                        item.get('mitigated_probability'), item.get('mitigated_probability_value'),
                        item.get('mitigated_consequence'), item.get('mitigated_consequence_value'),
                        item.get('mitigated_effect'), item.get('bcr'), item.get('responsibility')
                    ))
                
                st.success(f"✅ RCM saved successfully! RCM ID: {rcm_id}")
                st.success(f"Status: {status}")
                
                # Reset session state
                for key in list(st.session_state.keys()):
                    if key.startswith('rcm_'):
                        del st.session_state[key]
                
                st.rerun()
                
        except Exception as e:
            st.error(f"Error saving RCM: {str(e)}")
    
    def _preview_excel_export(self):
        """Preview Excel export format"""
        try:
            primary_details = st.session_state.rcm_primary_details
            rcm_items = st.session_state.rcm_items
            
            # Create DataFrame matching Excel format
            export_data = []
            
            for item in rcm_items:
                export_data.append({
                    'System': item.get('system', ''),
                    'Functions': item.get('functions', ''),
                    'Functional Failure': item.get('functional_failure', ''),
                    'Failure mode': item.get('failure_mode', ''),
                    'Failure Cause': item.get('failure_cause', ''),
                    'Failure Mechanism': item.get('failure_mechanism', ''),
                    'Unmitigated Failure Probability': item.get('unmitigated_probability', ''),
                    'Unmitigated Failure Consequence': item.get('unmitigated_consequence', ''),
                    'Failure Effect=Failure Probability*Failure Consequence': f"${item.get('failure_effect', 0):,.2f}",
                    'Task ': item.get('task', ''),
                    'Task Type': item.get('task_type', ''),
                    'Task Cost': f"${item.get('task_cost', 0):,.2f}",
                    'Task Details': item.get('task_details', ''),
                    'Task Frequency': item.get('task_frequency', ''),
                    'Mitigated Failure Probability': item.get('mitigated_probability', ''),
                    'Mitigated Failure consequence': item.get('mitigated_consequence', ''),
                    'BCR=Benefit to Cost Ratio = (Unmitigated Consequence-Mitigated Consequence)/Task cost': f"{item.get('bcr', 0):.2f}",
                    'Responsibility': item.get('responsibility', '')
                })
            
            df = pd.DataFrame(export_data)
            
            # Display preview
            st.markdown("### 📊 Excel Export Preview")
            st.dataframe(df, use_container_width=True)
            
            # Add RCM metadata
            st.markdown("### 📋 RCM Metadata")
            metadata_df = pd.DataFrame([
                ['Title', primary_details.get('title', '')],
                ['Plant', primary_details.get('plant', '')],
                ['Functional Location', primary_details.get('functional_location', '')],
                ['Equipment Tag', primary_details.get('equipment_tag', '')],
                ['Equipment Class', primary_details.get('equipment_class', '')],
                ['Production Loss ($/day)', f"${primary_details.get('production_loss_per_day', 0):,.2f}"],
                ['Analyst', primary_details.get('analyst_name', '')],
                ['Analysis Date', primary_details.get('analysis_date', '')]
            ])
            metadata_df.columns = ['Field', 'Value']
            
            st.dataframe(metadata_df, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error creating preview: {str(e)}")
    
    def _render_rcm_repository(self):
        """Render RCM repository with search and export"""
        st.subheader("📚 RCM Repository")
        
        # Fetch all RCM analyses
        rcm_query = "SELECT * FROM rcm_analysis ORDER BY created_at DESC"
        rcm_analyses = self.db_manager.fetch_data(rcm_query)
        
        if not rcm_analyses:
            st.info("No RCM analyses found. Create your first RCM analysis!")
            return
        
        # Statistics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total RCM Analyses", len(rcm_analyses))
        with col2:
            draft_count = len([r for r in rcm_analyses if r.get('status') == 'Draft'])
            st.metric("Draft", draft_count)
        with col3:
            submitted_count = len([r for r in rcm_analyses if r.get('status') == 'Submitted'])
            st.metric("Submitted", submitted_count)
        with col4:
            ai_generated = len([r for r in rcm_analyses if r.get('ai_generated')])
            st.metric("AI Generated", ai_generated)
        
        # Search and filter
        st.markdown("---")
        search_term = st.text_input("🔍 Search RCM", placeholder="Search by title, equipment tag, or plant")
        
        # Display RCM analyses
        for rcm in rcm_analyses:
            if search_term and search_term.lower() not in str(rcm).lower():
                continue
            
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.markdown(f"### {rcm['title']}")
                    st.write(f"**Equipment:** {rcm.get('equipment_tag')} | **Plant:** {rcm.get('plant')}")
                
                with col2:
                    status_color = "🟢" if rcm.get('status') == 'Submitted' else "🟡"
                    st.write(f"{status_color} **Status:** {rcm.get('status')}")
                    if rcm.get('ai_generated'):
                        st.info("🤖 AI Generated")
                
                with col3:
                    if st.button("📊 View Details", key=f"view_rcm_{rcm['id']}"):
                        self._display_rcm_details(rcm['id'])
                    
                    col_exp1, col_exp2 = st.columns(2)
                    with col_exp1:
                        if st.button("📄 Excel", key=f"export_excel_rcm_{rcm['id']}", use_container_width=True):
                            self._export_rcm_to_excel(rcm['id'])
                    with col_exp2:
                        if st.button("📑 PDF", key=f"export_pdf_rcm_{rcm['id']}", use_container_width=True):
                            self._export_rcm_to_pdf(rcm['id'])
                
                st.markdown("---")
    
    def _display_rcm_details(self, rcm_id: int):
        """Display detailed RCM information in horizontal dialog"""
        try:
            # Get RCM analysis
            rcm_query = "SELECT * FROM rcm_analysis WHERE id = %s"
            rcm = self.db_manager.fetch_data(rcm_query, (rcm_id,))[0]
            
            # Get RCM items
            items_query = "SELECT * FROM rcm_items WHERE rcm_id = %s ORDER BY id"
            rcm_items = self.db_manager.fetch_data(items_query, (rcm_id,))
            
            # Open dialog modal
            @st.dialog(f"📋 RCM Details: {rcm['title']}", width="large")
            def show_rcm_dialog():
                # RCM Summary in horizontal layout
                st.markdown("### 📊 RCM Summary")
                
                # First row of summary
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.write(f"**Title:** {rcm['title']}")
                with col2:
                    st.write(f"**Plant:** {rcm.get('plant', 'N/A')}")
                with col3:
                    st.write(f"**Equipment Tag:** {rcm.get('equipment_tag', 'N/A')}")
                with col4:
                    st.write(f"**Equipment Class:** {rcm.get('equipment_class', 'N/A')}")
                
                # Second row of summary
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.write(f"**Analyst:** {rcm.get('analyst', 'N/A')}")
                with col2:
                    st.write(f"**Analysis Date:** {rcm.get('analysis_date', 'N/A')}")
                with col3:
                    st.write(f"**Production Loss:** ${rcm.get('production_loss_per_day', 0):,.2f}/day")
                with col4:
                    status_color = "🟢" if rcm.get('status') == 'Approved' else "🟡" if rcm.get('status') == 'Submitted' else "⚪"
                    ai_badge = "🤖 AI" if rcm.get('ai_generated') else ""
                    st.write(f"**Status:** {status_color} {rcm.get('status', 'N/A')} {ai_badge}")
                
                st.markdown("---")
                
                # RCM Items with horizontal layout
                st.markdown(f"### 📋 RCM Items ({len(rcm_items)} items)")
                
                for idx, item in enumerate(rcm_items):
                    with st.expander(f"**Item {idx + 1}:** {item.get('system')} - {item.get('failure_mode')}", expanded=False):
                        # System Information - Horizontal layout
                        st.markdown("**System & Failure Information**")
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.write(f"**System:** {item.get('system')}")
                        with col2:
                            st.write(f"**Failure Mode:** {item.get('failure_mode')}")
                        with col3:
                            st.write(f"**Mechanism:** {item.get('failure_mechanism', 'N/A')}")
                        with col4:
                            st.write(f"**Task Type:** {item.get('task_type')}")
                        
                        # Functions and Failures - Horizontal layout
                        col1, col2 = st.columns(2)
                        with col1:
                            st.text_area("Functions", value=item.get('functions', 'N/A'), height=80, disabled=True, key=f"func_{rcm_id}_{idx}")
                        with col2:
                            st.text_area("Functional Failure", value=item.get('functional_failure', 'N/A'), height=80, disabled=True, key=f"ff_{rcm_id}_{idx}")
                        
                        # Failure details - Horizontal layout
                        col1, col2 = st.columns(2)
                        with col1:
                            st.text_area("Failure Cause", value=item.get('failure_cause', 'N/A'), height=80, disabled=True, key=f"fc_{rcm_id}_{idx}")
                        with col2:
                            st.text_area("Task Details", value=item.get('task_details', 'N/A'), height=80, disabled=True, key=f"td_{rcm_id}_{idx}")
                        
                        st.markdown("---")
                        
                        # Risk Assessment - Horizontal layout
                        st.markdown("**Risk Assessment & Task Information**")
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.markdown("**Unmitigated Risk**")
                            st.write(f"Probability: **{item.get('unmitigated_probability')}**")
                            st.write(f"Value: {item.get('unmitigated_probability_value')}")
                            st.write(f"Consequence: **{item.get('unmitigated_consequence')}**")
                            st.write(f"Value: ${item.get('unmitigated_consequence_value', 0):,.2f}")
                            st.write(f"**Effect:** ${item.get('failure_effect', 0):,.2f}")
                        
                        with col2:
                            st.markdown("**Maintenance Task**")
                            st.write(f"Frequency: {item.get('task_frequency')}")
                            st.write(f"Cost: ${item.get('task_cost', 0):,.2f}")
                            st.write(f"Responsibility: {item.get('responsibility', 'N/A')}")
                        
                        with col3:
                            st.markdown("**Mitigated Risk**")
                            st.write(f"Probability: **{item.get('mitigated_probability')}**")
                            st.write(f"Value: {item.get('mitigated_probability_value')}")
                            st.write(f"Consequence: **{item.get('mitigated_consequence')}**")
                            st.write(f"Value: ${item.get('mitigated_consequence_value', 0):,.2f}")
                            st.write(f"**Effect:** ${item.get('mitigated_effect', 0):,.2f}")
                        
                        with col4:
                            st.markdown("**Cost-Benefit**")
                            bcr = item.get('bcr', 0)
                            bcr_color = "🟢" if bcr > 1 else "🔴"
                            st.metric("BCR", f"{bcr:.2f}", delta=bcr_color)
                            
                            risk_reduction = item.get('failure_effect', 0) - item.get('mitigated_effect', 0)
                            st.write(f"**Risk Reduction:** ${risk_reduction:,.2f}")
                        
                        st.markdown("---")
            
            # Call the dialog
            show_rcm_dialog()
                
        except Exception as e:
            st.error(f"Error displaying RCM details: {str(e)}")
    
    def _display_extracted_rcm_data(self):
        """Display extracted RCM data from uploaded document for validation"""
        extracted_data = st.session_state.rcm_extracted_data
        
        with st.expander("📄 Extracted Insights from Document", expanded=True):
            st.markdown("### Review Extracted Information")
            st.markdown("Reliabot has analyzed your uploaded document. Review the extracted insights that can help guide your RCM analysis.")
            
            # Display data quality
            if extracted_data.get('data_quality'):
                st.info(f"**Data Quality:** {extracted_data['data_quality']}")
            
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
            
            # Display failure modes
            failure_modes = extracted_data.get('failure_modes', [])
            if failure_modes:
                st.markdown("---")
                st.markdown(f"### 📋 Identified Failure Modes ({len(failure_modes)})")
                
                for idx, fm in enumerate(failure_modes):
                    with st.container():
                        confidence_color = "🟢" if fm.get('confidence') == 'high' else "🟡" if fm.get('confidence') == 'medium' else "🔴"
                        st.markdown(f"**{idx + 1}. {fm.get('failure_mode', 'N/A')}** {confidence_color}")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if fm.get('equipment_component'):
                                st.write(f"**Component:** {fm.get('equipment_component')}")
                            if fm.get('cause'):
                                st.write(f"**Cause:** {fm.get('cause')}")
                            if fm.get('effect'):
                                st.write(f"**Effect:** {fm.get('effect')}")
                        
                        with col2:
                            if fm.get('frequency'):
                                st.write(f"**Frequency:** {fm.get('frequency')}")
                            if fm.get('severity'):
                                st.write(f"**Severity:** {fm.get('severity')}")
                            if fm.get('corrective_action'):
                                st.write(f"**Recommended Action:** {fm.get('corrective_action')}")
                        
                        if idx < len(failure_modes) - 1:
                            st.markdown("---")
            
            st.markdown("---")
            st.info("💡 **Tip:** Use these insights to inform your manual RCM entry or enhance the AI-assisted analysis. The AI will incorporate this information if you select AI-assisted mode.")
            
            # Button to acknowledge and continue
            if st.button("✅ Acknowledge & Continue", type="primary"):
                # Keep the data for AI-assisted mode to use
                st.rerun()
    
    def _export_rcm_to_excel(self, rcm_id: int):
        """Export RCM to Excel format"""
        try:
            # Get RCM data
            rcm_query = "SELECT * FROM rcm_analysis WHERE id = %s"
            rcm = self.db_manager.fetch_data(rcm_query, (rcm_id,))[0]
            
            # Get RCM items
            items_query = "SELECT * FROM rcm_items WHERE rcm_id = %s ORDER BY id"
            rcm_items = self.db_manager.fetch_data(items_query, (rcm_id,))
            
            if not rcm_items:
                st.warning("No RCM items found for this analysis")
                return
            
            # Create Excel data
            export_data = []
            
            for item in rcm_items:
                export_data.append({
                    'System': item.get('system', ''),
                    'Functions': item.get('functions', ''),
                    'Functional Failure': item.get('functional_failure', ''),
                    'Failure mode': item.get('failure_mode', ''),
                    'Failure Cause': item.get('failure_cause', ''),
                    'Failure Mechanism': item.get('failure_mechanism', ''),
                    'Unmitigated Failure Probability': item.get('unmitigated_probability', ''),
                    'Unmitigated Failure Consequence': item.get('unmitigated_consequence', ''),
                    'Failure Effect=Failure Probability*Failure Consequence': item.get('failure_effect', 0),
                    'Task ': item.get('task', ''),
                    'Task Type': item.get('task_type', ''),
                    'Task Cost': item.get('task_cost', 0),
                    'Task Details': item.get('task_details', ''),
                    'Task Frequency': item.get('task_frequency', ''),
                    'Mitigated Failure Probability': item.get('mitigated_probability', ''),
                    'Mitigated Failure consequence': item.get('mitigated_consequence', ''),
                    'BCR=Benefit to Cost Ratio = (Unmitigated Consequence-Mitigated Consequence)/Task cost': item.get('bcr', 0),
                    'Responsibility': item.get('responsibility', '')
                })
            
            df = pd.DataFrame(export_data)
            
            # Create Excel file in memory
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl', mode='wb') as writer:
                # Write main RCM data
                df.to_excel(writer, sheet_name='RCM_Analysis', index=False)
                
                # Write metadata sheet
                metadata = pd.DataFrame([
                    ['RCM Title', rcm.get('title', '')],
                    ['Plant', rcm.get('plant', '')],
                    ['Functional Location', rcm.get('functional_location', '')],
                    ['Equipment Tag', rcm.get('equipment_tag', '')],
                    ['Equipment Class', rcm.get('equipment_class', '')],
                    ['Production Loss ($/day)', rcm.get('production_loss_per_day', 0)],
                    ['Analyst', rcm.get('analyst', '')],
                    ['Analysis Date', rcm.get('analysis_date', '')],
                    ['Status', rcm.get('status', '')],
                    ['AI Generated', 'Yes' if rcm.get('ai_generated') else 'No']
                ])
                metadata.columns = ['Field', 'Value']
                metadata.to_excel(writer, sheet_name='RCM_Metadata', index=False)
            
            # Provide download
            filename = f"RCM_{rcm.get('equipment_tag', 'Unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            st.download_button(
                label="📥 Download Excel File",
                data=output.getvalue(),
                file_name=filename,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            st.success(f"✅ Excel file ready for download: {filename}")
            
        except Exception as e:
            st.error(f"Error exporting to Excel: {str(e)}")
    
    def _export_rcm_to_pdf(self, rcm_id: int):
        """Export RCM to PDF format with comprehensive details"""
        try:
            # Get RCM data
            rcm_query = "SELECT * FROM rcm_analysis WHERE id = %s"
            rcm_data = self.db_manager.fetch_data(rcm_query, (rcm_id,))
            
            if not rcm_data:
                st.warning("RCM analysis not found")
                return
            
            rcm = rcm_data[0]
            
            # Get RCM items
            items_query = "SELECT * FROM rcm_items WHERE rcm_id = %s ORDER BY id"
            rcm_items = self.db_manager.fetch_data(items_query, (rcm_id,))
            
            if not rcm_items:
                st.warning("No RCM items found for this analysis")
                return
            
            # Generate PDF using PDF generator
            pdf_generator = PDFReportGenerator()
            pdf_buffer = pdf_generator.generate_rcm_report(rcm, rcm_items)
            
            # Provide download
            filename = f"RCM_Report_{rcm.get('equipment_tag', 'Unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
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
    
    def _render_rcm_analytics(self):
        """Render RCM analytics and insights"""
        st.subheader("📊 RCM Analytics & Insights")
        
        # Fetch all RCM items
        items_query = """
        SELECT ri.*, ra.equipment_class, ra.plant
        FROM rcm_items ri
        JOIN rcm_analysis ra ON ri.rcm_id = ra.id
        """
        rcm_items = self.db_manager.fetch_data(items_query)
        
        if not rcm_items:
            st.info("No RCM data available for analytics")
            return
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_items = len(rcm_items)
            st.metric("Total RCM Items", total_items)
        
        with col2:
            high_bcr_items = len([i for i in rcm_items if i.get('bcr', 0) > 1])
            st.metric("High BCR Items (>1)", high_bcr_items)
        
        with col3:
            avg_bcr = sum([i.get('bcr', 0) for i in rcm_items]) / len(rcm_items) if rcm_items else 0
            st.metric("Average BCR", f"{avg_bcr:.2f}")
        
        with col4:
            total_cost = sum([i.get('task_cost', 0) for i in rcm_items])
            st.metric("Total Task Cost", f"${total_cost:,.0f}")
        
        # Charts and analysis
        st.markdown("---")
        
        # BCR Distribution
        st.markdown("### BCR Distribution")
        bcr_data = pd.DataFrame([
            {'Item': f"Item {idx+1}", 'BCR': item.get('bcr', 0), 'System': item.get('system', 'Unknown')}
            for idx, item in enumerate(rcm_items)
        ])
        st.bar_chart(bcr_data.set_index('Item')['BCR'])
        
        # Task type distribution
        st.markdown("### Task Type Distribution")
        task_types = {}
        for item in rcm_items:
            task_type = item.get('task_type', 'Unknown')
            task_types[task_type] = task_types.get(task_type, 0) + 1
        
        task_df = pd.DataFrame(list(task_types.items()), columns=['Task Type', 'Count'])
        st.bar_chart(task_df.set_index('Task Type'))
        
        st.success("✅ RCM analytics dashboard ready!")
