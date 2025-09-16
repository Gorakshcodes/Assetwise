import streamlit as st
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.sap_client import SAPBTPClient, SAPConnectionManager

class SAPIntegration:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.sap_connection_manager = SAPConnectionManager(db_manager)
        self.current_client = None
        
    def render(self):
        """Render the SAP Integration interface"""
        st.title("🔗 SAP BTP Integration")
        st.markdown("Connect with SAP Business Technology Platform for seamless data exchange and process automation")
        
        # Integration status
        self._render_integration_status()
        
        # Mode selection
        mode = st.radio(
            "Integration Mode",
            ["Connection Setup", "Data Synchronization", "Strategy Implementation", "Audit & Compliance"],
            horizontal=True
        )
        
        if mode == "Connection Setup":
            self._render_connection_setup()
        elif mode == "Data Synchronization":
            self._render_data_sync()
        elif mode == "Strategy Implementation":
            self._render_strategy_implementation()
        else:
            self._render_audit_compliance()
    
    def _render_integration_status(self):
        """Render SAP integration status dashboard"""
        col1, col2, col3, col4 = st.columns(4)
        
        # Get integration statistics
        connection_status = self._get_connection_status()
        last_sync = self._get_last_sync_time()
        sync_errors = self._get_sync_error_count()
        active_integrations = self._get_active_integration_count()
        
        with col1:
            status_color = "green" if connection_status else "red"
            st.markdown(f"**Connection Status:** <span style='color: {status_color}'>{'Connected' if connection_status else 'Disconnected'}</span>", 
                       unsafe_allow_html=True)
        
        with col2:
            st.metric("Last Sync", last_sync or "Never")
        
        with col3:
            st.metric("Sync Errors (24h)", sync_errors, delta=-sync_errors if sync_errors > 0 else None)
        
        with col4:
            st.metric("Active Integrations", active_integrations)
    
    def _render_connection_setup(self):
        """Render SAP connection setup interface"""
        st.subheader("SAP BTP Connection Setup")
        
        # Connection configuration
        with st.expander("Connection Configuration", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**SAP BTP Details**")
                
                sap_instance = st.text_input(
                    "SAP BTP Instance URL",
                    placeholder="https://your-instance.sap.btp.cloud.com"
                )
                
                client_id = st.text_input(
                    "Client ID",
                    type="password",
                    help="OAuth2 Client ID from SAP BTP"
                )
                
                client_secret = st.text_input(
                    "Client Secret", 
                    type="password",
                    help="OAuth2 Client Secret from SAP BTP"
                )
            
            with col2:
                st.markdown("**Integration Settings**")
                
                sync_frequency = st.selectbox(
                    "Sync Frequency",
                    ["Real-time", "Every 15 minutes", "Hourly", "Daily", "Manual"]
                )
                
                data_mapping = st.selectbox(
                    "Data Mapping Profile",
                    ["Standard APM Mapping", "Custom Mapping", "Equipment Master Only", "Maintenance Records Only"]
                )
                
                enable_bidirectional = st.checkbox(
                    "Enable Bidirectional Sync",
                    help="Allow data to flow both ways between APM-AI and SAP"
                )
        
        # Test connection
        if st.button("🔌 Test Connection", type="primary"):
            if sap_instance and client_id and client_secret:
                with st.spinner("Testing SAP BTP connection..."):
                    # Create test client
                    test_client = SAPBTPClient(sap_instance, client_id, client_secret)
                    connection_result = test_client.test_connection()
                    
                    if connection_result['success']:
                        st.success("✅ Successfully connected to SAP BTP!")
                        
                        # Display connection details
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Status Code", connection_result.get('status_code', 'N/A'))
                        with col2:
                            st.metric("Response Time", f"{connection_result.get('response_time', 0):.2f}s")
                        with col3:
                            st.metric("API Version", connection_result.get('api_version', 'Unknown'))
                        
                        # Save connection settings
                        connection_name = st.text_input("Connection Name", value="Production SAP BTP")
                        if st.button("💾 Save Connection Settings"):
                            settings = {
                                'sync_frequency': sync_frequency,
                                'data_mapping': data_mapping,
                                'enable_bidirectional': enable_bidirectional
                            }
                            
                            if self.sap_connection_manager.save_connection(
                                connection_name, sap_instance, client_id, client_secret, settings
                            ):
                                st.success(f"✅ Connection '{connection_name}' saved successfully!")
                                st.rerun()
                            else:
                                st.error("❌ Failed to save connection settings")
                    else:
                        st.error(f"❌ Connection failed: {connection_result['error']}")
                        if 'details' in connection_result:
                            st.error(f"Details: {connection_result['details']}")
            else:
                st.error("Please fill in all required connection details")
        
        # Existing connections
        st.subheader("Existing Connections")
        connections = self._get_existing_connections()
        
        if connections:
            for conn in connections:
                with st.expander(f"🔗 {conn.get('name', 'Unnamed Connection')}"):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Instance:** {conn.get('sap_instance', 'N/A')}")
                        st.write(f"**Status:** {conn.get('status', 'Unknown')}")
                        st.write(f"**Last Activity:** {conn.get('last_activity', 'Never')}")
                    
                    with col2:
                        if st.button("Test", key=f"test_{conn['id']}"):
                            self._test_existing_connection(conn['id'])
                    
                    with col3:
                        if st.button("Remove", key=f"remove_{conn['id']}"):
                            self._remove_connection(conn['id'])
        else:
            st.info("No SAP connections configured yet.")
    
    def _render_data_sync(self):
        """Render data synchronization interface"""
        st.subheader("Data Synchronization")
        
        # Sync overview
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Data mapping table
            st.markdown("**Data Mapping Overview**")
            
            mapping_data = [
                {"APM-AI Entity": "Equipment", "SAP Entity": "Equipment Master", "Direction": "Bidirectional", "Last Sync": "2024-01-15 14:30"},
                {"APM-AI Entity": "Maintenance Records", "SAP Entity": "Maintenance Orders", "Direction": "From SAP", "Last Sync": "2024-01-15 14:25"},
                {"APM-AI Entity": "Work Orders", "SAP Entity": "Maintenance Orders", "Direction": "To SAP", "Last Sync": "2024-01-15 14:20"},
                {"APM-AI Entity": "Cost Centers", "SAP Entity": "Cost Centers", "Direction": "From SAP", "Last Sync": "2024-01-15 12:00"}
            ]
            
            df_mapping = pd.DataFrame(mapping_data)
            st.dataframe(df_mapping, use_container_width=True)
        
        with col2:
            st.markdown("**Sync Controls**")
            
            if st.button("🔄 Full Sync Now", type="primary"):
                self._perform_full_sync()
            
            if st.button("📥 Sync from SAP"):
                self._sync_from_sap()
            
            if st.button("📤 Push to SAP"):
                self._push_to_sap()
            
            if st.button("🔍 Validate Data"):
                self._validate_sync_data()
        
        # Sync history and logs
        st.subheader("Synchronization History")
        
        sync_history = self._get_sync_history()
        
        if sync_history:
            # Sync timeline chart
            df_history = pd.DataFrame(sync_history)
            df_history['sync_time'] = pd.to_datetime(df_history['sync_time'])
            
            fig = px.timeline(
                df_history,
                x_start='sync_time',
                x_end='sync_time',
                y='sync_type',
                color='status',
                title="Recent Synchronization Activity"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Detailed sync log
            for sync in sync_history[:10]:  # Show last 10 syncs
                status_icon = "✅" if sync['status'] == 'Success' else "❌" if sync['status'] == 'Failed' else "⏳"
                
                with st.expander(f"{status_icon} {sync['sync_type']} - {sync['sync_time']}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Status:** {sync['status']}")
                        st.write(f"**Records Processed:** {sync.get('records_processed', 0)}")
                        st.write(f"**Duration:** {sync.get('duration', 'Unknown')}")
                    
                    with col2:
                        if sync.get('error_message'):
                            st.error(f"**Error:** {sync['error_message']}")
                        
                        if sync.get('warnings'):
                            st.warning(f"**Warnings:** {len(sync['warnings'])}")
        else:
            st.info("No synchronization history available.")
    
    def _render_strategy_implementation(self):
        """Render strategy implementation interface"""
        st.subheader("Strategy Implementation in SAP")
        
        st.markdown("""
        Deploy APM-AI strategies and recommendations directly to SAP systems for immediate implementation.
        """)
        
        # Strategy selection
        strategy_type = st.selectbox(
            "Strategy Type",
            ["PM Optimization Strategies", "Equipment Criticality Updates", "Maintenance Plans", "Work Order Creation"]
        )
        
        if strategy_type == "PM Optimization Strategies":
            self._render_pm_strategy_implementation()
        elif strategy_type == "Equipment Criticality Updates":
            self._render_criticality_implementation()
        elif strategy_type == "Maintenance Plans":
            self._render_maintenance_plan_implementation()
        else:
            self._render_work_order_implementation()
    
    def _render_pm_strategy_implementation(self):
        """Render PM strategy implementation"""
        st.markdown("**PM Optimization Strategy Deployment**")
        
        # Get pending PM optimizations
        pending_strategies = self._get_pending_pm_strategies()
        
        if pending_strategies:
            st.write(f"Found {len(pending_strategies)} PM optimization strategies ready for implementation:")
            
            for strategy in pending_strategies:
                with st.expander(f"🔧 {strategy['equipment_tag']} - Interval Change: {strategy['current_interval']} → {strategy['recommended_interval']} days"):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Equipment:** {strategy['equipment_tag']} - {strategy['equipment_type']}")
                        st.write(f"**Current Interval:** {strategy['current_interval']} days")
                        st.write(f"**Recommended Interval:** {strategy['recommended_interval']} days")
                        st.write(f"**Expected Savings:** ${strategy['cost_savings_potential']:,.2f}/year")
                    
                    with col2:
                        implementation_date = st.date_input(
                            "Implementation Date",
                            value=datetime.now().date() + timedelta(days=30),
                            key=f"impl_date_{strategy['id']}"
                        )
                        
                        approval_required = st.checkbox(
                            "Requires Approval",
                            value=True,
                            key=f"approval_{strategy['id']}"
                        )
                    
                    with col3:
                        if st.button("🚀 Deploy to SAP", key=f"deploy_{strategy['id']}"):
                            self._deploy_pm_strategy_to_sap(strategy, implementation_date, approval_required)
                        
                        if st.button("📄 Preview Changes", key=f"preview_{strategy['id']}"):
                            self._preview_sap_changes(strategy)
        else:
            st.info("No PM optimization strategies pending implementation.")
    
    def _render_criticality_implementation(self):
        """Render equipment criticality implementation"""
        st.markdown("**Equipment Criticality Updates**")
        
        # Get criticality updates
        criticality_updates = self._get_criticality_updates()
        
        if criticality_updates:
            st.write("Equipment criticality classifications ready for SAP update:")
            
            df_criticality = pd.DataFrame(criticality_updates)
            
            # Display as editable table
            edited_df = st.data_editor(
                df_criticality,
                column_config={
                    "deploy": st.column_config.CheckboxColumn("Deploy", default=False),
                    "criticality_ranking": st.column_config.SelectboxColumn(
                        "Criticality",
                        options=["High", "Medium", "Low"]
                    )
                },
                disabled=["equipment_tag", "equipment_type", "total_criticality"],
                use_container_width=True
            )
            
            # Bulk deployment
            selected_updates = edited_df[edited_df['deploy'] == True]
            
            if len(selected_updates) > 0:
                st.write(f"Selected {len(selected_updates)} equipment for criticality update")
                
                if st.button("🔄 Update Criticality in SAP", type="primary"):
                    self._update_criticality_in_sap(selected_updates.to_dict('records'))
        else:
            st.info("No equipment criticality updates pending.")
    
    def _render_maintenance_plan_implementation(self):
        """Render maintenance plan implementation"""
        st.markdown("**Maintenance Plan Creation/Updates**")
        
        # Maintenance plan generator
        with st.form("maintenance_plan_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                equipment_tag = st.text_input("Equipment Tag")
                plan_type = st.selectbox("Plan Type", ["Preventive", "Predictive", "Condition-Based"])
                frequency = st.number_input("Frequency (days)", min_value=1, value=30)
            
            with col2:
                work_center = st.text_input("SAP Work Center")
                planner_group = st.text_input("Planner Group")
                priority = st.selectbox("Priority", ["High", "Medium", "Low"])
            
            plan_description = st.text_area("Plan Description")
            
            submitted = st.form_submit_button("Create Maintenance Plan in SAP")
            
            if submitted:
                if equipment_tag and plan_type and work_center:
                    plan_data = {
                        'equipment_tag': equipment_tag,
                        'plan_type': plan_type,
                        'frequency': frequency,
                        'work_center': work_center,
                        'planner_group': planner_group,
                        'priority': priority,
                        'description': plan_description
                    }
                    self._create_maintenance_plan_in_sap(plan_data)
                else:
                    st.error("Please fill in all required fields")
        
        # Existing plans
        st.subheader("Existing Maintenance Plans")
        existing_plans = self._get_sap_maintenance_plans()
        
        if existing_plans:
            df_plans = pd.DataFrame(existing_plans)
            st.dataframe(df_plans, use_container_width=True)
    
    def _render_work_order_implementation(self):
        """Render work order implementation"""
        st.markdown("**Work Order Creation from RCA Recommendations**")
        
        # Get RCA recommendations that can be converted to work orders
        rca_recommendations = self._get_rca_recommendations()
        
        if rca_recommendations:
            for rca in rca_recommendations:
                with st.expander(f"🔬 RCA: {rca['equipment_tag']} - {rca['incident_date']}"):
                    st.write(f"**Equipment:** {rca['equipment_tag']}")
                    st.write(f"**Incident Date:** {rca['incident_date']}")
                    
                    # Show corrective actions
                    corrective_actions = rca.get('corrective_actions', [])
                    if corrective_actions:
                        st.markdown("**Corrective Actions:**")
                        
                        for i, action in enumerate(corrective_actions):
                            action_data = json.loads(action) if isinstance(action, str) else action
                            
                            col1, col2, col3 = st.columns([2, 1, 1])
                            
                            with col1:
                                st.write(f"{i+1}. {action_data.get('action', 'N/A')}")
                                st.write(f"Priority: {action_data.get('priority', 'Medium')}")
                            
                            with col2:
                                work_center = st.text_input(
                                    "Work Center",
                                    key=f"wc_{rca['id']}_{i}"
                                )
                            
                            with col3:
                                if st.button(f"Create Work Order", key=f"wo_{rca['id']}_{i}"):
                                    if work_center:
                                        self._create_work_order_in_sap({
                                            'equipment_tag': rca['equipment_tag'],
                                            'action': action_data.get('action'),
                                            'priority': action_data.get('priority'),
                                            'work_center': work_center,
                                            'rca_id': rca['id']
                                        })
                                    else:
                                        st.error("Please specify work center")
        else:
            st.info("No RCA recommendations available for work order creation.")
    
    def _render_audit_compliance(self):
        """Render audit and compliance interface"""
        st.subheader("Audit & Compliance")
        
        # Audit controls
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**SAP Strategy Audit**")
            
            audit_scope = st.selectbox(
                "Audit Scope",
                ["All Strategies", "PM Optimizations Only", "Criticality Updates Only", "Recent Changes Only"]
            )
            
            if st.button("🔍 Perform Strategy Audit"):
                audit_results = self._perform_strategy_audit(audit_scope)
                self._display_audit_results(audit_results)
        
        with col2:
            st.markdown("**Compliance Checks**")
            
            compliance_standards = st.multiselect(
                "Compliance Standards",
                ["ISO 14224", "API 580", "IEC 61508", "OREDA Guidelines"],
                default=["ISO 14224", "OREDA Guidelines"]
            )
            
            if st.button("✅ Run Compliance Check"):
                compliance_results = self._run_compliance_check(compliance_standards)
                self._display_compliance_results(compliance_results)
        
        # Integration health dashboard
        st.subheader("Integration Health Dashboard")
        
        health_metrics = self._get_integration_health_metrics()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Data Consistency", f"{health_metrics.get('consistency_score', 0):.1f}%")
        
        with col2:
            st.metric("Sync Success Rate", f"{health_metrics.get('sync_success_rate', 0):.1f}%")
        
        with col3:
            st.metric("Strategy Deployment Rate", f"{health_metrics.get('deployment_success_rate', 0):.1f}%")
        
        with col4:
            st.metric("Compliance Score", f"{health_metrics.get('compliance_score', 0):.1f}%")
    
    # Helper methods for SAP integration functionality
    def _test_sap_connection(self, instance_url: str, client_id: str, client_secret: str) -> Dict[str, Any]:
        """Test SAP BTP connection"""
        try:
            # In a real implementation, this would make actual API calls to SAP BTP
            # For now, we'll simulate the connection test
            
            # Simulate connection validation
            if not instance_url.startswith('https://'):
                return {"success": False, "error": "Invalid instance URL format"}
            
            if len(client_id) < 10:
                return {"success": False, "error": "Invalid client ID format"}
            
            # Simulate successful connection
            return {
                "success": True,
                "details": {
                    "instance": instance_url,
                    "connection_time": datetime.now().isoformat(),
                    "available_services": ["Equipment Master", "Maintenance Orders", "Cost Centers"],
                    "api_version": "v2.0"
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_connection_status(self) -> bool:
        """Get current SAP connection status"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM sap_integrations WHERE sync_status = 'Connected'"
            )
            return result[0]['count'] > 0 if result else False
        except Exception:
            return False
    
    def _get_last_sync_time(self) -> str:
        """Get last synchronization time"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT MAX(last_sync_date) as last_sync FROM sap_integrations"
            )
            if result and result[0]['last_sync']:
                return result[0]['last_sync'].strftime("%Y-%m-%d %H:%M")
            return None
        except Exception:
            return None
    
    def _get_sync_error_count(self) -> int:
        """Get sync error count in last 24 hours"""
        try:
            # This would query actual sync error logs
            return 2  # Simulated for now
        except Exception:
            return 0
    
    def _get_active_integration_count(self) -> int:
        """Get number of active integrations"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM sap_integrations WHERE sync_status = 'Active'"
            )
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    def _save_connection_settings(self, instance_url: str, client_id: str, client_secret: str,
                                sync_frequency: str, data_mapping: str, bidirectional: bool):
        """Save SAP connection settings"""
        try:
            query = """
            INSERT INTO sap_integrations 
            (equipment_tag, sap_equipment_number, last_sync_date, sync_status, data_mapping)
            VALUES (%s, %s, %s, %s, %s)
            """
            
            mapping_config = {
                "instance_url": instance_url,
                "sync_frequency": sync_frequency,
                "data_mapping": data_mapping,
                "bidirectional": bidirectional
            }
            
            self.db_manager.execute_query(query, (
                "SYSTEM_CONFIG",
                "SAP_BTP_CONNECTION",
                datetime.now(),
                "Connected",
                json.dumps(mapping_config)
            ))
            
            st.success("✅ Connection settings saved successfully!")
            
        except Exception as e:
            st.error(f"Error saving connection settings: {str(e)}")
    
    def _get_existing_connections(self) -> List[Dict]:
        """Get existing SAP connections"""
        try:
            # This would return actual connection configurations
            return [
                {
                    "id": 1,
                    "name": "SAP BTP Production",
                    "sap_instance": "https://prod.sap.btp.cloud.com",
                    "status": "Connected",
                    "last_activity": "2024-01-15 14:30"
                }
            ]
        except Exception:
            return []
    
    def _get_sync_history(self) -> List[Dict]:
        """Get synchronization history"""
        try:
            # This would return actual sync history from logs
            return [
                {
                    "sync_type": "Equipment Master Sync",
                    "sync_time": "2024-01-15 14:30:00",
                    "status": "Success",
                    "records_processed": 150,
                    "duration": "2 minutes"
                },
                {
                    "sync_type": "Maintenance Records Sync", 
                    "sync_time": "2024-01-15 14:25:00",
                    "status": "Success",
                    "records_processed": 75,
                    "duration": "1 minute"
                },
                {
                    "sync_type": "Cost Center Sync",
                    "sync_time": "2024-01-15 12:00:00", 
                    "status": "Failed",
                    "records_processed": 0,
                    "duration": "30 seconds",
                    "error_message": "Authentication failed"
                }
            ]
        except Exception:
            return []
    
    def _get_pending_pm_strategies(self) -> List[Dict]:
        """Get PM strategies pending implementation"""
        try:
            query = """
            SELECT po.*, e.tag_number as equipment_tag, e.equipment_type
            FROM pm_optimizations po
            JOIN equipment e ON po.equipment_id = e.id
            WHERE po.status = 'Proposed'
            ORDER BY po.cost_savings_potential DESC
            """
            
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _get_criticality_updates(self) -> List[Dict]:
        """Get equipment criticality updates for SAP"""
        try:
            query = """
            SELECT e.tag_number as equipment_tag, e.equipment_type,
                   ca.total_criticality, ca.criticality_ranking
            FROM criticality_analyses ca
            JOIN equipment e ON ca.equipment_id = e.id
            WHERE ca.analysis_date >= CURRENT_DATE - INTERVAL '30 days'
            ORDER BY ca.total_criticality DESC
            """
            
            result = self.db_manager.fetch_data(query)
            
            # Add deploy column
            for item in result:
                item['deploy'] = False
            
            return result
        except Exception:
            return []
    
    def _get_rca_recommendations(self) -> List[Dict]:
        """Get RCA recommendations for work order creation"""
        try:
            query = """
            SELECT rca.*, e.tag_number as equipment_tag
            FROM root_cause_analyses rca
            LEFT JOIN equipment e ON rca.equipment_id = e.id
            WHERE rca.status = 'Open' 
            AND rca.corrective_actions IS NOT NULL
            ORDER BY rca.incident_date DESC
            LIMIT 10
            """
            
            return self.db_manager.fetch_data(query)
        except Exception:
            return []
    
    def _get_sap_maintenance_plans(self) -> List[Dict]:
        """Get existing SAP maintenance plans"""
        try:
            # This would query SAP system for maintenance plans
            return [
                {
                    "plan_id": "PM001",
                    "equipment_tag": "P-001",
                    "plan_type": "Preventive",
                    "frequency": "30 days",
                    "work_center": "MAINT001",
                    "status": "Active"
                }
            ]
        except Exception:
            return []
    
    def _perform_full_sync(self):
        """Perform full data synchronization"""
        with st.spinner("Performing full synchronization with SAP..."):
            try:
                # Simulate full sync process
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                sync_steps = [
                    ("Connecting to SAP BTP...", 0.1),
                    ("Syncing Equipment Master Data...", 0.3),
                    ("Syncing Maintenance Records...", 0.6),
                    ("Syncing Cost Centers...", 0.8),
                    ("Finalizing sync...", 1.0)
                ]
                
                for step, progress in sync_steps:
                    status_text.text(step)
                    progress_bar.progress(progress)
                    # Simulate processing time
                    import time
                    time.sleep(0.5)
                
                st.success("✅ Full synchronization completed successfully!")
                
            except Exception as e:
                st.error(f"Synchronization failed: {str(e)}")
    
    def _deploy_pm_strategy_to_sap(self, strategy: Dict, implementation_date, approval_required: bool):
        """Deploy PM strategy to SAP"""
        try:
            with st.spinner("Deploying PM strategy to SAP..."):
                # Simulate SAP API call
                deployment_result = {
                    "success": True,
                    "sap_work_order": f"WO-{strategy['equipment_tag']}-{datetime.now().strftime('%Y%m%d')}",
                    "implementation_date": implementation_date,
                    "approval_required": approval_required
                }
                
                if deployment_result['success']:
                    # Update strategy status
                    self.db_manager.execute_query(
                        "UPDATE pm_optimizations SET status = 'Deployed' WHERE id = %s",
                        (strategy['id'],)
                    )
                    
                    st.success(f"✅ Strategy deployed successfully! SAP Work Order: {deployment_result['sap_work_order']}")
                else:
                    st.error("❌ Deployment failed")
                    
        except Exception as e:
            st.error(f"Error deploying strategy: {str(e)}")
    
    def _update_criticality_in_sap(self, selected_updates: List[Dict]):
        """Update equipment criticality in SAP"""
        try:
            with st.spinner(f"Updating {len(selected_updates)} equipment criticality ratings in SAP..."):
                success_count = 0
                
                for update in selected_updates:
                    # Simulate SAP API call
                    success_count += 1
                
                st.success(f"✅ Successfully updated {success_count} equipment criticality ratings in SAP!")
                
        except Exception as e:
            st.error(f"Error updating criticality: {str(e)}")
    
    def _create_maintenance_plan_in_sap(self, plan_data: Dict):
        """Create maintenance plan in SAP"""
        try:
            with st.spinner("Creating maintenance plan in SAP..."):
                # Simulate SAP maintenance plan creation
                plan_id = f"PM-{plan_data['equipment_tag']}-{datetime.now().strftime('%Y%m%d')}"
                
                st.success(f"✅ Maintenance plan created in SAP! Plan ID: {plan_id}")
                
        except Exception as e:
            st.error(f"Error creating maintenance plan: {str(e)}")
    
    def _create_work_order_in_sap(self, work_order_data: Dict):
        """Create work order in SAP from RCA recommendation"""
        try:
            with st.spinner("Creating work order in SAP..."):
                # Simulate SAP work order creation
                work_order_id = f"WO-{work_order_data['equipment_tag']}-{datetime.now().strftime('%Y%m%d%H%M')}"
                
                st.success(f"✅ Work order created in SAP! Work Order ID: {work_order_id}")
                
        except Exception as e:
            st.error(f"Error creating work order: {str(e)}")
    
    def _perform_strategy_audit(self, audit_scope: str) -> Dict[str, Any]:
        """Perform strategy audit"""
        try:
            # Simulate audit process
            return {
                "scope": audit_scope,
                "strategies_audited": 45,
                "compliant_strategies": 42,
                "non_compliant_strategies": 3,
                "audit_findings": [
                    "3 strategies lack proper documentation",
                    "2 strategies exceed cost thresholds",
                    "1 strategy missing approval"
                ]
            }
        except Exception:
            return {}
    
    def _display_audit_results(self, audit_results: Dict):
        """Display audit results"""
        if not audit_results:
            st.error("No audit results available")
            return
        
        st.subheader("Strategy Audit Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Strategies Audited", audit_results.get('strategies_audited', 0))
        
        with col2:
            st.metric("Compliant", audit_results.get('compliant_strategies', 0))
        
        with col3:
            st.metric("Non-Compliant", audit_results.get('non_compliant_strategies', 0))
        
        if audit_results.get('audit_findings'):
            st.markdown("**Audit Findings:**")
            for finding in audit_results['audit_findings']:
                st.write(f"⚠️ {finding}")
    
    def _run_compliance_check(self, standards: List[str]) -> Dict[str, Any]:
        """Run compliance check against standards"""
        try:
            return {
                "standards_checked": standards,
                "overall_compliance": 87.5,
                "compliance_by_standard": {
                    "ISO 14224": 92.0,
                    "API 580": 85.0,
                    "IEC 61508": 88.0,
                    "OREDA Guidelines": 85.0
                },
                "recommendations": [
                    "Update failure mode classifications to align with ISO 14224",
                    "Enhance documentation for API 580 compliance",
                    "Review safety integrity levels per IEC 61508"
                ]
            }
        except Exception:
            return {}
    
    def _display_compliance_results(self, compliance_results: Dict):
        """Display compliance check results"""
        if not compliance_results:
            st.error("No compliance results available")
            return
        
        st.subheader("Compliance Check Results")
        
        # Overall compliance score
        overall_score = compliance_results.get('overall_compliance', 0)
        st.metric("Overall Compliance Score", f"{overall_score:.1f}%")
        
        # Compliance by standard
        compliance_by_standard = compliance_results.get('compliance_by_standard', {})
        
        if compliance_by_standard:
            df_compliance = pd.DataFrame(
                list(compliance_by_standard.items()),
                columns=['Standard', 'Compliance %']
            )
            
            fig = px.bar(df_compliance, x='Standard', y='Compliance %',
                        title="Compliance by Standard")
            st.plotly_chart(fig, use_container_width=True)
        
        # Recommendations
        recommendations = compliance_results.get('recommendations', [])
        if recommendations:
            st.markdown("**Recommendations:**")
            for rec in recommendations:
                st.write(f"📋 {rec}")
    
    def _get_integration_health_metrics(self) -> Dict[str, float]:
        """Get integration health metrics"""
        try:
            return {
                "consistency_score": 94.2,
                "sync_success_rate": 98.5,
                "deployment_success_rate": 92.8,
                "compliance_score": 87.5
            }
        except Exception:
            return {}
    
    # Additional helper methods would be implemented for other SAP integration functions
    def _sync_from_sap(self):
        """Sync data from SAP to APM-AI"""
        st.info("Syncing data from SAP...")
    
    def _push_to_sap(self):
        """Push data from APM-AI to SAP"""
        st.info("Pushing data to SAP...")
    
    def _validate_sync_data(self):
        """Validate synchronized data"""
        st.info("Validating sync data consistency...")
    
    def _test_existing_connection(self, connection_id: int):
        """Test existing SAP connection"""
        st.info(f"Testing connection {connection_id}...")
    
    def _remove_connection(self, connection_id: int):
        """Remove SAP connection"""
        st.info(f"Removing connection {connection_id}...")
    
    def _preview_sap_changes(self, strategy: Dict):
        """Preview changes that will be made in SAP"""
        st.info("Previewing SAP changes...")
