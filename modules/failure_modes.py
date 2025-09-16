import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Dict, List, Any

class FailureModeManager:
    def __init__(self, db_manager):
        self.db_manager = db_manager
    
    def render(self):
        """Render the failure mode library interface"""
        st.title("OREDA Failure Mode Library")
        
        # Search and filter section
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            search_term = st.text_input("Search failure modes", placeholder="Enter keywords...")
        
        with col2:
            categories = self._get_categories()
            selected_category = st.selectbox("Category", ["All"] + categories)
        
        with col3:
            if st.button("🔍 Search"):
                st.rerun()
        
        # Display failure modes
        failure_modes = self._get_failure_modes(search_term, selected_category)
        
        if failure_modes:
            # Summary stats
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Failure Modes", len(failure_modes))
            
            with col2:
                critical_count = len([fm for fm in failure_modes if fm.get('category') == 'Critical'])
                st.metric("Critical", critical_count)
            
            with col3:
                degraded_count = len([fm for fm in failure_modes if fm.get('category') == 'Degraded'])
                st.metric("Degraded", degraded_count)
            
            with col4:
                incipient_count = len([fm for fm in failure_modes if fm.get('category') == 'Incipient'])
                st.metric("Incipient", incipient_count)
            
            # Category distribution chart
            if len(failure_modes) > 0:
                df = pd.DataFrame(failure_modes)
                if 'category' in df.columns:
                    fig = px.pie(df, names='category', title="Failure Mode Distribution by Category")
                    st.plotly_chart(fig, use_container_width=True)
            
            # Detailed table
            st.subheader("Failure Mode Details")
            
            # Create expandable sections for each failure mode
            for idx, fm in enumerate(failure_modes):
                with st.expander(f"{fm.get('code', 'N/A')} - {fm.get('name', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Basic Information**")
                        st.write(f"**Code:** {fm.get('code', 'N/A')}")
                        st.write(f"**Category:** {fm.get('category', 'N/A')}")
                        st.write(f"**Description:** {fm.get('description', 'N/A')}")
                    
                    with col2:
                        st.write("**Technical Details**")
                        st.write(f"**Typical Causes:** {fm.get('typical_causes', 'N/A')}")
                        st.write(f"**Detection Methods:** {fm.get('detection_methods', 'N/A')}")
                    
                    # Equipment associations
                    equipment_count = self._get_equipment_count_for_failure_mode(fm['id'])
                    if equipment_count > 0:
                        st.info(f"This failure mode is associated with {equipment_count} equipment items")
        
        else:
            st.warning("No failure modes found matching your criteria.")
        
        # Add new failure mode section
        st.markdown("---")
        
        with st.expander("➕ Add Custom Failure Mode"):
            self._render_add_failure_mode_form()
    
    def _get_categories(self) -> List[str]:
        """Get unique failure mode categories"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT category FROM failure_modes WHERE category IS NOT NULL ORDER BY category"
            )
            return [row['category'] for row in result]
        except Exception as e:
            st.error(f"Error fetching categories: {str(e)}")
            return []
    
    def _get_failure_modes(self, search_term: str = "", category: str = "All") -> List[Dict]:
        """Get failure modes based on search criteria"""
        try:
            query = "SELECT * FROM failure_modes WHERE 1=1"
            params = []
            
            if search_term:
                query += " AND (name ILIKE %s OR description ILIKE %s OR code ILIKE %s)"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            if category != "All":
                query += " AND category = %s"
                params.append(category)
            
            query += " ORDER BY code"
            
            return self.db_manager.fetch_data(query, params)
            
        except Exception as e:
            st.error(f"Error fetching failure modes: {str(e)}")
            return []
    
    def _get_equipment_count_for_failure_mode(self, failure_mode_id: int) -> int:
        """Get count of equipment associated with a failure mode"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM equipment_failure_modes WHERE failure_mode_id = %s",
                (failure_mode_id,)
            )
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    def _render_add_failure_mode_form(self):
        """Render form to add custom failure modes"""
        with st.form("add_failure_mode"):
            col1, col2 = st.columns(2)
            
            with col1:
                code = st.text_input("Failure Mode Code*", placeholder="e.g., CUS001")
                name = st.text_input("Failure Mode Name*", placeholder="e.g., Custom Failure Mode")
                category = st.selectbox("Category*", ["Critical", "Degraded", "Incipient", "Unknown"])
            
            with col2:
                description = st.text_area("Description", placeholder="Detailed description of the failure mode")
                typical_causes = st.text_area("Typical Causes", placeholder="Common causes of this failure mode")
                detection_methods = st.text_area("Detection Methods", placeholder="How to detect this failure mode")
            
            submitted = st.form_submit_button("Add Failure Mode")
            
            if submitted:
                if code and name and category:
                    try:
                        # Check if code already exists
                        existing = self.db_manager.fetch_data(
                            "SELECT id FROM failure_modes WHERE code = %s", (code,)
                        )
                        
                        if existing:
                            st.error(f"Failure mode code '{code}' already exists!")
                        else:
                            # Insert new failure mode
                            self.db_manager.execute_query(
                                """INSERT INTO failure_modes 
                                   (code, name, description, category, typical_causes, detection_methods)
                                   VALUES (%s, %s, %s, %s, %s, %s)""",
                                (code, name, description, category, typical_causes, detection_methods)
                            )
                            
                            st.success(f"Successfully added failure mode '{code}'!")
                            st.rerun()
                            
                    except Exception as e:
                        st.error(f"Error adding failure mode: {str(e)}")
                else:
                    st.error("Please fill in all required fields (marked with *)")
    
    def get_failure_modes_for_equipment_type(self, equipment_type: str) -> List[Dict]:
        """Get relevant failure modes for specific equipment type"""
        try:
            # This could be enhanced with equipment-specific mappings
            query = """
            SELECT fm.*, COUNT(efm.id) as usage_count
            FROM failure_modes fm
            LEFT JOIN equipment_failure_modes efm ON fm.id = efm.failure_mode_id
            LEFT JOIN equipment e ON efm.equipment_id = e.id
            WHERE e.equipment_type ILIKE %s OR %s = ''
            GROUP BY fm.id
            ORDER BY usage_count DESC, fm.code
            """
            
            return self.db_manager.fetch_data(query, (f"%{equipment_type}%", equipment_type))
            
        except Exception as e:
            st.error(f"Error fetching failure modes for equipment type: {str(e)}")
            return []
