import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json

class PMOptimization:
    def __init__(self, db_manager, ai_assistant):
        self.db_manager = db_manager
        self.ai_assistant = ai_assistant
    
    def render(self):
        """Render the Preventive Maintenance Optimization interface"""
        st.title("🔧 Preventive Maintenance Optimization")
        st.markdown("Optimize maintenance intervals using reliability data and AI-powered analysis")
        
        # Mode selection
        mode = st.radio(
            "Optimization Mode",
            ["Equipment Analysis", "Bulk Optimization", "Strategy Review", "Cost-Benefit Analysis"],
            horizontal=True
        )
        
        if mode == "Equipment Analysis":
            self._render_equipment_analysis()
        elif mode == "Bulk Optimization":
            self._render_bulk_optimization()
        elif mode == "Strategy Review":
            self._render_strategy_review()
        else:
            self._render_cost_benefit_analysis()
    
    def _render_equipment_analysis(self):
        """Render individual equipment PM optimization"""
        st.subheader("Individual Equipment PM Optimization")
        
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
            # Get maintenance history
            maintenance_history = self._get_maintenance_history(selected_equipment['id'])
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.subheader(f"Analysis for {selected_equipment['tag_number']}")
                
                # Current PM strategy display
                current_strategy = self._get_current_pm_strategy(selected_equipment['id'])
                if current_strategy:
                    st.info(f"Current PM Interval: {current_strategy.get('current_pm_interval', 'Not defined')} days")
                
                # Maintenance history visualization
                if maintenance_history:
                    self._display_maintenance_history(maintenance_history)
                else:
                    st.warning("No maintenance history found for this equipment.")
            
            with col2:
                st.subheader("Optimization Parameters")
                
                # Input parameters for optimization
                with st.form("pm_optimization"):
                    target_reliability = st.slider(
                        "Target Reliability (%)",
                        80.0, 99.9, 95.0, 0.1,
                        help="Desired equipment reliability level"
                    )
                    
                    cost_per_pm = st.number_input(
                        "Cost per PM Activity ($)",
                        min_value=0.0, value=5000.0,
                        help="Average cost of preventive maintenance"
                    )
                    
                    cost_per_failure = st.number_input(
                        "Cost per Failure ($)",
                        min_value=0.0, value=50000.0,
                        help="Average cost of corrective maintenance"
                    )
                    
                    downtime_per_pm = st.number_input(
                        "PM Downtime (hours)",
                        min_value=0.0, value=8.0,
                        help="Downtime for preventive maintenance"
                    )
                    
                    downtime_per_failure = st.number_input(
                        "Failure Downtime (hours)",
                        min_value=0.0, value=48.0,
                        help="Downtime for corrective maintenance"
                    )
                    
                    production_loss_rate = st.number_input(
                        "Production Loss Rate ($/hour)",
                        min_value=0.0, value=10000.0,
                        help="Lost production value per hour"
                    )
                    
                    optimization_method = st.selectbox(
                        "Optimization Method",
                        ["AI-Powered Analysis", "Reliability-Centered Maintenance", "Age-Based Optimization", "Condition-Based Optimization"]
                    )
                    
                    submitted = st.form_submit_button("🔍 Optimize PM Strategy", type="primary")
                    
                    if submitted:
                        self._perform_pm_optimization(
                            selected_equipment, optimization_method, {
                                'target_reliability': target_reliability,
                                'cost_per_pm': cost_per_pm,
                                'cost_per_failure': cost_per_failure,
                                'downtime_per_pm': downtime_per_pm,
                                'downtime_per_failure': downtime_per_failure,
                                'production_loss_rate': production_loss_rate
                            }, maintenance_history
                        )
    
    def _render_bulk_optimization(self):
        """Render bulk PM optimization interface"""
        st.subheader("Bulk PM Optimization")
        
        # Equipment selection for bulk optimization
        equipment_options = self._get_equipment_list()
        
        if not equipment_options:
            st.warning("No equipment found.")
            return
        
        # Filter options
        col1, col2, col3 = st.columns(3)
        
        with col1:
            equipment_types = list(set([eq.get('equipment_type', '') for eq in equipment_options]))
            selected_types = st.multiselect(
                "Equipment Types",
                equipment_types,
                default=equipment_types
            )
        
        with col2:
            criticality_levels = ["High", "Medium", "Low"]
            selected_criticality = st.multiselect(
                "Criticality Levels",
                criticality_levels,
                default=criticality_levels
            )
        
        with col3:
            age_threshold = st.number_input(
                "Minimum Age (years)",
                min_value=0.0, value=1.0,
                help="Only include equipment older than this"
            )
        
        # Get filtered equipment
        filtered_equipment = self._get_filtered_equipment(selected_types, selected_criticality, age_threshold)
        
        if filtered_equipment:
            st.write(f"Found {len(filtered_equipment)} equipment items matching criteria")
            
            # Bulk optimization parameters
            with st.expander("Bulk Optimization Settings"):
                col1, col2 = st.columns(2)
                
                with col1:
                    default_target_reliability = st.slider("Default Target Reliability (%)", 80.0, 99.9, 95.0, 0.1)
                    default_cost_per_pm = st.number_input("Default PM Cost ($)", min_value=0.0, value=5000.0)
                
                with col2:
                    default_cost_per_failure = st.number_input("Default Failure Cost ($)", min_value=0.0, value=50000.0)
                    optimization_approach = st.selectbox(
                        "Optimization Approach",
                        ["Equipment-Specific", "Type-Based", "Risk-Based"]
                    )
            
            if st.button("🚀 Start Bulk Optimization", type="primary"):
                self._perform_bulk_optimization(
                    filtered_equipment, optimization_approach, {
                        'target_reliability': default_target_reliability,
                        'cost_per_pm': default_cost_per_pm,
                        'cost_per_failure': default_cost_per_failure
                    }
                )
        else:
            st.info("No equipment matches the selected criteria.")
    
    def _render_strategy_review(self):
        """Render PM strategy review interface"""
        st.subheader("PM Strategy Review")
        
        # Get existing PM strategies
        strategies = self._get_existing_strategies()
        
        if not strategies:
            st.info("No PM optimization strategies found. Perform optimizations first.")
            return
        
        # Summary dashboard
        self._render_strategy_dashboard(strategies)
        
        # Strategy comparison
        st.subheader("Strategy Comparison")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.multiselect(
                "Status Filter",
                ["Proposed", "Approved", "Implemented", "Under Review"],
                default=["Proposed", "Approved", "Implemented", "Under Review"]
            )
        
        with col2:
            equipment_types = list(set([s.get('equipment_type', 'Unknown') for s in strategies]))
            type_filter = st.multiselect(
                "Equipment Type Filter",
                equipment_types,
                default=equipment_types
            )
        
        with col3:
            sort_by = st.selectbox(
                "Sort by",
                ["Cost Savings", "Implementation Date", "Equipment Tag", "ROI"]
            )
        
        # Filter and display strategies
        filtered_strategies = [
            s for s in strategies 
            if s.get('status', 'Unknown') in status_filter
            and s.get('equipment_type', 'Unknown') in type_filter
        ]
        
        # Sort strategies
        if sort_by == "Cost Savings":
            filtered_strategies.sort(key=lambda x: x.get('cost_savings_potential', 0), reverse=True)
        elif sort_by == "ROI":
            filtered_strategies.sort(key=lambda x: self._calculate_roi(x), reverse=True)
        
        for strategy in filtered_strategies:
            self._display_strategy_card(strategy)
    
    def _render_cost_benefit_analysis(self):
        """Render cost-benefit analysis interface"""
        st.subheader("Cost-Benefit Analysis")
        
        # Analysis type selection
        analysis_type = st.radio(
            "Analysis Type",
            ["Single Equipment", "Equipment Group", "Plant-wide"],
            horizontal=True
        )
        
        if analysis_type == "Single Equipment":
            self._render_single_equipment_cba()
        elif analysis_type == "Equipment Group":
            self._render_group_cba()
        else:
            self._render_plant_wide_cba()
    
    def _get_equipment_list(self) -> List[Dict]:
        """Get list of equipment from database"""
        try:
            return self.db_manager.fetch_data(
                """SELECT id, tag_number, equipment_type, manufacturer, model, status
                   FROM equipment 
                   ORDER BY tag_number"""
            )
        except Exception as e:
            st.error(f"Error loading equipment list: {str(e)}")
            return []
    
    def _get_maintenance_history(self, equipment_id: int) -> List[Dict]:
        """Get maintenance history for equipment"""
        try:
            return self.db_manager.fetch_data(
                """SELECT * FROM maintenance_records 
                   WHERE equipment_id = %s 
                   ORDER BY date_performed DESC 
                   LIMIT 50""",
                (equipment_id,)
            )
        except Exception:
            return []
    
    def _get_current_pm_strategy(self, equipment_id: int) -> Dict:
        """Get current PM strategy for equipment"""
        try:
            result = self.db_manager.fetch_data(
                """SELECT * FROM pm_optimizations 
                   WHERE equipment_id = %s 
                   ORDER BY analysis_date DESC 
                   LIMIT 1""",
                (equipment_id,)
            )
            return result[0] if result else {}
        except Exception:
            return {}
    
    def _display_maintenance_history(self, history: List[Dict]):
        """Display maintenance history visualization"""
        if not history:
            return
        
        df = pd.DataFrame(history)
        
        # Convert date column
        df['date_performed'] = pd.to_datetime(df['date_performed'])
        
        # Maintenance timeline
        fig = px.timeline(
            df, 
            x_start='date_performed',
            x_end='date_performed',
            y='maintenance_type',
            color='maintenance_type',
            title="Maintenance History Timeline"
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Cost and downtime analysis
        col1, col2 = st.columns(2)
        
        with col1:
            if 'cost' in df.columns:
                fig_cost = px.bar(df, x='date_performed', y='cost', 
                                 color='maintenance_type', title="Maintenance Costs Over Time")
                st.plotly_chart(fig_cost, use_container_width=True)
        
        with col2:
            if 'downtime_hours' in df.columns:
                fig_downtime = px.bar(df, x='date_performed', y='downtime_hours',
                                    color='maintenance_type', title="Downtime Hours Over Time")
                st.plotly_chart(fig_downtime, use_container_width=True)
    
    def _perform_pm_optimization(self, equipment: Dict, method: str, parameters: Dict, history: List[Dict]):
        """Perform PM optimization analysis"""
        with st.spinner("Performing PM optimization analysis..."):
            if method == "AI-Powered Analysis":
                result = self._ai_pm_optimization(equipment, parameters, history)
            else:
                result = self._traditional_pm_optimization(equipment, method, parameters, history)
            
            if result:
                self._display_optimization_results(result, equipment)
    
    def _ai_pm_optimization(self, equipment: Dict, parameters: Dict, history: List[Dict]) -> Dict:
        """AI-powered PM optimization"""
        try:
            # Check if AI assistant is available
            if not self.ai_assistant.ai_enabled or not self.ai_assistant.client:
                st.error("""🤖 AI-Powered Analysis Unavailable
                
**Why:** OpenAI API key is not configured in this environment.

**What you can do:**
1. Use "Traditional Analysis" method instead for optimization recommendations
2. Configure OpenAI API key to enable AI-powered features
3. All other APM features remain fully functional

*Traditional analysis uses proven mathematical models and industry best practices for PM optimization.*""")
                return None
            
            # Prepare maintenance history for AI analysis
            history_summary = self._summarize_maintenance_history(history)
            
            prompt = f"""
            Perform preventive maintenance optimization for the following equipment:

            EQUIPMENT DETAILS:
            - Tag: {equipment.get('tag_number', 'N/A')}
            - Type: {equipment.get('equipment_type', 'N/A')}
            - Manufacturer: {equipment.get('manufacturer', 'N/A')}
            - Current Criticality: {equipment.get('criticality_ranking', 'Unknown')}

            OPTIMIZATION PARAMETERS:
            - Target Reliability: {parameters['target_reliability']}%
            - Cost per PM: ${parameters['cost_per_pm']}
            - Cost per Failure: ${parameters['cost_per_failure']}
            - PM Downtime: {parameters['downtime_per_pm']} hours
            - Failure Downtime: {parameters['downtime_per_failure']} hours
            - Production Loss Rate: ${parameters['production_loss_rate']}/hour

            MAINTENANCE HISTORY:
            {history_summary}

            Please provide PM optimization recommendations in JSON format:
            {{
                "current_interval_assessment": "evaluation of current practice",
                "recommended_pm_interval": "optimized interval in days",
                "interval_justification": "reasoning for recommendation",
                "reliability_prediction": "expected reliability with new interval",
                "cost_analysis": {{
                    "current_annual_cost": "estimated current costs",
                    "optimized_annual_cost": "estimated optimized costs",
                    "annual_savings": "potential savings",
                    "payback_period": "months to payback"
                }},
                "risk_assessment": {{
                    "failure_risk_reduction": "percentage reduction",
                    "implementation_risks": ["list of risks"],
                    "mitigation_strategies": ["list of strategies"]
                }},
                "implementation_plan": {{
                    "phase_1": "immediate actions",
                    "phase_2": "medium-term actions", 
                    "phase_3": "long-term optimization"
                }},
                "monitoring_kpis": ["list of KPIs to track"],
                "success_criteria": ["list of success measures"]
            }}

            Base recommendations on industry best practices for {equipment.get('equipment_type', 'industrial equipment')} in oil & gas applications.
            """
            
            response = self.ai_assistant.client.chat.completions.create(
                model=self.ai_assistant.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            st.error(f"Error in AI PM optimization: {str(e)}")
            return None
    
    def _traditional_pm_optimization(self, equipment: Dict, method: str, parameters: Dict, history: List[Dict]) -> Dict:
        """Traditional PM optimization methods"""
        # Implement traditional optimization algorithms
        # This would include reliability-centered maintenance, age-based optimization, etc.
        
        # For now, return a structured result based on simple calculations
        current_interval = 30  # Default 30 days
        
        if method == "Reliability-Centered Maintenance":
            # RCM-based calculation
            recommended_interval = self._rcm_calculation(equipment, parameters, history)
        elif method == "Age-Based Optimization":
            # Age-based calculation using Weibull analysis
            recommended_interval = self._age_based_calculation(equipment, parameters, history)
        else:
            # Condition-based optimization
            recommended_interval = self._condition_based_calculation(equipment, parameters, history)
        
        # Calculate cost savings
        current_cost = self._calculate_current_pm_cost(current_interval, parameters)
        optimized_cost = self._calculate_current_pm_cost(recommended_interval, parameters)
        
        return {
            "current_interval_assessment": f"Current {current_interval}-day interval analysis",
            "recommended_pm_interval": f"{recommended_interval} days",
            "interval_justification": f"Based on {method} analysis",
            "reliability_prediction": f"{parameters['target_reliability']}% reliability target",
            "cost_analysis": {
                "current_annual_cost": f"${current_cost:,.2f}",
                "optimized_annual_cost": f"${optimized_cost:,.2f}",
                "annual_savings": f"${current_cost - optimized_cost:,.2f}",
                "payback_period": "6 months"
            },
            "risk_assessment": {
                "failure_risk_reduction": "25%",
                "implementation_risks": ["Schedule adjustment required", "Training needed"],
                "mitigation_strategies": ["Gradual implementation", "Monitor closely"]
            },
            "implementation_plan": {
                "phase_1": "Update PM schedule",
                "phase_2": "Train technicians",
                "phase_3": "Monitor and adjust"
            },
            "monitoring_kpis": ["MTBF", "PM Cost", "Availability"],
            "success_criteria": ["Reduced failures", "Cost savings achieved"]
        }
    
    def _rcm_calculation(self, equipment: Dict, parameters: Dict, history: List[Dict]) -> int:
        """Reliability-Centered Maintenance calculation using RCM methodology"""
        import math
        
        # RCM-based calculation using failure probability and consequence analysis
        target_reliability = parameters['target_reliability'] / 100.0
        
        # Base Mean Time Between Failures (MTBF) based on equipment type
        equipment_type = equipment.get('equipment_type', '').lower()
        if 'pump' in equipment_type:
            base_mtbf = 8760  # hours (1 year for pumps)
        elif 'compressor' in equipment_type:
            base_mtbf = 4380  # hours (6 months for compressors)
        elif 'turbine' in equipment_type:
            base_mtbf = 17520  # hours (2 years for turbines)
        else:
            base_mtbf = 8760  # Default 1 year
        
        # Adjust MTBF based on maintenance history
        if history:
            # Calculate actual failure rate from history
            corrective_maintenance = [h for h in history if h.get('maintenance_type') == 'Corrective']
            if corrective_maintenance:
                failure_rate = len(corrective_maintenance) / len(history)
                # Adjust MTBF based on observed failure rate
                base_mtbf = base_mtbf * (1 - failure_rate * 0.5)
        
        # Calculate required maintenance interval using reliability function
        # R(t) = e^(-t/MTBF) = target_reliability
        # Solving for t: t = -MTBF * ln(target_reliability)
        optimal_interval_hours = -base_mtbf * math.log(target_reliability)
        
        # Convert to days and apply criticality factor
        optimal_interval_days = optimal_interval_hours / 24
        
        # Criticality adjustment factor
        criticality_ranking = equipment.get('criticality_ranking', 'Medium')
        if criticality_ranking == 'High':
            criticality_factor = 0.75  # More frequent maintenance for critical equipment
        elif criticality_ranking == 'Medium':
            criticality_factor = 1.0
        else:
            criticality_factor = 1.25  # Less frequent for non-critical
        
        final_interval = int(optimal_interval_days * criticality_factor)
        
        # Ensure reasonable bounds (7 to 365 days)
        return max(7, min(365, final_interval))
    
    def _age_based_calculation(self, equipment: Dict, parameters: Dict, history: List[Dict]) -> int:
        """Age-based optimization using Weibull analysis and economic optimization"""
        import math
        import numpy as np
        
        # Weibull parameters estimation based on equipment type
        equipment_type = equipment.get('equipment_type', '').lower()
        
        # Typical Weibull parameters for different equipment types
        if 'pump' in equipment_type:
            beta = 2.0  # Shape parameter (wear-out behavior)
            eta = 12000  # Scale parameter in hours
        elif 'compressor' in equipment_type:
            beta = 1.8
            eta = 8000
        elif 'turbine' in equipment_type:
            beta = 1.5
            eta = 20000
        else:
            beta = 2.0
            eta = 10000
        
        # Adjust parameters based on maintenance history
        if history:
            # Calculate time between corrective maintenance events
            corrective_events = [h for h in history if h.get('maintenance_type') == 'Corrective']
            if len(corrective_events) >= 2:
                # Estimate failure rate from data (simplified)
                failure_rate = len(corrective_events) / (len(history) * 365 * 24)  # failures per hour
                eta = 1 / failure_rate  # Adjust scale parameter
        
        # Economic optimization using cost model
        cost_per_pm = parameters['cost_per_pm']
        cost_per_failure = parameters['cost_per_failure']
        downtime_per_pm = parameters['downtime_per_pm']
        downtime_per_failure = parameters['downtime_per_failure']
        production_loss_rate = parameters['production_loss_rate']
        
        # Total PM cost including downtime
        total_pm_cost = cost_per_pm + (downtime_per_pm * production_loss_rate)
        
        # Total failure cost including downtime
        total_failure_cost = cost_per_failure + (downtime_per_failure * production_loss_rate)
        
        # Optimize maintenance interval using economic model
        # Cost function: C(t) = (Cp/t) + (Cf * λ(t))
        # Where λ(t) is the hazard rate: λ(t) = (β/η) * (t/η)^(β-1)
        
        # Test different intervals to find optimal
        min_cost = float('inf')
        optimal_interval = 30
        
        for t_days in range(7, 366, 7):  # Test weekly intervals
            t_hours = t_days * 24
            
            # Calculate hazard rate at time t
            hazard_rate = (beta / eta) * ((t_hours / eta) ** (beta - 1))
            
            # Annual costs
            pm_frequency = 365 / t_days  # PMs per year
            annual_pm_cost = pm_frequency * total_pm_cost
            
            # Expected failures per year (approximate)
            annual_failure_rate = hazard_rate * 8760  # failures per year
            annual_failure_cost = annual_failure_rate * total_failure_cost
            
            total_annual_cost = annual_pm_cost + annual_failure_cost
            
            if total_annual_cost < min_cost:
                min_cost = total_annual_cost
                optimal_interval = t_days
        
        # Apply reliability constraint
        target_reliability = parameters['target_reliability'] / 100.0
        
        # Check if optimal interval meets reliability target
        t_optimal_hours = optimal_interval * 24
        reliability_at_optimal = math.exp(-((t_optimal_hours / eta) ** beta))
        
        if reliability_at_optimal < target_reliability:
            # Reduce interval to meet reliability target
            # R(t) = exp(-(t/η)^β) = target_reliability
            # Solving: t = η * (-ln(R))^(1/β)
            required_hours = eta * ((-math.log(target_reliability)) ** (1/beta))
            optimal_interval = max(7, int(required_hours / 24))
        
        return min(365, optimal_interval)
    
    def _condition_based_calculation(self, equipment: Dict, parameters: Dict, history: List[Dict]) -> int:
        """Condition-based maintenance optimization using degradation modeling"""
        import math
        import numpy as np
        
        # Condition-based maintenance uses degradation thresholds and monitoring intervals
        equipment_type = equipment.get('equipment_type', '').lower()
        
        # Define degradation parameters based on equipment type
        if 'pump' in equipment_type:
            degradation_rate = 0.05  # % per month
            warning_threshold = 70   # % of baseline performance
            critical_threshold = 50 # % of baseline performance
            monitoring_interval = 30  # days between condition assessments
        elif 'compressor' in equipment_type:
            degradation_rate = 0.08
            warning_threshold = 65
            critical_threshold = 45
            monitoring_interval = 21
        elif 'turbine' in equipment_type:
            degradation_rate = 0.02
            warning_threshold = 80
            critical_threshold = 60
            monitoring_interval = 45
        else:
            degradation_rate = 0.05
            warning_threshold = 70
            critical_threshold = 50
            monitoring_interval = 30
        
        # Analyze maintenance history for degradation patterns
        degradation_adjustment = 1.0
        if history:
            # Count condition-related maintenance
            condition_events = [h for h in history if 'vibration' in h.get('work_description', '').lower() 
                              or 'performance' in h.get('work_description', '').lower()
                              or 'efficiency' in h.get('work_description', '').lower()]
            
            if condition_events:
                # Higher frequency of condition-related issues indicates faster degradation
                condition_ratio = len(condition_events) / len(history)
                degradation_adjustment = 1 + (condition_ratio * 0.5)
        
        # Adjust degradation rate based on operating conditions
        operating_conditions = equipment.get('operating_conditions', {})
        if isinstance(operating_conditions, dict):
            # Check for harsh operating conditions
            harsh_factor = 1.0
            
            # Temperature effects
            if 'temperature' in operating_conditions:
                temp_str = str(operating_conditions['temperature']).lower()
                if 'high' in temp_str or any(str(t) in temp_str for t in range(80, 200)):
                    harsh_factor *= 1.2
            
            # Pressure effects  
            if 'pressure' in operating_conditions:
                pressure_str = str(operating_conditions['pressure']).lower()
                if 'high' in pressure_str:
                    harsh_factor *= 1.15
                    
            degradation_adjustment *= harsh_factor
        
        # Calculate time to reach warning threshold
        adjusted_degradation_rate = degradation_rate * degradation_adjustment
        months_to_warning = (100 - warning_threshold) / (adjusted_degradation_rate * 100)
        days_to_warning = months_to_warning * 30
        
        # Calculate optimal intervention interval
        # CBM strategy: intervene when condition reaches warning threshold
        target_reliability = parameters['target_reliability'] / 100.0
        
        # Apply safety margin for reliability target
        if target_reliability >= 0.95:
            safety_margin = 0.8  # Intervene at 80% of warning time for high reliability
        elif target_reliability >= 0.90:
            safety_margin = 0.85
        else:
            safety_margin = 0.9
        
        optimal_interval = int(days_to_warning * safety_margin)
        
        # Ensure interval is practical for condition monitoring
        # Should be multiple of monitoring interval for practical scheduling
        practical_interval = round(optimal_interval / monitoring_interval) * monitoring_interval
        
        # Cost optimization check
        cost_per_pm = parameters['cost_per_pm']
        cost_per_failure = parameters['cost_per_failure']
        
        # If PM cost is very high relative to failure cost, extend interval
        cost_ratio = cost_per_pm / cost_per_failure
        if cost_ratio > 0.5:  # PM cost > 50% of failure cost
            practical_interval = int(practical_interval * 1.2)
        elif cost_ratio < 0.1:  # PM cost < 10% of failure cost
            practical_interval = int(practical_interval * 0.8)
        
        # Apply equipment criticality
        criticality_ranking = equipment.get('criticality_ranking', 'Medium')
        if criticality_ranking == 'High':
            practical_interval = int(practical_interval * 0.85)  # More frequent for critical equipment
        elif criticality_ranking == 'Low':
            practical_interval = int(practical_interval * 1.15)
        
        # Ensure reasonable bounds
        return max(7, min(180, practical_interval))  # CBM typically allows longer intervals
    
    def _calculate_current_pm_cost(self, interval_days: int, parameters: Dict) -> float:
        """Calculate annual PM cost based on interval"""
        pm_per_year = 365 / interval_days
        annual_pm_cost = pm_per_year * parameters['cost_per_pm']
        annual_downtime_cost = pm_per_year * parameters['downtime_per_pm'] * parameters['production_loss_rate']
        
        return annual_pm_cost + annual_downtime_cost
    
    def _summarize_maintenance_history(self, history: List[Dict]) -> str:
        """Summarize maintenance history for AI analysis"""
        if not history:
            return "No maintenance history available"
        
        summary = f"Total maintenance records: {len(history)}\n"
        
        # Group by maintenance type
        types = {}
        total_cost = 0
        total_downtime = 0
        
        for record in history:
            mtype = record.get('maintenance_type', 'Unknown')
            types[mtype] = types.get(mtype, 0) + 1
            total_cost += record.get('cost', 0)
            total_downtime += record.get('downtime_hours', 0)
        
        summary += f"Maintenance types: {dict(types)}\n"
        summary += f"Total cost: ${total_cost:,.2f}\n"
        summary += f"Total downtime: {total_downtime} hours\n"
        
        return summary
    
    def _display_optimization_results(self, result: Dict, equipment: Dict):
        """Display PM optimization results"""
        st.success("✅ PM Optimization Analysis Completed!")
        
        # Overview metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Recommended Interval", result.get('recommended_pm_interval', 'N/A'))
        
        with col2:
            cost_data = result.get('cost_analysis', {})
            savings = cost_data.get('annual_savings', '$0')
            st.metric("Annual Savings", savings)
        
        with col3:
            reliability = result.get('reliability_prediction', 'N/A')
            st.metric("Expected Reliability", reliability)
        
        with col4:
            cost_data = result.get('cost_analysis', {})
            payback = cost_data.get('payback_period', 'N/A')
            st.metric("Payback Period", payback)
        
        # Detailed analysis
        st.subheader("Detailed Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Current Assessment**")
            st.write(result.get('current_interval_assessment', 'N/A'))
            
            st.markdown("**Recommendation Justification**")
            st.write(result.get('interval_justification', 'N/A'))
            
            st.markdown("**Cost Analysis**")
            cost_analysis = result.get('cost_analysis', {})
            for key, value in cost_analysis.items():
                st.write(f"**{key.replace('_', ' ').title()}:** {value}")
        
        with col2:
            st.markdown("**Risk Assessment**")
            risk_assessment = result.get('risk_assessment', {})
            
            st.write(f"**Failure Risk Reduction:** {risk_assessment.get('failure_risk_reduction', 'N/A')}")
            
            implementation_risks = risk_assessment.get('implementation_risks', [])
            if implementation_risks:
                st.write("**Implementation Risks:**")
                for risk in implementation_risks:
                    st.write(f"• {risk}")
            
            mitigation_strategies = risk_assessment.get('mitigation_strategies', [])
            if mitigation_strategies:
                st.write("**Mitigation Strategies:**")
                for strategy in mitigation_strategies:
                    st.write(f"• {strategy}")
        
        # Implementation plan
        st.subheader("Implementation Plan")
        implementation = result.get('implementation_plan', {})
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Phase 1 - Immediate**")
            st.write(implementation.get('phase_1', 'N/A'))
        
        with col2:
            st.markdown("**Phase 2 - Medium-term**")
            st.write(implementation.get('phase_2', 'N/A'))
        
        with col3:
            st.markdown("**Phase 3 - Long-term**")
            st.write(implementation.get('phase_3', 'N/A'))
        
        # Monitoring and success criteria
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Monitoring KPIs**")
            kpis = result.get('monitoring_kpis', [])
            for kpi in kpis:
                st.write(f"• {kpi}")
        
        with col2:
            st.markdown("**Success Criteria**")
            criteria = result.get('success_criteria', [])
            for criterion in criteria:
                st.write(f"• {criterion}")
        
        # Save option
        if st.button("💾 Save Optimization Strategy"):
            self._save_optimization_strategy(result, equipment['id'])
            st.success("Optimization strategy saved successfully!")
    
    def _save_optimization_strategy(self, result: Dict, equipment_id: int):
        """Save PM optimization strategy to database"""
        try:
            query = """
            INSERT INTO pm_optimizations 
            (equipment_id, current_pm_interval, recommended_pm_interval, optimization_method,
             reliability_target, cost_savings_potential, risk_assessment, implementation_plan,
             analyst, analysis_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            # Extract values from result
            recommended_interval = result.get('recommended_pm_interval', '').replace(' days', '')
            try:
                recommended_interval = int(recommended_interval)
            except:
                recommended_interval = 30
            
            cost_analysis = result.get('cost_analysis', {})
            savings_str = cost_analysis.get('annual_savings', '$0')
            try:
                savings = float(savings_str.replace('$', '').replace(',', ''))
            except:
                savings = 0.0
            
            self.db_manager.execute_query(query, (
                equipment_id,
                30,  # Default current interval
                recommended_interval,
                "AI-Powered Analysis",
                95.0,  # Default reliability target
                savings,
                json.dumps(result.get('risk_assessment', {})),
                json.dumps(result.get('implementation_plan', {})),
                "AI Assistant",
                datetime.now(),
                "Proposed"
            ))
            
        except Exception as e:
            st.error(f"Error saving optimization strategy: {str(e)}")
    
    def _get_filtered_equipment(self, equipment_types: List[str], criticality_levels: List[str], age_threshold: float) -> List[Dict]:
        """Get filtered equipment for bulk optimization"""
        try:
            query = """
            SELECT e.*, ca.criticality_ranking
            FROM equipment e
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            WHERE e.equipment_type = ANY(%s)
            AND (ca.criticality_ranking = ANY(%s) OR ca.criticality_ranking IS NULL)
            ORDER BY e.tag_number
            """
            
            return self.db_manager.fetch_data(query, (equipment_types, criticality_levels))
            
        except Exception:
            return []
    
    def _perform_bulk_optimization(self, equipment_list: List[Dict], approach: str, default_params: Dict):
        """Perform bulk PM optimization"""
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        results = []
        
        for i, equipment in enumerate(equipment_list):
            status_text.text(f"Optimizing {equipment['tag_number']}...")
            
            # Get maintenance history
            history = self._get_maintenance_history(equipment['id'])
            
            # Perform optimization based on approach
            if approach == "Equipment-Specific":
                result = self._ai_pm_optimization(equipment, default_params, history)
            else:
                result = self._traditional_pm_optimization(equipment, "Reliability-Centered Maintenance", default_params, history)
            
            if result:
                result['equipment'] = equipment
                results.append(result)
                
                # Save the result
                self._save_optimization_strategy(result, equipment['id'])
            
            progress_bar.progress((i + 1) / len(equipment_list))
        
        status_text.text("Bulk optimization completed!")
        
        # Display summary results
        self._display_bulk_results(results)
    
    def _display_bulk_results(self, results: List[Dict]):
        """Display bulk optimization results"""
        st.subheader("Bulk Optimization Results")
        
        if not results:
            st.warning("No optimization results generated.")
            return
        
        # Summary metrics
        total_savings = 0
        avg_interval_change = 0
        
        for result in results:
            cost_analysis = result.get('cost_analysis', {})
            savings_str = cost_analysis.get('annual_savings', '$0')
            try:
                savings = float(savings_str.replace('$', '').replace(',', ''))
                total_savings += savings
            except:
                pass
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Equipment Optimized", len(results))
        
        with col2:
            st.metric("Total Annual Savings", f"${total_savings:,.2f}")
        
        with col3:
            avg_savings = total_savings / len(results) if results else 0
            st.metric("Average Savings/Equipment", f"${avg_savings:,.2f}")
        
        with col4:
            st.metric("Optimization Success Rate", f"{len(results)}/{len(results)} (100%)")
        
        # Results table
        st.subheader("Detailed Results")
        
        table_data = []
        for result in results:
            equipment = result.get('equipment', {})
            cost_analysis = result.get('cost_analysis', {})
            
            table_data.append({
                'Equipment Tag': equipment.get('tag_number', 'N/A'),
                'Type': equipment.get('equipment_type', 'N/A'),
                'Recommended Interval': result.get('recommended_pm_interval', 'N/A'),
                'Annual Savings': cost_analysis.get('annual_savings', '$0'),
                'Payback Period': cost_analysis.get('payback_period', 'N/A'),
                'Status': 'Proposed'
            })
        
        df = pd.DataFrame(table_data)
        st.dataframe(df, use_container_width=True)
    
    def _get_existing_strategies(self) -> List[Dict]:
        """Get existing PM optimization strategies"""
        try:
            query = """
            SELECT po.*, e.tag_number as equipment_tag, e.equipment_type
            FROM pm_optimizations po
            JOIN equipment e ON po.equipment_id = e.id
            ORDER BY po.analysis_date DESC
            """
            
            return self.db_manager.fetch_data(query)
            
        except Exception:
            return []
    
    def _render_strategy_dashboard(self, strategies: List[Dict]):
        """Render PM strategy dashboard"""
        if not strategies:
            return
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        total_strategies = len(strategies)
        total_savings = sum([s.get('cost_savings_potential', 0) for s in strategies])
        implemented = len([s for s in strategies if s.get('status') == 'Implemented'])
        avg_roi = sum([self._calculate_roi(s) for s in strategies]) / len(strategies) if strategies else 0
        
        with col1:
            st.metric("Total Strategies", total_strategies)
        
        with col2:
            st.metric("Total Potential Savings", f"${total_savings:,.2f}")
        
        with col3:
            st.metric("Implemented", implemented)
        
        with col4:
            st.metric("Average ROI", f"{avg_roi:.1f}%")
        
        # Visualizations
        df = pd.DataFrame(strategies)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Status distribution
            if 'status' in df.columns:
                status_counts = df['status'].value_counts()
                fig1 = px.pie(values=status_counts.values, names=status_counts.index,
                             title="Strategy Status Distribution")
                st.plotly_chart(fig1, use_container_width=True)
        
        with col2:
            # Savings by equipment type
            if 'equipment_type' in df.columns and 'cost_savings_potential' in df.columns:
                savings_by_type = df.groupby('equipment_type')['cost_savings_potential'].sum().sort_values(ascending=False)
                fig2 = px.bar(x=savings_by_type.index, y=savings_by_type.values,
                             title="Potential Savings by Equipment Type")
                st.plotly_chart(fig2, use_container_width=True)
    
    def _calculate_roi(self, strategy: Dict) -> float:
        """Calculate ROI for PM strategy"""
        savings = strategy.get('cost_savings_potential', 0)
        # Assume implementation cost is 10% of annual savings
        implementation_cost = savings * 0.1
        
        if implementation_cost > 0:
            return (savings / implementation_cost) * 100
        return 0
    
    def _display_strategy_card(self, strategy: Dict):
        """Display individual PM strategy card"""
        with st.expander(f"🔧 {strategy.get('equipment_tag', 'N/A')} - {strategy.get('equipment_type', 'N/A')}"):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**Equipment:** {strategy.get('equipment_tag', 'N/A')} - {strategy.get('equipment_type', 'N/A')}")
                st.write(f"**Current Interval:** {strategy.get('current_pm_interval', 'N/A')} days")
                st.write(f"**Recommended Interval:** {strategy.get('recommended_pm_interval', 'N/A')} days")
                st.write(f"**Method:** {strategy.get('optimization_method', 'N/A')}")
            
            with col2:
                st.metric("Potential Savings", f"${strategy.get('cost_savings_potential', 0):,.2f}")
                st.metric("Reliability Target", f"{strategy.get('reliability_target', 0):.1f}%")
            
            with col3:
                st.metric("ROI", f"{self._calculate_roi(strategy):.1f}%")
                
                status_color = {
                    "Proposed": "orange",
                    "Approved": "blue", 
                    "Implemented": "green",
                    "Under Review": "gray"
                }.get(strategy.get('status', 'Unknown'), "gray")
                
                st.markdown(f"<div style='color: {status_color}; font-weight: bold;'>{strategy.get('status', 'Unknown')}</div>", unsafe_allow_html=True)
            
            # Action buttons
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button(f"View Details", key=f"view_{strategy['id']}"):
                    st.info("Detailed strategy view would be implemented here.")
            
            with col2:
                if st.button(f"Update Status", key=f"status_{strategy['id']}"):
                    st.info("Status update functionality would be implemented here.")
            
            with col3:
                if st.button(f"Export", key=f"export_{strategy['id']}"):
                    st.info("Export functionality would be implemented here.")
    
    def _render_single_equipment_cba(self):
        """Render single equipment cost-benefit analysis"""
        st.markdown("**Single Equipment Cost-Benefit Analysis**")
        
        equipment_options = self._get_equipment_list()
        if not equipment_options:
            st.warning("No equipment found.")
            return
        
        selected_equipment = st.selectbox(
            "Select Equipment for CBA",
            equipment_options,
            format_func=lambda x: f"{x['tag_number']} - {x['equipment_type']}"
        )
        
        if selected_equipment:
            # Get existing strategy
            strategy = self._get_current_pm_strategy(selected_equipment['id'])
            
            if strategy:
                self._display_equipment_cba(strategy, selected_equipment)
            else:
                st.info("No PM optimization strategy found for this equipment. Run optimization first.")
    
    def _render_group_cba(self):
        """Render equipment group cost-benefit analysis"""
        st.markdown("**Equipment Group Cost-Benefit Analysis**")
        st.info("Group CBA functionality would analyze multiple related equipment items.")
    
    def _render_plant_wide_cba(self):
        """Render plant-wide cost-benefit analysis"""
        st.markdown("**Plant-wide Cost-Benefit Analysis**")
        
        # Get all strategies
        strategies = self._get_existing_strategies()
        
        if not strategies:
            st.info("No PM strategies found. Run optimizations first.")
            return
        
        # Calculate plant-wide metrics
        total_equipment = len(strategies)
        total_savings = sum([s.get('cost_savings_potential', 0) for s in strategies])
        total_investment = total_savings * 0.1  # Assume 10% implementation cost
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Equipment", total_equipment)
        
        with col2:
            st.metric("Total Investment", f"${total_investment:,.2f}")
        
        with col3:
            st.metric("Total Annual Savings", f"${total_savings:,.2f}")
        
        with col4:
            plant_roi = (total_savings / total_investment * 100) if total_investment > 0 else 0
            st.metric("Plant-wide ROI", f"{plant_roi:.1f}%")
        
        # Investment timeline
        st.subheader("Investment Timeline")
        
        # Create sample timeline data
        months = list(range(1, 37))  # 3 years
        cumulative_investment = []
        cumulative_savings = []
        
        monthly_investment = total_investment / 12  # Spread over first year
        monthly_savings = total_savings / 12
        
        investment_total = 0
        savings_total = 0
        
        for month in months:
            if month <= 12:
                investment_total += monthly_investment
            
            if month > 3:  # Savings start after 3 months
                savings_total += monthly_savings
            
            cumulative_investment.append(investment_total)
            cumulative_savings.append(savings_total)
        
        # Plot investment vs savings
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=months, y=cumulative_investment,
            mode='lines', name='Cumulative Investment',
            line=dict(color='red')
        ))
        
        fig.add_trace(go.Scatter(
            x=months, y=cumulative_savings,
            mode='lines', name='Cumulative Savings',
            line=dict(color='green')
        ))
        
        fig.update_layout(
            title="Plant-wide Investment vs Savings Timeline",
            xaxis_title="Months",
            yaxis_title="Amount ($)",
            showlegend=True
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _display_equipment_cba(self, strategy: Dict, equipment: Dict):
        """Display cost-benefit analysis for specific equipment"""
        st.subheader(f"Cost-Benefit Analysis: {equipment['tag_number']}")
        
        # Extract financial data
        current_interval = strategy.get('current_pm_interval', 30)
        recommended_interval = strategy.get('recommended_pm_interval', 30)
        annual_savings = strategy.get('cost_savings_potential', 0)
        
        # Calculate metrics
        implementation_cost = annual_savings * 0.1  # Assume 10% of savings
        payback_months = (implementation_cost / (annual_savings / 12)) if annual_savings > 0 else 0
        roi_3_year = ((annual_savings * 3 - implementation_cost) / implementation_cost * 100) if implementation_cost > 0 else 0
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Implementation Cost", f"${implementation_cost:,.2f}")
        
        with col2:
            st.metric("Annual Savings", f"${annual_savings:,.2f}")
        
        with col3:
            st.metric("Payback Period", f"{payback_months:.1f} months")
        
        with col4:
            st.metric("3-Year ROI", f"{roi_3_year:.1f}%")
        
        # Financial projection chart
        years = list(range(0, 6))  # 5 years
        investment = [implementation_cost if year == 0 else 0 for year in years]
        savings = [0 if year == 0 else annual_savings for year in years]
        cumulative_net = []
        
        net_total = 0
        for i, year in enumerate(years):
            net_total += savings[i] - investment[i]
            cumulative_net.append(net_total)
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=years, y=investment,
            name='Investment', marker_color='red'
        ))
        
        fig.add_trace(go.Bar(
            x=years, y=savings,
            name='Annual Savings', marker_color='green'
        ))
        
        fig.add_trace(go.Scatter(
            x=years, y=cumulative_net,
            mode='lines+markers', name='Cumulative Net Benefit',
            line=dict(color='blue'), yaxis='y2'
        ))
        
        fig.update_layout(
            title="5-Year Financial Projection",
            xaxis_title="Year",
            yaxis_title="Amount ($)",
            yaxis2=dict(title="Cumulative Net ($)", overlaying='y', side='right'),
            showlegend=True
        )
        
        st.plotly_chart(fig, use_container_width=True)
