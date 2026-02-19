import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional
import json
from datetime import datetime
from io import BytesIO
import base64
import time
import random
import numpy as np
from scipy import stats
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as ReportLabImage
from reportlab.lib.styles import getSampleStyleSheet
from modules.ai_assistant import AIAssistant
from utils.security import sanitize_html
from utils.anthropic_report_service import AnthropicReportService
from utils.fmea_report_formatter import generate_fmea_excel, generate_fmea_pdf, format_fmea_for_chat, get_risk_level


class ReliabotCLI:
    """Fullscreen Reliabot CLI with Replit-style UI and dynamic status indicators"""
    
    # AI Status indicators
    STATUS_INDICATORS = [
        "Thinking",
        "Analyzing",
        "Processing data",
        "Strategizing",
        "Planning approach",
        "Computing solutions",
        "Investigating",
        "Generating insights",
        "Crafting response",
        "Optimizing"
    ]
    
    def __init__(self):
        self.ai_assistant = AIAssistant()
        self.report_service = AnthropicReportService()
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
        
        # Professional standard CSS
        st.markdown("""
        <style>
        /* Professional standard font */
        .reliabot-main {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif;
            font-size: 14px;
            line-height: 1.5;
            color: #333333;
        }
        
        /* Header styling */
        .reliabot-header {
            font-size: 28px;
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 0.5rem;
            margin-top: 0;
        }
        
        /* Text area styling */
        .stTextArea textarea {
            font-size: 14px !important;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            border-radius: 4px !important;
            border: 1px solid #d1d5db !important;
            padding: 12px !important;
            min-height: 200px !important;
        }
        
        .stTextArea textarea:focus {
            border-color: #3b82f6 !important;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
        }
        
        /* Button styling */
        .stButton > button {
            font-size: 14px !important;
            padding: 8px 16px !important;
            border-radius: 4px !important;
            font-weight: 500;
        }
        
        /* Status indicator */
        .status-indicator {
            display: inline-block;
            padding: 8px 12px;
            background: #f3f4f6;
            border-radius: 4px;
            font-weight: 500;
            margin: 1rem 0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            font-size: 14px;
            color: #374151;
        }
        
        /* Chat message styling */
        .chat-message {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            font-size: 14px;
            line-height: 1.6;
            color: #1f2937;
        }
        
        /* Output container */
        .output-container {
            background: #f9fafb;
            border-radius: 4px;
            padding: 12px;
            margin: 1rem 0;
            border: 1px solid #e5e7eb;
        }
        
        /* Download button styling */
        .stDownloadButton > button {
            font-size: 13px !important;
            padding: 6px 12px !important;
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
        st.markdown('<h1 class="reliabot-header">Reliabot CLI</h1>', unsafe_allow_html=True)
        st.write("Command-driven AI assistant for Asset Performance Management - Just tell me what you need")
        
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
            if st.button("Attach Files", help="Upload documents for analysis"):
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
                st.success(f"Uploaded: {uploaded_file.name}")
        
        # Example commands
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("### Example Commands")
        st.markdown("""
        **Analysis & Reports:**
        - "Create a FMEA for centrifugal pump P-101"
        - "Generate RCM analysis for heat exchanger"
        - "Perform root cause analysis for motor failure"
        - "Analyze bad actors in my maintenance data"
        
        **Reliability Charts:**
        - "Show me a Weibull distribution for beta=2, eta=1000 hours"
        - "Generate a bathtub curve for product lifecycle"
        - "Create a reliability growth chart for 10 iterations"
        - "Plot failure rate trends for my equipment"
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def _render_chat_screen(self):
        """Render the fullscreen chat interface"""
        
        st.markdown('<div class="reliabot-main">', unsafe_allow_html=True)
        
        # Compact header with back button
        col1, col2, col3 = st.columns([1, 4, 1])
        
        with col1:
            if st.button("Back", type="secondary"):
                st.session_state.cli_chat_active = False
                st.session_state.cli_thread_id = None
                st.rerun()
        
        with col2:
            st.markdown("### Reliabot CLI - Command Mode")
        
        with col3:
            if st.button("Clear", type="secondary"):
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
                    # Render message with sanitized content to prevent XSS
                    safe_content = sanitize_html(message["content"]) if message["content"] else ""
                    st.markdown(f'<div class="chat-message">{safe_content}</div>', unsafe_allow_html=True)
                    
                    # Add PDF download button for assistant messages
                    if message["role"] == "assistant" and message["content"]:
                        pdf_data = self._generate_text_pdf_report(
                            message["content"], 
                            f"Reliabot Analysis - Message {idx+1}"
                        )
                        st.download_button(
                            label="Download as PDF",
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
            if st.button("Export Chat History", use_container_width=True):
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
            
            # Get current module context if available
            current_module = st.session_state.get("current_page", "Reliabot CLI")
            auto_mode = st.session_state.get("reliabot_auto_mode", False)
            
            result = self.ai_assistant.chat_with_reliabot(
                user_message=prompt,
                thread_id=current_thread,
                current_module=current_module,
                auto_mode=auto_mode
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
            
            # Intelligent chart detection and Claude report routing
            output = None
            viz_error_msg = None
            
            try:
                # Detect specific chart types from user request
                prompt_lower = prompt.lower()
                
                # Weibull Analysis - Full Report or Just Chart
                if any(word in prompt_lower for word in ['weibull', 'reliability function', 'hazard rate', 'failure probability']):
                    import re
                    beta = 2.0
                    eta = 1000.0
                    operating_hours = 800.0
                    asset_name = "Equipment Asset"
                    
                    beta_match = re.search(r'beta\s*[=:]\s*(\d+\.?\d*)', prompt_lower)
                    if beta_match:
                        beta = float(beta_match.group(1))
                    eta_match = re.search(r'eta\s*[=:]\s*(\d+\.?\d*)', prompt_lower)
                    if eta_match:
                        eta = float(eta_match.group(1))
                    shape_match = re.search(r'shape\s*[=:]\s*(\d+\.?\d*)', prompt_lower)
                    if shape_match:
                        beta = float(shape_match.group(1))
                    scale_match = re.search(r'scale\s*[=:]\s*(\d+\.?\d*)', prompt_lower)
                    if scale_match:
                        eta = float(scale_match.group(1))
                    hours_match = re.search(r'(\d+\.?\d*)\s*(?:operating\s*)?hours?', prompt_lower)
                    if hours_match:
                        operating_hours = float(hours_match.group(1))
                    
                    if any(word in prompt_lower for word in ['analysis', 'report', 'study', 'assessment', 'complete', 'detailed', 'comprehensive', 'rul', 'remaining life']):
                        output = self.generate_weibull_analysis_report(
                            asset_name=asset_name, beta=beta, eta=eta, operating_hours=operating_hours
                        )
                    else:
                        output = self.generate_weibull_chart(beta=beta, eta=eta)
                
                # FMEA Analysis - Claude-powered professional report
                elif any(word in prompt_lower for word in ['fmea', 'failure mode', 'failure modes and effects']):
                    equipment_name = self._extract_equipment_name(prompt)
                    output = self._generate_claude_analysis_report("FMEA", equipment_name, prompt, human_text)
                
                # RCM Analysis - Claude-powered professional report
                elif any(word in prompt_lower for word in ['rcm', 'reliability centered', 'reliability-centered']):
                    equipment_name = self._extract_equipment_name(prompt)
                    output = self._generate_claude_analysis_report("RCM", equipment_name, prompt, human_text)
                
                # RCA Analysis - Claude-powered professional report
                elif any(word in prompt_lower for word in ['rca', 'root cause', '5-why', '5 why', 'fishbone', 'ishikawa', 'fault tree']):
                    equipment_name = self._extract_equipment_name(prompt)
                    methodology = "5-Why"
                    if 'fishbone' in prompt_lower or 'ishikawa' in prompt_lower:
                        methodology = "Fishbone/Ishikawa"
                    elif 'fault tree' in prompt_lower:
                        methodology = "Fault Tree Analysis"
                    elif 'barrier' in prompt_lower:
                        methodology = "Barrier Analysis"
                    output = self._generate_claude_analysis_report("RCA", equipment_name, prompt, human_text, methodology)
                
                # Bad Actor Analysis - Claude-powered professional report
                elif any(word in prompt_lower for word in ['bad actor', 'bad-actor', 'worst performer', 'chronic failure', 'problem equipment']):
                    output = self._generate_claude_analysis_report("Bad Actor", "Multiple Equipment", prompt, human_text)
                
                # PM Optimization - Claude-powered professional report
                elif any(word in prompt_lower for word in ['pm optim', 'preventive maintenance optim', 'maintenance interval', 'pm schedule', 'maintenance optimization']):
                    output = self._generate_claude_analysis_report("PM Optimization", "Equipment Fleet", prompt, human_text)
                
                # Criticality Analysis - Claude-powered professional report
                elif any(word in prompt_lower for word in ['criticality', 'critical equipment', 'equipment ranking', 'risk ranking']):
                    equipment_name = self._extract_equipment_name(prompt)
                    output = self._generate_claude_analysis_report("Criticality", equipment_name, prompt, human_text)
                
                # Bathtub curve
                elif any(word in prompt_lower for word in ['bathtub', 'infant mortality', 'wear-out', 'product lifecycle', 'product life cycle']):
                    output = self.generate_bathtub_curve()
                
                # Reliability growth curves
                elif any(word in prompt_lower for word in ['reliability growth', 'mtbf growth', 'design iteration']):
                    import re
                    iterations = 10
                    iter_match = re.search(r'(\d+)\s*iteration', prompt_lower)
                    if iter_match:
                        iterations = int(iter_match.group(1))
                    output = self.generate_reliability_growth_curve(iterations=iterations)
                
                # Generic charts/visualizations
                elif any(word in prompt_lower for word in ['chart', 'graph', 'plot', 'visualize', 'show data', 'failure rate']):
                    output = self._generate_sample_visualization(prompt)
                
                # General analysis/report requests - Claude-enhanced
                elif any(kw in prompt_lower for kw in ['report', 'analysis', 'assessment', 'generate report',
                                                        'create report', 'detailed analysis', 'comprehensive',
                                                        'maintenance strategy', 'recommendation']):
                    output = self._generate_claude_general_report(prompt, human_text)
                
            except Exception as viz_error:
                viz_error_msg = "\n\nI encountered an error generating the report. Please try rephrasing your request."
                output = None
            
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
            return {
                "content": "I apologize, but I encountered an unexpected error. Please try again or rephrase your question.",
                "output": None,
                "error": True
            }
    
    def generate_weibull_chart(self, beta: float = 2.0, eta: float = 1000.0, title: str = "Weibull Distribution Analysis") -> Dict:
        """
        Generate comprehensive Weibull distribution charts
        
        Args:
            beta: Shape parameter (β) - controls curve shape
                  β < 1: Decreasing failure rate (infant mortality)
                  β = 1: Constant failure rate (exponential)
                  β > 1: Increasing failure rate (wear-out)
            eta: Scale parameter (η) - characteristic life in hours
            title: Chart title
        """
        # Time range
        t = np.linspace(0.01, eta * 3, 500)
        
        # Weibull reliability function: R(t) = exp(-(t/eta)^beta)
        reliability = np.exp(-(t/eta)**beta)
        
        # Failure probability (CDF): F(t) = 1 - R(t)
        failure_prob = 1 - reliability
        
        # Probability density function: f(t) = (beta/eta) * (t/eta)^(beta-1) * exp(-(t/eta)^beta)
        pdf = (beta/eta) * (t/eta)**(beta-1) * np.exp(-(t/eta)**beta)
        
        # Hazard rate (failure rate): h(t) = (beta/eta) * (t/eta)^(beta-1)
        hazard_rate = (beta/eta) * (t/eta)**(beta-1)
        
        # Create subplot figure
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Reliability Function R(t)', 'Failure Probability F(t)',
                          'Probability Density f(t)', 'Hazard Rate h(t)'),
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )
        
        # Reliability function
        fig.add_trace(go.Scatter(x=t, y=reliability, name='R(t)', 
                                line=dict(color='#2563eb', width=2.5)), row=1, col=1)
        
        # Failure probability
        fig.add_trace(go.Scatter(x=t, y=failure_prob, name='F(t)', 
                                line=dict(color='#dc2626', width=2.5)), row=1, col=2)
        
        # PDF
        fig.add_trace(go.Scatter(x=t, y=pdf, name='f(t)', 
                                line=dict(color='#16a34a', width=2.5)), row=2, col=1)
        
        # Hazard rate
        fig.add_trace(go.Scatter(x=t, y=hazard_rate, name='h(t)', 
                                line=dict(color='#ea580c', width=2.5)), row=2, col=2)
        
        # Update axes
        fig.update_xaxes(title_text="Time (hours)", row=1, col=1)
        fig.update_xaxes(title_text="Time (hours)", row=1, col=2)
        fig.update_xaxes(title_text="Time (hours)", row=2, col=1)
        fig.update_xaxes(title_text="Time (hours)", row=2, col=2)
        
        fig.update_yaxes(title_text="Reliability", row=1, col=1)
        fig.update_yaxes(title_text="Probability", row=1, col=2)
        fig.update_yaxes(title_text="Density", row=2, col=1)
        fig.update_yaxes(title_text="Failure Rate", row=2, col=2)
        
        # Overall layout
        fig.update_layout(
            title_text=f"{title}<br><sub>β={beta}, η={eta} hours</sub>",
            height=700,
            showlegend=False,
            font=dict(family='Inter, sans-serif', size=12)
        )
        
        # Create data table
        df = pd.DataFrame({
            'Time (hours)': t[::50],
            'Reliability R(t)': reliability[::50],
            'Failure Prob F(t)': failure_prob[::50],
            'Hazard Rate h(t)': hazard_rate[::50]
        })
        
        return {
            "type": "chart",
            "data": df,
            "figure": fig
        }
    
    def generate_bathtub_curve(self, title: str = "Bathtub Curve - Product Life Cycle") -> Dict:
        """Generate the classic bathtub curve showing failure rate over product lifetime"""
        t = np.linspace(0, 100, 500)
        
        # Bathtub curve: high at start (infant mortality), low in middle (useful life), high at end (wear-out)
        infant_mortality = 2.5 * np.exp(-t/10)
        useful_life = 0.3 * np.ones_like(t)
        wear_out = 0.001 * t**2
        
        failure_rate = infant_mortality + useful_life + wear_out
        
        fig = go.Figure()
        
        # Overall bathtub curve
        fig.add_trace(go.Scatter(x=t, y=failure_rate, name='Failure Rate',
                                line=dict(color='#1e40af', width=3),
                                fill='tozeroy', fillcolor='rgba(30, 64, 175, 0.1)'))
        
        # Add phase annotations
        fig.add_vrect(x0=0, x1=20, fillcolor="rgba(239, 68, 68, 0.1)", 
                     annotation_text="Infant Mortality", annotation_position="top left")
        fig.add_vrect(x0=20, x1=75, fillcolor="rgba(34, 197, 94, 0.1)", 
                     annotation_text="Useful Life", annotation_position="top")
        fig.add_vrect(x0=75, x1=100, fillcolor="rgba(251, 146, 60, 0.1)", 
                     annotation_text="Wear-Out", annotation_position="top right")
        
        fig.update_layout(
            title=title,
            xaxis_title="Product Life Cycle (%)",
            yaxis_title="Failure Rate λ(t)",
            height=450,
            font=dict(family='Inter, sans-serif', size=13),
            showlegend=False
        )
        
        df = pd.DataFrame({
            'Life Cycle (%)': t,
            'Failure Rate': failure_rate
        })
        
        return {
            "type": "chart",
            "data": df,
            "figure": fig
        }
    
    def generate_reliability_growth_curve(self, iterations: int = 10, title: str = "Reliability Growth Curve") -> Dict:
        """Generate reliability growth curve showing improvement over design iterations"""
        n = np.arange(1, iterations + 1)
        
        # Duane model: MTBF growth with lambda = a * t^(-b)
        # Simulating MTBF improvement
        mtbf = 500 * (1 - np.exp(-0.4 * n))  # Asymptotic approach to target
        reliability = 1 - np.exp(-1000/mtbf)  # Reliability at mission time = 1000 hours
        
        fig = go.Figure()
        
        # MTBF growth
        fig.add_trace(go.Scatter(x=n, y=mtbf, name='MTBF',
                                mode='lines+markers',
                                line=dict(color='#059669', width=2.5),
                                marker=dict(size=8)))
        
        fig.update_layout(
            title=title,
            xaxis_title="Design Iteration",
            yaxis_title="MTBF (hours)",
            height=400,
            font=dict(family='Inter, sans-serif', size=13),
            showlegend=False
        )
        
        df = pd.DataFrame({
            'Iteration': n,
            'MTBF (hours)': mtbf,
            'Reliability': reliability
        })
        
        return {
            "type": "chart",
            "data": df,
            "figure": fig
        }
    
    def generate_weibull_analysis_report(self, asset_name: str = "Equipment Asset", 
                                         beta: float = 2.0, eta: float = 1000.0,
                                         operating_hours: float = 800.0,
                                         prepared_by: str = "Reliability Engineer") -> Dict:
        """
        Generate comprehensive Weibull Analysis Study Report following professional standards
        
        Args:
            asset_name: Name/tag of asset being analyzed
            beta: Shape parameter (β)
            eta: Scale parameter (η) - characteristic life in hours
            operating_hours: Current operating hours for RUL calculation
            prepared_by: Name of engineer preparing report
        
        Returns:
            Dict with report content, charts, and data tables
        """
        from datetime import datetime
        
        # Calculate key metrics
        t_mission = eta  # Mission time
        
        # Reliability at current operating hours
        R_current = np.exp(-(operating_hours/eta)**beta)
        
        # Failure probability at current operating hours
        F_current = 1 - R_current
        
        # Hazard rate at current operating hours
        h_current = (beta/eta) * (operating_hours/eta)**(beta-1)
        
        # B10 life (10% failure)
        B10 = eta * (np.log(1/0.9))**(1/beta)
        
        # B50 life (50% failure - median life)
        B50 = eta * (np.log(2))**(1/beta)
        
        # Remaining Useful Life (RUL) - hours until 90% reliability
        target_reliability = 0.90
        if R_current > target_reliability:
            t_target = eta * (np.log(1/target_reliability))**(1/beta)
            RUL = max(0, t_target - operating_hours)
        else:
            RUL = 0
        
        # RUL confidence range (simplified)
        RUL_lower = RUL * 0.85
        RUL_upper = RUL * 1.15
        
        # Failure behavior classification
        if beta < 1:
            failure_behavior = "Infant Mortality (Decreasing Failure Rate)"
            failure_phase = "Early-Life Failures"
            recommendation_priority = "Quality control, burn-in testing, design review"
        elif beta == 1:
            failure_behavior = "Random Failures (Constant Failure Rate)"
            failure_phase = "Useful Life Period"
            recommendation_priority = "Condition monitoring, predictive maintenance"
        else:
            failure_behavior = "Wear-Out (Increasing Failure Rate)"
            failure_phase = "End-of-Life / Degradation Phase"
            recommendation_priority = "Age-based replacement, preventive overhaul"
        
        # Generate timestamp
        report_date = datetime.now().strftime("%d/%m/%Y")
        
        # Build professional report
        report = f"""
# Weibull Reliability Analysis Study Report

---

## 1. Report Identification

| Item | Description |
|------|-------------|
| **Title** | Weibull Reliability Analysis Study |
| **System / Asset** | {asset_name} |
| **Prepared By** | {prepared_by} |
| **Date** | {report_date} |
| **Revision** | Rev 0 |

---

## 2. Executive Summary

This Weibull analysis evaluates the reliability characteristics of **{asset_name}** using statistical failure distribution modeling. The analysis reveals:

- **Weibull Shape Parameter (β):** {beta:.2f}
- **Scale Parameter (η):** {eta:.0f} hours
- **Failure Behavior:** {failure_behavior}
- **Current Operating Hours:** {operating_hours:.0f} hours
- **Current Reliability:** {R_current*100:.2f}%
- **Estimated Remaining Useful Life (RUL):** {RUL:.0f} hours
- **B10 Life:** {B10:.0f} hours (10% failure point)
- **B50 Life (Median):** {B50:.0f} hours

**Key Finding:** The asset is in the **{failure_phase}** phase of its lifecycle.

---

## 3. Objective of Study

The purpose of this Weibull analysis is to:

- Determine the reliability pattern and failure behavior of {asset_name}
- Estimate the probability of future failures
- Evaluate current system health and remaining life
- Support maintenance strategy optimization and spare parts planning
- Provide data-driven recommendations for life extension or replacement decisions

---

## 4. Weibull Distribution Parameters

### 4.1 Calculated Parameters

| Parameter | Symbol | Value | Interpretation |
|-----------|--------|-------|----------------|
| **Shape Factor** | β | {beta:.2f} | {failure_behavior} |
| **Scale Parameter** | η | {eta:.0f} hours | Characteristic life (63.2% failure point) |
| **Location Parameter** | γ | 0 hours | Failure-free period (2-parameter model) |

### 4.2 Interpretation of β (Shape Factor)

**β = {beta:.2f}** indicates:

"""
        
        if beta < 1:
            report += f"""
- **Decreasing failure rate** - failures are more likely early in life
- **Root causes:** Manufacturing defects, installation errors, quality issues
- **Implication:** Early failures dominate; infant mortality phase
"""
        elif beta == 1:
            report += f"""
- **Constant failure rate** - failures occur randomly over time
- **Root causes:** Random events, external stresses, unpredictable conditions
- **Implication:** Exponential distribution; memoryless property
"""
        else:
            report += f"""
- **Increasing failure rate** - failures accelerate with age/usage
- **Root causes:** Wear, fatigue, corrosion, degradation
- **Implication:** Age-related failures; wear-out phase
"""
        
        report += f"""

---

## 5. Reliability & Hazard Analysis

### 5.1 Current Status Metrics

| Metric | Value |
|--------|-------|
| **Reliability R(t) at {operating_hours:.0f} hours** | {R_current*100:.2f}% |
| **Failure Probability F(t)** | {F_current*100:.2f}% |
| **Hazard Rate h(t)** | {h_current:.6f} failures/hour |
| **B10 Life** | {B10:.0f} hours |
| **B50 Life (Median)** | {B50:.0f} hours |

**B10 = {B10:.0f} hours** means 10% of units are expected to fail by this time.  
**B50 = {B50:.0f} hours** is the median life - 50% failure probability.

### 5.2 Remaining Useful Life (RUL)

**Estimated RUL:** {RUL:.0f} hours

**Confidence Range:** {RUL_lower:.0f} to {RUL_upper:.0f} hours

This estimate assumes operation continues under similar conditions and targets 90% reliability threshold.

---

## 6. Key Findings

**Current Reliability State:**
- The asset has {R_current*100:.2f}% reliability after {operating_hours:.0f} operating hours
- Failure probability is {F_current*100:.2f}%
- The asset is operating in the **{failure_phase}** region

**Failure Pattern Insights:**
- Shape parameter β = {beta:.2f} confirms **{failure_behavior}**
- Characteristic life η = {eta:.0f} hours provides the time scale reference
- {'The asset has substantial remaining life' if RUL > 100 else 'The asset is approaching end of useful life'}

**Risk Assessment:**
"""
        
        if R_current > 0.90:
            report += f"- **Low risk** - Reliability is above 90%\n"
        elif R_current > 0.75:
            report += f"- **Moderate risk** - Reliability between 75-90%\n"
        else:
            report += f"- **High risk** - Reliability below 75%\n"
        
        report += f"""
---

## 7. Recommendations

Based on the Weibull analysis findings (β = {beta:.2f}, η = {eta:.0f} hours):

### Primary Actions:

**1. Maintenance Strategy:**
   - **Priority:** {recommendation_priority}
"""
        
        if beta < 1:
            report += """   - Implement quality assurance checks for new installations
   - Review supplier quality and manufacturing processes
   - Consider burn-in period for new units
"""
        elif beta > 1:
            report += """   - Establish age-based replacement program
   - Schedule preventive overhaul before B10 life
   - Implement condition monitoring for wear indicators
"""
        else:
            report += """   - Maintain random failure mitigation strategies
   - Focus on condition-based monitoring
   - Keep adequate spares inventory
"""
        
        report += f"""
**2. Inspection & Monitoring:**
"""
        
        if RUL > 500:
            report += f"""   - Continue routine inspection intervals
   - Monitor performance trending
"""
        elif RUL > 100:
            report += f"""   - Increase inspection frequency
   - Implement predictive monitoring
   - Prepare replacement/overhaul planning
"""
        else:
            report += f"""   - IMMEDIATE ACTION REQUIRED
   - Critical monitoring essential
   - Prepare for imminent replacement
"""
        
        report += f"""
**3. Spares & Life Extension:**
   - Maintain critical spares for failure modes typical at β = {beta:.2f}
   - {'Consider life extension feasibility study' if RUL > 200 else 'Plan replacement acquisition'}
   - Budget for {'preventive replacement' if beta > 1 else 'corrective maintenance'}

**4. Data Collection:**
   - Continue tracking failure events for model refinement
   - Record operating conditions and stresses
   - Update Weibull parameters with new failure data

---

## 8. Conclusion

The Weibull analysis of **{asset_name}** reveals it is in the **{failure_phase}** phase with:

- Shape parameter β = {beta:.2f} indicating **{failure_behavior}**
- Current reliability of **{R_current*100:.2f}%** at {operating_hours:.0f} hours
- Estimated remaining useful life of **{RUL:.0f} hours**

**Critical Actions:**
"""
        
        if R_current < 0.80:
            report += f"- URGENT: Asset reliability below 80% - immediate attention required\n"
        
        if RUL < 100:
            report += f"- URGENT: Low RUL - plan replacement within {RUL:.0f} hours\n"
        
        report += f"""- Implement {recommendation_priority}
- {'Schedule replacement planning' if beta > 1 and RUL < 500 else 'Continue monitoring and data collection'}

**Next Steps:**
1. Review and approve recommendations
2. Update maintenance procedures accordingly
3. Schedule next Weibull analysis after 500 operating hours or next failure event

---

## 9. Charts & Visualizations

See attached Weibull distribution charts showing:
- Reliability function R(t)
- Failure probability F(t)
- Probability density f(t)
- Hazard rate h(t)

---

## 10. Appendices

### A. Weibull Formulas Used

- **Reliability:** R(t) = exp(-(t/η)^β)
- **Failure Probability:** F(t) = 1 - R(t)
- **Hazard Rate:** h(t) = (β/η) × (t/η)^(β-1)
- **B-Life:** t_B = η × (ln(1/(1-B)))^(1/β)

### B. Parameter Summary Table

| Parameter | Value |
|-----------|-------|
| β (shape) | {beta:.2f} |
| η (scale) | {eta:.0f} hours |
| Operating Hours | {operating_hours:.0f} hours |
| R(t) Current | {R_current*100:.2f}% |
| B10 | {B10:.0f} hours |
| B50 | {B50:.0f} hours |
| RUL | {RUL:.0f} hours |

---

**Report Generated:** {report_date}  
**Analysis Tool:** APM-AI Reliabot CLI  
**Model:** 2-Parameter Weibull Distribution

---
"""
        
        # Generate the Weibull chart
        chart_result = self.generate_weibull_chart(beta=beta, eta=eta, 
                                                   title=f"Weibull Analysis - {asset_name}")
        
        metrics = {
            "beta": beta,
            "eta": eta,
            "operating_hours": operating_hours,
            "reliability": R_current,
            "failure_prob": F_current,
            "hazard_rate": h_current,
            "B10": B10,
            "B50": B50,
            "RUL": RUL,
            "RUL_lower": RUL_lower,
            "RUL_upper": RUL_upper,
            "failure_behavior": failure_behavior,
            "chart_figure": chart_result.get("figure") if chart_result else None
        }
        
        if self.report_service.enabled:
            try:
                claude_narrative = self.report_service.generate_weibull_report_narrative(metrics)
                if claude_narrative:
                    report += f"""

---

## 11. Expert Analysis (AI-Enhanced)

{claude_narrative}

---
"""
            except Exception:
                pass
        
        return {
            "type": "weibull_report",
            "report": report,
            "chart": chart_result,
            "metrics": metrics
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
        
        if output["type"] == "fmea_structured_report":
            st.markdown("---")
            st.markdown("### FMEA Report (IEC 60812 / SAE J1739)")
            st.markdown(f"*Generated by AI Analysis Engine | {datetime.now().strftime('%B %d, %Y')}*")
            st.markdown("---")
            
            st.markdown(output["content"])
            
            st.markdown("---")
            st.markdown("#### Download Professional Reports")
            col1, col2, col3 = st.columns(3)
            
            fmea_data = output.get("fmea_data", {})
            
            with col1:
                try:
                    excel_bytes = generate_fmea_excel(fmea_data)
                    st.download_button(
                        label="Download Excel Report (5 Sheets)",
                        data=excel_bytes,
                        file_name=f"FMEA_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key=f"fmea_excel_{message_idx}"
                    )
                except Exception as e:
                    st.info(f"Excel download temporarily unavailable.")
            
            with col2:
                try:
                    pdf_bytes = generate_fmea_pdf(fmea_data)
                    st.download_button(
                        label="Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"FMEA_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf",
                        key=f"fmea_pdf_{message_idx}"
                    )
                except Exception as e:
                    st.info(f"PDF download temporarily unavailable.")
            
            with col3:
                st.download_button(
                    label="Download Markdown Report",
                    data=output["content"],
                    file_name=f"FMEA_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                    mime="text/markdown",
                    key=f"fmea_md_{message_idx}"
                )
        
        elif output["type"] == "claude_report":
            st.markdown("---")
            report_type = output.get("report_type", "Analysis")
            st.markdown(f"### {report_type} Report")
            st.markdown(f"*Generated by AI Analysis Engine | {datetime.now().strftime('%B %d, %Y')}*")
            st.markdown("---")
            
            st.markdown(output["content"])
            
            st.markdown("---")
            col1, col2 = st.columns(2)
            
            with col1:
                try:
                    pdf_bytes = self._generate_claude_report_pdf(
                        output["content"],
                        output.get("report_title", "Analysis Report"),
                        output.get("report_type", "Analysis")
                    )
                    st.download_button(
                        label="Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"{report_type.lower().replace(' ', '_')}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf",
                        key=f"claude_pdf_{message_idx}"
                    )
                except Exception:
                    st.info("PDF download temporarily unavailable. Use Markdown download.")
            
            with col2:
                st.download_button(
                    label="Download Markdown Report",
                    data=output["content"],
                    file_name=f"{report_type.lower().replace(' ', '_')}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                    mime="text/markdown",
                    key=f"claude_md_{message_idx}"
                )
        
        elif output["type"] == "weibull_report":
            st.markdown("---")
            st.markdown("### Weibull Reliability Analysis Report")
            st.markdown(f"*Generated by AI Analysis Engine | {datetime.now().strftime('%B %d, %Y')}*")
            st.markdown("---")
            
            st.markdown(output["report"])
            
            st.markdown("---")
            st.markdown("### Weibull Distribution Charts")
            chart_data = output.get("chart", {})
            if chart_data and "figure" in chart_data:
                st.plotly_chart(chart_data["figure"], use_container_width=True)
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                try:
                    pdf_bytes = self._generate_weibull_report_pdf(output["report"], output.get("metrics", {}))
                    st.download_button(
                        label="Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"weibull_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf",
                        key=f"weibull_pdf_{message_idx}"
                    )
                except Exception:
                    st.info("PDF download temporarily unavailable. Use Markdown download.")
            
            with col2:
                if chart_data and "data" in chart_data:
                    csv_data = chart_data["data"].to_csv(index=False)
                    st.download_button(
                        label="Download CSV Data",
                        data=csv_data,
                        file_name=f"weibull_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        key=f"weibull_csv_{message_idx}"
                    )
            
            with col3:
                st.download_button(
                    label="Download Markdown",
                    data=output["report"],
                    file_name=f"weibull_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                    mime="text/markdown",
                    key=f"weibull_md_{message_idx}"
                )
        
        elif output["type"] == "chart":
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
    
    def _generate_weibull_report_pdf(self, report_text: str, metrics: Dict) -> bytes:
        """Generate professional PDF for Weibull Analysis Report with embedded charts"""
        from reportlab.lib.units import inch
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
        from reportlab.platypus import PageBreak, KeepTogether
        from PIL import Image as PILImage
        import re
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=letter,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch,
            leftMargin=0.75*inch,
            rightMargin=0.75*inch
        )
        elements = []
        
        # Custom Styles
        styles = getSampleStyleSheet()
        
        # Title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=18,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        # Heading styles
        h1_style = ParagraphStyle(
            'CustomH1',
            parent=styles['Heading1'],
            fontSize=14,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=12,
            spaceBefore=16,
            fontName='Helvetica-Bold'
        )
        
        h2_style = ParagraphStyle(
            'CustomH2',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        h3_style = ParagraphStyle(
            'CustomH3',
            parent=styles['Heading3'],
            fontSize=11,
            textColor=colors.HexColor('#444444'),
            spaceAfter=8,
            spaceBefore=10,
            fontName='Helvetica-Bold'
        )
        
        # Normal text style
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#000000'),
            alignment=TA_JUSTIFY,
            fontName='Helvetica'
        )
        
        # Bullet style
        bullet_style = ParagraphStyle(
            'CustomBullet',
            parent=normal_style,
            leftIndent=20,
            spaceAfter=6
        )
        
        # Title Page
        elements.append(Spacer(1, 1*inch))
        title_para = Paragraph("<b>WEIBULL RELIABILITY ANALYSIS REPORT</b>", title_style)
        elements.append(title_para)
        elements.append(Spacer(1, 0.3*inch))
        
        # Subtitle
        timestamp = Paragraph(
            f"<i>Generated: {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</i>", 
            ParagraphStyle('Subtitle', parent=normal_style, alignment=TA_CENTER, fontSize=9)
        )
        elements.append(timestamp)
        elements.append(Spacer(1, 0.5*inch))
        
        # Add horizontal line
        elements.append(Table([['']], colWidths=[6.5*inch], style=TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 2, colors.grey),
        ])))
        elements.append(Spacer(1, 0.3*inch))
        
        # Parse markdown and extract tables
        lines = report_text.split('\n')
        i = 0
        current_table = []
        in_table = False
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines and separators
            if not line or line == '---':
                if in_table and current_table:
                    # Render the accumulated table
                    elements.append(self._render_markdown_table(current_table))
                    elements.append(Spacer(1, 12))
                    current_table = []
                    in_table = False
                elif not in_table:
                    elements.append(Spacer(1, 8))
                i += 1
                continue
            
            # Detect table rows
            if line.startswith('|'):
                in_table = True
                # Skip separator lines (|---|---|)
                if not re.match(r'^\|[\s\-:]+\|', line):
                    current_table.append(line)
                i += 1
                continue
            else:
                # End of table if we were in one
                if in_table and current_table:
                    elements.append(self._render_markdown_table(current_table))
                    elements.append(Spacer(1, 12))
                    current_table = []
                    in_table = False
            
            # Headers
            if line.startswith('# '):
                elements.append(PageBreak())
                # Convert bold in headers too
                header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[2:])
                para = Paragraph(header_text, h1_style)
                elements.append(para)
            elif line.startswith('## '):
                header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[3:])
                para = Paragraph(header_text, h2_style)
                elements.append(para)
            elif line.startswith('### '):
                header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[4:])
                para = Paragraph(header_text, h3_style)
                elements.append(para)
            # Bullet points - apply bold conversion
            elif line.startswith('- '):
                bullet_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[2:])
                para = Paragraph(f"• {bullet_text}", bullet_style)
                elements.append(para)
            # Bold text
            elif line.startswith('**') and line.endswith('**'):
                para = Paragraph(f"<b>{line[2:-2]}</b>", normal_style)
                elements.append(para)
                elements.append(Spacer(1, 6))
            # Regular text
            else:
                # Convert markdown bold (**text**) to HTML
                line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
                para = Paragraph(line, normal_style)
                elements.append(para)
                elements.append(Spacer(1, 6))
            
            i += 1
        
        # Render any remaining table
        if current_table:
            elements.append(self._render_markdown_table(current_table))
            elements.append(Spacer(1, 12))
        
        # Add page break before charts section
        elements.append(PageBreak())
        elements.append(Paragraph("<b>WEIBULL DISTRIBUTION CHARTS</b>", h1_style))
        elements.append(Spacer(1, 12))
        
        # Embed the Weibull chart if available
        if 'chart_figure' in metrics and metrics['chart_figure'] is not None:
            fig = metrics['chart_figure']
            try:
                # Convert Plotly figure to image using kaleido
                img_bytes = fig.to_image(format="png", width=700, height=600, engine="kaleido")
                img_buffer = BytesIO(img_bytes)
                
                # Create image for PDF
                img = ReportLabImage(img_buffer, width=6*inch, height=5.14*inch)
                elements.append(img)
                elements.append(Spacer(1, 12))
            except (ImportError, ValueError, RuntimeError) as e:
                # Fallback if kaleido is not available or fails
                try:
                    # Try alternative static image export
                    img_bytes = fig.to_image(format="png", width=700, height=600)
                    img_buffer = BytesIO(img_bytes)
                    img = ReportLabImage(img_buffer, width=6*inch, height=5.14*inch)
                    elements.append(img)
                    elements.append(Spacer(1, 12))
                except Exception as inner_e:
                    # Final fallback: informative message
                    elements.append(Paragraph(
                        "<i>Note: Chart visualization requires kaleido package for PDF embedding. "
                        "Please download the chart separately or install kaleido. "
                        f"Technical details: {str(inner_e)}</i>", 
                        normal_style
                    ))
                    elements.append(Spacer(1, 12))
        
        # Add metrics summary table at end
        elements.append(PageBreak())
        elements.append(Paragraph("<b>KEY METRICS SUMMARY</b>", h1_style))
        elements.append(Spacer(1, 12))
        
        # Create metrics table with proper formatting
        if metrics:
            table_data = [
                [Paragraph('<b>Metric</b>', normal_style), Paragraph('<b>Value</b>', normal_style)]
            ]
            
            # Add metrics with proper formatting
            table_data.append([
                Paragraph('Shape Parameter (β)', normal_style),
                Paragraph(f"{metrics.get('beta', 'N/A'):.3f}", normal_style)
            ])
            table_data.append([
                Paragraph('Scale Parameter (η)', normal_style),
                Paragraph(f"{metrics.get('eta', 'N/A'):.1f} hours", normal_style)
            ])
            table_data.append([
                Paragraph('Current Operating Hours', normal_style),
                Paragraph(f"{metrics.get('operating_hours', 'N/A'):.1f} hours", normal_style)
            ])
            table_data.append([
                Paragraph('Current Reliability R(t)', normal_style),
                Paragraph(f"{metrics.get('reliability', 0)*100:.2f}%", normal_style)
            ])
            table_data.append([
                Paragraph('B10 Life (10% failure)', normal_style),
                Paragraph(f"{metrics.get('B10', 'N/A'):.1f} hours", normal_style)
            ])
            table_data.append([
                Paragraph('B50 Life (Median life)', normal_style),
                Paragraph(f"{metrics.get('B50', 'N/A'):.1f} hours", normal_style)
            ])
            table_data.append([
                Paragraph('Remaining Useful Life (RUL)', normal_style),
                Paragraph(f"{metrics.get('RUL', 'N/A'):.1f} hours", normal_style)
            ])
            
            # Create table with automatic column widths
            col_widths = [3.5*inch, 2.5*inch]
            table = Table(table_data, colWidths=col_widths)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f5f5f5')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BOX', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
    
    def _render_markdown_table(self, table_lines: list) -> Table:
        """Convert markdown table to ReportLab Table with proper formatting"""
        from reportlab.lib.units import inch
        from reportlab.lib.styles import ParagraphStyle
        
        # Parse table data
        table_data = []
        for line in table_lines:
            # Remove leading/trailing pipes and split
            cells = [cell.strip() for cell in line.strip('|').split('|')]
            table_data.append(cells)
        
        if not table_data:
            # Return empty table instead of Spacer to satisfy type checking
            return Table([['']], colWidths=[1*inch])
        
        # Normalize table data - ensure all rows have same column count
        max_cols = max(len(row) for row in table_data)
        normalized_data = []
        for row in table_data:
            # Pad short rows with empty strings
            if len(row) < max_cols:
                row = row + [''] * (max_cols - len(row))
            # Truncate long rows
            elif len(row) > max_cols:
                row = row[:max_cols]
            normalized_data.append(row)
        
        table_data = normalized_data
        
        # Calculate column widths based on content
        num_cols = max_cols
        # Available width (letter size - margins)
        available_width = 6.5 * inch
        col_width = available_width / num_cols
        
        # Create Paragraph objects for each cell to handle text wrapping
        styles = getSampleStyleSheet()
        normal_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontSize=9,
            leading=11,
            fontName='Helvetica'
        )
        
        header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontSize=9,
            leading=11,
            fontName='Helvetica-Bold'
        )
        
        formatted_data = []
        for i, row in enumerate(table_data):
            formatted_row = []
            for cell in row:
                # Use bold for first row (header)
                style = header_style if i == 0 else normal_style
                # Convert markdown bold (**text**) to HTML <b>text</b>
                import re
                cell = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', cell)
                formatted_row.append(Paragraph(cell, style))
            formatted_data.append(formatted_row)
        
        # Create table with equal column widths
        table = Table(formatted_data, colWidths=[col_width] * num_cols)
        
        # Apply styling
        table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            # Data rows
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BOX', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _extract_equipment_name(self, prompt: str) -> str:
        """Extract equipment name from user prompt"""
        import re
        patterns = [
            r'(?:for|of|on)\s+(?:the\s+)?([A-Za-z][\w\s\-]+(?:pump|motor|compressor|valve|exchanger|turbine|generator|fan|blower|conveyor|boiler|vessel|tank|reactor|separator|filter|heater|cooler|dryer|mixer|agitator|centrifuge|crusher))',
            r'(?:for|of|on)\s+(?:the\s+)?([A-Z][\w\-]+\s*[\w\-]*\s*[A-Z0-9\-]+)',
            r'(?:for|of|on)\s+(?:the\s+)?(.+?)(?:\s+(?:equipment|system|unit|asset|machine))',
            r'(?:for|of|on)\s+(?:the\s+)?([A-Za-z][\w\s\-]{2,30}?)(?:\.|$|,|\s+with|\s+using|\s+and)',
        ]
        for pattern in patterns:
            match = re.search(pattern, prompt, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                if len(name) > 3 and name.lower() not in ['the', 'this', 'that', 'analysis', 'report']:
                    return name
        return "Equipment Asset"
    
    def _generate_claude_analysis_report(self, report_type: str, equipment_name: str, 
                                         prompt: str, ai_context: str, methodology: str = "") -> Dict:
        """Generate professional analysis report using Claude for any report type"""
        if not self.report_service.enabled:
            return self._fallback_report(report_type, equipment_name, ai_context)
        
        try:
            report_content = None
            title_suffix = methodology if methodology else report_type
            
            if report_type == "FMEA":
                fmea_data = self.report_service.generate_fmea_report_content(
                    equipment_name=equipment_name,
                    equipment_type=equipment_name,
                    failure_modes=[],
                    operating_context=f"User request: {prompt}\nAI Context: {ai_context[:2000]}"
                )
                if fmea_data and isinstance(fmea_data, dict) and "fmea_items" in fmea_data:
                    chat_content = format_fmea_for_chat(fmea_data)
                    return {
                        "type": "fmea_structured_report",
                        "report_title": f"FMEA - {equipment_name}",
                        "report_type": "FMEA",
                        "content": chat_content,
                        "fmea_data": fmea_data,
                        "equipment_name": equipment_name
                    }
                elif fmea_data and isinstance(fmea_data, str):
                    report_content = fmea_data
                else:
                    return self._fallback_report(report_type, equipment_name, ai_context)
            elif report_type == "RCM":
                report_content = self.report_service.generate_rcm_report_content(
                    equipment_name=equipment_name,
                    rcm_items=[],
                    operating_context=f"User request: {prompt}\nAI Context: {ai_context[:2000]}"
                )
            elif report_type == "RCA":
                rca_data = {
                    "equipment": equipment_name,
                    "user_request": prompt,
                    "ai_analysis": ai_context[:2000],
                    "methodology": methodology or "5-Why"
                }
                report_content = self.report_service.generate_rca_report_content(
                    rca_data=rca_data, methodology=methodology or "5-Why"
                )
                title_suffix = f"RCA ({methodology or '5-Why'})"
            elif report_type == "Bad Actor":
                report_content = self.report_service.generate_bad_actor_report_content(
                    bad_actors=[],
                    analysis_period=f"User request: {prompt}\nAI Context: {ai_context[:2000]}"
                )
            elif report_type == "PM Optimization":
                report_content = self.report_service.generate_pm_optimization_report(
                    equipment_data=[{"user_request": prompt, "ai_context": ai_context[:2000]}]
                )
            else:
                report_content = self.report_service.enhance_chat_report_output(
                    topic=f"{report_type} for {equipment_name}",
                    data_context=f"User request: {prompt}\nAI Analysis: {ai_context[:2000]}",
                    report_type=report_type.lower()
                )
            
            if report_content:
                return {
                    "type": "claude_report",
                    "report_title": f"{title_suffix} - {equipment_name}",
                    "report_type": report_type,
                    "content": report_content,
                    "equipment_name": equipment_name
                }
        except Exception as e:
            print(f"Warning: Claude {report_type} report generation failed: {e}")
        
        return self._fallback_report(report_type, equipment_name, ai_context)
    
    def _generate_claude_general_report(self, prompt: str, ai_context: str) -> Optional[Dict]:
        """Generate a general Claude-enhanced analysis report"""
        if not self.report_service.enabled:
            return None
        
        try:
            enhanced = self.report_service.enhance_chat_report_output(
                topic=prompt,
                data_context=ai_context[:3000],
                report_type="reliability analysis"
            )
            if enhanced:
                return {
                    "type": "claude_report",
                    "report_title": "Analysis Report",
                    "report_type": "General Analysis",
                    "content": enhanced,
                    "equipment_name": "General"
                }
        except Exception:
            pass
        return None
    
    def _fallback_report(self, report_type: str, equipment_name: str, ai_context: str) -> Dict:
        """Generate a fallback report when Claude is unavailable"""
        fallback_content = f"""# {report_type} - {equipment_name}

---

**Note:** AI-enhanced report generation is currently unavailable. Below is the analysis from the assistant.

---

{ai_context}

---

*Report generated by APM-AI Reliabot CLI on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return {
            "type": "claude_report",
            "report_title": f"{report_type} - {equipment_name}",
            "report_type": report_type,
            "content": fallback_content,
            "equipment_name": equipment_name
        }
    
    def _generate_claude_report_pdf(self, report_content: str, report_title: str, report_type: str) -> bytes:
        """Generate professional PDF from Claude report content"""
        import re
        from reportlab.lib.units import inch
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
        from reportlab.platypus import PageBreak
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=letter,
            topMargin=0.75*inch, bottomMargin=0.75*inch,
            leftMargin=0.75*inch, rightMargin=0.75*inch
        )
        elements = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'ReportTitle', parent=styles['Title'], fontSize=18,
            textColor=colors.HexColor('#1a1a1a'), spaceAfter=20,
            alignment=TA_CENTER, fontName='Helvetica-Bold'
        )
        h1_style = ParagraphStyle(
            'ReportH1', parent=styles['Heading1'], fontSize=14,
            textColor=colors.HexColor('#1a1a1a'), spaceAfter=12,
            spaceBefore=16, fontName='Helvetica-Bold'
        )
        h2_style = ParagraphStyle(
            'ReportH2', parent=styles['Heading2'], fontSize=12,
            textColor=colors.HexColor('#333333'), spaceAfter=10,
            spaceBefore=12, fontName='Helvetica-Bold'
        )
        h3_style = ParagraphStyle(
            'ReportH3', parent=styles['Heading3'], fontSize=11,
            textColor=colors.HexColor('#444444'), spaceAfter=8,
            spaceBefore=10, fontName='Helvetica-Bold'
        )
        normal_style = ParagraphStyle(
            'ReportNormal', parent=styles['Normal'], fontSize=10,
            leading=14, textColor=colors.HexColor('#000000'),
            alignment=TA_JUSTIFY, fontName='Helvetica'
        )
        bullet_style = ParagraphStyle(
            'ReportBullet', parent=normal_style, leftIndent=20, spaceAfter=6
        )
        
        elements.append(Spacer(1, 0.5*inch))
        elements.append(Paragraph(f"<b>{report_title.upper()}</b>", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        type_line = Paragraph(
            f"<i>Report Type: {report_type}</i>",
            ParagraphStyle('TypeLine', parent=normal_style, alignment=TA_CENTER, fontSize=9)
        )
        elements.append(type_line)
        timestamp = Paragraph(
            f"<i>Generated: {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</i>",
            ParagraphStyle('Timestamp', parent=normal_style, alignment=TA_CENTER, fontSize=9)
        )
        elements.append(timestamp)
        elements.append(Spacer(1, 0.3*inch))
        
        elements.append(Table([['']], colWidths=[6.5*inch], style=TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 2, colors.grey),
        ])))
        elements.append(Spacer(1, 0.2*inch))
        
        lines = report_content.split('\n')
        i = 0
        current_table = []
        in_table = False
        
        while i < len(lines):
            line = lines[i].strip()
            
            if not line or line == '---':
                if in_table and current_table:
                    try:
                        elements.append(self._render_markdown_table(current_table))
                        elements.append(Spacer(1, 12))
                    except Exception:
                        pass
                    current_table = []
                    in_table = False
                elif not in_table:
                    elements.append(Spacer(1, 6))
                i += 1
                continue
            
            if line.startswith('|'):
                in_table = True
                if not re.match(r'^\|[\s\-:]+\|', line):
                    current_table.append(line)
                i += 1
                continue
            else:
                if in_table and current_table:
                    try:
                        elements.append(self._render_markdown_table(current_table))
                        elements.append(Spacer(1, 12))
                    except Exception:
                        pass
                    current_table = []
                    in_table = False
            
            try:
                if line.startswith('# '):
                    header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[2:])
                    elements.append(Paragraph(header_text, h1_style))
                elif line.startswith('## '):
                    header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[3:])
                    elements.append(Paragraph(header_text, h2_style))
                elif line.startswith('### '):
                    header_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line[4:])
                    elements.append(Paragraph(header_text, h3_style))
                elif line.startswith('- ') or line.startswith('* '):
                    bullet_text = line[2:]
                    bullet_text = bullet_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    bullet_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', bullet_text)
                    elements.append(Paragraph(f"\u2022 {bullet_text}", bullet_style))
                elif line.startswith('**') and line.endswith('**'):
                    clean = line[2:-2].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    elements.append(Paragraph(f"<b>{clean}</b>", normal_style))
                    elements.append(Spacer(1, 6))
                else:
                    safe_line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    safe_line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', safe_line)
                    elements.append(Paragraph(safe_line, normal_style))
                    elements.append(Spacer(1, 4))
            except Exception:
                pass
            
            i += 1
        
        if current_table:
            try:
                elements.append(self._render_markdown_table(current_table))
            except Exception:
                pass
        
        elements.append(Spacer(1, 0.5*inch))
        elements.append(Table([['']], colWidths=[6.5*inch], style=TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 1, colors.grey),
        ])))
        elements.append(Spacer(1, 0.2*inch))
        footer = Paragraph(
            f"<i>Generated by APM-AI Reliabot CLI | {report_type} Report | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>",
            ParagraphStyle('Footer', parent=normal_style, alignment=TA_CENTER, fontSize=8, textColor=colors.grey)
        )
        elements.append(footer)
        
        try:
            doc.build(elements)
        except Exception:
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            fallback_elements = [
                Paragraph(f"<b>{report_title}</b>", styles['Title']),
                Spacer(1, 20),
                Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']),
                Spacer(1, 20),
            ]
            for line in report_content.split('\n'):
                if line.strip():
                    safe = line.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    safe = safe.lstrip('#').strip()
                    try:
                        fallback_elements.append(Paragraph(safe, styles['Normal']))
                    except Exception:
                        pass
            doc.build(fallback_elements)
        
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
