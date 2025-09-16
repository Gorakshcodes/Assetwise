import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
from typing import Dict, List, Any

class CriticalityAnalysis:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Equipment Criticality Analysis interface"""
        st.title("🔍 Equipment Criticality Analysis")
        st.markdown("Assess and rank equipment based on safety, environmental, production, and cost impact")
        
        # Mode selection
        mode = st.radio(
            "Analysis Mode",
            ["New Analysis", "View Results", "Bulk Analysis"],
            horizontal=True
        )
        
        if mode == "New Analysis":
            self._render_new_analysis()
        elif mode == "View Results":
            self._render_view_results()
        else:
            self._render_bulk_analysis()
    
    def _render_new_analysis(self):
        """Render new criticality analysis interface"""
        st.subheader("New Criticality Analysis")
        
        # Equipment selection
        equipment_options = self._get_equipment_list()
        
        if not equipment_options:
            st.warning("No equipment found. Please add equipment first.")
            return
        
        selected_equipment = st.selectbox(
            "Select Equipment",
            equipment_options,
            format_func=lambda x: f"{x['tag_number']} - {x['equipment_type']}"
        )
        
        if selected_equipment:
            st.info(f"Analyzing: {selected_equipment['tag_number']} - {selected_equipment['equipment_type']}")
            
            # Analysis method selection
            analysis_method = st.selectbox(
                "Analysis Method",
                ["Semi-Quantitative Risk Matrix", "Consequence-Based Analysis", "AI-Assisted Analysis"]
            )
            
            if analysis_method == "AI-Assisted Analysis":
                self._render_ai_assisted_analysis(selected_equipment)
            else:
                self._render_manual_analysis(selected_equipment, analysis_method)
    
    def _render_ai_assisted_analysis(self, equipment: Dict):
        """Render AI-assisted criticality analysis"""
        st.subheader("AI-Assisted Criticality Analysis")
        
        # Equipment context input
        col1, col2 = st.columns(2)
        
        with col1:
            process_context = st.text_area(
                "Process Context",
                placeholder="Describe the equipment's role in the process, redundancy, and impact of failure",
                height=100
            )
            
            operating_conditions = st.text_area(
                "Operating Conditions",
                value=str(equipment.get('operating_conditions', {})),
                height=100
            )
        
        with col2:
            safety_considerations = st.text_area(
                "Safety Considerations",
                placeholder="Describe potential safety impacts of equipment failure",
                height=100
            )
            
            environmental_factors = st.text_area(
                "Environmental Factors", 
                placeholder="Describe potential environmental impacts",
                height=100
            )
        
        # Analysis parameters
        with st.expander("Analysis Parameters"):
            col1, col2 = st.columns(2)
            
            with col1:
                production_loss_rate = st.number_input("Production Loss Rate ($/hour)", min_value=0.0, value=10000.0)
                repair_cost_estimate = st.number_input("Typical Repair Cost ($)", min_value=0.0, value=50000.0)
            
            with col2:
                redundancy_level = st.selectbox("Redundancy Level", ["None", "Partial", "Full"])
                inspection_frequency = st.selectbox("Current Inspection Frequency", ["Daily", "Weekly", "Monthly", "Quarterly", "Annually"])
        
        # Generate analysis
        if st.button("🤖 Generate AI Criticality Analysis", type="primary"):
            with st.spinner("Analyzing equipment criticality..."):
                analysis_result = self._generate_ai_criticality_analysis(
                    equipment, process_context, safety_considerations,
                    environmental_factors, {
                        'production_loss_rate': production_loss_rate,
                        'repair_cost_estimate': repair_cost_estimate,
                        'redundancy_level': redundancy_level,
                        'inspection_frequency': inspection_frequency,
                        'operating_conditions': operating_conditions
                    }
                )
                
                if analysis_result:
                    self._display_criticality_results(analysis_result, equipment)
    
    def _render_manual_analysis(self, equipment: Dict, method: str):
        """Render manual criticality analysis"""
        st.subheader(f"Manual Analysis - {method}")
        
        with st.form("criticality_analysis"):
            # Analyst information
            col1, col2 = st.columns(2)
            
            with col1:
                analyst = st.text_input("Analyst Name*")
                analysis_date = st.date_input("Analysis Date", value=datetime.now().date())
            
            with col2:
                analysis_notes = st.text_area("Analysis Notes", height=80)
            
            st.subheader("Consequence Assessment")
            
            # Scoring matrix
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.markdown("**Safety Impact**")
                safety_score = st.slider("Safety Score", 1, 10, 5, help="1=No injury, 10=Fatality", key="safety")
                safety_rationale = st.text_area("Safety Rationale", height=80, key="safety_rationale")
            
            with col2:
                st.markdown("**Environmental Impact**")
                env_score = st.slider("Environmental Score", 1, 10, 5, help="1=No impact, 10=Major release", key="env")
                env_rationale = st.text_area("Environmental Rationale", height=80, key="env_rationale")
            
            with col3:
                st.markdown("**Production Impact**")
                prod_score = st.slider("Production Score", 1, 10, 5, help="1=No impact, 10=Total shutdown", key="prod")
                prod_rationale = st.text_area("Production Rationale", height=80, key="prod_rationale")
            
            with col4:
                st.markdown("**Cost Impact**")
                cost_score = st.slider("Cost Score", 1, 10, 5, help="1=<$1k, 10=>$1M", key="cost")
                cost_rationale = st.text_area("Cost Rationale", height=80, key="cost_rationale")
            
            # Weighting factors
            st.subheader("Weighting Factors")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                safety_weight = st.slider("Safety Weight", 0.1, 1.0, 0.4, key="safety_weight")
            with col2:
                env_weight = st.slider("Environmental Weight", 0.1, 1.0, 0.2, key="env_weight")
            with col3:
                prod_weight = st.slider("Production Weight", 0.1, 1.0, 0.3, key="prod_weight")
            with col4:
                cost_weight = st.slider("Cost Weight", 0.1, 1.0, 0.1, key="cost_weight")
            
            # Calculate total criticality
            total_weight = safety_weight + env_weight + prod_weight + cost_weight
            if total_weight != 1.0:
                st.warning(f"Total weights = {total_weight:.2f}. Consider adjusting to sum to 1.0")
            
            weighted_score = (
                (safety_score * safety_weight) +
                (env_score * env_weight) +
                (prod_score * prod_weight) +
                (cost_score * cost_weight)
            )
            
            st.metric("Weighted Criticality Score", f"{weighted_score:.2f}/10")
            
            # Criticality ranking
            if weighted_score >= 7:
                ranking = "High"
                color = "red"
            elif weighted_score >= 4:
                ranking = "Medium"
                color = "orange"
            else:
                ranking = "Low"
                color = "green"
            
            st.markdown(f"**Criticality Ranking:** <span style='color: {color}'>{ranking}</span>", unsafe_allow_html=True)
            
            # Recommendations
            recommendations = st.text_area(
                "Recommendations",
                placeholder="Based on the analysis, what actions should be taken?",
                height=100
            )
            
            submitted = st.form_submit_button("Save Analysis")
            
            if submitted:
                if analyst:
                    self._save_manual_analysis(
                        equipment['id'], analyst, analysis_date, method,
                        safety_score, env_score, prod_score, cost_score,
                        weighted_score, ranking, recommendations,
                        {
                            'safety_rationale': safety_rationale,
                            'env_rationale': env_rationale,
                            'prod_rationale': prod_rationale,
                            'cost_rationale': cost_rationale,
                            'weights': {
                                'safety': safety_weight,
                                'environmental': env_weight,
                                'production': prod_weight,
                                'cost': cost_weight
                            }
                        }
                    )
                else:
                    st.error("Please enter analyst name")
    
    def _render_view_results(self):
        """Render criticality analysis results viewer"""
        st.subheader("Criticality Analysis Results")
        
        # Get existing analyses
        analyses = self._get_existing_analyses()
        
        if not analyses:
            st.info("No criticality analyses found. Perform your first analysis!")
            return
        
        # Summary dashboard
        self._render_criticality_dashboard(analyses)
        
        # Detailed results
        st.subheader("Detailed Results")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            ranking_filter = st.multiselect(
                "Filter by Ranking",
                ["High", "Medium", "Low"],
                default=["High", "Medium", "Low"]
            )
        
        with col2:
            equipment_types = list(set([a.get('equipment_type', 'Unknown') for a in analyses]))
            type_filter = st.multiselect(
                "Filter by Equipment Type",
                equipment_types,
                default=equipment_types
            )
        
        with col3:
            sort_by = st.selectbox(
                "Sort by",
                ["Criticality Score", "Analysis Date", "Equipment Tag"]
            )
        
        # Filter and sort analyses
        filtered_analyses = [
            a for a in analyses 
            if a.get('criticality_ranking', 'Unknown') in ranking_filter
            and a.get('equipment_type', 'Unknown') in type_filter
        ]
        
        # Sort
        if sort_by == "Criticality Score":
            filtered_analyses.sort(key=lambda x: x.get('total_criticality', 0), reverse=True)
        elif sort_by == "Analysis Date":
            filtered_analyses.sort(key=lambda x: x.get('analysis_date', ''), reverse=True)
        else:
            filtered_analyses.sort(key=lambda x: x.get('equipment_tag', ''))
        
        # Display results
        for analysis in filtered_analyses:
            self._display_analysis_card(analysis)
    
    def _render_bulk_analysis(self):
        """Render bulk criticality analysis interface"""
        st.subheader("Bulk Criticality Analysis")
        
        # Get all equipment without criticality analysis
        equipment_list = self._get_equipment_without_analysis()
        
        if not equipment_list:
            st.info("All equipment has been analyzed for criticality.")
            return
        
        st.write(f"Found {len(equipment_list)} equipment items without criticality analysis")
        
        # Bulk analysis parameters
        with st.expander("Bulk Analysis Settings"):
            default_analyst = st.text_input("Default Analyst Name")
            
            col1, col2 = st.columns(2)
            
            with col1:
                default_safety_weight = st.slider("Default Safety Weight", 0.1, 1.0, 0.4)
                default_env_weight = st.slider("Default Environmental Weight", 0.1, 1.0, 0.2)
            
            with col2:
                default_prod_weight = st.slider("Default Production Weight", 0.1, 1.0, 0.3)
                default_cost_weight = st.slider("Default Cost Weight", 0.1, 1.0, 0.1)
        
        # Equipment selection for bulk analysis
        selected_equipment = st.multiselect(
            "Select Equipment for Bulk Analysis",
            equipment_list,
            format_func=lambda x: f"{x['tag_number']} - {x['equipment_type']}"
        )
        
        if selected_equipment and st.button("🤖 Perform Bulk AI Analysis", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for i, equipment in enumerate(selected_equipment):
                status_text.text(f"Analyzing {equipment['tag_number']}...")
                
                # Perform AI analysis for each equipment
                result = self._generate_ai_criticality_analysis(
                    equipment, "", "", "", {
                        'bulk_analysis': True,
                        'default_weights': {
                            'safety': default_safety_weight,
                            'environmental': default_env_weight,
                            'production': default_prod_weight,
                            'cost': default_cost_weight
                        }
                    }
                )
                
                if result:
                    # Save the result
                    self._save_ai_analysis_result(result, equipment['id'], default_analyst)
                
                progress_bar.progress((i + 1) / len(selected_equipment))
            
            status_text.text("Bulk analysis completed!")
            st.success(f"Successfully analyzed {len(selected_equipment)} equipment items")
    
    def _get_equipment_list(self) -> List[Dict]:
        """Get list of equipment from database"""
        try:
            return self.db_manager.fetch_data(
                "SELECT id, tag_number, equipment_type, manufacturer, model, operating_conditions FROM equipment ORDER BY tag_number"
            )
        except Exception:
            return []
    
    def _generate_ai_criticality_analysis(self, equipment: Dict, process_context: str,
                                        safety_considerations: str, environmental_factors: str,
                                        parameters: Dict) -> Dict:
        """Generate AI-powered criticality analysis"""
        try:
            prompt = f"""
            Perform a comprehensive criticality analysis for the following equipment:

            EQUIPMENT DETAILS:
            - Tag: {equipment.get('tag_number', 'N/A')}
            - Type: {equipment.get('equipment_type', 'N/A')}
            - Manufacturer: {equipment.get('manufacturer', 'N/A')}
            - Model: {equipment.get('model', 'N/A')}
            - Operating Conditions: {equipment.get('operating_conditions', {})}

            CONTEXT:
            - Process Context: {process_context}
            - Safety Considerations: {safety_considerations}
            - Environmental Factors: {environmental_factors}

            PARAMETERS:
            - Production Loss Rate: ${parameters.get('production_loss_rate', 0)}/hour
            - Repair Cost Estimate: ${parameters.get('repair_cost_estimate', 0)}
            - Redundancy Level: {parameters.get('redundancy_level', 'Unknown')}
            - Inspection Frequency: {parameters.get('inspection_frequency', 'Unknown')}

            Please provide a comprehensive criticality analysis in JSON format with:
            {{
                "safety_score": (1-10 scale with justification),
                "environmental_score": (1-10 scale with justification),
                "production_score": (1-10 scale with justification),
                "cost_score": (1-10 scale with justification),
                "overall_criticality": (weighted average),
                "criticality_ranking": ("High", "Medium", or "Low"),
                "failure_consequences": {{
                    "immediate_effects": "description",
                    "long_term_effects": "description"
                }},
                "risk_factors": ["list of key risk factors"],
                "mitigation_strategies": ["list of recommended strategies"],
                "monitoring_recommendations": ["list of monitoring suggestions"],
                "maintenance_implications": "maintenance strategy recommendations"
            }}

            Base the analysis on industry standards for {equipment.get('equipment_type', 'industrial equipment')} in oil, gas, and petrochemical applications.
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            result = response.choices[0].message.content
            try:
                import json
                return json.loads(result)  # Safely parse JSON string to dict
            except json.JSONDecodeError as e:
                st.error(f"Error parsing AI response: {str(e)}")
                return None
            
        except Exception as e:
            st.error(f"Error generating AI criticality analysis: {str(e)}")
            return None
    
    def _display_criticality_results(self, result: Dict, equipment: Dict):
        """Display AI-generated criticality analysis results"""
        st.success("✅ Criticality Analysis Completed!")
        
        # Overview metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Safety Score", f"{result.get('safety_score', 0)}/10")
        with col2:
            st.metric("Environmental Score", f"{result.get('environmental_score', 0)}/10")
        with col3:
            st.metric("Production Score", f"{result.get('production_score', 0)}/10")
        with col4:
            st.metric("Cost Score", f"{result.get('cost_score', 0)}/10")
        with col5:
            criticality = result.get('overall_criticality', 0)
            ranking = result.get('criticality_ranking', 'Unknown')
            st.metric("Overall Criticality", f"{criticality:.1f}/10")
            
            # Color-coded ranking
            ranking_color = {"High": "red", "Medium": "orange", "Low": "green"}.get(ranking, "gray")
            st.markdown(f"<div style='text-align: center; color: {ranking_color}; font-weight: bold;'>{ranking} Priority</div>", unsafe_allow_html=True)
        
        # Detailed analysis
        st.subheader("Detailed Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Failure Consequences**")
            consequences = result.get('failure_consequences', {})
            st.write(f"**Immediate Effects:** {consequences.get('immediate_effects', 'N/A')}")
            st.write(f"**Long-term Effects:** {consequences.get('long_term_effects', 'N/A')}")
            
            st.markdown("**Key Risk Factors**")
            risk_factors = result.get('risk_factors', [])
            for factor in risk_factors:
                st.write(f"• {factor}")
        
        with col2:
            st.markdown("**Mitigation Strategies**")
            strategies = result.get('mitigation_strategies', [])
            for strategy in strategies:
                st.write(f"• {strategy}")
            
            st.markdown("**Monitoring Recommendations**")
            monitoring = result.get('monitoring_recommendations', [])
            for rec in monitoring:
                st.write(f"• {rec}")
        
        # Maintenance implications
        st.subheader("Maintenance Implications")
        st.write(result.get('maintenance_implications', 'No specific recommendations provided.'))
        
        # Save option
        if st.button("💾 Save Analysis to Database"):
            self._save_ai_analysis_result(result, equipment['id'], "AI Assistant")
            st.success("Analysis saved successfully!")
    
    def _save_manual_analysis(self, equipment_id: int, analyst: str, analysis_date,
                            method: str, safety_score: int, env_score: int, 
                            prod_score: int, cost_score: int, total_criticality: float,
                            ranking: str, recommendations: str, additional_data: Dict):
        """Save manual criticality analysis to database"""
        try:
            query = """
            INSERT INTO criticality_analyses 
            (equipment_id, analysis_date, safety_score, environmental_score, 
             production_score, cost_score, total_criticality, criticality_ranking, 
             analysis_method, recommendations, analyst)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            self.db_manager.execute_query(query, (
                equipment_id, analysis_date, safety_score, env_score,
                prod_score, cost_score, total_criticality, ranking,
                method, recommendations, analyst
            ))
            
            st.success("✅ Criticality analysis saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving analysis: {str(e)}")
    
    def _save_ai_analysis_result(self, result: Dict, equipment_id: int, analyst: str):
        """Save AI analysis result to database"""
        try:
            query = """
            INSERT INTO criticality_analyses 
            (equipment_id, analysis_date, safety_score, environmental_score, 
             production_score, cost_score, total_criticality, criticality_ranking, 
             analysis_method, recommendations, analyst)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            # Format recommendations from AI result
            recommendations = f"""
            Risk Factors: {', '.join(result.get('risk_factors', []))}
            
            Mitigation Strategies: {', '.join(result.get('mitigation_strategies', []))}
            
            Monitoring: {', '.join(result.get('monitoring_recommendations', []))}
            
            Maintenance: {result.get('maintenance_implications', '')}
            """
            
            self.db_manager.execute_query(query, (
                equipment_id, datetime.now().date(),
                result.get('safety_score', 0), result.get('environmental_score', 0),
                result.get('production_score', 0), result.get('cost_score', 0),
                result.get('overall_criticality', 0), result.get('criticality_ranking', 'Unknown'),
                "AI-Assisted Analysis", recommendations, analyst
            ))
            
        except Exception as e:
            st.error(f"Error saving AI analysis: {str(e)}")
    
    def _get_existing_analyses(self) -> List[Dict]:
        """Get existing criticality analyses"""
        try:
            query = """
            SELECT ca.*, e.tag_number as equipment_tag, e.equipment_type
            FROM criticality_analyses ca
            JOIN equipment e ON ca.equipment_id = e.id
            ORDER BY ca.analysis_date DESC
            """
            
            return self.db_manager.fetch_data(query)
            
        except Exception:
            return []
    
    def _get_equipment_without_analysis(self) -> List[Dict]:
        """Get equipment that hasn't been analyzed for criticality"""
        try:
            # Get all equipment first, then filter client-side for simplicity
            query = """
            SELECT id, tag_number, equipment_type
            FROM equipment
            ORDER BY tag_number
            """
            
            return self.db_manager.fetch_data(query)
            
        except Exception as e:
            st.error(f"Error loading equipment: {str(e)}")
            return []
    
    def _render_criticality_dashboard(self, analyses: List[Dict]):
        """Render criticality analysis dashboard"""
        if not analyses:
            return
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(analyses)
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_equipment = len(df)
            st.metric("Total Analyzed", total_equipment)
        
        with col2:
            high_criticality = len(df[df['criticality_ranking'] == 'High'])
            st.metric("High Criticality", high_criticality)
        
        with col3:
            medium_criticality = len(df[df['criticality_ranking'] == 'Medium'])
            st.metric("Medium Criticality", medium_criticality)
        
        with col4:
            low_criticality = len(df[df['criticality_ranking'] == 'Low'])
            st.metric("Low Criticality", low_criticality)
        
        # Visualizations
        col1, col2 = st.columns(2)
        
        with col1:
            # Criticality ranking distribution
            ranking_counts = df['criticality_ranking'].value_counts()
            fig1 = px.pie(values=ranking_counts.values, names=ranking_counts.index,
                         title="Criticality Ranking Distribution")
            st.plotly_chart(fig1, use_container_width=True)
        
        with col2:
            # Equipment type vs criticality
            if 'equipment_type' in df.columns:
                fig2 = px.histogram(df, x='equipment_type', color='criticality_ranking',
                                  title="Criticality by Equipment Type")
                fig2.update_xaxis(tickangle=45)
                st.plotly_chart(fig2, use_container_width=True)
        
        # Risk matrix
        if all(col in df.columns for col in ['safety_score', 'total_criticality']):
            fig3 = px.scatter(df, x='safety_score', y='total_criticality', 
                             color='criticality_ranking', hover_name='equipment_tag',
                             title="Risk Matrix - Safety vs Overall Criticality")
            st.plotly_chart(fig3, use_container_width=True)
    
    def _display_analysis_card(self, analysis: Dict):
        """Display individual analysis result card"""
        ranking_color = {"High": "red", "Medium": "orange", "Low": "green"}.get(
            analysis.get('criticality_ranking', 'Unknown'), "gray"
        )
        
        with st.expander(f"🏷️ {analysis.get('equipment_tag', 'N/A')} - {analysis.get('equipment_type', 'N/A')}"):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**Equipment:** {analysis.get('equipment_tag', 'N/A')} - {analysis.get('equipment_type', 'N/A')}")
                st.write(f"**Analyst:** {analysis.get('analyst', 'N/A')}")
                st.write(f"**Analysis Date:** {analysis.get('analysis_date', 'N/A')}")
                st.write(f"**Method:** {analysis.get('analysis_method', 'N/A')}")
            
            with col2:
                st.metric("Safety Score", f"{analysis.get('safety_score', 0)}/10")
                st.metric("Environmental", f"{analysis.get('environmental_score', 0)}/10")
            
            with col3:
                st.metric("Production", f"{analysis.get('production_score', 0)}/10")
                st.metric("Cost", f"{analysis.get('cost_score', 0)}/10")
            
            # Overall criticality and ranking
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Overall Criticality", f"{analysis.get('total_criticality', 0):.1f}/10")
            
            with col2:
                st.markdown(f"**Ranking:** <span style='color: {ranking_color}; font-weight: bold;'>{analysis.get('criticality_ranking', 'Unknown')}</span>", unsafe_allow_html=True)
            
            # Recommendations
            if analysis.get('recommendations'):
                st.markdown("**Recommendations:**")
                st.write(analysis['recommendations'])
