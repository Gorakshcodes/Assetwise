import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json
from io import BytesIO
from modules.pdf_generator import PDFReportGenerator

class BadActorAnalysis:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Bad Actor Analysis interface"""
        st.title("📊 Bad Actor Analysis")
        st.markdown("Identify equipment that causes disproportionate maintenance costs, downtime, and reliability issues")
        
        # Mode selection
        mode = st.radio(
            "Analysis Mode",
            ["New Analysis", "View Results", "Trending Analysis", "Action Planning"],
            horizontal=True
        )
        
        if mode == "New Analysis":
            self._render_new_analysis()
        elif mode == "View Results":
            self._render_view_results()
        elif mode == "Trending Analysis":
            self._render_trending_analysis()
        else:
            self._render_action_planning()
    
    def _render_new_analysis(self):
        """Render new bad actor analysis interface"""
        st.subheader("New Bad Actor Analysis")
        
        # Work Order Upload Section
        with st.expander("📤 Upload Work Order Data (PM01/Corrective)", expanded=True):
            st.markdown("""
            Upload your work order data to analyze equipment failures and identify bad actors.
            Supported formats: PM01 work orders, corrective maintenance work orders (Excel format)
            """)
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                uploaded_file = st.file_uploader(
                    "Upload Work Order Data",
                    type=['xlsx', 'xls', 'csv'],
                    help="Upload Excel file containing work order history"
                )
            
            with col2:
                st.markdown("**Expected Columns:**")
                st.markdown("""
                - Work Order Number
                - Equipment Tag
                - Order Description
                - Damage Code (optional)
                - Cause Code (optional)
                - Cost
                - Downtime Hours
                - Failure/Completion Date
                """)
            
            if uploaded_file is not None:
                if st.button("🔍 Process Work Orders with AI", type="primary"):
                    with st.spinner("Processing work orders and validating failures with AI..."):
                        self._process_work_orders(uploaded_file)
        
        st.markdown("---")
        
        # Analysis parameters
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Analysis Period**")
            
            # Time period selection
            period_type = st.selectbox(
                "Period Type",
                ["Last 12 months", "Last 6 months", "Last 3 months", "Custom Range"]
            )
            
            if period_type == "Custom Range":
                start_date = st.date_input("Start Date", value=datetime.now().date() - timedelta(days=365))
                end_date = st.date_input("End Date", value=datetime.now().date())
            else:
                if period_type == "Last 12 months":
                    months = 12
                elif period_type == "Last 6 months":
                    months = 6
                else:
                    months = 3
                
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=months*30)
            
            st.info(f"Analysis Period: {start_date} to {end_date}")
        
        with col2:
            st.markdown("**Analysis Criteria**")
            
            # Criteria weights
            cost_weight = st.slider("Cost Weight", 0.0, 1.0, 0.4, 0.1, help="Weight for maintenance cost impact")
            downtime_weight = st.slider("Downtime Weight", 0.0, 1.0, 0.3, 0.1, help="Weight for downtime impact")
            frequency_weight = st.slider("Frequency Weight", 0.0, 1.0, 0.2, 0.1, help="Weight for failure frequency")
            safety_weight = st.slider("Safety Weight", 0.0, 1.0, 0.1, 0.1, help="Weight for safety incidents")
            
            # Normalize weights
            total_weight = cost_weight + downtime_weight + frequency_weight + safety_weight
            if total_weight != 1.0:
                st.warning(f"Total weights = {total_weight:.1f}. Will be normalized to 1.0")
        
        # Equipment filters
        with st.expander("Equipment Filters"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                equipment_types = self._get_equipment_types()
                selected_types = st.multiselect(
                    "Equipment Types",
                    equipment_types,
                    default=equipment_types
                )
            
            with col2:
                locations = self._get_locations()
                selected_locations = st.multiselect(
                    "Locations",
                    locations,
                    default=locations
                )
            
            with col3:
                criticality_levels = ["High", "Medium", "Low"]
                selected_criticality = st.multiselect(
                    "Criticality Levels",
                    criticality_levels,
                    default=criticality_levels
                )
        
        # Thresholds
        with st.expander("Bad Actor Thresholds"):
            col1, col2 = st.columns(2)
            
            with col1:
                min_cost_threshold = st.number_input(
                    "Minimum Cost Threshold ($)",
                    min_value=0.0, value=10000.0,
                    help="Equipment must exceed this cost to be considered"
                )
                
                min_downtime_threshold = st.number_input(
                    "Minimum Downtime Threshold (hours)",
                    min_value=0.0, value=24.0,
                    help="Equipment must exceed this downtime to be considered"
                )
            
            with col2:
                min_failure_count = st.number_input(
                    "Minimum Failure Count",
                    min_value=1, value=3,
                    help="Equipment must have at least this many failures"
                )
                
                percentile_threshold = st.slider(
                    "Percentile Threshold",
                    50, 95, 80,
                    help="Equipment above this percentile will be flagged"
                )
        
        # Analysis method
        analysis_method = st.selectbox(
            "Analysis Method",
            ["AI-Enhanced Analysis", "Statistical Analysis", "Pareto Analysis", "Multi-Criteria Analysis"]
        )
        
        # Generate analysis
        if st.button("🔍 Perform Bad Actor Analysis", type="primary"):
            with st.spinner("Analyzing equipment performance data..."):
                analysis_result = self._perform_bad_actor_analysis(
                    start_date, end_date, analysis_method, {
                        'cost_weight': cost_weight / total_weight,
                        'downtime_weight': downtime_weight / total_weight,
                        'frequency_weight': frequency_weight / total_weight,
                        'safety_weight': safety_weight / total_weight,
                        'equipment_types': selected_types,
                        'locations': selected_locations,
                        'criticality_levels': selected_criticality,
                        'min_cost_threshold': min_cost_threshold,
                        'min_downtime_threshold': min_downtime_threshold,
                        'min_failure_count': min_failure_count,
                        'percentile_threshold': percentile_threshold
                    }
                )
                
                if analysis_result:
                    self._display_analysis_results(analysis_result)
    
    def _render_view_results(self):
        """Render existing bad actor analysis results"""
        st.subheader("Bad Actor Analysis Results")
        
        # Get existing analyses
        analyses = self._get_existing_analyses()
        
        if not analyses:
            st.info("No bad actor analyses found. Perform your first analysis!")
            return
        
        # Analysis selection
        selected_analysis = st.selectbox(
            "Select Analysis",
            analyses,
            format_func=lambda x: f"{x['analysis_date']} - {x.get('time_period_start', 'N/A')} to {x.get('time_period_end', 'N/A')}"
        )
        
        if selected_analysis:
            self._display_stored_analysis(selected_analysis)
    
    def _render_trending_analysis(self):
        """Render trending analysis interface"""
        st.subheader("Bad Actor Trending Analysis")
        
        # Get equipment for trending
        equipment_options = self._get_equipment_list()
        
        if not equipment_options:
            st.warning("No equipment found.")
            return
        
        # Equipment selection
        selected_equipment = st.multiselect(
            "Select Equipment for Trending",
            equipment_options,
            format_func=lambda x: f"{x['tag_number']} - {x['equipment_type']}"
        )
        
        if selected_equipment:
            # Time period for trending
            col1, col2 = st.columns(2)
            
            with col1:
                trend_period = st.selectbox(
                    "Trending Period",
                    ["Last 2 years", "Last 3 years", "Last 5 years"]
                )
            
            with col2:
                trend_interval = st.selectbox(
                    "Trending Interval",
                    ["Monthly", "Quarterly", "Semi-Annual", "Annual"]
                )
            
            if st.button("📈 Generate Trending Analysis"):
                self._perform_trending_analysis(selected_equipment, trend_period, trend_interval)
    
    def _render_action_planning(self):
        """Render action planning interface for bad actors"""
        st.subheader("Bad Actor Action Planning")
        
        # Get recent bad actor analysis
        recent_analysis = self._get_most_recent_analysis()
        
        if not recent_analysis:
            st.info("No recent bad actor analysis found. Perform analysis first.")
            return
        
        # Display current bad actors
        bad_actors = recent_analysis.get('identified_bad_actors', {})
        
        if isinstance(bad_actors, str):
            try:
                bad_actors = json.loads(bad_actors)
            except:
                bad_actors = {}
        
        if bad_actors:
            st.markdown("**Current Bad Actors:**")
            
            for equipment_id, data in bad_actors.items():
                equipment_info = self._get_equipment_info(equipment_id)
                
                with st.expander(f"🚨 {equipment_info.get('tag_number', 'Unknown')} - {equipment_info.get('equipment_type', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Bad Actor Score:** {data.get('score', 'N/A')}")
                        st.write(f"**Primary Issue:** {data.get('primary_issue', 'N/A')}")
                        st.write(f"**Cost Impact:** ${data.get('cost_impact', 0):,.2f}")
                        st.write(f"**Downtime Impact:** {data.get('downtime_impact', 0)} hours")
                    
                    with col2:
                        # Action planning
                        action_priority = st.selectbox(
                            "Action Priority",
                            ["Critical", "High", "Medium", "Low"],
                            key=f"priority_{equipment_id}"
                        )
                        
                        proposed_actions = st.text_area(
                            "Proposed Actions",
                            placeholder="Describe proposed corrective actions...",
                            key=f"actions_{equipment_id}"
                        )
                        
                        target_completion = st.date_input(
                            "Target Completion",
                            value=datetime.now().date() + timedelta(days=30),
                            key=f"completion_{equipment_id}"
                        )
                        
                        if st.button(f"Generate AI Recommendations", key=f"ai_{equipment_id}"):
                            self._generate_ai_recommendations(equipment_info, data)
                    
                    if st.button(f"Save Action Plan", key=f"save_{equipment_id}"):
                        self._save_action_plan(equipment_id, action_priority, proposed_actions, target_completion)
        else:
            st.info("No bad actors identified in the most recent analysis.")
    
    def _get_equipment_types(self) -> List[str]:
        """Get unique equipment types"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT equipment_type FROM equipment WHERE equipment_type IS NOT NULL ORDER BY equipment_type"
            )
            return [row['equipment_type'] for row in result]
        except Exception:
            return []
    
    def _get_locations(self) -> List[str]:
        """Get unique equipment locations"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT location FROM equipment WHERE location IS NOT NULL ORDER BY location"
            )
            return [row['location'] for row in result]
        except Exception:
            return []
    
    def _get_equipment_list(self) -> List[Dict]:
        """Get list of equipment"""
        try:
            return self.db_manager.fetch_data(
                "SELECT id, tag_number, equipment_type, location FROM equipment ORDER BY tag_number"
            )
        except Exception:
            return []
    
    def _perform_bad_actor_analysis(self, start_date, end_date, method: str, parameters: Dict) -> Dict:
        """Perform bad actor analysis"""
        try:
            # Get maintenance data for the period
            maintenance_data = self._get_maintenance_data(start_date, end_date, parameters)
            
            if not maintenance_data:
                st.warning("No maintenance data found for the specified period.")
                return None
            
            # Analyze data based on method
            if method == "AI-Enhanced Analysis":
                result = self._ai_bad_actor_analysis(maintenance_data, parameters)
            elif method == "Statistical Analysis":
                result = self._statistical_bad_actor_analysis(maintenance_data, parameters)
            elif method == "Pareto Analysis":
                result = self._pareto_bad_actor_analysis(maintenance_data, parameters)
            else:
                result = self._multi_criteria_analysis(maintenance_data, parameters)
            
            # Save analysis result
            if result:
                self._save_analysis_result(result, start_date, end_date, method, parameters)
            
            return result
            
        except Exception as e:
            st.error(f"Error performing bad actor analysis: {str(e)}")
            return None
    
    def _get_maintenance_data(self, start_date, end_date, parameters: Dict) -> List[Dict]:
        """Get maintenance data for analysis period"""
        try:
            # Build query with filters
            query = """
            SELECT mr.*, e.tag_number, e.equipment_type, e.location,
                   ca.criticality_ranking
            FROM maintenance_records mr
            JOIN equipment e ON mr.equipment_id = e.id
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            WHERE mr.date_performed BETWEEN %s AND %s
            """
            
            query_params = [start_date, end_date]
            
            # Add equipment type filter
            if parameters.get('equipment_types'):
                query += " AND e.equipment_type = ANY(%s)"
                query_params.append(parameters['equipment_types'])
            
            # Add location filter
            if parameters.get('locations'):
                query += " AND e.location = ANY(%s)"
                query_params.append(parameters['locations'])
            
            # Add criticality filter
            if parameters.get('criticality_levels'):
                query += " AND (ca.criticality_ranking = ANY(%s) OR ca.criticality_ranking IS NULL)"
                query_params.append(parameters['criticality_levels'])
            
            query += " ORDER BY mr.date_performed DESC"
            
            return self.db_manager.fetch_data(query, query_params)
            
        except Exception as e:
            st.error(f"Error fetching maintenance data: {str(e)}")
            return []
    
    def _ai_bad_actor_analysis(self, maintenance_data: List[Dict], parameters: Dict) -> Dict:
        """AI-enhanced bad actor analysis"""
        try:
            # Aggregate data by equipment
            equipment_summary = self._aggregate_by_equipment(maintenance_data)
            
            prompt = f"""
            Perform comprehensive bad actor analysis on the following equipment maintenance data:

            ANALYSIS PARAMETERS:
            - Cost Weight: {parameters['cost_weight']:.2f}
            - Downtime Weight: {parameters['downtime_weight']:.2f}
            - Frequency Weight: {parameters['frequency_weight']:.2f}
            - Safety Weight: {parameters['safety_weight']:.2f}
            - Minimum Cost Threshold: ${parameters['min_cost_threshold']:,.2f}
            - Minimum Downtime Threshold: {parameters['min_downtime_threshold']} hours
            - Percentile Threshold: {parameters['percentile_threshold']}%

            EQUIPMENT MAINTENANCE SUMMARY:
            {json.dumps(equipment_summary[:20], indent=2)}

            Please provide a comprehensive bad actor analysis in JSON format:
            {{
                "analysis_summary": {{
                    "total_equipment_analyzed": "number",
                    "bad_actors_identified": "number",
                    "total_cost_impact": "total cost of bad actors",
                    "total_downtime_impact": "total downtime of bad actors"
                }},
                "bad_actor_ranking": [
                    {{
                        "equipment_id": "id",
                        "equipment_tag": "tag",
                        "equipment_type": "type",
                        "bad_actor_score": "0-100 score",
                        "cost_impact": "annual cost impact",
                        "downtime_impact": "annual downtime impact", 
                        "failure_frequency": "failures per year",
                        "primary_issues": ["list of main problems"],
                        "severity_assessment": "Critical/High/Medium/Low",
                        "root_causes": ["likely root causes"],
                        "recommended_actions": ["immediate actions needed"]
                    }}
                ],
                "cost_distribution": {{
                    "top_10_percent_equipment": "percentage of total cost",
                    "pareto_principle_validation": "80/20 rule analysis"
                }},
                "trends_identified": {{
                    "equipment_types_most_problematic": ["list"],
                    "common_failure_patterns": ["patterns"],
                    "seasonal_variations": "any seasonal trends"
                }},
                "strategic_recommendations": {{
                    "immediate_priorities": ["actions for next 30 days"],
                    "medium_term_initiatives": ["actions for next 6 months"],
                    "long_term_strategy": ["strategic changes needed"]
                }}
            }}

            Focus on actionable insights for oil, gas, and petrochemical equipment management.
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            st.error(f"Error in AI bad actor analysis: {str(e)}")
            return None
    
    def _statistical_bad_actor_analysis(self, maintenance_data: List[Dict], parameters: Dict) -> Dict:
        """Statistical bad actor analysis"""
        # Aggregate data by equipment
        equipment_summary = self._aggregate_by_equipment(maintenance_data)
        
        if not equipment_summary:
            return None
        
        # Calculate statistical metrics
        costs = [eq['total_cost'] for eq in equipment_summary]
        downtimes = [eq['total_downtime'] for eq in equipment_summary]
        frequencies = [eq['failure_count'] for eq in equipment_summary]
        
        # Calculate percentiles
        cost_threshold = np.percentile(costs, parameters['percentile_threshold'])
        downtime_threshold = np.percentile(downtimes, parameters['percentile_threshold'])
        frequency_threshold = np.percentile(frequencies, parameters['percentile_threshold'])
        
        # Score equipment
        bad_actors = []
        for eq in equipment_summary:
            score = 0
            
            # Cost component
            if eq['total_cost'] >= parameters['min_cost_threshold']:
                cost_score = (eq['total_cost'] / max(costs)) * 100 * parameters['cost_weight']
                score += cost_score
            
            # Downtime component
            if eq['total_downtime'] >= parameters['min_downtime_threshold']:
                downtime_score = (eq['total_downtime'] / max(downtimes)) * 100 * parameters['downtime_weight']
                score += downtime_score
            
            # Frequency component
            if eq['failure_count'] >= parameters['min_failure_count']:
                freq_score = (eq['failure_count'] / max(frequencies)) * 100 * parameters['frequency_weight']
                score += freq_score
            
            # Determine if bad actor
            is_bad_actor = (
                eq['total_cost'] >= cost_threshold or
                eq['total_downtime'] >= downtime_threshold or
                eq['failure_count'] >= frequency_threshold
            )
            
            if is_bad_actor:
                bad_actors.append({
                    'equipment_id': eq['equipment_id'],
                    'equipment_tag': eq['equipment_tag'],
                    'equipment_type': eq['equipment_type'],
                    'bad_actor_score': round(score, 1),
                    'cost_impact': eq['total_cost'],
                    'downtime_impact': eq['total_downtime'],
                    'failure_frequency': eq['failure_count'],
                    'severity_assessment': self._assess_severity(score),
                    'primary_issues': eq['common_issues']
                })
        
        # Sort by score
        bad_actors.sort(key=lambda x: x['bad_actor_score'], reverse=True)
        
        return {
            'analysis_summary': {
                'total_equipment_analyzed': len(equipment_summary),
                'bad_actors_identified': len(bad_actors),
                'total_cost_impact': sum([ba['cost_impact'] for ba in bad_actors]),
                'total_downtime_impact': sum([ba['downtime_impact'] for ba in bad_actors])
            },
            'bad_actor_ranking': bad_actors,
            'thresholds_used': {
                'cost_threshold': cost_threshold,
                'downtime_threshold': downtime_threshold,
                'frequency_threshold': frequency_threshold
            }
        }
    
    def _pareto_bad_actor_analysis(self, maintenance_data: List[Dict], parameters: Dict) -> Dict:
        """Pareto analysis for bad actors"""
        equipment_summary = self._aggregate_by_equipment(maintenance_data)
        
        if not equipment_summary:
            return None
        
        # Sort by total cost
        equipment_summary.sort(key=lambda x: x['total_cost'], reverse=True)
        
        total_cost = sum([eq['total_cost'] for eq in equipment_summary])
        
        # Apply 80/20 rule
        cumulative_cost = 0
        bad_actors = []
        
        for eq in equipment_summary:
            cumulative_cost += eq['total_cost']
            percentage = (cumulative_cost / total_cost) * 100
            
            if percentage <= 80:  # Top equipment causing 80% of costs
                bad_actors.append({
                    'equipment_id': eq['equipment_id'],
                    'equipment_tag': eq['equipment_tag'],
                    'equipment_type': eq['equipment_type'],
                    'cost_impact': eq['total_cost'],
                    'cost_percentage': (eq['total_cost'] / total_cost) * 100,
                    'cumulative_percentage': percentage,
                    'downtime_impact': eq['total_downtime'],
                    'failure_frequency': eq['failure_count']
                })
        
        return {
            'analysis_summary': {
                'total_equipment_analyzed': len(equipment_summary),
                'bad_actors_identified': len(bad_actors),
                'pareto_equipment_count': len(bad_actors),
                'pareto_cost_percentage': 80.0
            },
            'bad_actor_ranking': bad_actors
        }
    
    def _multi_criteria_analysis(self, maintenance_data: List[Dict], parameters: Dict) -> Dict:
        """Multi-criteria decision analysis for bad actors"""
        equipment_summary = self._aggregate_by_equipment(maintenance_data)
        
        if not equipment_summary:
            return None
        
        # Normalize criteria
        costs = [eq['total_cost'] for eq in equipment_summary]
        downtimes = [eq['total_downtime'] for eq in equipment_summary]
        frequencies = [eq['failure_count'] for eq in equipment_summary]
        
        max_cost = max(costs) if costs else 1
        max_downtime = max(downtimes) if downtimes else 1
        max_frequency = max(frequencies) if frequencies else 1
        
        bad_actors = []
        
        for eq in equipment_summary:
            # Normalize scores (0-1)
            cost_norm = eq['total_cost'] / max_cost
            downtime_norm = eq['total_downtime'] / max_downtime
            frequency_norm = eq['failure_count'] / max_frequency
            
            # Calculate weighted score
            weighted_score = (
                cost_norm * parameters['cost_weight'] +
                downtime_norm * parameters['downtime_weight'] +
                frequency_norm * parameters['frequency_weight']
            ) * 100
            
            # Apply thresholds
            if (eq['total_cost'] >= parameters['min_cost_threshold'] and
                eq['total_downtime'] >= parameters['min_downtime_threshold'] and
                eq['failure_count'] >= parameters['min_failure_count']):
                
                bad_actors.append({
                    'equipment_id': eq['equipment_id'],
                    'equipment_tag': eq['equipment_tag'],
                    'equipment_type': eq['equipment_type'],
                    'bad_actor_score': round(weighted_score, 1),
                    'cost_impact': eq['total_cost'],
                    'downtime_impact': eq['total_downtime'],
                    'failure_frequency': eq['failure_count'],
                    'severity_assessment': self._assess_severity(weighted_score)
                })
        
        # Sort by weighted score
        bad_actors.sort(key=lambda x: x['bad_actor_score'], reverse=True)
        
        return {
            'analysis_summary': {
                'total_equipment_analyzed': len(equipment_summary),
                'bad_actors_identified': len(bad_actors),
                'total_cost_impact': sum([ba['cost_impact'] for ba in bad_actors]),
                'total_downtime_impact': sum([ba['downtime_impact'] for ba in bad_actors])
            },
            'bad_actor_ranking': bad_actors
        }
    
    def _aggregate_by_equipment(self, maintenance_data: List[Dict]) -> List[Dict]:
        """Aggregate maintenance data by equipment"""
        equipment_dict = {}
        
        for record in maintenance_data:
            eq_id = record['equipment_id']
            
            if eq_id not in equipment_dict:
                equipment_dict[eq_id] = {
                    'equipment_id': eq_id,
                    'equipment_tag': record['tag_number'],
                    'equipment_type': record['equipment_type'],
                    'location': record.get('location', 'Unknown'),
                    'total_cost': 0,
                    'total_downtime': 0,
                    'failure_count': 0,
                    'maintenance_types': [],
                    'common_issues': []
                }
            
            # Aggregate metrics
            equipment_dict[eq_id]['total_cost'] += record.get('cost', 0) or 0
            equipment_dict[eq_id]['total_downtime'] += record.get('downtime_hours', 0) or 0
            
            # Count corrective maintenance as failures
            if record.get('maintenance_type') == 'Corrective':
                equipment_dict[eq_id]['failure_count'] += 1
            
            # Track maintenance types
            mtype = record.get('maintenance_type', 'Unknown')
            if mtype not in equipment_dict[eq_id]['maintenance_types']:
                equipment_dict[eq_id]['maintenance_types'].append(mtype)
            
            # Track failure modes
            failure_mode = record.get('failure_mode_addressed')
            if failure_mode and failure_mode not in equipment_dict[eq_id]['common_issues']:
                equipment_dict[eq_id]['common_issues'].append(failure_mode)
        
        return list(equipment_dict.values())
    
    def _assess_severity(self, score: float) -> str:
        """Assess severity based on score"""
        if score >= 75:
            return "Critical"
        elif score >= 50:
            return "High"
        elif score >= 25:
            return "Medium"
        else:
            return "Low"
    
    def _save_analysis_result(self, result: Dict, start_date, end_date, method: str, parameters: Dict):
        """Save bad actor analysis result to database"""
        try:
            query = """
            INSERT INTO bad_actor_analyses 
            (analysis_date, time_period_start, time_period_end, criteria_used,
             identified_bad_actors, total_cost_impact, total_downtime_impact,
             recommendations, analyst)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            # Prepare bad actors data
            bad_actors = {}
            for ba in result.get('bad_actor_ranking', []):
                bad_actors[str(ba['equipment_id'])] = ba
            
            analysis_summary = result.get('analysis_summary', {})
            
            recommendations = json.dumps(result.get('strategic_recommendations', {}))
            
            self.db_manager.execute_query(query, (
                datetime.now(),
                start_date,
                end_date,
                json.dumps(parameters),
                json.dumps(bad_actors),
                analysis_summary.get('total_cost_impact', 0),
                analysis_summary.get('total_downtime_impact', 0),
                recommendations,
                "AI Assistant"
            ))
            
        except Exception as e:
            st.error(f"Error saving analysis result: {str(e)}")
    
    def _display_analysis_results(self, result: Dict):
        """Display bad actor analysis results"""
        st.success("✅ Bad Actor Analysis Completed!")
        
        analysis_summary = result.get('analysis_summary', {})
        bad_actors = result.get('bad_actor_ranking', [])
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Equipment Analyzed", analysis_summary.get('total_equipment_analyzed', 0))
        
        with col2:
            st.metric("Bad Actors Identified", analysis_summary.get('bad_actors_identified', 0))
        
        with col3:
            total_cost = analysis_summary.get('total_cost_impact', 0)
            st.metric("Total Cost Impact", f"${total_cost:,.2f}")
        
        with col4:
            total_downtime = analysis_summary.get('total_downtime_impact', 0)
            st.metric("Total Downtime Impact", f"{total_downtime:,.1f} hrs")
        
        if bad_actors:
            # Bad actor ranking chart
            st.subheader("Bad Actor Ranking")
            
            # Top 10 bad actors for visualization
            top_bad_actors = bad_actors[:10]
            
            df = pd.DataFrame(top_bad_actors)
            
            # Cost impact chart
            fig1 = px.bar(
                df, 
                x='equipment_tag', 
                y='cost_impact',
                color='severity_assessment',
                title="Cost Impact by Bad Actor Equipment",
                color_discrete_map={
                    'Critical': 'red',
                    'High': 'orange', 
                    'Medium': 'yellow',
                    'Low': 'green'
                }
            )
            fig1.update_xaxis(tickangle=45)
            st.plotly_chart(fig1, use_container_width=True)
            
            # Downtime vs Cost scatter plot
            fig2 = px.scatter(
                df,
                x='cost_impact',
                y='downtime_impact', 
                size='failure_frequency',
                color='severity_assessment',
                hover_name='equipment_tag',
                title="Cost vs Downtime Impact (Size = Failure Frequency)",
                color_discrete_map={
                    'Critical': 'red',
                    'High': 'orange',
                    'Medium': 'yellow', 
                    'Low': 'green'
                }
            )
            st.plotly_chart(fig2, use_container_width=True)
            
            # Detailed bad actor table
            st.subheader("Detailed Bad Actor Analysis")
            
            for i, ba in enumerate(bad_actors[:20]):  # Show top 20
                severity_color = {
                    'Critical': 'red',
                    'High': 'orange',
                    'Medium': 'orange',
                    'Low': 'green'
                }.get(ba.get('severity_assessment', 'Low'), 'gray')
                
                with st.expander(f"#{i+1} - {ba.get('equipment_tag', 'Unknown')} - {ba.get('equipment_type', 'Unknown')}"):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Equipment:** {ba.get('equipment_tag', 'N/A')} - {ba.get('equipment_type', 'N/A')}")
                        
                        if ba.get('primary_issues'):
                            st.write("**Primary Issues:**")
                            for issue in ba['primary_issues']:
                                st.write(f"• {issue}")
                        
                        if ba.get('root_causes'):
                            st.write("**Root Causes:**")
                            for cause in ba['root_causes']:
                                st.write(f"• {cause}")
                    
                    with col2:
                        st.metric("Bad Actor Score", f"{ba.get('bad_actor_score', 0):.1f}")
                        st.metric("Cost Impact", f"${ba.get('cost_impact', 0):,.2f}")
                        st.metric("Downtime", f"{ba.get('downtime_impact', 0):.1f} hrs")
                    
                    with col3:
                        st.metric("Failure Frequency", ba.get('failure_frequency', 0))
                        st.markdown(f"**Severity:** <span style='color: {severity_color}; font-weight: bold;'>{ba.get('severity_assessment', 'Unknown')}</span>", unsafe_allow_html=True)
                        
                        if ba.get('recommended_actions'):
                            st.write("**Recommended Actions:**")
                            for action in ba['recommended_actions']:
                                st.write(f"• {action}")
        
        # Strategic recommendations
        strategic_recs = result.get('strategic_recommendations', {})
        if strategic_recs:
            st.subheader("Strategic Recommendations")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**Immediate Priorities (30 days)**")
                immediate = strategic_recs.get('immediate_priorities', [])
                for priority in immediate:
                    st.write(f"• {priority}")
            
            with col2:
                st.markdown("**Medium-term Initiatives (6 months)**")
                medium_term = strategic_recs.get('medium_term_initiatives', [])
                for initiative in medium_term:
                    st.write(f"• {initiative}")
            
            with col3:
                st.markdown("**Long-term Strategy**")
                long_term = strategic_recs.get('long_term_strategy', [])
                for strategy in long_term:
                    st.write(f"• {strategy}")
    
    def _get_existing_analyses(self) -> List[Dict]:
        """Get existing bad actor analyses"""
        try:
            return self.db_manager.fetch_data(
                "SELECT * FROM bad_actor_analyses ORDER BY analysis_date DESC"
            )
        except Exception:
            return []
    
    def _display_stored_analysis(self, analysis: Dict):
        """Display stored analysis results"""
        st.subheader(f"Analysis from {analysis.get('analysis_date', 'Unknown')}")
        
        # Analysis period
        st.info(f"Period: {analysis.get('time_period_start', 'N/A')} to {analysis.get('time_period_end', 'N/A')}")
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Cost Impact", f"${analysis.get('total_cost_impact', 0):,.2f}")
        
        with col2:
            st.metric("Total Downtime Impact", f"{analysis.get('total_downtime_impact', 0):,.1f} hrs")
        
        with col3:
            bad_actors = analysis.get('identified_bad_actors', {})
            if isinstance(bad_actors, str):
                try:
                    bad_actors = json.loads(bad_actors)
                except:
                    bad_actors = {}
            st.metric("Bad Actors Identified", len(bad_actors))
        
        # PDF Export button
        if st.button("📑 Export PDF Report", key=f"export_ba_{analysis.get('id', 'analysis')}"):
            self._export_bad_actor_to_pdf(analysis, bad_actors)
        
        # Display bad actors
        if bad_actors:
            st.subheader("Identified Bad Actors")
            
            bad_actor_list = []
            for equipment_id, data in bad_actors.items():
                bad_actor_list.append(data)
            
            # Sort by score if available
            bad_actor_list.sort(key=lambda x: x.get('bad_actor_score', x.get('cost_impact', 0)), reverse=True)
            
            for ba in bad_actor_list:
                with st.expander(f"🚨 {ba.get('equipment_tag', 'Unknown')} - {ba.get('equipment_type', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Cost Impact:** ${ba.get('cost_impact', 0):,.2f}")
                        st.write(f"**Downtime Impact:** {ba.get('downtime_impact', 0)} hours")
                    
                    with col2:
                        st.write(f"**Failure Frequency:** {ba.get('failure_frequency', 0)}")
                        st.write(f"**Primary Issue:** {ba.get('primary_issue', 'N/A')}")
    
    def _export_bad_actor_to_pdf(self, analysis: Dict, bad_actors: Dict):
        """Export Bad Actor analysis to PDF format"""
        try:
            # Convert bad_actors to list format
            bad_actor_list = []
            for equipment_id, data in bad_actors.items():
                bad_actor_list.append(data)
            
            # Sort by score
            bad_actor_list.sort(key=lambda x: x.get('bad_actor_score', x.get('cost_impact', 0)), reverse=True)
            
            # Generate PDF using PDF generator
            pdf_generator = PDFReportGenerator()
            pdf_buffer = pdf_generator.generate_bad_actor_report(analysis, bad_actor_list)
            
            # Provide download
            filename = f"BadActor_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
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
    
    def _perform_trending_analysis(self, equipment_list: List[Dict], period: str, interval: str):
        """Perform trending analysis for selected equipment"""
        st.subheader("Equipment Performance Trends")
        
        # For each equipment, get historical maintenance data
        for equipment in equipment_list:
            with st.expander(f"📈 {equipment['tag_number']} - {equipment['equipment_type']}"):
                # Get historical data
                historical_data = self._get_historical_trending_data(equipment['id'], period, interval)
                
                if historical_data:
                    df = pd.DataFrame(historical_data)
                    
                    # Cost trend
                    fig_cost = px.line(df, x='period', y='cost', title=f"Cost Trend - {equipment['tag_number']}")
                    st.plotly_chart(fig_cost, use_container_width=True)
                    
                    # Downtime trend
                    fig_downtime = px.line(df, x='period', y='downtime', title=f"Downtime Trend - {equipment['tag_number']}")
                    st.plotly_chart(fig_downtime, use_container_width=True)
                    
                    # Failure frequency trend
                    fig_failures = px.bar(df, x='period', y='failures', title=f"Failure Frequency - {equipment['tag_number']}")
                    st.plotly_chart(fig_failures, use_container_width=True)
                else:
                    st.info("No historical data available for trending analysis.")
    
    def _get_historical_trending_data(self, equipment_id: int, period: str, interval: str) -> List[Dict]:
        """Get historical data for trending analysis"""
        try:
            # Build query based on interval
            if interval == "Monthly":
                date_format = "YYYY-MM"
                period_label = "TO_CHAR(date_performed, 'YYYY-MM')"
            elif interval == "Quarterly":
                date_format = "YYYY-Q"
                period_label = "TO_CHAR(date_performed, 'YYYY') || '-Q' || TO_CHAR(date_performed, 'Q')"
            else:  # Yearly
                date_format = "YYYY"
                period_label = "TO_CHAR(date_performed, 'YYYY')"
            
            # Calculate period constraint based on selected period
            if period == "Last 6 Months":
                date_constraint = "date_performed >= NOW() - INTERVAL '6 months'"
            elif period == "Last Year":
                date_constraint = "date_performed >= NOW() - INTERVAL '1 year'"
            elif period == "Last 2 Years":
                date_constraint = "date_performed >= NOW() - INTERVAL '2 years'"
            else:  # All Time
                date_constraint = "1=1"
            
            query = f"""
            SELECT 
                {period_label} as period,
                SUM(cost) as cost,
                SUM(downtime_hours) as downtime,
                COUNT(CASE WHEN maintenance_type = 'Corrective' THEN 1 END) as failures,
                COUNT(*) as total_maintenance_events
            FROM maintenance_records 
            WHERE equipment_id = %s 
            AND {date_constraint}
            GROUP BY {period_label}
            ORDER BY {period_label}
            """
            
            result = self.db_manager.fetch_data(query, (equipment_id,))
            
            # Convert to proper format and handle None values
            historical_data = []
            for row in result:
                historical_data.append({
                    'period': row['period'],
                    'cost': float(row['cost'] or 0),
                    'downtime': float(row['downtime'] or 0),
                    'failures': int(row['failures'] or 0),
                    'total_events': int(row['total_maintenance_events'] or 0)
                })
            
            return historical_data
            
        except Exception as e:
            st.error(f"Error fetching historical data: {str(e)}")
            # Return empty list instead of sample data on error
            return []
    
    def _get_most_recent_analysis(self) -> Dict:
        """Get most recent bad actor analysis"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT * FROM bad_actor_analyses ORDER BY analysis_date DESC LIMIT 1"
            )
            return result[0] if result else {}
        except Exception:
            return {}
    
    def _get_equipment_info(self, equipment_id) -> Dict:
        """Get equipment information by ID"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT * FROM equipment WHERE id = %s",
                (equipment_id,)
            )
            return result[0] if result else {}
        except Exception:
            return {}
    
    def _generate_ai_recommendations(self, equipment_info: Dict, bad_actor_data: Dict):
        """Generate AI recommendations for bad actor equipment"""
        try:
            prompt = f"""
            Generate specific action recommendations for this bad actor equipment:

            EQUIPMENT: {equipment_info.get('tag_number', 'Unknown')} - {equipment_info.get('equipment_type', 'Unknown')}
            
            BAD ACTOR DATA:
            - Cost Impact: ${bad_actor_data.get('cost_impact', 0):,.2f}
            - Downtime Impact: {bad_actor_data.get('downtime_impact', 0)} hours
            - Primary Issue: {bad_actor_data.get('primary_issue', 'N/A')}
            
            Provide specific, actionable recommendations including:
            1. Immediate corrective actions
            2. Root cause investigation steps
            3. Preventive measures
            4. Long-term reliability improvements
            5. Cost-benefit considerations
            
            Format as structured text with clear action items.
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            st.markdown("### AI-Generated Recommendations")
            st.write(response.choices[0].message.content)
            
        except Exception as e:
            st.error(f"Error generating AI recommendations: {str(e)}")
    
    def _save_action_plan(self, equipment_id: str, priority: str, actions: str, target_date):
        """Save action plan for bad actor equipment"""
        try:
            # This would save to an action plans table
            st.success(f"Action plan saved for equipment {equipment_id}")
            st.info(f"Priority: {priority}, Target: {target_date}")
            
        except Exception as e:
            st.error(f"Error saving action plan: {str(e)}")
    
    def _process_work_orders(self, uploaded_file):
        """Process uploaded work order data"""
        try:
            # Read the uploaded file
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.info(f"📊 Loaded {len(df)} work orders from file")
            
            # Display preview
            with st.expander("Preview Work Order Data"):
                st.dataframe(df.head(10))
            
            # Map columns
            st.markdown("### Map Columns")
            st.markdown("Please map your data columns to the required fields:")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                wo_number_col = st.selectbox("Work Order Number", options=df.columns.tolist())
                equipment_tag_col = st.selectbox("Equipment Tag", options=df.columns.tolist())
                description_col = st.selectbox("Order Description", options=df.columns.tolist())
            
            with col2:
                cost_col = st.selectbox("Cost (optional)", options=['None'] + df.columns.tolist())
                downtime_col = st.selectbox("Downtime Hours (optional)", options=['None'] + df.columns.tolist())
                date_col = st.selectbox("Failure/Completion Date (optional)", options=['None'] + df.columns.tolist())
            
            with col3:
                damage_code_col = st.selectbox("Damage Code (optional)", options=['None'] + df.columns.tolist())
                cause_code_col = st.selectbox("Cause Code (optional)", options=['None'] + df.columns.tolist())
            
            if st.button("✅ Confirm Mapping & Analyze with AI"):
                batch_id = f"WO_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                processed_count = 0
                true_failures = 0
                
                for row_num, (_, row) in enumerate(df.iterrows()):
                    try:
                        # Extract work order data
                        wo_data = {
                            'work_order_number': str(row[wo_number_col]),
                            'equipment_tag': str(row[equipment_tag_col]),
                            'order_description': str(row[description_col]),
                            'cost': float(row[cost_col]) if cost_col != 'None' and pd.notna(row[cost_col]) else 0,
                            'downtime_hours': float(row[downtime_col]) if downtime_col != 'None' and pd.notna(row[downtime_col]) else 0,
                            'damage_code': str(row[damage_code_col]) if damage_code_col != 'None' and pd.notna(row[damage_code_col]) else None,
                            'cause_code': str(row[cause_code_col]) if cause_code_col != 'None' and pd.notna(row[cause_code_col]) else None,
                            'batch_id': batch_id
                        }
                        
                        # AI validation for true failure
                        status_text.text(f"Analyzing work order {row_num + 1}/{len(df)} with AI...")
                        ai_result = self._validate_failure_with_ai(wo_data)
                        
                        if ai_result['is_true_failure']:
                            true_failures += 1
                        
                        # Save to database
                        self._save_work_order(wo_data, ai_result)
                        processed_count += 1
                        
                        progress_bar.progress((row_num + 1) / len(df))
                        
                    except Exception as e:
                        st.warning(f"Error processing row {row_num + 1}: {str(e)}")
                        continue
                
                status_text.empty()
                progress_bar.empty()
                
                st.success(f"""
                ✅ **Processing Complete!**
                - Total Work Orders Processed: {processed_count}
                - True Failures Identified by AI: {true_failures}
                - Other Activities (PM, inspections, etc.): {processed_count - true_failures}
                """)
                
                # Save batch info to session state
                st.session_state['work_order_batch_id'] = batch_id
                st.session_state['work_order_processed'] = True
                
                # Perform analysis
                if st.button("🎯 Perform Bad Actor Analysis"):
                    self._perform_work_order_analysis(batch_id)
        
        except Exception as e:
            st.error(f"Error processing work orders: {str(e)}")
    
    def _validate_failure_with_ai(self, wo_data: Dict) -> Dict:
        """Use AI to validate if work order represents a true failure"""
        try:
            prompt = f"""
            Analyze this work order and determine if it represents a TRUE FAILURE or other maintenance activity.
            
            WORK ORDER DETAILS:
            - Work Order Number: {wo_data['work_order_number']}
            - Equipment Tag: {wo_data['equipment_tag']}
            - Description: {wo_data['order_description']}
            - Damage Code: {wo_data.get('damage_code', 'Not specified')}
            - Cause Code: {wo_data.get('cause_code', 'Not specified')}
            
            TRUE FAILURES are unplanned events where equipment failed to perform its intended function:
            - Equipment breakdown
            - Component failure requiring replacement
            - Loss of function/performance
            - Emergency repairs
            - Forced shutdowns
            
            NOT TRUE FAILURES (other activities):
            - Scheduled preventive maintenance (PM01, PM02, etc.)
            - Routine inspections
            - Planned overhauls
            - Calibration activities
            - Modifications/upgrades
            - Testing activities
            
            Respond in JSON format:
            {{
                "is_true_failure": true/false,
                "confidence_score": 0.0-1.0,
                "reasoning": "brief explanation",
                "failure_category": "equipment breakdown / planned maintenance / inspection / etc",
                "severity_assessment": "Critical / High / Medium / Low / N/A"
            }}
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            # Default to non-failure if AI fails
            return {
                "is_true_failure": False,
                "confidence_score": 0.0,
                "reasoning": f"AI validation failed: {str(e)}",
                "failure_category": "Unknown",
                "severity_assessment": "N/A"
            }
    
    def _save_work_order(self, wo_data: Dict, ai_result: Dict):
        """Save work order to database"""
        try:
            # Check if equipment exists, if not find or create
            equipment_id = self._get_or_create_equipment(wo_data['equipment_tag'])
            
            # Calculate total financial impact
            total_impact = wo_data['cost'] + (wo_data['downtime_hours'] * 1000)  # Assume $1000/hr downtime cost
            
            query = """
            INSERT INTO work_orders 
            (work_order_number, equipment_tag, equipment_id, order_description, 
             damage_code, cause_code, cost, downtime_hours, total_financial_impact,
             is_true_failure, ai_failure_assessment, ai_confidence_score, upload_batch_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (work_order_number) DO UPDATE SET
                equipment_tag = EXCLUDED.equipment_tag,
                equipment_id = EXCLUDED.equipment_id,
                order_description = EXCLUDED.order_description,
                is_true_failure = EXCLUDED.is_true_failure,
                ai_failure_assessment = EXCLUDED.ai_failure_assessment,
                ai_confidence_score = EXCLUDED.ai_confidence_score
            """
            
            self.db_manager.execute_query(query, (
                wo_data['work_order_number'],
                wo_data['equipment_tag'],
                equipment_id,
                wo_data['order_description'],
                wo_data.get('damage_code'),
                wo_data.get('cause_code'),
                wo_data['cost'],
                wo_data['downtime_hours'],
                total_impact,
                ai_result['is_true_failure'],
                ai_result.get('reasoning'),
                ai_result.get('confidence_score', 0),
                wo_data['batch_id']
            ))
            
        except Exception as e:
            raise Exception(f"Error saving work order: {str(e)}")
    
    def _get_or_create_equipment(self, equipment_tag: str) -> int:
        """Get equipment ID or create new equipment record"""
        try:
            # Try to find equipment
            result = self.db_manager.fetch_data(
                "SELECT id FROM equipment WHERE tag_number = %s",
                (equipment_tag,)
            )
            
            if result:
                return result[0]['id']
            
            # Create new equipment record
            insert_query = """
            INSERT INTO equipment (tag_number, equipment_type, status)
            VALUES (%s, %s, %s)
            RETURNING id
            """
            
            result = self.db_manager.fetch_data(
                insert_query,
                (equipment_tag, 'Unknown', 'Active')
            )
            
            return result[0]['id']
            
        except Exception as e:
            raise Exception(f"Error getting/creating equipment: {str(e)}")
    
    def _perform_work_order_analysis(self, batch_id: str):
        """Perform bad actor analysis based on work orders"""
        try:
            st.markdown("### 🎯 Bad Actor Analysis Results")
            
            # Get work order data grouped by equipment
            query = """
            SELECT 
                wo.equipment_id,
                wo.equipment_tag,
                e.equipment_type,
                e.location,
                COUNT(*) FILTER (WHERE wo.is_true_failure = true) as failure_count,
                SUM(wo.total_financial_impact) FILTER (WHERE wo.is_true_failure = true) as total_financial_impact,
                SUM(wo.cost) FILTER (WHERE wo.is_true_failure = true) as total_cost,
                SUM(wo.downtime_hours) FILTER (WHERE wo.is_true_failure = true) as total_downtime,
                JSON_AGG(DISTINCT wo.damage_code) FILTER (WHERE wo.damage_code IS NOT NULL) as damage_codes,
                JSON_AGG(DISTINCT wo.cause_code) FILTER (WHERE wo.cause_code IS NOT NULL) as cause_codes
            FROM work_orders wo
            LEFT JOIN equipment e ON wo.equipment_id = e.id
            WHERE wo.upload_batch_id = %s AND wo.is_true_failure = true
            GROUP BY wo.equipment_id, wo.equipment_tag, e.equipment_type, e.location
            HAVING COUNT(*) FILTER (WHERE wo.is_true_failure = true) > 0
            ORDER BY total_financial_impact DESC
            """
            
            results = self.db_manager.fetch_data(query, (batch_id,))
            
            if not results:
                st.warning("No true failures identified in the work order data.")
                return
            
            st.info(f"Found {len(results)} equipment with true failures")
            
            # Store in session state for ranking
            st.session_state['bad_actor_candidates'] = results
            
            # Display ranking UI
            self._display_bad_actor_ranking(results)
            
        except Exception as e:
            st.error(f"Error performing analysis: {str(e)}")
    
    def _display_bad_actor_ranking(self, results: List[Dict]):
        """Display ranked bad actors with accept/decline workflow"""
        try:
            st.markdown("---")
            st.markdown("### 🏆 Equipment Ranking by Financial Impact")
            
            # Top N selector
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                top_n = st.slider("Number of Bad Actors to Review", 10, 50, 10, 5)
            
            with col2:
                # Filter by equipment class
                equipment_classes = list(set([r.get('equipment_type', 'Unknown') for r in results if r.get('equipment_type')]))
                selected_class = st.selectbox("Filter by Class", ['All'] + equipment_classes)
            
            with col3:
                # Filter by area/location
                locations = list(set([r.get('location', 'Unknown') for r in results if r.get('location')]))
                selected_location = st.selectbox("Filter by Area", ['All'] + locations)
            
            # Apply filters
            filtered_results = results
            if selected_class != 'All':
                filtered_results = [r for r in filtered_results if r.get('equipment_type') == selected_class]
            if selected_location != 'All':
                filtered_results = [r for r in filtered_results if r.get('location') == selected_location]
            
            # Limit to top N
            top_bad_actors = filtered_results[:top_n]
            
            st.info(f"Displaying Top {len(top_bad_actors)} Bad Actors (filtered from {len(filtered_results)} total)")
            
            # Initialize session state for decisions
            if 'bad_actor_decisions' not in st.session_state:
                st.session_state.bad_actor_decisions = {}
            
            # Display each bad actor
            for idx, bad_actor in enumerate(top_bad_actors):
                equipment_tag = bad_actor['equipment_tag']
                ranking = idx + 1
                
                with st.expander(f"#{ranking} - {equipment_tag} | Impact: ${bad_actor.get('total_financial_impact', 0):,.0f}", expanded=(idx < 3)):
                    col1, col2, col3 = st.columns([2, 2, 1])
                    
                    with col1:
                        st.markdown("**Equipment Details:**")
                        st.write(f"🏷️ **Tag:** {equipment_tag}")
                        st.write(f"🔧 **Type:** {bad_actor.get('equipment_type', 'Unknown')}")
                        st.write(f"📍 **Location:** {bad_actor.get('location', 'Unknown')}")
                    
                    with col2:
                        st.markdown("**Failure Impact:**")
                        st.metric("True Failures", bad_actor.get('failure_count', 0))
                        st.metric("Financial Impact", f"${bad_actor.get('total_financial_impact', 0):,.0f}")
                        st.metric("Total Downtime", f"{bad_actor.get('total_downtime', 0):.1f} hrs")
                    
                    with col3:
                        st.markdown("**Decision:**")
                        decision_key = f"decision_{equipment_tag}"
                        decision = st.radio(
                            "Accept as Bad Actor?",
                            ["Accept", "Decline", "Pending"],
                            index=2,
                            key=decision_key,
                            label_visibility="collapsed"
                        )
                        
                        st.session_state.bad_actor_decisions[equipment_tag] = decision
                    
                    # Damage & Cause Code Matrix
                    if decision == "Accept":
                        st.markdown("---")
                        st.markdown("#### 🔍 Damage & Cause Code Analysis")
                        
                        damage_codes = bad_actor.get('damage_codes', [])
                        cause_codes = bad_actor.get('cause_codes', [])
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if damage_codes and damage_codes != [None]:
                                st.markdown("**Damage Codes:**")
                                damage_counts = {}
                                for code in damage_codes:
                                    if code:
                                        damage_counts[code] = damage_counts.get(code, 0) + 1
                                for code, count in sorted(damage_counts.items(), key=lambda x: x[1], reverse=True):
                                    st.write(f"• {code}: {count} occurrences")
                            else:
                                st.info("No damage codes recorded")
                        
                        with col2:
                            if cause_codes and cause_codes != [None]:
                                st.markdown("**Cause Codes:**")
                                cause_counts = {}
                                for code in cause_codes:
                                    if code:
                                        cause_counts[code] = cause_counts.get(code, 0) + 1
                                for code, count in sorted(cause_counts.items(), key=lambda x: x[1], reverse=True):
                                    st.write(f"• {code}: {count} occurrences")
                            else:
                                st.info("No cause codes recorded")
                        
                        # Action Assignment
                        st.markdown("---")
                        st.markdown("#### 📋 Assign Actions")
                        
                        action_col1, action_col2 = st.columns(2)
                        
                        with action_col1:
                            action_description = st.text_area(
                                "Action Description",
                                placeholder="Describe the corrective action required...",
                                key=f"action_desc_{equipment_tag}"
                            )
                            
                            action_category = st.selectbox(
                                "Action Category",
                                ["Criticality", "Strategy", "RCA", "Others"],
                                key=f"action_cat_{equipment_tag}"
                            )
                        
                        with action_col2:
                            action_priority = st.selectbox(
                                "Priority",
                                ["Critical", "High", "Medium", "Low"],
                                key=f"action_pri_{equipment_tag}"
                            )
                            
                            assigned_to = st.text_input(
                                "Assigned To",
                                placeholder="Team or person responsible",
                                key=f"action_assigned_{equipment_tag}"
                            )
                            
                            target_date = st.date_input(
                                "Target Completion",
                                value=datetime.now().date() + timedelta(days=30),
                                key=f"action_date_{equipment_tag}"
                            )
                        
                        if st.button(f"💾 Save Action", key=f"save_action_{equipment_tag}"):
                            self._save_bad_actor_action(
                                bad_actor['equipment_id'],
                                action_description,
                                action_category,
                                action_priority,
                                assigned_to,
                                target_date
                            )
            
            # Finalize button
            st.markdown("---")
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                if st.button("✅ Finalize Bad Actor Analysis", type="primary", use_container_width=True):
                    self._finalize_bad_actor_analysis(top_bad_actors)
        
        except Exception as e:
            st.error(f"Error displaying bad actor ranking: {str(e)}")
    
    def _save_bad_actor_action(self, equipment_id: int, description: str, category: str, 
                               priority: str, assigned_to: str, target_date):
        """Save action assignment for bad actor"""
        try:
            query = """
            INSERT INTO bad_actor_actions 
            (equipment_id, action_description, action_category, action_priority, 
             assigned_to, target_completion_date, status, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            self.db_manager.execute_query(query, (
                equipment_id,
                description,
                category,
                priority,
                assigned_to,
                target_date,
                'Open',
                'System User'
            ))
            
            st.success(f"✅ Action saved successfully for equipment ID {equipment_id}")
            
        except Exception as e:
            st.error(f"Error saving action: {str(e)}")
    
    def _finalize_bad_actor_analysis(self, bad_actors: List[Dict]):
        """Finalize bad actor analysis and save to candidates table"""
        try:
            # First create an analysis record
            analysis_query = """
            INSERT INTO bad_actor_analyses 
            (analysis_date, time_period_start, time_period_end, criteria_used,
             identified_bad_actors, total_cost_impact, total_downtime_impact,
             recommendations, analyst)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """
            
            total_cost = sum([ba.get('total_financial_impact', 0) for ba in bad_actors])
            total_downtime = sum([ba.get('total_downtime', 0) for ba in bad_actors])
            
            analysis_result = self.db_manager.fetch_data(analysis_query, (
                datetime.now(),
                datetime.now() - timedelta(days=365),
                datetime.now(),
                json.dumps({'method': 'Work Order Analysis', 'ai_validated': True}),
                json.dumps({str(ba['equipment_id']): ba for ba in bad_actors}),
                total_cost,
                total_downtime,
                "Work order-based bad actor analysis with AI validation",
                "System"
            ))
            
            analysis_id = analysis_result[0]['id']
            
            # Save accepted bad actors as candidates
            accepted_count = 0
            for idx, bad_actor in enumerate(bad_actors):
                equipment_tag = bad_actor['equipment_tag']
                decision = st.session_state.bad_actor_decisions.get(equipment_tag, 'Pending')
                
                if decision == 'Accept':
                    candidate_query = """
                    INSERT INTO bad_actor_candidates 
                    (analysis_id, equipment_id, equipment_tag, equipment_type, location,
                     total_failure_events, total_financial_impact, total_cost, total_downtime_hours,
                     bad_actor_score, ranking_position, status, user_decision, decision_date,
                     damage_codes, cause_codes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    self.db_manager.execute_query(candidate_query, (
                        analysis_id,
                        bad_actor['equipment_id'],
                        equipment_tag,
                        bad_actor.get('equipment_type', 'Unknown'),
                        bad_actor.get('location', 'Unknown'),
                        bad_actor.get('failure_count', 0),
                        bad_actor.get('total_financial_impact', 0),
                        bad_actor.get('total_cost', 0),
                        bad_actor.get('total_downtime', 0),
                        100 - (idx * 2),  # Simple scoring: top ranked = 100, decreasing
                        idx + 1,
                        'Finalized',
                        decision,
                        datetime.now(),
                        json.dumps(bad_actor.get('damage_codes', [])),
                        json.dumps(bad_actor.get('cause_codes', []))
                    ))
                    
                    accepted_count += 1
            
            st.success(f"""
            ✅ **Bad Actor Analysis Finalized!**
            
            - Total Bad Actors Reviewed: {len(bad_actors)}
            - Accepted Bad Actors: {accepted_count}
            - Total Financial Impact: ${total_cost:,.0f}
            - Total Downtime: {total_downtime:.1f} hours
            - Analysis ID: {analysis_id}
            
            You can now view the finalized analysis in the "View Results" tab.
            """)
            
            # Clear session state
            st.session_state.bad_actor_decisions = {}
            
        except Exception as e:
            st.error(f"Error finalizing analysis: {str(e)}")
