import streamlit as st
import pandas as pd
import io
import json
from datetime import datetime
from typing import Dict, List, Any
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from utils.anthropic_report_service import AnthropicReportService

class ExcelHandler:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.report_service = AnthropicReportService()
    
    def render_upload_interface(self):
        """Render Excel file upload interface"""
        st.subheader("Upload Data from Excel")
        
        # Upload type selection
        upload_type = st.selectbox(
            "Data Type to Upload",
            [
                "Equipment Master Data",
                "Maintenance Records", 
                "Failure Mode Assignments",
                "Criticality Assessment Data",
                "Inspection Results"
            ]
        )
        
        # File uploader
        uploaded_file = st.file_uploader(
            f"Choose Excel file for {upload_type}",
            type=['xlsx'],
            help="Upload Excel file with your data. Use the template format for best results."
        )
        
        if uploaded_file is not None:
            try:
                # Read Excel file
                if upload_type == "Equipment Master Data":
                    self._process_equipment_upload(uploaded_file)
                elif upload_type == "Maintenance Records":
                    self._process_maintenance_upload(uploaded_file)
                elif upload_type == "Failure Mode Assignments":
                    self._process_failure_mode_upload(uploaded_file)
                elif upload_type == "Criticality Assessment Data":
                    self._process_criticality_upload(uploaded_file)
                else:
                    self._process_inspection_upload(uploaded_file)
                    
            except Exception as e:
                st.error(f"Error processing file: {str(e)}")
        
        # Download templates
        st.markdown("---")
        st.subheader("Download Templates")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("📥 Equipment Template"):
                self._download_equipment_template()
        
        with col2:
            if st.button("📥 Maintenance Template"):
                self._download_maintenance_template()
        
        with col3:
            if st.button("📥 Failure Mode Template"):
                self._download_failure_mode_template()
        
        with col4:
            if st.button("📥 Criticality Template"):
                self._download_criticality_template()
    
    def render_export_interface(self):
        """Render Excel export interface"""
        st.subheader("Export Data to Excel")
        
        # Export type selection
        export_type = st.selectbox(
            "Data Type to Export",
            [
                "Equipment Master List",
                "Maintenance Records",
                "FMEA Reports",
                "Criticality Analysis Results",
                "Bad Actor Analysis Report",
                "PM Optimization Results",
                "RCA Summary Report",
                "Dashboard Summary"
            ]
        )
        
        # Date range for exports
        col1, col2 = st.columns(2)
        
        with col1:
            start_date = st.date_input("Start Date", value=datetime.now().date().replace(day=1))
        
        with col2:
            end_date = st.date_input("End Date", value=datetime.now().date())
        
        # Additional filters
        with st.expander("Export Filters"):
            col1, col2 = st.columns(2)
            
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
        
        # Export button
        if st.button("📤 Generate Excel Export", type="primary"):
            with st.spinner("Generating Excel file..."):
                excel_file = self._generate_export(
                    export_type, start_date, end_date,
                    selected_types, selected_locations
                )
                
                if excel_file:
                    # Provide download link
                    st.download_button(
                        label=f"📥 Download {export_type}",
                        data=excel_file,
                        file_name=f"{export_type.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
    
    def _process_equipment_upload(self, uploaded_file):
        """Process equipment master data upload"""
        try:
            # Read Excel file
            df = pd.read_excel(uploaded_file)
            
            # Display preview
            st.subheader("Equipment Data Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            # Validate required columns
            required_columns = ['tag_number', 'equipment_type']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {', '.join(missing_columns)}")
                return
            
            # Data validation
            st.subheader("Data Validation")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Rows", len(df))
            
            with col2:
                duplicate_tags = df['tag_number'].duplicated().sum()
                st.metric("Duplicate Tags", duplicate_tags)
            
            with col3:
                missing_data = df.isnull().sum().sum()
                st.metric("Missing Values", missing_data)
            
            # Show validation issues
            if duplicate_tags > 0:
                st.warning("Duplicate equipment tags found:")
                duplicates = df[df['tag_number'].duplicated(keep=False)]
                st.dataframe(duplicates[['tag_number', 'equipment_type']])
            
            # Upload options
            if st.checkbox("Replace existing equipment data"):
                replace_existing = True
            else:
                replace_existing = False
            
            if st.button("🚀 Upload Equipment Data"):
                success_count, error_count = self._upload_equipment_data(df, replace_existing)
                
                if success_count > 0:
                    st.success(f"Successfully uploaded {success_count} equipment records")
                
                if error_count > 0:
                    st.warning(f"{error_count} records had errors and were skipped")
                
        except Exception as e:
            st.error(f"Error reading Excel file: {str(e)}")
    
    def _process_maintenance_upload(self, uploaded_file):
        """Process maintenance records upload"""
        try:
            df = pd.read_excel(uploaded_file)
            
            st.subheader("Maintenance Records Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            # Validate required columns
            required_columns = ['equipment_tag', 'date_performed', 'maintenance_type']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {', '.join(missing_columns)}")
                return
            
            # Validate equipment tags exist
            existing_tags = self._get_existing_equipment_tags()
            invalid_tags = df[~df['equipment_tag'].isin(existing_tags)]
            
            if not invalid_tags.empty:
                st.warning("Equipment tags not found in database:")
                st.dataframe(invalid_tags[['equipment_tag']].drop_duplicates())
            
            if st.button("🚀 Upload Maintenance Records"):
                success_count, error_count = self._upload_maintenance_data(df)
                
                if success_count > 0:
                    st.success(f"Successfully uploaded {success_count} maintenance records")
                
                if error_count > 0:
                    st.warning(f"{error_count} records had errors and were skipped")
                
        except Exception as e:
            st.error(f"Error processing maintenance records: {str(e)}")
    
    def _process_failure_mode_upload(self, uploaded_file):
        """Process failure mode assignments upload"""
        try:
            df = pd.read_excel(uploaded_file)
            
            st.subheader("Failure Mode Assignments Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            required_columns = ['equipment_tag', 'failure_mode_code', 'failure_rate']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {', '.join(missing_columns)}")
                return
            
            if st.button("🚀 Upload Failure Mode Assignments"):
                success_count, error_count = self._upload_failure_mode_assignments(df)
                
                if success_count > 0:
                    st.success(f"Successfully uploaded {success_count} failure mode assignments")
                
                if error_count > 0:
                    st.warning(f"{error_count} assignments had errors and were skipped")
                
        except Exception as e:
            st.error(f"Error processing failure mode assignments: {str(e)}")
    
    def _process_criticality_upload(self, uploaded_file):
        """Process criticality assessment data upload"""
        try:
            df = pd.read_excel(uploaded_file)
            
            st.subheader("Criticality Assessment Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            required_columns = ['equipment_tag', 'safety_score', 'environmental_score', 'production_score', 'cost_score']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {', '.join(missing_columns)}")
                return
            
            if st.button("🚀 Upload Criticality Assessments"):
                success_count, error_count = self._upload_criticality_data(df)
                
                if success_count > 0:
                    st.success(f"Successfully uploaded {success_count} criticality assessments")
                
                if error_count > 0:
                    st.warning(f"{error_count} assessments had errors and were skipped")
                
        except Exception as e:
            st.error(f"Error processing criticality assessments: {str(e)}")
    
    def _process_inspection_upload(self, uploaded_file):
        """Process inspection results upload"""
        try:
            df = pd.read_excel(uploaded_file)
            
            st.subheader("Inspection Results Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            required_columns = ['equipment_tag', 'inspection_date', 'inspection_type', 'result']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {', '.join(missing_columns)}")
                return
            
            st.success(f"Inspection results preview ready. Found {len(df)} records.")
            st.info("Full inspection results upload functionality is planned for future release.")
            
        except Exception as e:
            st.error(f"Error processing inspection results: {str(e)}")
    
    def _upload_equipment_data(self, df: pd.DataFrame, replace_existing: bool) -> tuple:
        """Upload equipment data to database"""
        success_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                # Convert operating conditions to JSON if it's a string
                operating_conditions = {}
                if 'operating_conditions' in row and pd.notna(row['operating_conditions']):
                    if isinstance(row['operating_conditions'], str):
                        try:
                            operating_conditions = json.loads(row['operating_conditions'])
                        except:
                            operating_conditions = {'notes': row['operating_conditions']}
                    else:
                        operating_conditions = row['operating_conditions']
                
                if replace_existing:
                    # Update or insert
                    query = """
                    INSERT INTO equipment 
                    (tag_number, equipment_type, manufacturer, model, location, operating_conditions, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (tag_number) 
                    DO UPDATE SET 
                        equipment_type = EXCLUDED.equipment_type,
                        manufacturer = EXCLUDED.manufacturer,
                        model = EXCLUDED.model,
                        location = EXCLUDED.location,
                        operating_conditions = EXCLUDED.operating_conditions,
                        updated_at = CURRENT_TIMESTAMP
                    """
                else:
                    # Insert only new records
                    query = """
                    INSERT INTO equipment 
                    (tag_number, equipment_type, manufacturer, model, location, operating_conditions, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (tag_number) DO NOTHING
                    """
                
                self.db_manager.execute_query(query, (
                    row['tag_number'],
                    row['equipment_type'],
                    row.get('manufacturer'),
                    row.get('model'),
                    row.get('location'),
                    json.dumps(operating_conditions),
                    row.get('status', 'Active')
                ))
                
                success_count += 1
                
            except Exception as e:
                st.error(f"Error uploading equipment {row.get('tag_number', 'Unknown')}: {str(e)}")
                error_count += 1
        
        return success_count, error_count
    
    def _upload_maintenance_data(self, df: pd.DataFrame) -> tuple:
        """Upload maintenance data to database"""
        success_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                # Get equipment ID from tag
                equipment_id = self._get_equipment_id_by_tag(row['equipment_tag'])
                
                if not equipment_id:
                    st.warning(f"Equipment tag {row['equipment_tag']} not found in database")
                    error_count += 1
                    continue
                
                # Convert date
                date_performed = pd.to_datetime(row['date_performed']).date()
                
                query = """
                INSERT INTO maintenance_records 
                (equipment_id, maintenance_type, date_performed, work_description,
                 cost, downtime_hours, technician, failure_mode_addressed)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                self.db_manager.execute_query(query, (
                    equipment_id,
                    row['maintenance_type'],
                    date_performed,
                    row.get('work_description'),
                    row.get('cost', 0),
                    row.get('downtime_hours', 0),
                    row.get('technician'),
                    row.get('failure_mode_addressed')
                ))
                
                success_count += 1
                
            except Exception as e:
                st.error(f"Error uploading maintenance record for {row.get('equipment_tag', 'Unknown')}: {str(e)}")
                error_count += 1
        
        return success_count, error_count
    
    def _upload_failure_mode_assignments(self, df: pd.DataFrame) -> tuple:
        """Upload failure mode assignments to database"""
        success_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                # Get equipment ID and failure mode ID
                equipment_id = self._get_equipment_id_by_tag(row['equipment_tag'])
                failure_mode_id = self._get_failure_mode_id_by_code(row['failure_mode_code'])
                
                if not equipment_id or not failure_mode_id:
                    error_count += 1
                    continue
                
                query = """
                INSERT INTO equipment_failure_modes 
                (equipment_id, failure_mode_id, failure_rate, mttr,
                 consequence_safety, consequence_environmental, consequence_production, consequence_cost)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (equipment_id, failure_mode_id) 
                DO UPDATE SET 
                    failure_rate = EXCLUDED.failure_rate,
                    mttr = EXCLUDED.mttr,
                    consequence_safety = EXCLUDED.consequence_safety,
                    consequence_environmental = EXCLUDED.consequence_environmental,
                    consequence_production = EXCLUDED.consequence_production,
                    consequence_cost = EXCLUDED.consequence_cost
                """
                
                self.db_manager.execute_query(query, (
                    equipment_id,
                    failure_mode_id,
                    row['failure_rate'],
                    row.get('mttr', 0),
                    row.get('consequence_safety', 1),
                    row.get('consequence_environmental', 1),
                    row.get('consequence_production', 1),
                    row.get('consequence_cost', 0)
                ))
                
                success_count += 1
                
            except Exception as e:
                error_count += 1
        
        return success_count, error_count
    
    def _upload_criticality_data(self, df: pd.DataFrame) -> tuple:
        """Upload criticality assessment data to database"""
        success_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                equipment_id = self._get_equipment_id_by_tag(row['equipment_tag'])
                
                if not equipment_id:
                    error_count += 1
                    continue
                
                # Calculate total criticality
                total_criticality = (
                    row['safety_score'] + row['environmental_score'] + 
                    row['production_score'] + row['cost_score']
                ) / 4
                
                # Determine ranking
                if total_criticality >= 7:
                    ranking = "High"
                elif total_criticality >= 4:
                    ranking = "Medium"
                else:
                    ranking = "Low"
                
                query = """
                INSERT INTO criticality_analyses 
                (equipment_id, analysis_date, safety_score, environmental_score,
                 production_score, cost_score, total_criticality, criticality_ranking,
                 analysis_method, analyst)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                self.db_manager.execute_query(query, (
                    equipment_id,
                    datetime.now().date(),
                    row['safety_score'],
                    row['environmental_score'],
                    row['production_score'],
                    row['cost_score'],
                    total_criticality,
                    ranking,
                    "Excel Upload",
                    row.get('analyst', 'System')
                ))
                
                success_count += 1
                
            except Exception as e:
                error_count += 1
        
        return success_count, error_count
    
    def _generate_export(self, export_type: str, start_date, end_date, 
                        equipment_types: List[str], locations: List[str]) -> bytes:
        """Generate Excel export file"""
        try:
            # Create workbook
            wb = openpyxl.Workbook()
            ws = wb.active
            
            if export_type == "Equipment Master List":
                data = self._get_equipment_export_data(equipment_types, locations)
                self._create_equipment_export(ws, data)
                
            elif export_type == "Maintenance Records":
                data = self._get_maintenance_export_data(start_date, end_date, equipment_types, locations)
                self._create_maintenance_export(ws, data)
                
            elif export_type == "FMEA Reports":
                data = self._get_fmea_export_data(start_date, end_date, equipment_types)
                self._create_fmea_export(ws, data)
                
            elif export_type == "Criticality Analysis Results":
                data = self._get_criticality_export_data(equipment_types, locations)
                self._create_criticality_export(ws, data)
                
            elif export_type == "Bad Actor Analysis Report":
                data = self._get_bad_actor_export_data(start_date, end_date)
                self._create_bad_actor_export(ws, data)
                
            elif export_type == "PM Optimization Results":
                data = self._get_pm_optimization_export_data(equipment_types)
                self._create_pm_optimization_export(ws, data)
                
            elif export_type == "RCA Summary Report":
                data = self._get_rca_export_data(start_date, end_date, equipment_types)
                self._create_rca_export(ws, data)
                
            else:  # Dashboard Summary
                self._create_dashboard_export(wb, start_date, end_date)
            
            if self.report_service.enabled and export_type != "Dashboard Summary":
                try:
                    if 'data' in locals() and data:
                        self._add_ai_summary_sheet(wb, export_type, data)
                except Exception:
                    pass
            
            # Save to bytes
            excel_buffer = io.BytesIO()
            wb.save(excel_buffer)
            excel_buffer.seek(0)
            
            return excel_buffer.getvalue()
            
        except Exception as e:
            st.error(f"Error generating export: {str(e)}")
            return None
    
    def _create_equipment_export(self, ws, data: List[Dict]):
        """Create equipment master list export"""
        # Set title
        ws.title = "Equipment Master List"
        
        # Headers
        headers = [
            "Tag Number", "Equipment Type", "Manufacturer", "Model", 
            "Location", "Installation Date", "Status", "Criticality"
        ]
        
        # Add headers with formatting
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        # Add data
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('tag_number'))
            ws.cell(row=row, column=2, value=item.get('equipment_type'))
            ws.cell(row=row, column=3, value=item.get('manufacturer'))
            ws.cell(row=row, column=4, value=item.get('model'))
            ws.cell(row=row, column=5, value=item.get('location'))
            ws.cell(row=row, column=6, value=item.get('installation_date'))
            ws.cell(row=row, column=7, value=item.get('status'))
            ws.cell(row=row, column=8, value=item.get('criticality_ranking'))
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
    
    def _create_maintenance_export(self, ws, data: List[Dict]):
        """Create maintenance records export"""
        ws.title = "Maintenance Records"
        
        headers = [
            "Equipment Tag", "Equipment Type", "Date", "Maintenance Type",
            "Work Description", "Cost", "Downtime Hours", "Technician"
        ]
        
        # Add headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        # Add data
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('equipment_tag'))
            ws.cell(row=row, column=2, value=item.get('equipment_type'))
            ws.cell(row=row, column=3, value=item.get('date_performed'))
            ws.cell(row=row, column=4, value=item.get('maintenance_type'))
            ws.cell(row=row, column=5, value=item.get('work_description'))
            ws.cell(row=row, column=6, value=item.get('cost'))
            ws.cell(row=row, column=7, value=item.get('downtime_hours'))
            ws.cell(row=row, column=8, value=item.get('technician'))
        
        # Auto-adjust columns
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
    
    def _create_dashboard_export(self, wb, start_date, end_date):
        """Create comprehensive dashboard export with multiple sheets"""
        # Remove default sheet
        wb.remove(wb.active)
        
        # Create summary sheet
        summary_ws = wb.create_sheet("Dashboard Summary")
        
        # Add summary data
        summary_data = [
            ["APM-AI Dashboard Report", ""],
            ["Report Date", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
            ["Period", f"{start_date} to {end_date}"],
            ["", ""],
            ["Key Metrics", ""],
            ["Total Equipment", self._get_total_equipment_count()],
            ["Active FMEAs", self._get_active_fmea_count()],
            ["Open RCAs", self._get_open_rca_count()],
            ["High Criticality Equipment", self._get_high_criticality_count()],
            ["", ""],
            ["Generated by", "APM-AI Platform"]
        ]
        
        for row, (label, value) in enumerate(summary_data, 1):
            summary_ws.cell(row=row, column=1, value=label)
            summary_ws.cell(row=row, column=2, value=value)
        
        # Format summary sheet
        summary_ws.cell(row=1, column=1).font = Font(size=16, bold=True)
        
        # Add equipment data sheet
        equipment_data = self._get_equipment_export_data([], [])
        if equipment_data:
            equipment_ws = wb.create_sheet("Equipment List")
            self._create_equipment_export(equipment_ws, equipment_data)
        
        # Add maintenance data sheet
        maintenance_data = self._get_maintenance_export_data(start_date, end_date, [], [])
        if maintenance_data:
            maintenance_ws = wb.create_sheet("Maintenance Records")
            self._create_maintenance_export(maintenance_ws, maintenance_data)
    
    def _download_equipment_template(self):
        """Generate and download equipment template"""
        # Create template workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Equipment Template"
        
        # Headers
        headers = [
            "tag_number", "equipment_type", "manufacturer", "model",
            "location", "status", "operating_conditions"
        ]
        
        # Add headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
        
        # Add example row
        example_data = [
            "P-001", "Centrifugal Pump", "Flowserve", "Mark 3",
            "Process Unit 1", "Active", '{"flow_rate": "500 m3/h", "head": "120 m"}'
        ]
        
        for col, value in enumerate(example_data, 1):
            ws.cell(row=2, column=col, value=value)
        
        # Save to bytes
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        
        st.download_button(
            label="📥 Download Equipment Template",
            data=excel_buffer.getvalue(),
            file_name=f"equipment_template_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    def _download_maintenance_template(self):
        """Generate and download maintenance template"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Maintenance Template"
        
        headers = [
            "equipment_tag", "maintenance_type", "date_performed", "work_description",
            "cost", "downtime_hours", "technician", "failure_mode_addressed"
        ]
        
        # Add headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
        
        # Add example row
        example_data = [
            "P-001", "Preventive", "2024-01-15", "Bearing replacement",
            "5000", "8", "John Smith", "Bearing Failure"
        ]
        
        for col, value in enumerate(example_data, 1):
            ws.cell(row=2, column=col, value=value)
        
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        
        st.download_button(
            label="📥 Download Maintenance Template",
            data=excel_buffer.getvalue(),
            file_name=f"maintenance_template_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    def _download_criticality_template(self):
        """Generate and download criticality template"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Criticality Template"
        
        headers = [
            "equipment_tag", "safety_score", "environmental_score", 
            "production_score", "cost_score", "analyst"
        ]
        
        # Add headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
        
        # Add example row
        example_data = ["P-001", "8", "6", "9", "7", "Jane Doe"]
        
        for col, value in enumerate(example_data, 1):
            ws.cell(row=2, column=col, value=value)
        
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        
        st.download_button(
            label="📥 Download Criticality Template",
            data=excel_buffer.getvalue(),
            file_name=f"criticality_template_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    def _download_failure_mode_template(self):
        """Generate and download failure mode assignments template"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Failure Mode Template"
        
        headers = [
            "equipment_tag", "failure_mode_code", "failure_rate", 
            "consequence_safety", "consequence_environmental", "consequence_production", "consequence_cost"
        ]
        
        # Add headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
        
        # Add example row
        example_data = ["P-001", "BRF", "0.15", "4", "2", "5", "25000"]
        
        for col, value in enumerate(example_data, 1):
            ws.cell(row=2, column=col, value=value)
        
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        
        st.download_button(
            label="📥 Download Failure Mode Template",
            data=excel_buffer.getvalue(),
            file_name=f"failure_mode_template_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    # Helper methods for data retrieval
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
        """Get unique locations"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT DISTINCT location FROM equipment WHERE location IS NOT NULL ORDER BY location"
            )
            return [row['location'] for row in result]
        except Exception:
            return []
    
    def _get_existing_equipment_tags(self) -> List[str]:
        """Get existing equipment tags"""
        try:
            result = self.db_manager.fetch_data("SELECT tag_number FROM equipment")
            return [row['tag_number'] for row in result]
        except Exception:
            return []
    
    def _get_equipment_id_by_tag(self, tag: str) -> int:
        """Get equipment ID by tag number"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT id FROM equipment WHERE tag_number = %s", (tag,)
            )
            return result[0]['id'] if result else None
        except Exception:
            return None
    
    def _get_failure_mode_id_by_code(self, code: str) -> int:
        """Get failure mode ID by code"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT id FROM failure_modes WHERE code = %s", (code,)
            )
            return result[0]['id'] if result else None
        except Exception:
            return None
    
    # Data export methods
    def _get_equipment_export_data(self, equipment_types: List[str], locations: List[str]) -> List[Dict]:
        """Get equipment data for export"""
        try:
            query = """
            SELECT e.tag_number, e.equipment_type, e.manufacturer, e.model, 
                   e.location, e.installation_date, e.status, ca.criticality_ranking
            FROM equipment e
            LEFT JOIN criticality_analyses ca ON e.id = ca.equipment_id
            WHERE 1=1
            """
            params = []
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            if locations:
                query += " AND e.location = ANY(%s)"
                params.append(locations)
            
            query += " ORDER BY e.tag_number"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    def _get_maintenance_export_data(self, start_date, end_date, 
                                   equipment_types: List[str], locations: List[str]) -> List[Dict]:
        """Get maintenance data for export"""
        try:
            query = """
            SELECT e.tag_number as equipment_tag, e.equipment_type, 
                   mr.date_performed, mr.maintenance_type, mr.work_description,
                   mr.cost, mr.downtime_hours, mr.technician
            FROM maintenance_records mr
            JOIN equipment e ON mr.equipment_id = e.id
            WHERE mr.date_performed BETWEEN %s AND %s
            """
            params = [start_date, end_date]
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            if locations:
                query += " AND e.location = ANY(%s)"
                params.append(locations)
            
            query += " ORDER BY mr.date_performed DESC"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    def _get_fmea_export_data(self, start_date, end_date, equipment_types: List[str]) -> List[Dict]:
        """Get FMEA data for export"""
        try:
            query = """
            SELECT f.title, e.tag_number, e.equipment_type, f.analysis_date,
                   f.analyst, f.status, f.ai_generated
            FROM fmeas f
            JOIN equipment e ON f.equipment_id = e.id
            WHERE f.analysis_date BETWEEN %s AND %s
            """
            params = [start_date, end_date]
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            query += " ORDER BY f.analysis_date DESC"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    def _get_criticality_export_data(self, equipment_types: List[str], locations: List[str]) -> List[Dict]:
        """Get criticality analysis data for export"""
        try:
            query = """
            SELECT e.tag_number, e.equipment_type, e.location,
                   ca.safety_score, ca.environmental_score, ca.production_score, ca.cost_score,
                   ca.total_criticality, ca.criticality_ranking, ca.analyst, ca.analysis_date
            FROM criticality_analyses ca
            JOIN equipment e ON ca.equipment_id = e.id
            WHERE 1=1
            """
            params = []
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            if locations:
                query += " AND e.location = ANY(%s)"
                params.append(locations)
            
            query += " ORDER BY ca.total_criticality DESC"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    def _get_bad_actor_export_data(self, start_date, end_date) -> List[Dict]:
        """Get bad actor analysis data for export"""
        try:
            query = """
            SELECT analysis_date, time_period_start, time_period_end,
                   total_cost_impact, total_downtime_impact, analyst
            FROM bad_actor_analyses
            WHERE analysis_date BETWEEN %s AND %s
            ORDER BY analysis_date DESC
            """
            
            return self.db_manager.fetch_data(query, [start_date, end_date])
        except Exception:
            return []
    
    def _get_pm_optimization_export_data(self, equipment_types: List[str]) -> List[Dict]:
        """Get PM optimization data for export"""
        try:
            query = """
            SELECT e.tag_number, e.equipment_type, po.current_pm_interval,
                   po.recommended_pm_interval, po.cost_savings_potential,
                   po.analyst, po.analysis_date, po.status
            FROM pm_optimizations po
            JOIN equipment e ON po.equipment_id = e.id
            WHERE 1=1
            """
            params = []
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            query += " ORDER BY po.cost_savings_potential DESC"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    def _get_rca_export_data(self, start_date, end_date, equipment_types: List[str]) -> List[Dict]:
        """Get RCA data for export"""
        try:
            query = """
            SELECT e.tag_number, e.equipment_type, rca.incident_date,
                   rca.analysis_method, rca.analyst, rca.status, rca.cost_of_failure
            FROM root_cause_analyses rca
            LEFT JOIN equipment e ON rca.equipment_id = e.id
            WHERE rca.incident_date BETWEEN %s AND %s
            """
            params = [start_date, end_date]
            
            if equipment_types:
                query += " AND e.equipment_type = ANY(%s)"
                params.append(equipment_types)
            
            query += " ORDER BY rca.incident_date DESC"
            
            return self.db_manager.fetch_data(query, params)
        except Exception:
            return []
    
    # Summary count methods
    def _get_total_equipment_count(self) -> int:
        """Get total equipment count"""
        try:
            result = self.db_manager.fetch_data("SELECT COUNT(*) as count FROM equipment")
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    def _get_active_fmea_count(self) -> int:
        """Get active FMEA count"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM fmeas WHERE status IN ('Draft', 'Review')"
            )
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    def _get_open_rca_count(self) -> int:
        """Get open RCA count"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM root_cause_analyses WHERE status = 'Open'"
            )
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    def _get_high_criticality_count(self) -> int:
        """Get high criticality equipment count"""
        try:
            result = self.db_manager.fetch_data(
                "SELECT COUNT(*) as count FROM criticality_analyses WHERE criticality_ranking = 'High'"
            )
            return result[0]['count'] if result else 0
        except Exception:
            return 0
    
    # Additional export formatting methods
    def _create_fmea_export(self, ws, data: List[Dict]):
        """Create FMEA export sheet"""
        ws.title = "FMEA Reports"
        
        headers = [
            "Title", "Equipment Tag", "Equipment Type", "Analysis Date",
            "Analyst", "Status", "AI Generated"
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('title'))
            ws.cell(row=row, column=2, value=item.get('tag_number'))
            ws.cell(row=row, column=3, value=item.get('equipment_type'))
            ws.cell(row=row, column=4, value=item.get('analysis_date'))
            ws.cell(row=row, column=5, value=item.get('analyst'))
            ws.cell(row=row, column=6, value=item.get('status'))
            ws.cell(row=row, column=7, value="Yes" if item.get('ai_generated') else "No")
    
    def _create_criticality_export(self, ws, data: List[Dict]):
        """Create criticality analysis export sheet"""
        ws.title = "Criticality Analysis"
        
        headers = [
            "Equipment Tag", "Equipment Type", "Location", "Safety Score",
            "Environmental Score", "Production Score", "Cost Score", 
            "Total Criticality", "Ranking", "Analyst", "Analysis Date"
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('tag_number'))
            ws.cell(row=row, column=2, value=item.get('equipment_type'))
            ws.cell(row=row, column=3, value=item.get('location'))
            ws.cell(row=row, column=4, value=item.get('safety_score'))
            ws.cell(row=row, column=5, value=item.get('environmental_score'))
            ws.cell(row=row, column=6, value=item.get('production_score'))
            ws.cell(row=row, column=7, value=item.get('cost_score'))
            ws.cell(row=row, column=8, value=item.get('total_criticality'))
            ws.cell(row=row, column=9, value=item.get('criticality_ranking'))
            ws.cell(row=row, column=10, value=item.get('analyst'))
            ws.cell(row=row, column=11, value=item.get('analysis_date'))
    
    def _create_bad_actor_export(self, ws, data: List[Dict]):
        """Create bad actor analysis export sheet"""
        ws.title = "Bad Actor Analysis"
        
        headers = [
            "Analysis Date", "Period Start", "Period End", "Total Cost Impact",
            "Total Downtime Impact", "Analyst"
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('analysis_date'))
            ws.cell(row=row, column=2, value=item.get('time_period_start'))
            ws.cell(row=row, column=3, value=item.get('time_period_end'))
            ws.cell(row=row, column=4, value=item.get('total_cost_impact'))
            ws.cell(row=row, column=5, value=item.get('total_downtime_impact'))
            ws.cell(row=row, column=6, value=item.get('analyst'))
    
    def _create_pm_optimization_export(self, ws, data: List[Dict]):
        """Create PM optimization export sheet"""
        ws.title = "PM Optimization"
        
        headers = [
            "Equipment Tag", "Equipment Type", "Current Interval", "Recommended Interval",
            "Cost Savings Potential", "Analyst", "Analysis Date", "Status"
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('tag_number'))
            ws.cell(row=row, column=2, value=item.get('equipment_type'))
            ws.cell(row=row, column=3, value=item.get('current_pm_interval'))
            ws.cell(row=row, column=4, value=item.get('recommended_pm_interval'))
            ws.cell(row=row, column=5, value=item.get('cost_savings_potential'))
            ws.cell(row=row, column=6, value=item.get('analyst'))
            ws.cell(row=row, column=7, value=item.get('analysis_date'))
            ws.cell(row=row, column=8, value=item.get('status'))
    
    def _create_rca_export(self, ws, data: List[Dict]):
        """Create RCA export sheet"""
        ws.title = "Root Cause Analysis"
        
        headers = [
            "Equipment Tag", "Equipment Type", "Incident Date", "Analysis Method",
            "Analyst", "Status", "Cost of Failure"
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for row, item in enumerate(data, 2):
            ws.cell(row=row, column=1, value=item.get('tag_number'))
            ws.cell(row=row, column=2, value=item.get('equipment_type'))
            ws.cell(row=row, column=3, value=item.get('incident_date'))
            ws.cell(row=row, column=4, value=item.get('analysis_method'))
            ws.cell(row=row, column=5, value=item.get('analyst'))
            ws.cell(row=row, column=6, value=item.get('status'))
            ws.cell(row=row, column=7, value=item.get('cost_of_failure'))
    
    def _add_ai_summary_sheet(self, wb, export_type: str, data: list):
        """Add AI-generated summary sheet to Excel workbook using Claude"""
        if not data or not self.report_service.enabled:
            return
        
        summary = self.report_service.generate_excel_summary(
            data_type=export_type,
            data_records=data,
            analysis_context=f"Export of {export_type} data with {len(data)} records"
        )
        
        if not summary:
            return
        
        ws = wb.create_sheet("AI Summary", 0)
        
        title_font = Font(bold=True, size=14, color="1F4788")
        header_font = Font(bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(start_color="2C5AA0", end_color="2C5AA0", fill_type="solid")
        
        ws.cell(row=1, column=1, value=f"AI-Enhanced Summary - {export_type}")
        ws.cell(row=1, column=1).font = title_font
        ws.merge_cells('A1:D1')
        
        ws.cell(row=2, column=1, value=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Powered by Claude")
        ws.cell(row=2, column=1).font = Font(italic=True, color="7F8C8D")
        
        row = 4
        ws.cell(row=row, column=1, value="Executive Summary")
        ws.cell(row=row, column=1).font = Font(bold=True, size=12, color="2C5AA0")
        row += 1
        exec_summary = summary.get('executive_summary', '')
        if exec_summary:
            ws.cell(row=row, column=1, value=exec_summary)
            ws.merge_cells(f'A{row}:D{row}')
            ws.cell(row=row, column=1).alignment = Alignment(wrap_text=True)
            ws.row_dimensions[row].height = 60
        row += 2
        
        metrics = summary.get('key_metrics', [])
        if metrics:
            ws.cell(row=row, column=1, value="Key Metrics")
            ws.cell(row=row, column=1).font = Font(bold=True, size=12, color="2C5AA0")
            row += 1
            for col_idx, header in enumerate(["Metric", "Value", "Interpretation"], 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
            row += 1
            for metric in metrics:
                ws.cell(row=row, column=1, value=metric.get('metric', ''))
                ws.cell(row=row, column=2, value=metric.get('value', ''))
                ws.cell(row=row, column=3, value=metric.get('interpretation', ''))
                row += 1
            row += 1
        
        observations = summary.get('observations', [])
        if observations:
            ws.cell(row=row, column=1, value="Key Observations")
            ws.cell(row=row, column=1).font = Font(bold=True, size=12, color="2C5AA0")
            row += 1
            for obs in observations:
                ws.cell(row=row, column=1, value=f"- {obs}")
                ws.merge_cells(f'A{row}:D{row}')
                ws.cell(row=row, column=1).alignment = Alignment(wrap_text=True)
                row += 1
            row += 1
        
        recommendations = summary.get('recommendations', [])
        if recommendations:
            ws.cell(row=row, column=1, value="Recommendations")
            ws.cell(row=row, column=1).font = Font(bold=True, size=12, color="2C5AA0")
            row += 1
            for rec in recommendations:
                ws.cell(row=row, column=1, value=f"- {rec}")
                ws.merge_cells(f'A{row}:D{row}')
                ws.cell(row=row, column=1).alignment = Alignment(wrap_text=True)
                row += 1
            row += 1
        
        risk_items = summary.get('risk_items', [])
        if risk_items:
            ws.cell(row=row, column=1, value="Risk Items")
            ws.cell(row=row, column=1).font = Font(bold=True, size=12, color="2C5AA0")
            row += 1
            for col_idx, header in enumerate(["Risk Item", "Severity", "Recommended Action"], 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = PatternFill(start_color="E74C3C", end_color="E74C3C", fill_type="solid")
            row += 1
            for risk in risk_items:
                ws.cell(row=row, column=1, value=risk.get('item', ''))
                ws.cell(row=row, column=2, value=risk.get('severity', ''))
                ws.cell(row=row, column=3, value=risk.get('action', ''))
                row += 1
        
        ws.column_dimensions['A'].width = 35
        ws.column_dimensions['B'].width = 25
        ws.column_dimensions['C'].width = 40
        ws.column_dimensions['D'].width = 30
