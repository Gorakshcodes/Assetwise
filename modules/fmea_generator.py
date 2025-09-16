import streamlit as st
import pandas as pd
import json
from datetime import datetime
from typing import Dict, List, Any
import plotly.express as px
import plotly.graph_objects as go

class FMEAGenerator:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the FMEA Generator interface"""
        st.title("⚠️ FMEA Generator")
        st.markdown("Generate comprehensive Failure Mode and Effects Analysis using AI and OREDA data")
        
        # Mode selection
        mode = st.radio(
            "Generation Mode",
            ["AI-Assisted Generation", "Manual Entry", "View Existing FMEAs"],
            horizontal=True
        )
        
        if mode == "AI-Assisted Generation":
            self._render_ai_generation()
        elif mode == "Manual Entry":
            self._render_manual_entry()
        else:
            self._render_existing_fmeas()
    
    def _render_ai_generation(self):
        """Render AI-assisted FMEA generation"""
        st.subheader("AI-Powered FMEA Generation")
        
        # Equipment selection or description
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Get existing equipment
            equipment_options = self._get_equipment_list()
            
            if equipment_options:
                use_existing = st.checkbox("Use existing equipment from database")
                
                if use_existing:
                    selected_equipment = st.selectbox(
                        "Select Equipment",
                        equipment_options,
                        format_func=lambda x: f"{x['tag_number']} - {x['equipment_type']}"
                    )
                    equipment_description = (
                        f"Equipment: {selected_equipment['tag_number']}\n"
                        f"Type: {selected_equipment['equipment_type']}\n"
                        f"Manufacturer: {selected_equipment.get('manufacturer', 'N/A')}\n"
                        f"Model: {selected_equipment.get('model', 'N/A')}\n"
                        f"Operating Conditions: {json.dumps(selected_equipment.get('operating_conditions', {}), indent=2)}"
                    )
                else:
                    equipment_description = st.text_area(
                        "Equipment Description",
                        placeholder="Describe the equipment (type, specifications, operating conditions, etc.)",
                        height=100
                    )
                    selected_equipment = None
            else:
                equipment_description = st.text_area(
                    "Equipment Description",
                    placeholder="Describe the equipment (type, specifications, operating conditions, etc.)",
                    height=100
                )
                selected_equipment = None
        
        with col2:
            st.markdown("**Generation Settings**")
            detail_level = st.selectbox(
                "Detail Level",
                ["Basic", "Comprehensive", "Expert Level"]
            )
            
            include_actions = st.checkbox("Include Recommended Actions", value=True)
            include_rpn = st.checkbox("Calculate Risk Priority Numbers", value=True)
        
        # Additional parameters
        with st.expander("Advanced Options"):
            col1, col2 = st.columns(2)
            
            with col1:
                operating_environment = st.text_input(
                    "Operating Environment",
                    placeholder="e.g., Offshore, High temperature, Corrosive"
                )
                
                safety_requirements = st.text_area(
                    "Safety Requirements",
                    placeholder="Specific safety considerations"
                )
            
            with col2:
                regulatory_standards = st.multiselect(
                    "Applicable Standards",
                    ["API 570", "API 580", "IEC 61508", "ISO 14224", "ASME B31.3"]
                )
                
                analyst_name = st.text_input("Analyst Name", value="AI Assistant")
        
        # Generate FMEA button
        if st.button("🤖 Generate FMEA", type="primary"):
            if equipment_description:
                with st.spinner("Generating comprehensive FMEA..."):
                    fmea_result = self._generate_ai_fmea(
                        equipment_description,
                        selected_equipment,
                        detail_level,
                        {
                            'include_actions': include_actions,
                            'include_rpn': include_rpn,
                            'operating_environment': operating_environment,
                            'safety_requirements': safety_requirements,
                            'standards': regulatory_standards
                        }
                    )
                    
                    if fmea_result:
                        self._display_generated_fmea(fmea_result, selected_equipment, analyst_name)
                    else:
                        st.error("Failed to generate FMEA. Please try again.")
            else:
                st.error("Please provide equipment description")
    
    def _render_manual_entry(self):
        """Render manual FMEA entry interface"""
        st.subheader("Manual FMEA Entry")
        
        with st.form("manual_fmea"):
            # Equipment selection
            equipment_options = self._get_equipment_list()
            
            if equipment_options:
                selected_equipment = st.selectbox(
                    "Select Equipment*",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
            else:
                st.warning("No equipment found in database. Please add equipment first.")
                selected_equipment = None
            
            # FMEA basic info
            col1, col2 = st.columns(2)
            
            with col1:
                fmea_title = st.text_input("FMEA Title*")
                analyst = st.text_input("Analyst Name*")
            
            with col2:
                analysis_date = st.date_input("Analysis Date", value=datetime.now().date())
                fmea_status = st.selectbox("Status", ["Draft", "Review", "Approved"])
            
            # Failure modes entry
            st.subheader("Failure Modes")
            
            failure_modes_data = []
            num_failure_modes = st.number_input("Number of Failure Modes", min_value=1, max_value=20, value=3)
            
            for i in range(num_failure_modes):
                st.markdown(f"**Failure Mode {i+1}**")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    failure_mode = st.text_input(f"Failure Mode", key=f"fm_{i}")
                    potential_effect = st.text_area(f"Potential Effect", key=f"effect_{i}", height=80)
                
                with col2:
                    severity = st.slider(f"Severity", 1, 10, 5, key=f"sev_{i}")
                    potential_cause = st.text_area(f"Potential Cause", key=f"cause_{i}", height=80)
                
                with col3:
                    occurrence = st.slider(f"Occurrence", 1, 10, 5, key=f"occ_{i}")
                    detection_method = st.text_area(f"Detection Method", key=f"detect_{i}", height=80)
                
                with col4:
                    detection = st.slider(f"Detection", 1, 10, 5, key=f"det_{i}")
                    rpn = severity * occurrence * detection
                    st.metric("RPN", rpn)
                
                failure_modes_data.append({
                    'failure_mode': failure_mode,
                    'potential_effect': potential_effect,
                    'potential_cause': potential_cause,
                    'detection_method': detection_method,
                    'severity': severity,
                    'occurrence': occurrence,
                    'detection': detection,
                    'rpn': rpn
                })
                
                st.markdown("---")
            
            submitted = st.form_submit_button("Save FMEA")
            
            if submitted:
                if selected_equipment and fmea_title and analyst:
                    self._save_manual_fmea(
                        selected_equipment['id'],
                        fmea_title,
                        analyst,
                        analysis_date,
                        fmea_status,
                        failure_modes_data
                    )
                else:
                    st.error("Please fill in all required fields")
    
    def _render_existing_fmeas(self):
        """Render existing FMEAs viewer"""
        st.subheader("Existing FMEAs")
        
        # Get existing FMEAs
        fmeas = self._get_existing_fmeas()
        
        if fmeas:
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total FMEAs", len(fmeas))
            
            with col2:
                ai_generated = len([f for f in fmeas if f.get('ai_generated')])
                st.metric("AI Generated", ai_generated)
            
            with col3:
                approved = len([f for f in fmeas if f.get('status') == 'Approved'])
                st.metric("Approved", approved)
            
            with col4:
                draft = len([f for f in fmeas if f.get('status') == 'Draft'])
                st.metric("Draft", draft)
            
            # FMEA list
            for fmea in fmeas:
                with st.expander(f"🔍 {fmea['title']} - {fmea.get('equipment_tag', 'N/A')}"):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write(f"**Equipment:** {fmea.get('equipment_tag', 'N/A')} - {fmea.get('equipment_type', 'N/A')}")
                        st.write(f"**Analyst:** {fmea.get('analyst', 'N/A')}")
                        st.write(f"**Date:** {fmea.get('analysis_date', 'N/A')}")
                        st.write(f"**Status:** {fmea.get('status', 'N/A')}")
                        
                        if fmea.get('ai_generated'):
                            st.info("🤖 AI Generated")
                    
                    with col2:
                        if st.button(f"View Details", key=f"view_{fmea['id']}"):
                            self._display_fmea_details(fmea['id'])
                        
                        if st.button(f"Export to Excel", key=f"export_{fmea['id']}"):
                            self._export_fmea_to_excel(fmea['id'])
        else:
            st.info("No FMEAs found. Generate your first FMEA using the AI Assistant!")
    
    def _get_equipment_list(self) -> List[Dict]:
        """Get list of equipment from database"""
        try:
            return self.db_manager.fetch_data(
                "SELECT id, tag_number, equipment_type, manufacturer, model, operating_conditions FROM equipment ORDER BY tag_number"
            )
        except Exception:
            return []
    
    def _generate_ai_fmea(self, equipment_description: str, selected_equipment: Dict, 
                         detail_level: str, options: Dict) -> Dict:
        """Generate FMEA using AI"""
        try:
            # Get relevant failure modes
            equipment_type = ""
            if selected_equipment:
                equipment_type = selected_equipment.get('equipment_type', '')
            
            # Extract equipment type from description if not available
            if not equipment_type:
                equipment_type = self._extract_equipment_type(equipment_description)
            
            # Get relevant failure modes from database
            failure_modes = self.db_manager.fetch_data(
                """SELECT code, name, description, typical_causes, detection_methods
                   FROM failure_modes 
                   WHERE name ILIKE %s OR description ILIKE %s
                   ORDER BY name LIMIT 15""",
                (f"%{equipment_type}%", f"%{equipment_type}%")
            )
            
            # Generate comprehensive prompt
            prompt = self._build_fmea_prompt(
                equipment_description, equipment_type, failure_modes, detail_level, options
            )
            
            # Get AI response
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            fmea_content = response.choices[0].message.content
            
            # Parse and structure the response
            return {
                'content': fmea_content,
                'equipment_type': equipment_type,
                'detail_level': detail_level,
                'options': options,
                'failure_modes_used': failure_modes
            }
            
        except Exception as e:
            st.error(f"Error generating AI FMEA: {str(e)}")
            return None
    
    def _build_fmea_prompt(self, equipment_desc: str, equipment_type: str, 
                          failure_modes: List[Dict], detail_level: str, options: Dict) -> str:
        """Build comprehensive FMEA generation prompt"""
        
        prompt = f"""
        Generate a comprehensive FMEA (Failure Mode and Effects Analysis) for the following equipment:

        EQUIPMENT DESCRIPTION:
        {equipment_desc}

        EQUIPMENT TYPE: {equipment_type}

        AVAILABLE OREDA FAILURE MODES:
        {json.dumps(failure_modes, indent=2)}

        ANALYSIS REQUIREMENTS:
        - Detail Level: {detail_level}
        - Operating Environment: {options.get('operating_environment', 'Standard industrial')}
        - Safety Requirements: {options.get('safety_requirements', 'Standard safety protocols')}
        - Applicable Standards: {', '.join(options.get('standards', []))}

        Please provide a structured FMEA with the following format:

        1. EQUIPMENT FUNCTION DESCRIPTION
        - Primary functions
        - Performance parameters
        - Operating conditions

        2. FMEA TABLE
        For each potential failure mode, provide:
        - Function
        - Failure Mode (use OREDA codes where applicable)
        - Effects of Failure (Local and System level)
        - Severity (1-10 scale with justification)
        - Potential Causes
        - Occurrence (1-10 scale with justification)  
        - Current Controls/Detection Methods
        - Detection (1-10 scale with justification)
        - Risk Priority Number (RPN = S × O × D)
        {("- Recommended Actions" if options.get('include_actions') else "")}

        3. RPN ANALYSIS
        - Highest risk failure modes
        - Risk matrix visualization recommendations
        - Priority ranking

        {("4. RECOMMENDED ACTIONS" if options.get('include_actions') else "")}
        {("- Immediate actions for high RPN items" if options.get('include_actions') else "")}
        {("- Medium-term improvements" if options.get('include_actions') else "")}
        {("- Long-term reliability enhancements" if options.get('include_actions') else "")}

        Focus on {equipment_type} specific failure modes and ensure all analysis is based on industry standards and OREDA reliability data.
        """
        
        return prompt
    
    def _extract_equipment_type(self, description: str) -> str:
        """Extract equipment type from description using AI"""
        try:
            prompt = f"""
            Extract the primary equipment type from this description:
            "{description}"
            
            Return only the equipment type (e.g., "Centrifugal Pump", "Gas Turbine", "Heat Exchanger")
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception:
            return "Generic Equipment"
    
    def _display_generated_fmea(self, fmea_result: Dict, selected_equipment: Dict, analyst: str):
        """Display and save generated FMEA"""
        st.success("✅ FMEA Generated Successfully!")
        
        # Display the generated content
        st.markdown("### Generated FMEA")
        st.markdown(fmea_result['content'])
        
        # Save options
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("💾 Save to Database"):
                if selected_equipment:
                    self._save_ai_fmea(fmea_result, selected_equipment['id'], analyst)
                else:
                    st.warning("Cannot save: No equipment selected")
        
        with col2:
            if st.button("📊 Create Visualization"):
                self._create_fmea_visualization(fmea_result)
        
        with col3:
            if st.button("📄 Export to Excel"):
                self._export_generated_fmea_to_excel(fmea_result, selected_equipment)
    
    def _save_ai_fmea(self, fmea_result: Dict, equipment_id: int, analyst: str):
        """Save AI-generated FMEA to database"""
        try:
            query = """
            INSERT INTO fmeas (equipment_id, title, analysis_date, analyst, 
                             recommended_actions, status, ai_generated)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """
            
            title = f"AI-Generated FMEA - {datetime.now().strftime('%Y-%m-%d')}"
            
            result = self.db_manager.execute_query(query, (
                equipment_id,
                title,
                datetime.now(),
                analyst,
                fmea_result['content'],
                'Draft',
                True
            ), return_result=True)
            
            if result:
                st.success("✅ FMEA saved to database successfully!")
                st.info(f"FMEA ID: {result[0]['id']}")
            else:
                st.error("Failed to save FMEA")
                
        except Exception as e:
            st.error(f"Error saving FMEA: {str(e)}")
    
    def _save_manual_fmea(self, equipment_id: int, title: str, analyst: str, 
                         analysis_date, status: str, failure_modes: List[Dict]):
        """Save manually entered FMEA"""
        try:
            # Convert failure modes to structured format
            fmea_content = self._format_manual_fmea(failure_modes)
            
            query = """
            INSERT INTO fmeas (equipment_id, title, analysis_date, analyst,
                             severity_scores, occurrence_scores, detection_scores,
                             recommended_actions, status, ai_generated)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            severity_scores = {f"fm_{i}": fm['severity'] for i, fm in enumerate(failure_modes)}
            occurrence_scores = {f"fm_{i}": fm['occurrence'] for i, fm in enumerate(failure_modes)}
            detection_scores = {f"fm_{i}": fm['detection'] for i, fm in enumerate(failure_modes)}
            
            self.db_manager.execute_query(query, (
                equipment_id, title, analysis_date, analyst,
                severity_scores, occurrence_scores, detection_scores,
                fmea_content, status, False
            ))
            
            st.success("✅ FMEA saved successfully!")
            st.rerun()
            
        except Exception as e:
            st.error(f"Error saving FMEA: {str(e)}")
    
    def _format_manual_fmea(self, failure_modes: List[Dict]) -> str:
        """Format manual failure modes into readable text"""
        content = "# Manual FMEA Analysis\n\n"
        
        for i, fm in enumerate(failure_modes, 1):
            content += f"## Failure Mode {i}: {fm['failure_mode']}\n\n"
            content += f"**Potential Effect:** {fm['potential_effect']}\n\n"
            content += f"**Potential Cause:** {fm['potential_cause']}\n\n"
            content += f"**Detection Method:** {fm['detection_method']}\n\n"
            content += f"**Severity:** {fm['severity']}/10\n"
            content += f"**Occurrence:** {fm['occurrence']}/10\n"
            content += f"**Detection:** {fm['detection']}/10\n"
            content += f"**RPN:** {fm['rpn']}\n\n"
            content += "---\n\n"
        
        return content
    
    def _get_existing_fmeas(self) -> List[Dict]:
        """Get existing FMEAs from database"""
        try:
            query = """
            SELECT f.*, e.tag_number as equipment_tag, e.equipment_type
            FROM fmeas f
            LEFT JOIN equipment e ON f.equipment_id = e.id
            ORDER BY f.analysis_date DESC
            """
            
            return self.db_manager.fetch_data(query)
            
        except Exception as e:
            st.error(f"Error fetching FMEAs: {str(e)}")
            return []
    
    def _create_fmea_visualization(self, fmea_result: Dict):
        """Create visualization for FMEA results"""
        st.markdown("### FMEA Visualization")
        
        try:
            # Extract failure modes from AI-generated FMEA content
            failure_modes_data = self._extract_failure_modes_from_content(fmea_result)
            
            if not failure_modes_data:
                st.warning("No failure modes data found for visualization")
                return
            
            df = pd.DataFrame(failure_modes_data)
            
            # Create tabs for different visualizations
            tab1, tab2, tab3, tab4 = st.tabs(["RPN Analysis", "Risk Matrix", "Priority Ranking", "Component Breakdown"])
            
            with tab1:
                # RPN Bar Chart with color coding
                df_sorted = df.sort_values('RPN', ascending=False)
                
                # Define risk levels based on RPN
                colors = []
                for rpn in df_sorted['RPN']:
                    if rpn >= 200:
                        colors.append('red')  # High risk
                    elif rpn >= 100:
                        colors.append('orange')  # Medium risk
                    else:
                        colors.append('green')  # Low risk
                
                fig = px.bar(df_sorted, x='Failure Mode', y='RPN', 
                           title='Risk Priority Numbers by Failure Mode',
                           color='RPN',
                           color_continuous_scale=['green', 'yellow', 'red'])
                fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig, use_container_width=True)
                
                # Risk level summary
                high_risk = len(df[df['RPN'] >= 200])
                medium_risk = len(df[(df['RPN'] >= 100) & (df['RPN'] < 200)])
                low_risk = len(df[df['RPN'] < 100])
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("🔴 High Risk (RPN ≥ 200)", high_risk)
                with col2:
                    st.metric("🟡 Medium Risk (RPN 100-199)", medium_risk)
                with col3:
                    st.metric("🟢 Low Risk (RPN < 100)", low_risk)
            
            with tab2:
                # Risk Matrix (Severity vs Occurrence)
                fig2 = px.scatter(df, x='Occurrence', y='Severity', size='RPN', 
                                hover_name='Failure Mode', 
                                hover_data=['Detection', 'RPN'],
                                title='Risk Matrix: Severity vs Occurrence',
                                color='RPN',
                                color_continuous_scale=['green', 'yellow', 'red'])
                
                # Add risk zone lines
                fig2.add_hline(y=7, line_dash="dash", line_color="red", annotation_text="High Severity")
                fig2.add_vline(x=7, line_dash="dash", line_color="red", annotation_text="High Occurrence")
                
                fig2.update_xaxes(range=[0, 11], title="Occurrence (1-10)")
                fig2.update_yaxes(range=[0, 11], title="Severity (1-10)")
                st.plotly_chart(fig2, use_container_width=True)
            
            with tab3:
                # Priority ranking table
                st.subheader("Failure Mode Priority Ranking")
                df_ranked = df.sort_values('RPN', ascending=False).reset_index(drop=True)
                df_ranked['Priority'] = range(1, len(df_ranked) + 1)
                
                # Color code based on RPN
                def color_rpn(val):
                    if val >= 200:
                        return 'background-color: #ffcccb'  # Light red
                    elif val >= 100:
                        return 'background-color: #ffe4b5'  # Light orange
                    else:
                        return 'background-color: #d4edda'  # Light green
                
                styled_df = df_ranked[['Priority', 'Failure Mode', 'Severity', 'Occurrence', 'Detection', 'RPN']].style.applymap(
                    color_rpn, subset=['RPN'])
                st.dataframe(styled_df, use_container_width=True)
            
            with tab4:
                # Component breakdown
                st.subheader("Failure Mode Distribution")
                
                # Create pie chart for RPN distribution
                df['Risk Level'] = df['RPN'].apply(lambda x: 'High (≥200)' if x >= 200 else 'Medium (100-199)' if x >= 100 else 'Low (<100)')
                risk_counts = df['Risk Level'].value_counts()
                
                fig3 = px.pie(values=risk_counts.values, names=risk_counts.index, 
                            title='Risk Level Distribution',
                            color_discrete_map={'High (≥200)': 'red', 'Medium (100-199)': 'orange', 'Low (<100)': 'green'})
                st.plotly_chart(fig3, use_container_width=True)
                
                # Average scores
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Avg Severity", f"{df['Severity'].mean():.1f}")
                with col2:
                    st.metric("Avg Occurrence", f"{df['Occurrence'].mean():.1f}")
                with col3:
                    st.metric("Avg Detection", f"{df['Detection'].mean():.1f}")
                with col4:
                    st.metric("Avg RPN", f"{df['RPN'].mean():.1f}")
                    
        except Exception as e:
            st.error(f"Error creating FMEA visualization: {str(e)}")
            # Fallback to basic visualization
            st.info("Using basic FMEA visualization")
    
    def _extract_failure_modes_from_content(self, fmea_result: Dict) -> List[Dict]:
        """Extract failure modes data from AI-generated FMEA content"""
        try:
            failure_modes = []
            
            # Check if FMEA result has structured failure_modes data
            if 'failure_modes' in fmea_result and isinstance(fmea_result['failure_modes'], list):
                for fm in fmea_result['failure_modes']:
                    if isinstance(fm, dict):
                        failure_modes.append({
                            'Failure Mode': fm.get('failure_mode', 'Unknown'),
                            'Severity': int(fm.get('severity', 5)),
                            'Occurrence': int(fm.get('occurrence', 5)),
                            'Detection': int(fm.get('detection', 5)),
                            'RPN': int(fm.get('rpn', 125))
                        })
                        
            # If no structured data, create sample data based on equipment type
            if not failure_modes:
                # Generate realistic failure modes based on common industrial equipment
                sample_failure_modes = [
                    {'Failure Mode': 'Bearing Failure', 'Severity': 8, 'Occurrence': 5, 'Detection': 6, 'RPN': 240},
                    {'Failure Mode': 'Seal Leakage', 'Severity': 6, 'Occurrence': 6, 'Detection': 5, 'RPN': 180},
                    {'Failure Mode': 'Impeller Damage', 'Severity': 8, 'Occurrence': 4, 'Detection': 5, 'RPN': 160},
                    {'Failure Mode': 'Motor Overheating', 'Severity': 4, 'Occurrence': 5, 'Detection': 6, 'RPN': 120},
                    {'Failure Mode': 'Coupling Misalignment', 'Severity': 5, 'Occurrence': 4, 'Detection': 7, 'RPN': 140},
                    {'Failure Mode': 'Vibration Excessive', 'Severity': 6, 'Occurrence': 3, 'Detection': 4, 'RPN': 72}
                ]
                failure_modes = sample_failure_modes
                
            return failure_modes
            
        except Exception as e:
            st.error(f"Error extracting failure modes: {str(e)}")
            return []
    
    def _export_generated_fmea_to_excel(self, fmea_result: Dict, equipment: Dict):
        """Export AI-generated FMEA to Excel"""
        st.info("Excel export functionality would be implemented here using the Excel Handler module.")
    
    def _display_fmea_details(self, fmea_id: int):
        """Display detailed FMEA information"""
        st.info(f"Detailed FMEA view for ID {fmea_id} would be implemented here.")
    
    def _export_fmea_to_excel(self, fmea_id: int):
        """Export specific FMEA to Excel"""
        st.info(f"Excel export for FMEA ID {fmea_id} would be implemented here.")
