import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any

class Dashboard:
    def __init__(self, db_manager):
        self.db_manager = db_manager
    
    def render(self):
        """Render the main dashboard"""
        st.title("🏠 APM-AI Dashboard")
        st.markdown("Asset Performance Management - Real-time insights and analytics")
        
        # Key metrics overview
        self._render_kpi_overview()
        
        # Main dashboard sections
        col1, col2 = st.columns([2, 1])
        
        with col1:
            self._render_equipment_overview()
            self._render_maintenance_trends()
        
        with col2:
            self._render_alerts_notifications()
            self._render_recent_activities()
        
        # Additional insights
        self._render_failure_analysis()
        self._render_cost_analysis()
    
    def render_analytics(self):
        """Render advanced analytics dashboard"""
        st.title("📈 Advanced Analytics")
        
        # Analytics filters
        self._render_analytics_filters()
        
        # Advanced analytics sections
        self._render_reliability_analytics()
        self._render_cost_optimization_analytics()
        self._render_predictive_analytics()
        self._render_benchmarking_analytics()
    
    def _render_kpi_overview(self):
        """Render key performance indicators"""
        st.subheader("Key Performance Indicators")
        
        # Get KPI data
        kpi_data = self._get_kpi_data()
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            total_equipment = kpi_data.get('total_equipment', 0)
            active_equipment = kpi_data.get('active_equipment', 0)
            availability = (active_equipment / total_equipment * 100) if total_equipment > 0 else 0
            st.metric("Equipment Availability", f"{availability:.1f}%", delta=f"+{kpi_data.get('availability_delta', 0):.1f}%")
        
        with col2:
            mtbf = kpi_data.get('mtbf', 0)
            st.metric("MTBF (hours)", f"{mtbf:,.0f}", delta=f"+{kpi_data.get('mtbf_delta', 0):,.0f}")
        
        with col3:
            maintenance_cost = kpi_data.get('maintenance_cost_mtd', 0)
            st.metric("Maintenance Cost (MTD)", f"${maintenance_cost:,.0f}", delta=f"-${kpi_data.get('cost_savings', 0):,.0f}")
        
        with col4:
            critical_alerts = kpi_data.get('critical_alerts', 0)
            st.metric("Critical Alerts", critical_alerts, delta=-kpi_data.get('alerts_resolved', 0))
        
        with col5:
            efficiency = kpi_data.get('maintenance_efficiency', 0)
            st.metric("Maintenance Efficiency", f"{efficiency:.1f}%", delta=f"+{kpi_data.get('efficiency_improvement', 0):.1f}%")
    
    def _render_equipment_overview(self):
        """Render equipment overview section"""
        st.subheader("Equipment Overview")
        
        # Equipment status distribution
        equipment_data = self._get_equipment_status_data()
        
        if equipment_data:
            col1, col2 = st.columns(2)
            
            with col1:
                # Equipment status pie chart
                fig_status = px.pie(
                    equipment_data, 
                    names='status', 
                    values='count',
                    title="Equipment Status Distribution",
                    color_discrete_map={
                        'Active': '#2E8B57',
                        'Under Maintenance': '#FF8C00', 
                        'Out of Service': '#DC143C',
                        'Standby': '#4682B4'
                    }
                )
                st.plotly_chart(fig_status, use_container_width=True)
            
            with col2:
                # Equipment criticality distribution
                criticality_data = self._get_equipment_criticality_data()
                
                if criticality_data:
                    fig_criticality = px.bar(
                        criticality_data,
                        x='criticality_ranking',
                        y='count',
                        title="Equipment by Criticality",
                        color='criticality_ranking',
                        color_discrete_map={
                            'High': '#DC143C',
                            'Medium': '#FF8C00',
                            'Low': '#2E8B57'
                        }
                    )
                    st.plotly_chart(fig_criticality, use_container_width=True)
        
        # Equipment performance table
        st.markdown("**Equipment Performance Summary**")
        performance_data = self._get_equipment_performance_data()
        
        if performance_data:
            df_performance = pd.DataFrame(performance_data)
            
            # Format the dataframe for better display
            if 'availability' in df_performance.columns:
                df_performance['availability'] = df_performance['availability'].apply(lambda x: f"{x:.1f}%")
            if 'mtbf' in df_performance.columns:
                df_performance['mtbf'] = df_performance['mtbf'].apply(lambda x: f"{x:,.0f} hrs")
            if 'maintenance_cost_ytd' in df_performance.columns:
                df_performance['maintenance_cost_ytd'] = df_performance['maintenance_cost_ytd'].apply(lambda x: f"${x:,.0f}")
            
            st.dataframe(
                df_performance,
                column_config={
                    "tag_number": "Equipment Tag",
                    "equipment_type": "Type",
                    "availability": "Availability",
                    "mtbf": "MTBF",
                    "maintenance_cost_ytd": "YTD Cost",
                    "criticality_ranking": "Criticality"
                },
                use_container_width=True
            )
    
    def _render_maintenance_trends(self):
        """Render maintenance trends section"""
        st.subheader("Maintenance Trends")
        
        # Get maintenance trend data
        trend_data = self._get_maintenance_trend_data()
        
        if trend_data:
            df_trends = pd.DataFrame(trend_data)
            df_trends['date'] = pd.to_datetime(df_trends['date'])
            
            # Create subplots
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Maintenance Cost Trend', 'Work Orders by Type', 
                              'Downtime Trend', 'MTBF Trend'),
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                       [{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            # Maintenance cost trend
            cost_by_month = df_trends.groupby(df_trends['date'].dt.to_period('M'))['cost'].sum()
            fig.add_trace(
                go.Scatter(
                    x=cost_by_month.index.astype(str),
                    y=cost_by_month.values,
                    mode='lines+markers',
                    name='Maintenance Cost',
                    line=dict(color='#1f77b4')
                ),
                row=1, col=1
            )
            
            # Work orders by type
            wo_by_type = df_trends['maintenance_type'].value_counts()
            fig.add_trace(
                go.Bar(
                    x=wo_by_type.index,
                    y=wo_by_type.values,
                    name='Work Orders',
                    marker_color=['#2E8B57', '#FF8C00', '#DC143C'][:len(wo_by_type)]
                ),
                row=1, col=2
            )
            
            # Downtime trend
            downtime_by_month = df_trends.groupby(df_trends['date'].dt.to_period('M'))['downtime_hours'].sum()
            fig.add_trace(
                go.Scatter(
                    x=downtime_by_month.index.astype(str),
                    y=downtime_by_month.values,
                    mode='lines+markers',
                    name='Downtime Hours',
                    line=dict(color='#d62728')
                ),
                row=2, col=1
            )
            
            # MTBF trend (simulated)
            mtbf_trend = self._calculate_mtbf_trend(df_trends)
            fig.add_trace(
                go.Scatter(
                    x=mtbf_trend['month'],
                    y=mtbf_trend['mtbf'],
                    mode='lines+markers',
                    name='MTBF',
                    line=dict(color='#2ca02c')
                ),
                row=2, col=2
            )
            
            fig.update_layout(height=600, showlegend=False, title_text="Maintenance Analytics")
            st.plotly_chart(fig, use_container_width=True)
    
    def _render_alerts_notifications(self):
        """Render alerts and notifications section"""
        st.subheader("🔔 Alerts & Notifications")
        
        # Critical alerts
        critical_alerts = self._get_critical_alerts()
        
        if critical_alerts:
            for alert in critical_alerts[:5]:  # Show top 5 alerts
                alert_type = alert.get('type', 'Info')
                alert_color = {
                    'Critical': '#DC143C',
                    'Warning': '#FF8C00', 
                    'Info': '#4682B4'
                }.get(alert_type, '#4682B4')
                
                with st.container():
                    st.markdown(f"""
                    <div style='padding: 8px; margin: 4px 0; border-left: 4px solid {alert_color}; background-color: rgba(0,0,0,0.05);'>
                        <strong>{alert.get('title', 'Alert')}</strong><br>
                        <small>{alert.get('description', '')}</small><br>
                        <small style='color: gray;'>{alert.get('timestamp', '')}</small>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No active alerts")
        
        # Quick actions
        st.markdown("**Quick Actions**")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔧 New Work Order", use_container_width=True):
                st.info("Work order creation would be implemented here")
        
        with col2:
            if st.button("📊 Generate Report", use_container_width=True):
                st.info("Report generation would be implemented here")
    
    def _render_recent_activities(self):
        """Render recent activities section"""
        st.subheader("📋 Recent Activities")
        
        recent_activities = self._get_recent_activities()
        
        if recent_activities:
            for activity in recent_activities[:8]:  # Show last 8 activities
                activity_icon = {
                    'FMEA': '⚠️',
                    'RCA': '🔬',
                    'Maintenance': '🔧',
                    'Criticality': '🔍',
                    'PM Optimization': '⚡'
                }.get(activity.get('type', ''), '📝')
                
                with st.container():
                    col1, col2 = st.columns([1, 4])
                    
                    with col1:
                        st.markdown(f"<div style='text-align: center; font-size: 20px;'>{activity_icon}</div>", 
                                  unsafe_allow_html=True)
                    
                    with col2:
                        st.markdown(f"""
                        <div style='padding: 4px 0;'>
                            <strong>{activity.get('description', 'Activity')}</strong><br>
                            <small style='color: gray;'>{activity.get('timestamp', '')} • {activity.get('user', 'System')}</small>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.markdown("---")
        else:
            st.info("No recent activities")
    
    def _render_failure_analysis(self):
        """Render failure analysis section"""
        st.subheader("📈 Failure Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Failure modes distribution
            failure_modes_data = self._get_failure_modes_distribution()
            
            if failure_modes_data:
                fig_fm = px.treemap(
                    failure_modes_data,
                    path=['category', 'failure_mode'],
                    values='count',
                    title="Failure Modes by Category"
                )
                st.plotly_chart(fig_fm, use_container_width=True)
        
        with col2:
            # Top failure causes
            failure_causes = self._get_top_failure_causes()
            
            if failure_causes:
                fig_causes = px.bar(
                    failure_causes,
                    x='count',
                    y='cause',
                    orientation='h',
                    title="Top Failure Causes"
                )
                fig_causes.update_layout(yaxis={'categoryorder': 'total ascending'})
                st.plotly_chart(fig_causes, use_container_width=True)
        
        # Equipment reliability matrix
        st.markdown("**Equipment Reliability Matrix**")
        reliability_data = self._get_equipment_reliability_matrix()
        
        if reliability_data:
            fig_matrix = px.scatter(
                reliability_data,
                x='mtbf',
                y='availability',
                size='maintenance_cost',
                color='criticality_ranking',
                hover_name='equipment_tag',
                title="Equipment Reliability vs Availability",
                color_discrete_map={
                    'High': '#DC143C',
                    'Medium': '#FF8C00', 
                    'Low': '#2E8B57'
                }
            )
            fig_matrix.update_layout(
                xaxis_title="MTBF (hours)",
                yaxis_title="Availability (%)"
            )
            st.plotly_chart(fig_matrix, use_container_width=True)
    
    def _render_cost_analysis(self):
        """Render cost analysis section"""
        st.subheader("💰 Cost Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Cost breakdown
            cost_breakdown = self._get_cost_breakdown()
            
            if cost_breakdown:
                fig_cost = px.pie(
                    cost_breakdown,
                    names='category',
                    values='cost',
                    title="Maintenance Cost Breakdown"
                )
                st.plotly_chart(fig_cost, use_container_width=True)
        
        with col2:
            # Cost trends by equipment type
            cost_trends = self._get_cost_trends_by_type()
            
            if cost_trends:
                fig_trends = px.line(
                    cost_trends,
                    x='month',
                    y='cost',
                    color='equipment_type',
                    title="Cost Trends by Equipment Type"
                )
                st.plotly_chart(fig_trends, use_container_width=True)
        
        # Cost optimization opportunities
        st.markdown("**Cost Optimization Opportunities**")
        optimization_opps = self._get_cost_optimization_opportunities()
        
        if optimization_opps:
            df_opps = pd.DataFrame(optimization_opps)
            df_opps['potential_savings'] = df_opps['potential_savings'].apply(lambda x: f"${x:,.0f}")
            
            st.dataframe(
                df_opps,
                column_config={
                    "opportunity": "Optimization Opportunity",
                    "equipment_count": "Equipment Count", 
                    "potential_savings": "Potential Savings",
                    "implementation_effort": "Effort Level",
                    "priority": "Priority"
                },
                use_container_width=True
            )
    
    def _render_analytics_filters(self):
        """Render analytics filters"""
        st.subheader("Analytics Filters")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            date_range = st.date_input(
                "Date Range",
                value=[datetime.now().date() - timedelta(days=90), datetime.now().date()],
                format="YYYY-MM-DD"
            )
        
        with col2:
            equipment_types = self._get_equipment_types()
            selected_types = st.multiselect(
                "Equipment Types",
                equipment_types,
                default=equipment_types[:3] if len(equipment_types) > 3 else equipment_types
            )
        
        with col3:
            locations = self._get_locations()
            selected_locations = st.multiselect(
                "Locations",
                locations,
                default=locations[:3] if len(locations) > 3 else locations
            )
        
        with col4:
            criticality_levels = ["High", "Medium", "Low"]
            selected_criticality = st.multiselect(
                "Criticality",
                criticality_levels,
                default=criticality_levels
            )
        
        return {
            'date_range': date_range,
            'equipment_types': selected_types,
            'locations': selected_locations,
            'criticality_levels': selected_criticality
        }
    
    def _render_reliability_analytics(self):
        """Render reliability analytics section"""
        st.subheader("🔧 Reliability Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Reliability growth curve
            reliability_growth = self._get_reliability_growth_data()
            
            if reliability_growth:
                fig_growth = px.line(
                    reliability_growth,
                    x='month',
                    y='reliability',
                    color='equipment_type',
                    title="Reliability Growth by Equipment Type"
                )
                fig_growth.update_layout(yaxis_title="Reliability (%)")
                st.plotly_chart(fig_growth, use_container_width=True)
        
        with col2:
            # Failure rate trends
            failure_rates = self._get_failure_rate_trends()
            
            if failure_rates:
                fig_failure = px.area(
                    failure_rates,
                    x='month',
                    y='failure_rate',
                    color='equipment_type',
                    title="Failure Rate Trends"
                )
                fig_failure.update_layout(yaxis_title="Failures per 1000 hours")
                st.plotly_chart(fig_failure, use_container_width=True)
        
        # Weibull analysis
        st.markdown("**Weibull Analysis Results**")
        weibull_data = self._get_weibull_analysis_data()
        
        if weibull_data:
            df_weibull = pd.DataFrame(weibull_data)
            st.dataframe(
                df_weibull,
                column_config={
                    "equipment_type": "Equipment Type",
                    "beta": "Shape Parameter (β)",
                    "eta": "Scale Parameter (η)",
                    "characteristic_life": "Characteristic Life (hrs)",
                    "b10_life": "B10 Life (hrs)"
                },
                use_container_width=True
            )
    
    def _render_cost_optimization_analytics(self):
        """Render cost optimization analytics"""
        st.subheader("💡 Cost Optimization Analytics")
        
        # ROI analysis
        roi_analysis = self._get_roi_analysis()
        
        if roi_analysis:
            col1, col2 = st.columns(2)
            
            with col1:
                fig_roi = px.bar(
                    roi_analysis,
                    x='optimization_type',
                    y='roi_percentage',
                    title="ROI by Optimization Type"
                )
                fig_roi.update_layout(yaxis_title="ROI %")
                st.plotly_chart(fig_roi, use_container_width=True)
            
            with col2:
                fig_payback = px.scatter(
                    roi_analysis,
                    x='investment_required',
                    y='annual_savings',
                    size='roi_percentage',
                    color='optimization_type',
                    title="Investment vs Annual Savings"
                )
                st.plotly_chart(fig_payback, use_container_width=True)
    
    def _render_predictive_analytics(self):
        """Render predictive analytics section"""
        st.subheader("🔮 Predictive Analytics")
        
        # Failure predictions
        failure_predictions = self._get_failure_predictions()
        
        if failure_predictions:
            st.markdown("**Equipment Failure Predictions**")
            
            df_predictions = pd.DataFrame(failure_predictions)
            df_predictions['risk_level'] = df_predictions['failure_probability'].apply(
                lambda x: 'High' if x > 0.7 else 'Medium' if x > 0.4 else 'Low'
            )
            
            fig_pred = px.scatter(
                df_predictions,
                x='days_to_failure',
                y='failure_probability', 
                color='risk_level',
                size='maintenance_cost_impact',
                hover_name='equipment_tag',
                title="Failure Probability vs Time to Failure",
                color_discrete_map={
                    'High': '#DC143C',
                    'Medium': '#FF8C00',
                    'Low': '#2E8B57'
                }
            )
            st.plotly_chart(fig_pred, use_container_width=True)
            
            # High risk equipment table
            high_risk = df_predictions[df_predictions['risk_level'] == 'High']
            if not high_risk.empty:
                st.markdown("**High Risk Equipment**")
                st.dataframe(
                    high_risk[['equipment_tag', 'equipment_type', 'failure_probability', 'days_to_failure']],
                    use_container_width=True
                )
    
    def _render_benchmarking_analytics(self):
        """Render benchmarking analytics"""
        st.subheader("📊 Industry Benchmarking")
        
        # Industry comparison
        benchmark_data = self._get_industry_benchmark_data()
        
        if benchmark_data:
            col1, col2 = st.columns(2)
            
            with col1:
                fig_bench = px.bar(
                    benchmark_data,
                    x='metric',
                    y=['your_performance', 'industry_average', 'industry_best'],
                    title="Performance vs Industry Benchmarks",
                    barmode='group'
                )
                st.plotly_chart(fig_bench, use_container_width=True)
            
            with col2:
                # Performance gaps
                gaps = []
                for item in benchmark_data:
                    gap = item['industry_best'] - item['your_performance']
                    gaps.append({
                        'metric': item['metric'],
                        'gap': gap,
                        'improvement_potential': f"{(gap/item['industry_best']*100):.1f}%"
                    })
                
                st.markdown("**Improvement Opportunities**")
                st.dataframe(pd.DataFrame(gaps), use_container_width=True)
    
    # Data retrieval methods
    def _get_kpi_data(self) -> Dict[str, Any]:
        """Get KPI data from database"""
        try:
            # Total equipment
            total_eq = self.db_manager.fetch_data("SELECT COUNT(*) as count FROM equipment")
            total_equipment = total_eq[0]['count'] if total_eq else 0
            
            # Active equipment
            active_eq = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM equipment WHERE status = 'Active'"
            )
            active_equipment = active_eq[0]['count'] if active_eq else 0
            
            # Maintenance cost MTD
            mtd_cost = self.db_manager.fetch_data("""
                SELECT COALESCE(SUM(cost), 0) as total_cost 
                FROM maintenance_records 
                WHERE date_performed >= DATE_TRUNC('month', CURRENT_DATE)
            """)
            maintenance_cost_mtd = mtd_cost[0]['total_cost'] if mtd_cost else 0
            
            # Critical alerts (simulated)
            return {
                'total_equipment': total_equipment,
                'active_equipment': active_equipment,
                'availability_delta': 2.3,
                'mtbf': 2850,
                'mtbf_delta': 150,
                'maintenance_cost_mtd': float(maintenance_cost_mtd),
                'cost_savings': 15000,
                'critical_alerts': 3,
                'alerts_resolved': 2,
                'maintenance_efficiency': 87.5,
                'efficiency_improvement': 3.2
            }
        except Exception as e:
            st.error(f"Error getting KPI data: {str(e)}")
            return {}
    
    def _get_equipment_status_data(self) -> List[Dict]:
        """Get equipment status distribution"""
        try:
            query = """
            SELECT status, COUNT(*) as count 
            FROM equipment 
            GROUP BY status
            ORDER BY count DESC
            """
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _get_equipment_criticality_data(self) -> List[Dict]:
        """Get equipment criticality distribution"""
        try:
            query = """
            SELECT ca.criticality_ranking, COUNT(*) as count
            FROM equipment e
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            WHERE ca.criticality_ranking IS NOT NULL
            GROUP BY ca.criticality_ranking
            ORDER BY count DESC
            """
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _get_equipment_performance_data(self) -> List[Dict]:
        """Get equipment performance summary"""
        try:
            query = """
            SELECT 
                e.tag_number,
                e.equipment_type,
                ca.criticality_ranking,
                COALESCE(SUM(mr.cost), 0) as maintenance_cost_ytd,
                COUNT(mr.id) as maintenance_events,
                AVG(CASE WHEN mr.downtime_hours > 0 THEN mr.downtime_hours ELSE NULL END) as avg_downtime
            FROM equipment e
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            LEFT JOIN maintenance_records mr ON e.id = mr.equipment_id 
                AND mr.date_performed >= DATE_TRUNC('year', CURRENT_DATE)
            GROUP BY e.id, e.tag_number, e.equipment_type, ca.criticality_ranking
            ORDER BY maintenance_cost_ytd DESC
            LIMIT 10
            """
            
            results = self.db_manager.fetch_data(query)
            
            # Calculate simulated availability and MTBF
            for result in results:
                result['availability'] = 95.0 - (result['maintenance_events'] * 0.5)  # Simulated
                result['mtbf'] = 2000 + (500 * (5 - result['maintenance_events']))  # Simulated
            
            return results
        except Exception:
            return []
    
    def _get_maintenance_trend_data(self) -> List[Dict]:
        """Get maintenance trend data"""
        try:
            query = """
            SELECT 
                date_performed as date,
                maintenance_type,
                cost,
                downtime_hours
            FROM maintenance_records
            WHERE date_performed >= CURRENT_DATE - INTERVAL '12 months'
            ORDER BY date_performed
            """
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _calculate_mtbf_trend(self, df_trends: pd.DataFrame) -> pd.DataFrame:
        """Calculate MTBF trend from maintenance data"""
        try:
            # Group by month and calculate MTBF
            monthly_data = df_trends.groupby(df_trends['date'].dt.to_period('M')).agg({
                'maintenance_type': 'count'
            }).reset_index()
            
            # Simulate MTBF calculation (in real implementation, this would be more complex)
            monthly_data['mtbf'] = 3000 - (monthly_data['maintenance_type'] * 50)
            monthly_data['month'] = monthly_data['date'].astype(str)
            
            return monthly_data[['month', 'mtbf']]
        except Exception:
            return pd.DataFrame({'month': [], 'mtbf': []})
    
    def _get_critical_alerts(self) -> List[Dict]:
        """Get critical alerts and notifications"""
        try:
            # In real implementation, this would query an alerts table
            return [
                {
                    'type': 'Critical',
                    'title': 'High Vibration Detected - P-001',
                    'description': 'Centrifugal pump showing elevated vibration levels',
                    'timestamp': '2 hours ago'
                },
                {
                    'type': 'Warning', 
                    'title': 'PM Overdue - C-003',
                    'description': 'Preventive maintenance is 5 days overdue',
                    'timestamp': '1 day ago'
                },
                {
                    'type': 'Info',
                    'title': 'FMEA Analysis Complete',
                    'description': 'FMEA for Heat Exchanger HE-001 completed',
                    'timestamp': '3 hours ago'
                }
            ]
        except Exception:
            return []
    
    def _get_recent_activities(self) -> List[Dict]:
        """Get recent system activities"""
        try:
            activities = []
            
            # Get recent FMEAs
            fmeas = self.db_manager.fetch_data("""
                SELECT 'FMEA' as type, title as description, analysis_date as timestamp, analyst as user
                FROM fmeas 
                ORDER BY analysis_date DESC 
                LIMIT 3
            """)
            activities.extend(fmeas)
            
            # Get recent RCAs
            rcas = self.db_manager.fetch_data("""
                SELECT 'RCA' as type, 
                       CONCAT('Root cause analysis for incident on ', incident_date) as description,
                       created_at as timestamp, analyst as user
                FROM root_cause_analyses 
                ORDER BY created_at DESC 
                LIMIT 3
            """)
            activities.extend(rcas)
            
            # Get recent maintenance
            maintenance = self.db_manager.fetch_data("""
                SELECT 'Maintenance' as type,
                       CONCAT(maintenance_type, ' maintenance completed') as description,
                       date_performed as timestamp, technician as user
                FROM maintenance_records 
                ORDER BY date_performed DESC 
                LIMIT 2
            """)
            activities.extend(maintenance)
            
            # Sort all activities by timestamp
            activities.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            return activities[:8]
        except Exception:
            return []
    
    def _get_failure_modes_distribution(self) -> List[Dict]:
        """Get failure modes distribution"""
        try:
            # This would query failure mode occurrences
            return [
                {'category': 'Mechanical', 'failure_mode': 'Bearing Failure', 'count': 25},
                {'category': 'Mechanical', 'failure_mode': 'Seal Leakage', 'count': 18},
                {'category': 'Electrical', 'failure_mode': 'Motor Failure', 'count': 12},
                {'category': 'Process', 'failure_mode': 'Fouling', 'count': 15},
                {'category': 'Control', 'failure_mode': 'Sensor Drift', 'count': 8}
            ]
        except Exception:
            return []
    
    def _get_top_failure_causes(self) -> List[Dict]:
        """Get top failure causes"""
        try:
            return [
                {'cause': 'Inadequate Lubrication', 'count': 35},
                {'cause': 'Normal Wear', 'count': 28},
                {'cause': 'Process Upset', 'count': 22},
                {'cause': 'Installation Error', 'count': 18},
                {'cause': 'Design Deficiency', 'count': 15}
            ]
        except Exception:
            return []
    
    def _get_equipment_reliability_matrix(self) -> List[Dict]:
        """Get equipment reliability matrix data"""
        try:
            query = """
            SELECT 
                e.tag_number as equipment_tag,
                e.equipment_type,
                ca.criticality_ranking,
                COALESCE(SUM(mr.cost), 0) as maintenance_cost
            FROM equipment e
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            LEFT JOIN maintenance_records mr ON e.id = mr.equipment_id
            GROUP BY e.id, e.tag_number, e.equipment_type, ca.criticality_ranking
            LIMIT 20
            """
            
            results = self.db_manager.fetch_data(query)
            
            # Add simulated MTBF and availability
            for result in results:
                result['mtbf'] = np.random.normal(2500, 500)  # Simulated MTBF
                result['availability'] = np.random.normal(92, 5)  # Simulated availability
                result['maintenance_cost'] = float(result['maintenance_cost'])
            
            return results
        except Exception:
            return []
    
    def _get_cost_breakdown(self) -> List[Dict]:
        """Get maintenance cost breakdown"""
        try:
            query = """
            SELECT 
                maintenance_type as category,
                SUM(cost) as cost
            FROM maintenance_records
            WHERE date_performed >= CURRENT_DATE - INTERVAL '12 months'
            GROUP BY maintenance_type
            """
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _get_cost_trends_by_type(self) -> List[Dict]:
        """Get cost trends by equipment type"""
        try:
            query = """
            SELECT 
                DATE_TRUNC('month', mr.date_performed) as month,
                e.equipment_type,
                SUM(mr.cost) as cost
            FROM maintenance_records mr
            JOIN equipment e ON mr.equipment_id = e.id
            WHERE mr.date_performed >= CURRENT_DATE - INTERVAL '12 months'
            GROUP BY month, e.equipment_type
            ORDER BY month, e.equipment_type
            """
            
            results = self.db_manager.fetch_data(query)
            
            # Format month for display
            for result in results:
                result['month'] = result['month'].strftime('%Y-%m') if result['month'] else ''
            
            return results
        except Exception:
            return []
    
    def _get_cost_optimization_opportunities(self) -> List[Dict]:
        """Get cost optimization opportunities"""
        try:
            return [
                {
                    'opportunity': 'PM Interval Optimization',
                    'equipment_count': 25,
                    'potential_savings': 125000,
                    'implementation_effort': 'Medium',
                    'priority': 'High'
                },
                {
                    'opportunity': 'Predictive Maintenance Implementation', 
                    'equipment_count': 15,
                    'potential_savings': 85000,
                    'implementation_effort': 'High',
                    'priority': 'Medium'
                },
                {
                    'opportunity': 'Inventory Optimization',
                    'equipment_count': 50,
                    'potential_savings': 45000,
                    'implementation_effort': 'Low',
                    'priority': 'High'
                }
            ]
        except Exception:
            return []
    
    def _get_equipment_types(self) -> List[str]:
        """Get unique equipment types"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT equipment_type FROM equipment ORDER BY equipment_type"
            )
            return [row['equipment_type'] for row in result]
        except Exception:
            return []
    
    def _get_locations(self) -> List[str]:
        """Get unique locations"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT location FROM equipment WHERE location IS NOT NULL ORDER BY location"
            )
            return [row['location'] for row in result]
        except Exception:
            return []
    
    def _get_reliability_growth_data(self) -> List[Dict]:
        """Get reliability growth data"""
        try:
            # Simulated reliability growth data
            months = pd.date_range(start='2023-01-01', end='2024-01-01', freq='M')
            equipment_types = ['Pump', 'Compressor', 'Heat Exchanger']
            
            data = []
            for eq_type in equipment_types:
                base_reliability = np.random.uniform(85, 95)
                for i, month in enumerate(months):
                    reliability = base_reliability + (i * 0.5) + np.random.normal(0, 1)
                    data.append({
                        'month': month.strftime('%Y-%m'),
                        'equipment_type': eq_type,
                        'reliability': max(80, min(99, reliability))
                    })
            
            return data
        except Exception:
            return []
    
    def _get_failure_rate_trends(self) -> List[Dict]:
        """Get failure rate trends"""
        try:
            # Simulated failure rate data
            months = pd.date_range(start='2023-01-01', end='2024-01-01', freq='M')
            equipment_types = ['Pump', 'Compressor', 'Heat Exchanger']
            
            data = []
            for eq_type in equipment_types:
                base_rate = np.random.uniform(0.5, 2.0)
                for i, month in enumerate(months):
                    rate = base_rate * (1 - i * 0.02) + np.random.normal(0, 0.1)
                    data.append({
                        'month': month.strftime('%Y-%m'),
                        'equipment_type': eq_type,
                        'failure_rate': max(0, rate)
                    })
            
            return data
        except Exception:
            return []
    
    def _get_weibull_analysis_data(self) -> List[Dict]:
        """Get Weibull analysis results"""
        try:
            return [
                {
                    'equipment_type': 'Centrifugal Pump',
                    'beta': 2.1,
                    'eta': 8760,
                    'characteristic_life': 8760,
                    'b10_life': 3500
                },
                {
                    'equipment_type': 'Compressor',
                    'beta': 1.8,
                    'eta': 12000,
                    'characteristic_life': 12000,
                    'b10_life': 5200
                },
                {
                    'equipment_type': 'Heat Exchanger',
                    'beta': 3.2,
                    'eta': 15000,
                    'characteristic_life': 15000,
                    'b10_life': 8500
                }
            ]
        except Exception:
            return []
    
    def _get_roi_analysis(self) -> List[Dict]:
        """Get ROI analysis data"""
        try:
            return [
                {
                    'optimization_type': 'PM Optimization',
                    'investment_required': 50000,
                    'annual_savings': 125000,
                    'roi_percentage': 150
                },
                {
                    'optimization_type': 'Predictive Maintenance',
                    'investment_required': 100000,
                    'annual_savings': 180000,
                    'roi_percentage': 80
                },
                {
                    'optimization_type': 'Inventory Optimization',
                    'investment_required': 25000,
                    'annual_savings': 45000,
                    'roi_percentage': 80
                }
            ]
        except Exception:
            return []
    
    def _get_failure_predictions(self) -> List[Dict]:
        """Get failure predictions"""
        try:
            # Simulated failure predictions
            equipment_tags = ['P-001', 'P-002', 'C-001', 'HE-001', 'GT-001']
            equipment_types = ['Pump', 'Pump', 'Compressor', 'Heat Exchanger', 'Gas Turbine']
            
            predictions = []
            for tag, eq_type in zip(equipment_tags, equipment_types):
                predictions.append({
                    'equipment_tag': tag,
                    'equipment_type': eq_type,
                    'failure_probability': np.random.uniform(0.1, 0.9),
                    'days_to_failure': np.random.randint(10, 365),
                    'maintenance_cost_impact': np.random.randint(5000, 50000)
                })
            
            return predictions
        except Exception:
            return []
    
    def _get_industry_benchmark_data(self) -> List[Dict]:
        """Get industry benchmark data"""
        try:
            return [
                {
                    'metric': 'Equipment Availability (%)',
                    'your_performance': 87.5,
                    'industry_average': 91.2,
                    'industry_best': 96.8
                },
                {
                    'metric': 'MTBF (hours)',
                    'your_performance': 2850,
                    'industry_average': 3200,
                    'industry_best': 4500
                },
                {
                    'metric': 'Maintenance Cost per Asset ($)',
                    'your_performance': 12500,
                    'industry_average': 9800,
                    'industry_best': 7200
                },
                {
                    'metric': 'PM Compliance (%)',
                    'your_performance': 82.3,
                    'industry_average': 88.5,
                    'industry_best': 94.7
                }
            ]
        except Exception:
            return []
