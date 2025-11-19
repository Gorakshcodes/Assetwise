import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Optional
import json
from datetime import datetime
from io import BytesIO
import base64
import time
import random
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from modules.ai_assistant import AIAssistant


class ReliabotCLI:
    """Fullscreen Reliabot CLI with Replit-style UI and dynamic status indicators"""
    
    # AI Status indicators (like Replit Agent)
    STATUS_INDICATORS = [
        "🤔 Thinking",
        "🔍 Analyzing",
        "📊 Processing data",
        "⚡ Strategising",
        "✨ Vibing with your idea",
        "🎯 Planning approach",
        "🧠 Computing solutions",
        "🔬 Investigating",
        "💡 Generating insights",
        "🎨 Crafting response",
        "🚀 Optimizing",
        "🔧 Working on it"
    ]
    
    def __init__(self):
        self.ai_assistant = AIAssistant()
        self._initialize_session_state()
    
    def _initialize_session_state(self):
        """Initialize session state for CLI"""
        if "cli_messages" not in st.session_state:
            st.session_state.cli_messages = []
        if "cli_chat_active" not in st.session_state:
            st.session_state.cli_chat_active = False
        if "cli_thread_id" not in st.session_state:
            st.session_state.cli_thread_id = None
        if "cli_uploads" not in st.session_state:
            st.session_state.cli_uploads = []
        if "cli_output_data" not in st.session_state:
            st.session_state.cli_output_data = {}
    
    def render(self):
        """Main render function for Reliabot CLI"""
        
        # Add Replit-style CSS with modern font and animations
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        
        /* Replit-style modern font */
        .reliabot-main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            font-size: 16px;
            line-height: 1.6;
        }
        
        /* Clean header styling */
        .reliabot-header {
            font-size: 2rem;
            font-weight: 700;
            color: #1a1a1a;
            margin-bottom: 0.5rem;
            font-family: 'Inter', sans-serif;
        }
        
        /* Tab-style topic selector */
        .topic-tab {
            display: inline-block;
            padding: 0.5rem 1.2rem;
            margin-right: 0.5rem;
            border-radius: 8px;
            background: #f5f5f5;
            border: 1px solid #e0e0e0;
            cursor: pointer;
            transition: all 0.2s ease;
            font-weight: 500;
        }
        
        .topic-tab:hover {
            background: #e8e8e8;
            border-color: #d0d0d0;
        }
        
        .topic-tab.active {
            background: #4A9EFF;
            color: white;
            border-color: #4A9EFF;
        }
        
        /* Large text area styling */
        .stTextArea textarea {
            font-size: 1.1rem !important;
            font-family: 'Inter', sans-serif !important;
            border-radius: 12px !important;
            border: 2px solid #e0e0e0 !important;
            padding: 1.5rem !important;
            min-height: 200px !important;
            transition: border-color 0.2s ease !important;
        }
        
        .stTextArea textarea:focus {
            border-color: #4A9EFF !important;
            box-shadow: 0 0 0 3px rgba(74, 158, 255, 0.1) !important;
        }
        
        /* Start chat button styling */
        .start-chat-btn {
            background: linear-gradient(135deg, #4A9EFF 0%, #357ABD 100%);
            color: white;
            font-weight: 600;
            font-size: 1.1rem;
            padding: 0.8rem 2rem;
            border-radius: 10px;
            border: none;
            box-shadow: 0 4px 12px rgba(74, 158, 255, 0.3);
            transition: all 0.2s ease;
        }
        
        .start-chat-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(74, 158, 255, 0.4);
        }
        
        /* Status indicator animation */
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .status-indicator {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.6rem 1.2rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 20px;
            font-weight: 500;
            animation: pulse 2s ease-in-out infinite;
            margin: 1rem 0;
            font-family: 'Inter', sans-serif;
        }
        
        /* Chat message styling */
        .chat-message {
            font-family: 'Inter', sans-serif;
            font-size: 1rem;
            line-height: 1.7;
        }
        
        /* Quick action buttons */
        .quick-action {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.6rem 1.2rem;
            background: white;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-weight: 500;
            transition: all 0.2s ease;
            cursor: pointer;
            font-family: 'Inter', sans-serif;
        }
        
        .quick-action:hover {
            border-color: #4A9EFF;
            background: #f8fbff;
        }
        
        /* Output container styling */
        .output-container {
            background: #f9fafb;
            border-radius: 12px;
            padding: 1.5rem;
            margin: 1rem 0;
            border: 1px solid #e5e7eb;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Check if chat is active
        if not st.session_state.cli_chat_active:
            self._render_start_screen()
        else:
            self._render_chat_screen()
    
    def _render_start_screen(self):
        """Render the lean command-driven start screen"""
        
        st.markdown('<div class="reliabot-main">', unsafe_allow_html=True)
        
        # Header
        st.markdown('<h1 class="reliabot-header">💬 Reliabot CLI</h1>', unsafe_allow_html=True)
        st.caption("Command-driven AI assistant for Asset Performance Management - Just tell me what you need")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Large text input area
        placeholder_text = "Ask anything or request analysis (e.g., 'create a FMEA for centrifugal pump', 'generate RCM analysis', 'analyze equipment failures')..."
        
        user_input = st.text_area(
            "Your message",
            placeholder=placeholder_text,
            height=300,
            label_visibility="collapsed",
            key="cli_large_input"
        )
        
        # Bottom controls - lean design
        col1, col2 = st.columns([1, 4])
        
        with col1:
            # File upload button only
            if st.button("📎 Attach Files", help="Upload documents for analysis"):
                st.session_state.show_file_upload = not st.session_state.get('show_file_upload', False)
                st.rerun()
        
        with col2:
            # Start chat button
            if st.button("▶ Start Chat", type="primary", use_container_width=True, key="start_chat_btn"):
                if user_input and user_input.strip():
                    # Add user message
                    st.session_state.cli_messages.append({
                        "role": "user",
                        "content": user_input
                    })
                    st.session_state.cli_chat_active = True
                    st.rerun()
                else:
                    st.warning("Please enter your message first")
        
        # File upload panel
        if st.session_state.get('show_file_upload', False):
            st.markdown("---")
            st.markdown("##### 📎 Upload Files")
            uploaded_file = st.file_uploader(
                "Upload document for analysis (PDF, Word, Excel, CSV, Text)",
                type=['pdf', 'docx', 'xlsx', 'csv', 'txt'],
                help="Upload equipment manuals, failure reports, or maintenance data for analysis",
                label_visibility="collapsed"
            )
            
            if uploaded_file:
                st.session_state.cli_uploads.append({
                    "name": uploaded_file.name,
                    "type": uploaded_file.type,
                    "size": uploaded_file.size
                })
                st.success(f"✅ Uploaded: {uploaded_file.name}")
        
        # Example commands
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("### Example Commands")
        st.markdown("""
        - "Create a FMEA for centrifugal pump P-101"
        - "Generate RCM analysis for heat exchanger"
        - "Perform root cause analysis for motor failure"
        - "Analyze bad actors in my maintenance data"
        - "What is the criticality of my compressor?"
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def _render_chat_screen(self):
        """Render the fullscreen chat interface"""
        
        st.markdown('<div class="reliabot-main">', unsafe_allow_html=True)
        
        # Compact header with back button
        col1, col2, col3 = st.columns([1, 4, 1])
        
        with col1:
            if st.button("← Back", type="secondary"):
                st.session_state.cli_chat_active = False
                st.session_state.cli_thread_id = None
                st.rerun()
        
        with col2:
            st.markdown("### 💬 Reliabot CLI - Command Mode")
        
        with col3:
            if st.button("🗑️ Clear", type="secondary"):
                st.session_state.cli_messages = []
                st.session_state.cli_chat_active = False
                st.session_state.cli_thread_id = None
                st.session_state.cli_output_data = {}
                st.rerun()
        
        st.markdown("---")
        
        # Chat container (fullscreen-style)
        chat_container = st.container(height=550)
        
        with chat_container:
            for idx, message in enumerate(st.session_state.cli_messages):
                with st.chat_message(message["role"]):
                    # Render message with smart font
                    st.markdown(f'<div class="chat-message">{message["content"]}</div>', unsafe_allow_html=True)
                    
                    # Add PDF download button for assistant messages
                    if message["role"] == "assistant" and message["content"]:
                        pdf_data = self._generate_text_pdf_report(
                            message["content"], 
                            f"Reliabot Analysis - Message {idx+1}"
                        )
                        st.download_button(
                            label="📄 Download as PDF",
                            data=pdf_data,
                            file_name=f"reliabot_output_{idx+1}.pdf",
                            mime="application/pdf",
                            key=f"pdf_message_{idx}",
                            use_container_width=False
                        )
                    
                    # Render outputs (graphs, tables, reports)
                    if "output" in message and message["output"]:
                        self._render_output(message["output"], idx)
                    
                    # Render payload data if present (AUTO_FILL workflows)
                    if "payload" in message and message["payload"]:
                        self._render_payload(message["payload"], idx)
        
        # Check if we need to generate AI response
        if st.session_state.cli_messages and st.session_state.cli_messages[-1]["role"] == "user":
            # Show dynamic status indicator
            status = random.choice(self.STATUS_INDICATORS)
            st.markdown(f'<div class="status-indicator">{status}</div>', unsafe_allow_html=True)
            
            # Generate real AI response
            prompt = st.session_state.cli_messages[-1]["content"]
            
            # Pass user message directly - the OpenAI assistant maintains conversation context via thread
            response = self._get_real_ai_response(prompt)
            
            # Only add assistant response if no error occurred
            if not response.get("error", False):
                st.session_state.cli_messages.append({
                    "role": "assistant",
                    "content": response["content"],
                    "output": response.get("output"),
                    "payload": response.get("payload")
                })
            else:
                # Show error but allow user to continue
                st.session_state.cli_messages.append({
                    "role": "assistant",
                    "content": response["content"],
                    "output": None
                })
            
            st.rerun()
        
        # Chat input at bottom
        if prompt := st.chat_input("Continue your conversation or request analysis..."):
            st.session_state.cli_messages.append({
                "role": "user",
                "content": prompt
            })
            st.rerun()
        
        # Export button
        if st.session_state.cli_messages:
            if st.button("📥 Export Chat History", use_container_width=True):
                self._export_chat_history()
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def _get_real_ai_response(self, prompt: str) -> Dict:
        """Get real AI response using AIAssistant chat_with_reliabot with proper thread management"""
        
        # Check if AI is enabled
        if not self.ai_assistant.reliabot_enabled:
            return {
                "content": "I'm sorry, but AI features are currently unavailable. Please check your OpenAI API key configuration.",
                "output": None,
                "error": True
            }
        
        try:
            # Call real AI assistant with thread management
            # IMPORTANT: Pass existing thread_id or empty string (not None)
            current_thread = st.session_state.get('cli_thread_id') or ""
            
            result = self.ai_assistant.chat_with_reliabot(
                user_message=prompt,
                thread_id=current_thread
            )
            
            # Check for errors
            if result.get("error"):
                return {
                    "content": f"I apologize, but I encountered an error: {result.get('error')}",
                    "output": None,
                    "error": True
                }
            
            # CRITICAL FIX #1: Persist thread ID for conversation continuity
            if result.get("thread_id"):
                st.session_state.cli_thread_id = result["thread_id"]
            
            # Get response text
            response_text = result.get("response")
            
            if not response_text:
                return {
                    "content": "I encountered an error processing your request. Please try again.",
                    "output": None,
                    "error": True
                }
            
            # CRITICAL FIX #2: Parse payloads and structured outputs
            # Check if response contains AUTO_FILL payloads or structured data
            parsed_response = self.ai_assistant._parse_autofill_payload(response_text)
            
            human_text = parsed_response.get("human_text", response_text)
            payload = parsed_response.get("payload")
            
            # CRITICAL FIX #3: Detect visualization/table intents from response
            output = None
            
            # Check if user or AI response indicates need for visualization
            wants_viz = any(word in prompt.lower() for word in ['chart', 'graph', 'plot', 'visualize', 'show data', 'show me', 'failure rate'])
            wants_table = any(word in prompt.lower() for word in ['table', 'list', 'summary', 'matrix', 'fmea'])
            
            # Also check if AI suggests visualization
            if 'visualization' in human_text.lower() or 'chart' in human_text.lower():
                wants_viz = True
            if 'table' in human_text.lower() or 'matrix' in human_text.lower():
                wants_table = True
            
            # Generate output if requested (with error handling)
            output = None
            viz_error_msg = None
            try:
                if wants_viz:
                    output = self._generate_sample_visualization(prompt)
                elif wants_table:
                    output = self._generate_sample_table(prompt)
            except Exception as viz_error:
                print(f"ERROR generating visualization: {viz_error}")
                viz_error_msg = f"\n\n⚠️ I encountered an error generating the visualization: {str(viz_error)}\n\nPlease try rephrasing your request or ask for a different type of output."
                output = None
            
            # Append error message to human_text if visualization failed
            if viz_error_msg:
                human_text += viz_error_msg
            
            # Handle form payloads if present
            if payload:
                st.session_state.cli_output_data[len(st.session_state.cli_messages)] = payload
            
            return {
                "content": human_text,
                "output": output,
                "payload": payload,
                "error": False
            }
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"ERROR in _get_real_ai_response: {error_details}")
            
            return {
                "content": f"I apologize, but I encountered an unexpected error. Please try again or rephrase your question.",
                "output": None,
                "error": True
            }
    
    def _generate_sample_visualization(self, prompt: str) -> Dict:
        """Generate sample visualization"""
        
        # Sample data
        df = pd.DataFrame({
            'Equipment': ['Pump A', 'Pump B', 'Compressor C', 'Heat Exchanger D', 'Valve E'],
            'Failure Rate': [12, 8, 15, 5, 20],
            'MTBF (hours)': [2400, 3600, 1800, 5000, 1200],
            'Maintenance Cost ($K)': [45, 32, 78, 25, 15]
        })
        
        # Create Plotly chart
        fig = px.bar(df, x='Equipment', y='Failure Rate', 
                     title='Equipment Failure Rate Analysis',
                     labels={'Failure Rate': 'Failures per Year'},
                     color='Failure Rate',
                     color_continuous_scale='Reds')
        
        fig.update_layout(
            height=400,
            font=dict(family='Inter, sans-serif', size=14),
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        
        return {
            "type": "chart",
            "data": df,
            "figure": fig
        }
    
    def _generate_sample_table(self, prompt: str) -> Dict:
        """Generate sample data table"""
        
        # Sample FMEA data
        df = pd.DataFrame({
            'Failure Mode': ['Seal Leakage', 'Bearing Failure', 'Motor Overheating', 'Coupling Misalignment'],
            'Severity': [8, 9, 7, 6],
            'Occurrence': [6, 4, 5, 7],
            'Detection': [5, 6, 4, 5],
            'RPN': [240, 216, 140, 210],
            'Recommended Action': ['Monthly inspection', 'Vibration monitoring', 'Temperature sensors', 'Alignment check']
        })
        
        return {
            "type": "table",
            "data": df
        }
    
    def _render_payload(self, payload: Dict, message_idx: int):
        """Render AUTO_FILL payload data for user review"""
        try:
            form_type = payload.get("form_type", "unknown")
            
            with st.expander(f"📋 {form_type.upper()} Data Extracted", expanded=True):
                st.markdown("**Equipment Information:**")
                st.write(f"- Name: {payload.get('equipment_name', 'N/A')}")
                st.write(f"- Description: {payload.get('equipment_description', 'N/A')}")
                
                # Show items count
                if form_type == "fmea":
                    items = payload.get("fmea_items", [])
                    st.write(f"- Items: {len(items)} failure modes")
                    
                    if items:
                        st.markdown("**Failure Modes Preview:**")
                        import pandas as pd
                        df = pd.DataFrame(items[:3])  # Show first 3
                        st.dataframe(df, use_container_width=True)
                        
                elif form_type == "rcm":
                    items = payload.get("rcm_items", [])
                    st.write(f"- Items: {len(items)} RCM entries")
                    
                    if items:
                        st.markdown("**RCM Items Preview:**")
                        import pandas as pd
                        df = pd.DataFrame(items[:3])  # Show first 3
                        st.dataframe(df, use_container_width=True)
                
                st.info("💡 Navigate to the FMEA Generator or RCM Generator to use this data for form filling.")
                
                # Export payload data
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"📥 Download {form_type.upper()} JSON", key=f"download_payload_{message_idx}"):
                        import json
                        json_str = json.dumps(payload, indent=2)
                        st.download_button(
                            label=f"💾 Save {form_type.upper()} Data",
                            data=json_str,
                            file_name=f"{form_type}_data_{message_idx}.json",
                            mime="application/json",
                            key=f"save_payload_{message_idx}"
                        )
                
                with col2:
                    if form_type == "fmea":
                        st.info("🔗 Use this data in FMEA Generator page")
                    elif form_type == "rcm":
                        st.info("🔗 Use this data in RCM Generator page")
        
        except Exception as e:
            st.error(f"Error rendering payload: {str(e)}")
    
    def _render_output(self, output: Dict, message_idx: int):
        """Render output (chart, table, or report)"""
        
        if not output:
            return
        
        st.markdown('<div class="output-container">', unsafe_allow_html=True)
        
        if output["type"] == "chart":
            # Render Plotly chart
            st.plotly_chart(output["figure"], use_container_width=True)
            
            # Download buttons
            col1, col2 = st.columns(2)
            
            with col1:
                # Download as CSV
                csv = output["data"].to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name=f"reliabot_data_{message_idx}.csv",
                    mime="text/csv",
                    key=f"csv_{message_idx}"
                )
            
            with col2:
                # Download as PDF
                pdf_data = self._generate_pdf_report(output["data"], f"Chart Analysis - Message {message_idx}")
                st.download_button(
                    label="📄 Download PDF",
                    data=pdf_data,
                    file_name=f"reliabot_report_{message_idx}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{message_idx}"
                )
        
        elif output["type"] == "table":
            # Render dataframe
            st.dataframe(output["data"], use_container_width=True, hide_index=True)
            
            # Download buttons
            col1, col2 = st.columns(2)
            
            with col1:
                csv = output["data"].to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name=f"reliabot_table_{message_idx}.csv",
                    mime="text/csv",
                    key=f"csv_table_{message_idx}"
                )
            
            with col2:
                pdf_data = self._generate_pdf_report(output["data"], f"Data Table - Message {message_idx}")
                st.download_button(
                    label="📄 Download PDF",
                    data=pdf_data,
                    file_name=f"reliabot_table_{message_idx}.pdf",
                    mime="application/pdf",
                    key=f"pdf_table_{message_idx}"
                )
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def _generate_pdf_report(self, df: pd.DataFrame, title: str) -> bytes:
        """Generate PDF report from dataframe"""
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Title
        title_para = Paragraph(f"<b>{title}</b>", styles['Title'])
        elements.append(title_para)
        elements.append(Spacer(1, 20))
        
        # Timestamp
        timestamp = Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
        elements.append(timestamp)
        elements.append(Spacer(1, 20))
        
        # Table data
        table_data = [df.columns.tolist()] + df.values.tolist()
        
        # Create table
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        return buffer.getvalue()
    
    def _generate_text_pdf_report(self, text_content: str, title: str) -> bytes:
        """Generate PDF report from text/markdown content"""
        import re
        from reportlab.lib.units import inch
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_CENTER
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.75*inch, bottomMargin=0.75*inch)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading1'],
            fontSize=14,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        subheading_style = ParagraphStyle(
            'CustomSubHeading',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            spaceBefore=10,
            fontName='Helvetica-Bold'
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#000000'),
            fontName='Helvetica'
        )
        
        # Title
        title_para = Paragraph(f"<b>{title}</b>", styles['Title'])
        elements.append(title_para)
        elements.append(Spacer(1, 20))
        
        # Timestamp
        timestamp = Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
        elements.append(timestamp)
        elements.append(Spacer(1, 20))
        
        # Add divider line
        elements.append(Spacer(1, 10))
        
        # Process markdown content - collect table data first
        lines = text_content.split('\n')
        current_table_data = []
        
        for line in lines:
            line = line.strip()
            
            if not line:
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                elements.append(Spacer(1, 6))
                continue
            
            # Handle markdown tables
            if '|' in line and line.startswith('|'):
                # This is a table row
                if '---' in line:
                    # Skip separator rows
                    continue
                
                # Parse table cells
                cells = [cell.strip() for cell in line.split('|')[1:-1]]
                current_table_data.append(cells)
            
            # Handle headings
            elif line.startswith('### '):
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                para = Paragraph(line.replace('### ', ''), subheading_style)
                elements.append(para)
            elif line.startswith('## '):
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                para = Paragraph(line.replace('## ', ''), heading_style)
                elements.append(para)
            elif line.startswith('# '):
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                para = Paragraph(line.replace('# ', ''), styles['Heading1'])
                elements.append(para)
            
            # Handle bold text
            elif '**' in line:
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                # Convert markdown bold to HTML bold
                line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
                para = Paragraph(line, normal_style)
                elements.append(para)
            
            # Handle bullet points
            elif line.startswith('- ') or line.startswith('* '):
                # Flush any pending table data
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                bullet_text = line[2:].strip()
                bullet_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', bullet_text)
                para = Paragraph(f"• {bullet_text}", normal_style)
                elements.append(para)
            
            # Regular text
            else:
                # Flush any pending table data before adding text
                if current_table_data:
                    table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(table)
                    current_table_data = []
                
                # Escape HTML characters and handle markdown bold
                line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
                para = Paragraph(line, normal_style)
                elements.append(para)
        
        # Flush any remaining table data
        if current_table_data:
            table = Table(current_table_data, colWidths=[1.5*inch] * len(current_table_data[0]))
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('WORDWRAP', (0, 0), (-1, -1), True)
            ]))
            elements.append(table)
        
        # Build PDF
        try:
            doc.build(elements)
        except Exception as e:
            # Fallback: simple text-only PDF if complex rendering fails
            elements = []
            elements.append(Paragraph(f"<b>{title}</b>", styles['Title']))
            elements.append(Spacer(1, 20))
            elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            elements.append(Spacer(1, 20))
            
            # Add plain text
            for line in text_content.split('\n'):
                if line.strip():
                    para = Paragraph(line, styles['Normal'])
                    elements.append(para)
            
            doc.build(elements)
        
        buffer.seek(0)
        return buffer.getvalue()
    
    def _export_chat_history(self):
        """Export entire chat history"""
        
        if not st.session_state.cli_messages:
            st.warning("No chat history to export")
            return
        
        # Create chat export
        chat_text = f"Reliabot CLI Chat Export - Command Mode\n"
        chat_text += f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        chat_text += "="*60 + "\n\n"
        
        for msg in st.session_state.cli_messages:
            role = "USER" if msg["role"] == "user" else "RELIABOT"
            chat_text += f"[{role}]:\n{msg['content']}\n\n"
        
        st.download_button(
            label="📥 Download Chat History (TXT)",
            data=chat_text,
            file_name=f"reliabot_chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )
