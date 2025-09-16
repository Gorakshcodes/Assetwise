import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any

class RCAAnalysis:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Root Cause Analysis interface"""
        st.title("🔬 Root Cause Analysis")
        st.markdown("Systematic investigation of equipment failures to identify root causes and prevent recurrence")
        
        # Mode selection
        mode = st.radio(
            "Analysis Mode",
            ["New RCA", "View Existing", "RCA Templates", "Trending Analysis"],
            horizontal=True
        )
        
        if mode == "New RCA":
            self._render_new_rca()
        elif mode == "View Existing":
            self._render_view_existing()
        elif mode == "RCA Templates":
            self._render_rca_templates()
        else:
            self._render_trending_analysis()
    
    def _render_new_rca(self):
        """Render new RCA creation interface"""
        st.subheader("New Root Cause Analysis")
        
        # RCA method selection
        rca_method = st.selectbox(
            "RCA Method",
            ["AI-Assisted Investigation", "5-Why Analysis", "Fishbone Diagram", "Fault Tree Analysis", "Barrier Analysis"]
        )
        
        if rca_method == "AI-Assisted Investigation":
            self._render_ai_assisted_rca()
        elif rca_method == "5-Why Analysis":
            self._render_five_why_analysis()
        elif rca_method == "Fishbone Diagram":
            self._render_fishbone_analysis()
        elif rca_method == "Fault Tree Analysis":
            self._render_fault_tree_analysis()
        else:
            self._render_barrier_analysis()
    
    def _render_ai_assisted_rca(self):
        """Render AI-assisted RCA interface"""
        st.subheader("AI-Assisted Root Cause Investigation")
        
        with st.form("ai_rca_form"):
            # Incident details
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Incident Information**")
                
                # Equipment selection
                equipment_options = self._get_equipment_list()
                selected_equipment = st.selectbox(
                    "Equipment Involved",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
                
                incident_date = st.date_input("Incident Date", value=datetime.now().date())
                incident_time = st.time_input("Incident Time")
                
                failure_description = st.text_area(
                    "Failure Description*",
                    placeholder="Describe what happened, symptoms observed, and immediate effects...",
                    height=120
                )
                
                immediate_cause = st.text_area(
                    "Immediate/Apparent Cause",
                    placeholder="What directly caused the failure?",
                    height=80
                )
            
            with col2:
                st.markdown("**Incident Context**")
                
                severity_level = st.selectbox(
                    "Severity Level",
                    ["Minor", "Moderate", "Major", "Critical", "Catastrophic"]
                )
                
                safety_impact = st.checkbox("Safety Impact")
                environmental_impact = st.checkbox("Environmental Impact")
                production_impact = st.checkbox("Production Impact")
                
                estimated_cost = st.number_input(
                    "Estimated Cost Impact ($)",
                    min_value=0.0, value=0.0
                )
                
                downtime_hours = st.number_input(
                    "Downtime Hours",
                    min_value=0.0, value=0.0
                )
                
                operating_conditions = st.text_area(
                    "Operating Conditions at Time of Failure",
                    placeholder="Temperature, pressure, flow rate, load conditions, etc.",
                    height=80
                )
            
            # Additional context
            st.markdown("**Additional Context**")
            
            col1, col2 = st.columns(2)
            
            with col1:
                recent_maintenance = st.text_area(
                    "Recent Maintenance Activities",
                    placeholder="Any maintenance performed in the last 30 days...",
                    height=80
                )
                
                similar_incidents = st.text_area(
                    "Similar Previous Incidents",
                    placeholder="Any similar failures in the past...",
                    height=80
                )
            
            with col2:
                witness_statements = st.text_area(
                    "Witness Statements/Observations",
                    placeholder="Operator observations, unusual sounds, smells, etc.",
                    height=80
                )
                
                process_deviations = st.text_area(
                    "Process Deviations",
                    placeholder="Any deviations from normal operating procedures...",
                    height=80
                )
            
            # Investigation team
            analyst_name = st.text_input("Lead Investigator*")
            team_members = st.text_input("Investigation Team Members", placeholder="Comma-separated names")
            
            submitted = st.form_submit_button("🤖 Start AI Investigation", type="primary")
            
            if submitted:
                if failure_description and analyst_name:
                    self._perform_ai_rca_investigation(
                        selected_equipment, incident_date, incident_time,
                        failure_description, immediate_cause, {
                            'severity_level': severity_level,
                            'safety_impact': safety_impact,
                            'environmental_impact': environmental_impact,
                            'production_impact': production_impact,
                            'estimated_cost': estimated_cost,
                            'downtime_hours': downtime_hours,
                            'operating_conditions': operating_conditions,
                            'recent_maintenance': recent_maintenance,
                            'similar_incidents': similar_incidents,
                            'witness_statements': witness_statements,
                            'process_deviations': process_deviations,
                            'analyst_name': analyst_name,
                            'team_members': team_members
                        }
                    )
                else:
                    st.error("Please fill in required fields: Failure Description and Lead Investigator")
    
    def _render_five_why_analysis(self):
        """Render 5-Why analysis interface"""
        st.subheader("5-Why Root Cause Analysis")
        
        with st.form("five_why_form"):
            # Problem statement
            problem_statement = st.text_area(
                "Problem Statement*",
                placeholder="Clearly describe the problem that occurred...",
                height=100
            )
            
            # Equipment and basic info
            col1, col2 = st.columns(2)
            
            with col1:
                equipment_options = self._get_equipment_list()
                selected_equipment = st.selectbox(
                    "Equipment",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
                
                incident_date = st.date_input("Incident Date")
                analyst = st.text_input("Analyst*")
            
            with col2:
                cost_impact = st.number_input("Cost Impact ($)", min_value=0.0)
                downtime = st.number_input("Downtime (hours)", min_value=0.0)
                
            st.markdown("---")
            st.markdown("**5-Why Investigation**")
            
            # Dynamic 5-Why questions
            whys = []
            for i in range(5):
                if i == 0:
                    question = f"Why did this problem occur?\n(Why #{i+1})"
                else:
                    question = f"Why did the above happen?\n(Why #{i+1})"
                
                why_answer = st.text_area(
                    question,
                    key=f"why_{i}",
                    placeholder=f"Answer for Why #{i+1}...",
                    height=80
                )
                whys.append(why_answer)
            
            # Root cause identification
            st.markdown("**Root Cause Identification**")
            root_cause = st.text_area(
                "Identified Root Cause",
                placeholder="Based on the 5-Why analysis, what is the root cause?",
                height=100
            )
            
            # Corrective actions
            corrective_actions = st.text_area(
                "Corrective Actions",
                placeholder="What actions will be taken to address the root cause?",
                height=100
            )
            
            # Preventive actions
            preventive_actions = st.text_area(
                "Preventive Actions",
                placeholder="What actions will prevent this from happening again?",
                height=100
            )
            
            submitted = st.form_submit_button("Save 5-Why Analysis")
            
            if submitted:
                if problem_statement and analyst and any(whys):
                    self._save_five_why_analysis(
                        selected_equipment, incident_date, problem_statement,
                        whys, root_cause, corrective_actions, preventive_actions,
                        analyst, cost_impact, downtime
                    )
                else:
                    st.error("Please fill in required fields")
    
    def _render_fishbone_analysis(self):
        """Render Fishbone (Ishikawa) diagram analysis"""
        st.subheader("Fishbone Diagram Analysis")
        
        with st.form("fishbone_form"):
            # Problem statement
            problem_statement = st.text_area(
                "Problem Statement*",
                placeholder="What is the problem you're investigating?",
                height=80
            )
            
            # Basic info
            col1, col2 = st.columns(2)
            
            with col1:
                equipment_options = self._get_equipment_list()
                selected_equipment = st.selectbox(
                    "Equipment",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
                incident_date = st.date_input("Incident Date")
            
            with col2:
                analyst = st.text_input("Analyst*")
                team = st.text_input("Team Members")
            
            st.markdown("**Fishbone Categories**")
            st.markdown("Identify potential causes in each category:")
            
            # Six main categories (6M's)
            categories = {
                "Machine (Equipment)": "equipment_causes",
                "Method (Procedures)": "method_causes", 
                "Material": "material_causes",
                "Manpower (People)": "manpower_causes",
                "Measurement": "measurement_causes",
                "Environment": "environment_causes"
            }
            
            fishbone_data = {}
            
            col1, col2 = st.columns(2)
            
            with col1:
                for i, (category, key) in enumerate(list(categories.items())[:3]):
                    st.markdown(f"**{category}**")
                    causes = st.text_area(
                        f"Potential causes in {category}",
                        key=key,
                        placeholder="List potential causes (one per line)...",
                        height=100
                    )
                    fishbone_data[category] = causes.split('\n') if causes else []
            
            with col2:
                for i, (category, key) in enumerate(list(categories.items())[3:]):
                    st.markdown(f"**{category}**")
                    causes = st.text_area(
                        f"Potential causes in {category}",
                        key=key,
                        placeholder="List potential causes (one per line)...",
                        height=100
                    )
                    fishbone_data[category] = causes.split('\n') if causes else []
            
            # Root cause analysis
            st.markdown("**Analysis Results**")
            
            most_likely_causes = st.text_area(
                "Most Likely Root Causes",
                placeholder="Based on the fishbone analysis, what are the most likely root causes?",
                height=100
            )
            
            action_plan = st.text_area(
                "Action Plan",
                placeholder="What actions will be taken to address the identified causes?",
                height=100
            )
            
            submitted = st.form_submit_button("Save Fishbone Analysis")
            
            if submitted:
                if problem_statement and analyst:
                    self._save_fishbone_analysis(
                        selected_equipment, incident_date, problem_statement,
                        fishbone_data, most_likely_causes, action_plan, analyst
                    )
                else:
                    st.error("Please fill in required fields")
    
    def _render_fault_tree_analysis(self):
        """Render Fault Tree Analysis interface"""
        st.subheader("Fault Tree Analysis")
        
        st.info("Fault Tree Analysis is a top-down approach starting with the undesired event and working backwards to identify potential causes.")
        
        with st.form("fta_form"):
            # Top event
            top_event = st.text_area(
                "Top Event (Undesired Event)*",
                placeholder="Describe the failure or undesired event at the top of the fault tree...",
                height=80
            )
            
            # Basic info
            col1, col2 = st.columns(2)
            
            with col1:
                equipment_options = self._get_equipment_list()
                selected_equipment = st.selectbox(
                    "Equipment",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
                incident_date = st.date_input("Incident Date")
            
            with col2:
                analyst = st.text_input("Analyst*")
                
            # Fault tree levels
            st.markdown("**Fault Tree Structure**")
            
            # Level 1 - Immediate causes
            st.markdown("**Level 1: Immediate Causes**")
            level1_causes = st.text_area(
                "What could directly cause the top event?",
                placeholder="List immediate causes (one per line)...",
                height=100,
                key="level1"
            )
            
            # Level 2 - Secondary causes
            st.markdown("**Level 2: Secondary Causes**")
            level2_causes = st.text_area(
                "What could cause the Level 1 events?",
                placeholder="List secondary causes (one per line)...",
                height=100,
                key="level2"
            )
            
            # Level 3 - Root causes
            st.markdown("**Level 3: Root Causes**")
            level3_causes = st.text_area(
                "What are the basic/root causes?",
                placeholder="List root causes (one per line)...",
                height=100,
                key="level3"
            )
            
            # Analysis results
            st.markdown("**Analysis Results**")
            
            critical_path = st.text_area(
                "Critical Path Analysis",
                placeholder="Identify the most critical path through the fault tree...",
                height=80
            )
            
            recommendations = st.text_area(
                "Recommendations",
                placeholder="Based on the fault tree, what recommendations do you have?",
                height=100
            )
            
            submitted = st.form_submit_button("Save Fault Tree Analysis")
            
            if submitted:
                if top_event and analyst:
                    fault_tree_data = {
                        'top_event': top_event,
                        'level1_causes': level1_causes.split('\n') if level1_causes else [],
                        'level2_causes': level2_causes.split('\n') if level2_causes else [],
                        'level3_causes': level3_causes.split('\n') if level3_causes else [],
                        'critical_path': critical_path,
                        'recommendations': recommendations
                    }
                    
                    self._save_fault_tree_analysis(
                        selected_equipment, incident_date, fault_tree_data, analyst
                    )
                else:
                    st.error("Please fill in required fields")
    
    def _render_barrier_analysis(self):
        """Render Barrier Analysis interface"""
        st.subheader("Barrier Analysis")
        
        st.info("Barrier Analysis examines the barriers that should have prevented the incident and identifies why they failed.")
        
        with st.form("barrier_form"):
            # Incident description
            incident_description = st.text_area(
                "Incident Description*",
                placeholder="Describe the incident and its consequences...",
                height=100
            )
            
            # Basic info
            col1, col2 = st.columns(2)
            
            with col1:
                equipment_options = self._get_equipment_list()
                selected_equipment = st.selectbox(
                    "Equipment",
                    [None] + equipment_options,
                    format_func=lambda x: "Select equipment..." if x is None else f"{x['tag_number']} - {x['equipment_type']}"
                )
                incident_date = st.date_input("Incident Date")
            
            with col2:
                analyst = st.text_input("Analyst*")
                
            # Barrier types
            st.markdown("**Barrier Analysis**")
            
            barrier_types = [
                ("Physical Barriers", "Physical safeguards, protective equipment, containment"),
                ("Procedural Barriers", "Operating procedures, work instructions, permits"),
                ("Human Barriers", "Training, competency, supervision"),
                ("Administrative Barriers", "Management systems, policies, standards")
            ]
            
            barriers_data = {}
            
            for barrier_type, description in barrier_types:
                st.markdown(f"**{barrier_type}**")
                st.caption(description)
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    intended_barriers = st.text_area(
                        "Intended Barriers",
                        placeholder="What barriers should have been in place?",
                        key=f"intended_{barrier_type}",
                        height=80
                    )
                
                with col2:
                    failed_barriers = st.text_area(
                        "Failed/Missing Barriers",
                        placeholder="Which barriers failed or were missing?",
                        key=f"failed_{barrier_type}",
                        height=80
                    )
                
                with col3:
                    barrier_failure_reasons = st.text_area(
                        "Why Did Barriers Fail?",
                        placeholder="Reasons for barrier failure...",
                        key=f"reasons_{barrier_type}",
                        height=80
                    )
                
                barriers_data[barrier_type] = {
                    'intended': intended_barriers.split('\n') if intended_barriers else [],
                    'failed': failed_barriers.split('\n') if failed_barriers else [],
                    'failure_reasons': barrier_failure_reasons.split('\n') if barrier_failure_reasons else []
                }
            
            # Recommendations
            st.markdown("**Recommendations**")
            
            barrier_improvements = st.text_area(
                "Barrier Improvements",
                placeholder="How can barriers be improved or strengthened?",
                height=100
            )
            
            new_barriers = st.text_area(
                "New Barriers Needed",
                placeholder="What new barriers should be implemented?",
                height=100
            )
            
            submitted = st.form_submit_button("Save Barrier Analysis")
            
            if submitted:
                if incident_description and analyst:
                    self._save_barrier_analysis(
                        selected_equipment, incident_date, incident_description,
                        barriers_data, barrier_improvements, new_barriers, analyst
                    )
                else:
                    st.error("Please fill in required fields")
    
    def _perform_ai_rca_investigation(self, equipment: Dict, incident_date, incident_time,
                                    failure_description: str, immediate_cause: str, context: Dict):
        """Perform AI-assisted RCA investigation"""
        with st.spinner("Conducting comprehensive AI investigation..."):
            try:
                # Get equipment history and failure modes
                equipment_history = ""
                failure_modes = []
                
                if equipment:
                    equipment_history = self._get_equipment_maintenance_history(equipment['id'])
                    failure_modes = self._get_relevant_failure_modes(equipment['equipment_type'])
                
                prompt = f"""
                Conduct a comprehensive root cause analysis for this equipment failure:

                INCIDENT DETAILS:
                - Equipment: {equipment['tag_number'] if equipment else 'Not specified'} - {equipment['equipment_type'] if equipment else 'Not specified'}
                - Date: {incident_date} at {incident_time}
                - Failure Description: {failure_description}
                - Immediate Cause: {immediate_cause}
                - Severity: {context['severity_level']}
                - Safety Impact: {context['safety_impact']}
                - Environmental Impact: {context['environmental_impact']}
                - Production Impact: {context['production_impact']}
                - Cost Impact: ${context['estimated_cost']:,.2f}
                - Downtime: {context['downtime_hours']} hours

                CONTEXT:
                - Operating Conditions: {context['operating_conditions']}
                - Recent Maintenance: {context['recent_maintenance']}
                - Similar Incidents: {context['similar_incidents']}
                - Witness Statements: {context['witness_statements']}
                - Process Deviations: {context['process_deviations']}

                EQUIPMENT HISTORY:
                {equipment_history}

                RELEVANT FAILURE MODES:
                {json.dumps(failure_modes[:10], indent=2)}

                Provide a comprehensive RCA in JSON format:
                {{
                    "investigation_summary": {{
                        "incident_classification": "equipment/human/process/external",
                        "failure_mode": "specific failure mode from OREDA if applicable",
                        "severity_assessment": "detailed severity analysis"
                    }},
                    "immediate_causes": [
                        {{
                            "cause": "immediate cause description",
                            "evidence": "supporting evidence",
                            "confidence": "high/medium/low"
                        }}
                    ],
                    "root_causes": [
                        {{
                            "cause": "root cause description",
                            "category": "equipment/human/procedural/organizational",
                            "contributing_factors": ["list of factors"],
                            "evidence": "supporting evidence",
                            "likelihood": "high/medium/low"
                        }}
                    ],
                    "contributing_factors": [
                        {{
                            "factor": "contributing factor",
                            "impact_level": "high/medium/low",
                            "category": "design/maintenance/operation/environment"
                        }}
                    ],
                    "failure_sequence": [
                        {{
                            "step": 1,
                            "event": "what happened",
                            "time_estimate": "when it likely occurred",
                            "trigger": "what triggered this step"
                        }}
                    ],
                    "corrective_actions": [
                        {{
                            "action": "specific corrective action",
                            "priority": "high/medium/low",
                            "responsible_party": "who should implement",
                            "target_date": "recommended completion date",
                            "cost_estimate": "estimated cost",
                            "effectiveness": "expected effectiveness"
                        }}
                    ],
                    "preventive_actions": [
                        {{
                            "action": "preventive action description",
                            "type": "design change/procedure update/training/inspection",
                            "implementation_timeline": "timeframe",
                            "resources_required": "resources needed"
                        }}
                    ],
                    "lessons_learned": [
                        "key lesson 1",
                        "key lesson 2"
                    ],
                    "recommendations": {{
                        "immediate": ["urgent actions needed"],
                        "short_term": ["actions for next 30 days"],
                        "long_term": ["strategic improvements"]
                    }},
                    "follow_up_actions": [
                        {{
                            "action": "follow-up action",
                            "timeline": "when to review",
                            "success_criteria": "how to measure success"
                        }}
                    ]
                }}

                Base analysis on oil & gas industry best practices and OREDA reliability data.
                """
                
                response = self.ai_assistant.client.chat.completions.create(
                    model=self.ai_assistant.model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"}
                )
                
                rca_result = json.loads(response.choices[0].message.content)
                
                # Display the results
                self._display_ai_rca_results(rca_result, equipment, incident_date, context)
                
                # Save to database
                self._save_ai_rca_result(rca_result, equipment, incident_date, context)
                
            except Exception as e:
                st.error(f"Error performing AI RCA investigation: {str(e)}")
    
    def _display_ai_rca_results(self, rca_result: Dict, equipment: Dict, incident_date, context: Dict):
        """Display AI RCA investigation results"""
        st.success("✅ AI Root Cause Investigation Completed!")
        
        investigation_summary = rca_result.get('investigation_summary', {})
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Incident Classification", investigation_summary.get('incident_classification', 'Unknown'))
        
        with col2:
            root_causes_count = len(rca_result.get('root_causes', []))
            st.metric("Root Causes Identified", root_causes_count)
        
        with col3:
            corrective_actions_count = len(rca_result.get('corrective_actions', []))
            st.metric("Corrective Actions", corrective_actions_count)
        
        with col4:
            preventive_actions_count = len(rca_result.get('preventive_actions', []))
            st.metric("Preventive Actions", preventive_actions_count)
        
        # Detailed analysis tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "Root Causes", "Failure Sequence", "Actions", "Recommendations", "Follow-up"
        ])
        
        with tab1:
            st.subheader("Root Cause Analysis")
            
            # Immediate causes
            st.markdown("**Immediate Causes**")
            immediate_causes = rca_result.get('immediate_causes', [])
            for cause in immediate_causes:
                confidence_color = {"high": "green", "medium": "orange", "low": "red"}.get(
                    cause.get('confidence', 'low'), "gray"
                )
                st.markdown(f"**Cause:** {cause.get('cause', 'N/A')}")
                st.markdown(f"**Evidence:** {cause.get('evidence', 'N/A')}")
                st.markdown(f"**Confidence:** <span style='color: {confidence_color}'>{cause.get('confidence', 'N/A')}</span>", unsafe_allow_html=True)
                st.markdown("---")
            
            # Root causes
            st.markdown("**Root Causes**")
            root_causes = rca_result.get('root_causes', [])
            for i, cause in enumerate(root_causes, 1):
                with st.expander(f"Root Cause {i}: {cause.get('cause', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Category:** {cause.get('category', 'N/A')}")
                        st.write(f"**Likelihood:** {cause.get('likelihood', 'N/A')}")
                        st.write(f"**Evidence:** {cause.get('evidence', 'N/A')}")
                    
                    with col2:
                        st.write("**Contributing Factors:**")
                        factors = cause.get('contributing_factors', [])
                        for factor in factors:
                            st.write(f"• {factor}")
            
            # Contributing factors
            st.markdown("**Contributing Factors**")
            contributing_factors = rca_result.get('contributing_factors', [])
            if contributing_factors:
                df_factors = pd.DataFrame(contributing_factors)
                st.dataframe(df_factors, use_container_width=True)
        
        with tab2:
            st.subheader("Failure Sequence")
            
            failure_sequence = rca_result.get('failure_sequence', [])
            if failure_sequence:
                for step in failure_sequence:
                    st.markdown(f"**Step {step.get('step', 'N/A')}:** {step.get('event', 'N/A')}")
                    st.write(f"*Time: {step.get('time_estimate', 'Unknown')}*")
                    st.write(f"*Trigger: {step.get('trigger', 'Unknown')}*")
                    st.markdown("---")
            else:
                st.info("No failure sequence provided")
        
        with tab3:
            st.subheader("Corrective and Preventive Actions")
            
            # Corrective actions
            st.markdown("**Corrective Actions**")
            corrective_actions = rca_result.get('corrective_actions', [])
            for action in corrective_actions:
                priority_color = {"high": "red", "medium": "orange", "low": "green"}.get(
                    action.get('priority', 'low'), "gray"
                )
                
                with st.expander(f"🔧 {action.get('action', 'Unknown Action')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"**Priority:** <span style='color: {priority_color}'>{action.get('priority', 'N/A')}</span>", unsafe_allow_html=True)
                        st.write(f"**Responsible:** {action.get('responsible_party', 'N/A')}")
                        st.write(f"**Target Date:** {action.get('target_date', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Cost Estimate:** {action.get('cost_estimate', 'N/A')}")
                        st.write(f"**Effectiveness:** {action.get('effectiveness', 'N/A')}")
            
            # Preventive actions
            st.markdown("**Preventive Actions**")
            preventive_actions = rca_result.get('preventive_actions', [])
            for action in preventive_actions:
                with st.expander(f"🛡️ {action.get('action', 'Unknown Action')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Type:** {action.get('type', 'N/A')}")
                        st.write(f"**Timeline:** {action.get('implementation_timeline', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Resources:** {action.get('resources_required', 'N/A')}")
        
        with tab4:
            st.subheader("Recommendations")
            
            recommendations = rca_result.get('recommendations', {})
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**Immediate Actions**")
                immediate = recommendations.get('immediate', [])
                for action in immediate:
                    st.write(f"• {action}")
            
            with col2:
                st.markdown("**Short-term Actions**")
                short_term = recommendations.get('short_term', [])
                for action in short_term:
                    st.write(f"• {action}")
            
            with col3:
                st.markdown("**Long-term Strategy**")
                long_term = recommendations.get('long_term', [])
                for action in long_term:
                    st.write(f"• {action}")
            
            # Lessons learned
            st.markdown("**Lessons Learned**")
            lessons = rca_result.get('lessons_learned', [])
            for lesson in lessons:
                st.info(f"💡 {lesson}")
        
        with tab5:
            st.subheader("Follow-up Actions")
            
            follow_up_actions = rca_result.get('follow_up_actions', [])
            if follow_up_actions:
                for action in follow_up_actions:
                    with st.expander(f"📋 {action.get('action', 'Unknown Action')}"):
                        st.write(f"**Timeline:** {action.get('timeline', 'N/A')}")
                        st.write(f"**Success Criteria:** {action.get('success_criteria', 'N/A')}")
            else:
                st.info("No follow-up actions specified")
    
    def _save_ai_rca_result(self, rca_result: Dict, equipment: Dict, incident_date, context: Dict):
        """Save AI RCA result to database"""
        try:
            query = """
            INSERT INTO root_cause_analyses 
            (equipment_id, incident_date, failure_description, immediate_causes,
             root_causes, contributing_factors, corrective_actions, preventive_actions,
             analysis_method, analyst, status, cost_of_failure)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            equipment_id = equipment['id'] if equipment else None
            
            self.db_manager.execute_query(query, (
                equipment_id,
                incident_date,
                context.get('failure_description', ''),
                json.dumps(rca_result.get('immediate_causes', [])),
                json.dumps(rca_result.get('root_causes', [])),
                json.dumps(rca_result.get('contributing_factors', [])),
                json.dumps(rca_result.get('corrective_actions', [])),
                json.dumps(rca_result.get('preventive_actions', [])),
                "AI-Assisted Investigation",
                context.get('analyst_name', 'AI Assistant'),
                "Open",
                context.get('estimated_cost', 0)
            ))
            
            st.success("✅ RCA investigation saved to database!")
            
        except Exception as e:
            st.error(f"Error saving RCA result: {str(e)}")
    
    def _save_five_why_analysis(self, equipment: Dict, incident_date, problem_statement: str,
                              whys: List[str], root_cause: str, corrective_actions: str,
                              preventive_actions: str, analyst: str, cost: float, downtime: float):
        """Save 5-Why analysis to database"""
        try:
            query = """
            INSERT INTO root_cause_analyses 
            (equipment_id, incident_date, failure_description, immediate_causes,
             root_causes, corrective_actions, preventive_actions, analysis_method,
             analyst, status, cost_of_failure)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            equipment_id = equipment['id'] if equipment else None
            
            # Format 5-Why data
            why_data = []
            for i, why in enumerate(whys):
                if why.strip():
                    why_data.append(f"Why {i+1}: {why}")
            
            immediate_causes = [{"analysis": "\n".join(why_data)}]
            root_causes_data = [{"cause": root_cause, "method": "5-Why Analysis"}]
            corrective_actions_data = [{"action": corrective_actions}] if corrective_actions else []
            preventive_actions_data = [{"action": preventive_actions}] if preventive_actions else []
            
            self.db_manager.execute_query(query, (
                equipment_id,
                incident_date,
                problem_statement,
                json.dumps(immediate_causes),
                json.dumps(root_causes_data),
                json.dumps(corrective_actions_data),
                json.dumps(preventive_actions_data),
                "5-Why Analysis",
                analyst,
                "Open",
                cost
            ))
            
            st.success("✅ 5-Why analysis saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving 5-Why analysis: {str(e)}")
    
    def _save_fishbone_analysis(self, equipment: Dict, incident_date, problem_statement: str,
                              fishbone_data: Dict, root_causes: str, action_plan: str, analyst: str):
        """Save Fishbone analysis to database"""
        try:
            query = """
            INSERT INTO root_cause_analyses 
            (equipment_id, incident_date, failure_description, contributing_factors,
             root_causes, corrective_actions, analysis_method, analyst, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            equipment_id = equipment['id'] if equipment else None
            
            root_causes_data = [{"cause": root_causes, "method": "Fishbone Analysis"}]
            corrective_actions_data = [{"action": action_plan}] if action_plan else []
            
            self.db_manager.execute_query(query, (
                equipment_id,
                incident_date,
                problem_statement,
                json.dumps(fishbone_data),
                json.dumps(root_causes_data),
                json.dumps(corrective_actions_data),
                "Fishbone Diagram",
                analyst,
                "Open"
            ))
            
            st.success("✅ Fishbone analysis saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving Fishbone analysis: {str(e)}")
    
    def _save_fault_tree_analysis(self, equipment: Dict, incident_date, fault_tree_data: Dict, analyst: str):
        """Save Fault Tree analysis to database"""
        try:
            query = """
            INSERT INTO root_cause_analyses 
            (equipment_id, incident_date, failure_description, immediate_causes,
             root_causes, corrective_actions, analysis_method, analyst, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            equipment_id = equipment['id'] if equipment else None
            
            immediate_causes = fault_tree_data.get('level1_causes', [])
            root_causes_data = fault_tree_data.get('level3_causes', [])
            recommendations = fault_tree_data.get('recommendations', '')
            
            immediate_causes_formatted = [{"cause": cause} for cause in immediate_causes if cause.strip()]
            root_causes_formatted = [{"cause": cause} for cause in root_causes_data if cause.strip()]
            corrective_actions_data = [{"action": recommendations}] if recommendations else []
            
            self.db_manager.execute_query(query, (
                equipment_id,
                incident_date,
                fault_tree_data.get('top_event', ''),
                json.dumps(immediate_causes_formatted),
                json.dumps(root_causes_formatted),
                json.dumps(corrective_actions_data),
                "Fault Tree Analysis",
                analyst,
                "Open"
            ))
            
            st.success("✅ Fault Tree analysis saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving Fault Tree analysis: {str(e)}")
    
    def _save_barrier_analysis(self, equipment: Dict, incident_date, incident_description: str,
                             barriers_data: Dict, barrier_improvements: str, new_barriers: str, analyst: str):
        """Save Barrier analysis to database"""
        try:
            query = """
            INSERT INTO root_cause_analyses 
            (equipment_id, incident_date, failure_description, contributing_factors,
             corrective_actions, preventive_actions, analysis_method, analyst, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            equipment_id = equipment['id'] if equipment else None
            
            corrective_actions_data = [{"action": barrier_improvements}] if barrier_improvements else []
            preventive_actions_data = [{"action": new_barriers}] if new_barriers else []
            
            self.db_manager.execute_query(query, (
                equipment_id,
                incident_date,
                incident_description,
                json.dumps(barriers_data),
                json.dumps(corrective_actions_data),
                json.dumps(preventive_actions_data),
                "Barrier Analysis",
                analyst,
                "Open"
            ))
            
            st.success("✅ Barrier analysis saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving Barrier analysis: {str(e)}")
    
    def _render_view_existing(self):
        """Render existing RCA viewer"""
        st.subheader("Existing Root Cause Analyses")
        
        # Get existing RCAs
        rcas = self._get_existing_rcas()
        
        if not rcas:
            st.info("No root cause analyses found. Create your first RCA!")
            return
        
        # Summary dashboard
        self._render_rca_dashboard(rcas)
        
        # RCA list with filters
        st.subheader("RCA List")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.multiselect(
                "Status Filter",
                ["Open", "In Progress", "Closed"],
                default=["Open", "In Progress", "Closed"]
            )
        
        with col2:
            method_filter = st.multiselect(
                "Method Filter",
                ["AI-Assisted Investigation", "5-Why Analysis", "Fishbone Diagram", "Fault Tree Analysis", "Barrier Analysis"],
                default=["AI-Assisted Investigation", "5-Why Analysis", "Fishbone Diagram", "Fault Tree Analysis", "Barrier Analysis"]
            )
        
        with col3:
            sort_by = st.selectbox(
                "Sort by",
                ["Incident Date", "Cost Impact", "Analysis Method", "Status"]
            )
        
        # Filter and display RCAs
        filtered_rcas = [
            rca for rca in rcas
            if rca.get('status', 'Unknown') in status_filter
            and rca.get('analysis_method', 'Unknown') in method_filter
        ]
        
        for rca in filtered_rcas:
            self._display_rca_card(rca)
    
    def _render_rca_templates(self):
        """Render RCA templates interface"""
        st.subheader("RCA Templates and Best Practices")
        
        # Template categories
        template_category = st.selectbox(
            "Template Category",
            ["Equipment Failure Templates", "Process Incident Templates", "Safety Incident Templates", "Best Practice Guidelines"]
        )
        
        if template_category == "Equipment Failure Templates":
            self._display_equipment_failure_templates()
        elif template_category == "Process Incident Templates":
            self._display_process_incident_templates()
        elif template_category == "Safety Incident Templates":
            self._display_safety_incident_templates()
        else:
            self._display_best_practice_guidelines()
    
    def _render_trending_analysis(self):
        """Render RCA trending analysis"""
        st.subheader("RCA Trending Analysis")
        
        # Get RCA data for trending
        rcas = self._get_existing_rcas()
        
        if not rcas:
            st.info("No RCA data available for trending analysis.")
            return
        
        # Convert to DataFrame
        df = pd.DataFrame(rcas)
        df['incident_date'] = pd.to_datetime(df['incident_date'])
        
        # Trending charts
        col1, col2 = st.columns(2)
        
        with col1:
            # RCAs over time
            monthly_rcas = df.groupby(df['incident_date'].dt.to_period('M')).size()
            fig1 = px.line(x=monthly_rcas.index.astype(str), y=monthly_rcas.values,
                          title="RCAs Over Time")
            fig1.update_xaxis(title="Month")
            fig1.update_yaxis(title="Number of RCAs")
            st.plotly_chart(fig1, use_container_width=True)
        
        with col2:
            # RCAs by method
            if 'analysis_method' in df.columns:
                method_counts = df['analysis_method'].value_counts()
                fig2 = px.pie(values=method_counts.values, names=method_counts.index,
                             title="RCA Methods Used")
                st.plotly_chart(fig2, use_container_width=True)
        
        # Cost impact trending
        if 'cost_of_failure' in df.columns:
            df_cost = df[df['cost_of_failure'] > 0]
            if not df_cost.empty:
                monthly_cost = df_cost.groupby(df_cost['incident_date'].dt.to_period('M'))['cost_of_failure'].sum()
                fig3 = px.bar(x=monthly_cost.index.astype(str), y=monthly_cost.values,
                             title="Total Failure Costs Over Time")
                fig3.update_xaxis(title="Month")
                fig3.update_yaxis(title="Cost ($)")
                st.plotly_chart(fig3, use_container_width=True)
        
        # Equipment type analysis
        if 'equipment_type' in df.columns:
            equipment_rcas = df.groupby('equipment_type').size().sort_values(ascending=False)
            fig4 = px.bar(x=equipment_rcas.values, y=equipment_rcas.index,
                         title="RCAs by Equipment Type", orientation='h')
            st.plotly_chart(fig4, use_container_width=True)
    
    def _get_equipment_list(self) -> List[Dict]:
        """Get list of equipment from database"""
        try:
            return self.db_manager.fetch_data(
                "SELECT id, tag_number, equipment_type, manufacturer, model FROM equipment ORDER BY tag_number"
            )
        except Exception:
            return []
    
    def _get_equipment_maintenance_history(self, equipment_id: int) -> str:
        """Get equipment maintenance history summary"""
        try:
            history = self.db_manager.fetch_data(
                """SELECT maintenance_type, date_performed, work_description, cost, downtime_hours
                   FROM maintenance_records 
                   WHERE equipment_id = %s 
                   ORDER BY date_performed DESC 
                   LIMIT 10""",
                (equipment_id,)
            )
            
            if not history:
                return "No maintenance history available"
            
            summary = f"Recent maintenance history ({len(history)} records):\n"
            for record in history:
                summary += f"- {record['date_performed']}: {record['maintenance_type']} - {record.get('work_description', 'N/A')}\n"
            
            return summary
            
        except Exception:
            return "Error retrieving maintenance history"
    
    def _get_relevant_failure_modes(self, equipment_type: str) -> List[Dict]:
        """Get relevant failure modes for equipment type"""
        try:
            return self.db_manager.fetch_data(
                """SELECT code, name, description, typical_causes
                   FROM failure_modes 
                   WHERE name ILIKE %s OR description ILIKE %s
                   ORDER BY name LIMIT 10""",
                (f"%{equipment_type}%", f"%{equipment_type}%")
            )
        except Exception:
            return []
    
    def _get_existing_rcas(self) -> List[Dict]:
        """Get existing RCAs from database"""
        try:
            query = """
            SELECT rca.*, e.tag_number as equipment_tag, e.equipment_type
            FROM root_cause_analyses rca
            LEFT JOIN equipment e ON rca.equipment_id = e.id
            ORDER BY rca.incident_date DESC
            """
            
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _render_rca_dashboard(self, rcas: List[Dict]):
        """Render RCA dashboard with summary metrics"""
        if not rcas:
            return
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        total_rcas = len(rcas)
        open_rcas = len([r for r in rcas if r.get('status') == 'Open'])
        total_cost = sum([r.get('cost_of_failure', 0) for r in rcas])
        ai_rcas = len([r for r in rcas if r.get('analysis_method') == 'AI-Assisted Investigation'])
        
        with col1:
            st.metric("Total RCAs", total_rcas)
        
        with col2:
            st.metric("Open RCAs", open_rcas)
        
        with col3:
            st.metric("Total Failure Cost", f"${total_cost:,.2f}")
        
        with col4:
            st.metric("AI-Assisted RCAs", ai_rcas)
    
    def _display_rca_card(self, rca: Dict):
        """Display individual RCA card"""
        status_color = {"Open": "red", "In Progress": "orange", "Closed": "green"}.get(
            rca.get('status', 'Unknown'), "gray"
        )
        
        with st.expander(f"🔬 {rca.get('equipment_tag', 'Unknown')} - {rca.get('incident_date', 'Unknown')}"):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**Equipment:** {rca.get('equipment_tag', 'N/A')} - {rca.get('equipment_type', 'N/A')}")
                st.write(f"**Incident Date:** {rca.get('incident_date', 'N/A')}")
                st.write(f"**Method:** {rca.get('analysis_method', 'N/A')}")
                st.write(f"**Analyst:** {rca.get('analyst', 'N/A')}")
            
            with col2:
                st.metric("Cost Impact", f"${rca.get('cost_of_failure', 0):,.2f}")
                st.markdown(f"**Status:** <span style='color: {status_color}'>{rca.get('status', 'Unknown')}</span>", unsafe_allow_html=True)
            
            with col3:
                if st.button(f"View Details", key=f"view_{rca['id']}"):
                    self._display_rca_details(rca['id'])
                
                if st.button(f"Update Status", key=f"status_{rca['id']}"):
                    self._update_rca_status(rca['id'])
    
    def _display_equipment_failure_templates(self):
        """Display equipment failure RCA templates"""
        st.markdown("### Equipment Failure RCA Templates")
        
        templates = [
            {
                "name": "Centrifugal Pump Failure",
                "description": "Template for investigating pump failures including mechanical seal, bearing, and impeller issues",
                "key_areas": ["Mechanical components", "Lubrication system", "Operating conditions", "Maintenance practices"]
            },
            {
                "name": "Compressor Failure",
                "description": "Template for compressor failure analysis including surge, fouling, and mechanical failures",
                "key_areas": ["Performance curves", "Process conditions", "Vibration analysis", "Control systems"]
            },
            {
                "name": "Heat Exchanger Failure",
                "description": "Template for heat exchanger issues including fouling, corrosion, and thermal stress",
                "key_areas": ["Thermal performance", "Fouling analysis", "Material selection", "Cleaning procedures"]
            }
        ]
        
        for template in templates:
            with st.expander(f"📋 {template['name']}"):
                st.write(f"**Description:** {template['description']}")
                st.write("**Key Investigation Areas:**")
                for area in template['key_areas']:
                    st.write(f"• {area}")
                
                if st.button(f"Use Template", key=f"template_{template['name']}"):
                    st.info("Template functionality would be implemented here")
    
    def _display_process_incident_templates(self):
        """Display process incident RCA templates"""
        st.markdown("### Process Incident RCA Templates")
        st.info("Process incident templates would be displayed here with specific guidance for process-related failures.")
    
    def _display_safety_incident_templates(self):
        """Display safety incident RCA templates"""
        st.markdown("### Safety Incident RCA Templates")
        st.info("Safety incident templates would be displayed here with focus on safety management systems and human factors.")
    
    def _display_best_practice_guidelines(self):
        """Display RCA best practice guidelines"""
        st.markdown("### RCA Best Practice Guidelines")
        
        guidelines = [
            "Start investigation immediately while evidence is fresh",
            "Form a multi-disciplinary investigation team",
            "Focus on systems and processes, not individual blame",
            "Use multiple RCA methods to validate findings",
            "Document all evidence and maintain chain of custody",
            "Involve operations personnel in the investigation",
            "Consider human factors and organizational influences",
            "Validate root causes with data and evidence",
            "Develop SMART corrective actions",
            "Track implementation and effectiveness of actions"
        ]
        
        st.markdown("**Key Principles:**")
        for guideline in guidelines:
            st.write(f"✅ {guideline}")
        
        st.markdown("**Documentation Requirements:**")
        st.write("• Incident timeline and sequence of events")
        st.write("• Physical evidence and photographs")
        st.write("• Witness statements and interviews")
        st.write("• Equipment condition and maintenance records")
        st.write("• Process data and alarms")
        st.write("• Procedures and training records")
    
    def _display_rca_details(self, rca_id: int):
        """Display detailed RCA information"""
        st.info(f"Detailed RCA view for ID {rca_id} would be implemented here.")
    
    def _update_rca_status(self, rca_id: int):
        """Update RCA status"""
        st.info(f"Status update for RCA ID {rca_id} would be implemented here.")
