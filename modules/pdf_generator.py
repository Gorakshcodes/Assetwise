"""PDF Report Generator for APM-AI Platform
Generates professional PDF reports for FMEA, RCM, RCA, and Bad Actor analyses
Uses Anthropic Claude for enhanced report narratives when available
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from io import BytesIO
from datetime import datetime
import pandas as pd
from utils.anthropic_report_service import AnthropicReportService
import re as _re


class PDFReportGenerator:
    """Generate professional PDF reports for various analysis types"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
        self.report_service = AnthropicReportService()
    
    def _sanitize_for_reportlab(self, text: str) -> str:
        """Sanitize text for safe use in ReportLab Paragraphs"""
        if not text:
            return ""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;').replace('>', '&gt;')
        text = _re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        text = _re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
        text = _re.sub(r'^#{1,6}\s*', '', text, flags=_re.MULTILINE)
        text = _re.sub(r'^[-*]\s+', '- ', text, flags=_re.MULTILINE)
        return text
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2c5aa0'),
            spaceAfter=12,
            fontName='Helvetica-Bold'
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading3'],
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        ))
        
        # Metadata style
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#7f8c8d'),
            spaceAfter=6
        ))
    
    def generate_fmea_report(self, fmea_data: dict, failure_modes: list) -> BytesIO:
        """Generate comprehensive FMEA PDF report"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        story = []
        
        # Title
        title = Paragraph("FMEA Analysis Report", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Metadata section
        story.append(Paragraph("Analysis Information", self.styles['CustomSubtitle']))
        
        metadata_data = [
            ['Field', 'Value'],
            ['Equipment Tag', fmea_data.get('equipment_tag', 'N/A')],
            ['Equipment Class', fmea_data.get('equipment_class', 'N/A')],
            ['Plant', fmea_data.get('plant', 'N/A')],
            ['Functional Location', fmea_data.get('functional_location', 'N/A')],
            ['Production Loss ($/hr)', f"${fmea_data.get('production_loss_per_hour', 0):,.2f}"],
            ['Average MTTR (hrs)', f"{fmea_data.get('average_mttr', 0):.2f}"],
            ['Analyst', fmea_data.get('analyst_name', 'N/A')],
            ['Analysis Date', fmea_data.get('analysis_date', 'N/A')],
            ['Approval Status', fmea_data.get('approval_status', 'N/A')]
        ]
        
        metadata_table = Table(metadata_data, colWidths=[3*inch, 3.5*inch])
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(metadata_table)
        story.append(Spacer(1, 20))
        
        # Failure Modes Analysis
        story.append(Paragraph("Failure Modes Analysis", self.styles['CustomSubtitle']))
        story.append(Spacer(1, 10))
        
        for idx, fm in enumerate(failure_modes, 1):
            # Failure mode header
            fm_header = Paragraph(f"<b>Failure Mode #{idx}: {fm.get('failure_mode', 'N/A')}</b>", 
                                  self.styles['SectionHeader'])
            story.append(fm_header)
            
            # Failure mode details table
            fm_data = [
                ['Component', fm.get('component', 'N/A')],
                ['Failure Mode Type', fm.get('failure_mode_type', 'N/A')],
                ['Failure Effect', fm.get('failure_effect', 'N/A')],
                ['Failure Cause', fm.get('failure_cause', 'N/A')],
            ]
            
            fm_table = Table(fm_data, colWidths=[2*inch, 4.5*inch])
            fm_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTSIZE', (0, 0), (-1, -1), 10)
            ]))
            
            story.append(fm_table)
            story.append(Spacer(1, 10))
            
            # Risk assessment table
            unmitigated_rpn = fm.get('unmitigated_rpn', 0)
            mitigated_rpn = fm.get('mitigated_rpn', 0)
            
            # Determine risk levels
            def get_risk_level(rpn):
                if rpn >= 200:
                    return 'HIGH RISK', colors.red
                elif rpn >= 100:
                    return 'MEDIUM RISK', colors.orange
                else:
                    return 'LOW RISK', colors.green
            
            unmit_level, unmit_color = get_risk_level(unmitigated_rpn)
            mit_level, mit_color = get_risk_level(mitigated_rpn)
            
            risk_data = [
                ['Assessment', 'Severity', 'Occurrence', 'Detection', 'RPN', 'Risk Level'],
                ['Unmitigated',
                 str(fm.get('severity_overall', 0)),
                 str(fm.get('occurrence', 0)),
                 str(fm.get('detection', 0)),
                 str(unmitigated_rpn),
                 unmit_level],
                ['Mitigated',
                 str(fm.get('mitigated_severity_overall', 0)),
                 str(fm.get('mitigated_occurrence', 0)),
                 str(fm.get('mitigated_detection', 0)),
                 str(mitigated_rpn),
                 mit_level]
            ]
            
            risk_table = Table(risk_data, colWidths=[1.2*inch, 0.8*inch, 0.9*inch, 0.8*inch, 0.7*inch, 1.1*inch])
            risk_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#ecf0f1')),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('TEXTCOLOR', (5, 1), (5, 1), unmit_color),
                ('TEXTCOLOR', (5, 2), (5, 2), mit_color),
                ('FONTNAME', (5, 1), (5, -1), 'Helvetica-Bold')
            ]))
            
            story.append(risk_table)
            story.append(Spacer(1, 10))
            
            # Mitigation tasks
            if fm.get('task_detail'):
                task_data = [
                    ['Task Type', fm.get('task_type', 'N/A')],
                    ['Task Discipline', fm.get('task_discipline', 'N/A')],
                    ['Task Detail', fm.get('task_detail', 'N/A')],
                    ['Task Frequency', fm.get('task_frequency', 'N/A')]
                ]
                
                task_table = Table(task_data, colWidths=[2*inch, 4.5*inch])
                task_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#d5f4e6')),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10)
                ]))
                
                story.append(Paragraph("<b>Recommended Mitigation Tasks:</b>", self.styles['Normal']))
                story.append(Spacer(1, 5))
                story.append(task_table)
            
            story.append(Spacer(1, 15))
            
            # Page break after every 2 failure modes
            if idx % 2 == 0 and idx < len(failure_modes):
                story.append(PageBreak())
        
        # Summary statistics
        story.append(PageBreak())
        story.append(Paragraph("Summary Statistics", self.styles['CustomSubtitle']))
        
        total_fms = len(failure_modes)
        high_risk = sum(1 for fm in failure_modes if fm.get('unmitigated_rpn', 0) >= 200)
        medium_risk = sum(1 for fm in failure_modes if 100 <= fm.get('unmitigated_rpn', 0) < 200)
        low_risk = sum(1 for fm in failure_modes if fm.get('unmitigated_rpn', 0) < 100)
        
        avg_unmit_rpn = sum(fm.get('unmitigated_rpn', 0) for fm in failure_modes) / total_fms if total_fms > 0 else 0
        avg_mit_rpn = sum(fm.get('mitigated_rpn', 0) for fm in failure_modes) / total_fms if total_fms > 0 else 0
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Failure Modes', str(total_fms)],
            ['High Risk (RPN >= 200)', str(high_risk)],
            ['Medium Risk (100 <= RPN < 200)', str(medium_risk)],
            ['Low Risk (RPN < 100)', str(low_risk)],
            ['Average Unmitigated RPN', f"{avg_unmit_rpn:.1f}"],
            ['Average Mitigated RPN', f"{avg_mit_rpn:.1f}"],
            ['Risk Reduction', f"{((avg_unmit_rpn - avg_mit_rpn) / avg_unmit_rpn * 100):.1f}%" if avg_unmit_rpn > 0 else "0%"]
        ]
        
        summary_table = Table(summary_data, colWidths=[3.5*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(summary_table)
        
        if self.report_service.enabled:
            try:
                fm_dicts = []
                for fm in failure_modes:
                    fm_dicts.append({
                        'failure_mode': fm.get('failure_mode', ''),
                        'component': fm.get('component', ''),
                        'severity': fm.get('severity_overall', 0),
                        'occurrence': fm.get('occurrence', 0),
                        'detection': fm.get('detection', 0),
                        'rpn': fm.get('unmitigated_rpn', 0),
                        'failure_effect': fm.get('failure_effect', ''),
                        'task_detail': fm.get('task_detail', '')
                    })
                
                ai_narrative = self.report_service.generate_fmea_report_content(
                    equipment_name=fmea_data.get('equipment_tag', 'Equipment'),
                    equipment_type=fmea_data.get('equipment_class', 'General'),
                    failure_modes=fm_dicts,
                    operating_context=fmea_data.get('functional_location', '')
                )
                
                if ai_narrative:
                    story.append(PageBreak())
                    story.append(Paragraph("AI-Enhanced Analysis (Powered by Claude)", self.styles['CustomSubtitle']))
                    story.append(Spacer(1, 10))
                    for paragraph in ai_narrative.split('\n\n'):
                        clean_para = self._sanitize_for_reportlab(paragraph.strip())
                        if clean_para:
                            try:
                                story.append(Paragraph(clean_para, self.styles['Normal']))
                                story.append(Spacer(1, 6))
                            except Exception:
                                pass
            except Exception:
                pass
        
        # Footer
        story.append(Spacer(1, 30))
        footer_text = f"<i>Generated by APM-AI Platform on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
        story.append(Paragraph(footer_text, self.styles['Metadata']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def generate_rcm_report(self, rcm_data: dict, rcm_items: list) -> BytesIO:
        """Generate comprehensive RCM PDF report"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        story = []
        
        # Title
        title = Paragraph("RCM Analysis Report", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Metadata section
        story.append(Paragraph("Analysis Information", self.styles['CustomSubtitle']))
        
        metadata_data = [
            ['Field', 'Value'],
            ['Equipment Tag', rcm_data.get('equipment_tag', 'N/A')],
            ['Equipment Description', rcm_data.get('equipment_description', 'N/A')],
            ['Analysis Type', rcm_data.get('analysis_type', 'N/A')],
            ['Analyst', rcm_data.get('analyst_name', 'N/A')],
            ['Analysis Date', rcm_data.get('created_at', 'N/A')],
            ['Status', rcm_data.get('status', 'N/A')]
        ]
        
        metadata_table = Table(metadata_data, colWidths=[3*inch, 3.5*inch])
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(metadata_table)
        story.append(Spacer(1, 20))
        
        # RCM Items Analysis
        story.append(Paragraph("RCM Items Analysis", self.styles['CustomSubtitle']))
        story.append(Spacer(1, 10))
        
        for idx, item in enumerate(rcm_items, 1):
            # Item header
            item_header = Paragraph(f"<b>RCM Item #{idx}: {item.get('failure_mode', 'N/A')}</b>", 
                                    self.styles['SectionHeader'])
            story.append(item_header)
            
            # Item details
            item_data = [
                ['System', item.get('system', 'N/A')],
                ['Functions', item.get('functions', 'N/A')],
                ['Functional Failure', item.get('functional_failure', 'N/A')],
                ['Failure Mode', item.get('failure_mode', 'N/A')],
                ['Failure Cause', item.get('failure_cause', 'N/A')],
                ['Failure Mechanism', item.get('failure_mechanism', 'N/A')]
            ]
            
            item_table = Table(item_data, colWidths=[2*inch, 4.5*inch])
            item_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTSIZE', (0, 0), (-1, -1), 10)
            ]))
            
            story.append(item_table)
            story.append(Spacer(1, 10))
            
            # Risk assessment
            risk_data = [
                ['Assessment', 'Probability', 'Consequence', 'Risk Score'],
                ['Unmitigated',
                 item.get('unmitigated_probability', 'N/A'),
                 str(item.get('unmitigated_consequence', 'N/A')),
                 str(item.get('failure_effect', 0))],
                ['Mitigated',
                 item.get('mitigated_probability', 'N/A'),
                 str(item.get('mitigated_consequence', 'N/A')),
                 '-']
            ]
            
            risk_table = Table(risk_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
            risk_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#ecf0f1')),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(risk_table)
            story.append(Spacer(1, 10))
            
            # Maintenance tasks
            task_data = [
                ['Task', item.get('task', 'N/A')],
                ['Task Type', item.get('task_type', 'N/A')],
                ['Task Details', item.get('task_details', 'N/A')],
                ['Frequency', item.get('task_frequency', 'N/A')],
                ['Responsibility', item.get('responsibility', 'N/A')],
                ['BCR', str(item.get('bcr', 0))]
            ]
            
            task_table = Table(task_data, colWidths=[2*inch, 4.5*inch])
            task_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#d5f4e6')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTSIZE', (0, 0), (-1, -1), 10)
            ]))
            
            story.append(Paragraph("<b>Maintenance Tasks:</b>", self.styles['Normal']))
            story.append(Spacer(1, 5))
            story.append(task_table)
            story.append(Spacer(1, 15))
            
            # Page break after every 2 items
            if idx % 2 == 0 and idx < len(rcm_items):
                story.append(PageBreak())
        
        # Summary
        story.append(PageBreak())
        story.append(Paragraph("Summary Statistics", self.styles['CustomSubtitle']))
        
        total_items = len(rcm_items)
        avg_bcr = sum(item.get('bcr', 0) for item in rcm_items) / total_items if total_items > 0 else 0
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total RCM Items', str(total_items)],
            ['Average BCR', f"{avg_bcr:.2f}"],
            ['Unique Systems', str(len(set(item.get('system', 'N/A') for item in rcm_items)))]
        ]
        
        summary_table = Table(summary_data, colWidths=[3.5*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(summary_table)
        
        if self.report_service.enabled:
            try:
                rcm_dicts = []
                for item in rcm_items:
                    rcm_dicts.append({
                        'system': item.get('system', ''),
                        'failure_mode': item.get('failure_mode', ''),
                        'failure_cause': item.get('failure_cause', ''),
                        'task': item.get('task', ''),
                        'task_type': item.get('task_type', ''),
                        'frequency': item.get('task_frequency', ''),
                        'bcr': item.get('bcr', 0)
                    })
                
                ai_narrative = self.report_service.generate_rcm_report_content(
                    equipment_name=rcm_data.get('equipment_tag', 'Equipment'),
                    rcm_items=rcm_dicts,
                    operating_context=rcm_data.get('equipment_description', '')
                )
                
                if ai_narrative:
                    story.append(PageBreak())
                    story.append(Paragraph("AI-Enhanced Analysis (Powered by Claude)", self.styles['CustomSubtitle']))
                    story.append(Spacer(1, 10))
                    for paragraph in ai_narrative.split('\n\n'):
                        clean_para = self._sanitize_for_reportlab(paragraph.strip())
                        if clean_para:
                            try:
                                story.append(Paragraph(clean_para, self.styles['Normal']))
                                story.append(Spacer(1, 6))
                            except Exception:
                                pass
            except Exception:
                pass
        
        # Footer
        story.append(Spacer(1, 30))
        footer_text = f"<i>Generated by APM-AI Platform on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
        story.append(Paragraph(footer_text, self.styles['Metadata']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def generate_rca_report(self, rca_data: dict) -> BytesIO:
        """Generate comprehensive RCA PDF report"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        story = []
        
        # Title
        title = Paragraph("Root Cause Analysis Report", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Metadata
        story.append(Paragraph("Incident Information", self.styles['CustomSubtitle']))
        
        metadata_data = [
            ['Field', 'Value'],
            ['Incident Title', rca_data.get('title', 'N/A')],
            ['Equipment', rca_data.get('equipment_tag', 'N/A')],
            ['Incident Date', rca_data.get('incident_date', 'N/A')],
            ['Severity Level', rca_data.get('severity_level', 'N/A')],
            ['Lead Investigator', rca_data.get('lead_investigator', 'N/A')],
            ['Status', rca_data.get('status', 'N/A')]
        ]
        
        metadata_table = Table(metadata_data, colWidths=[3*inch, 3.5*inch])
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(metadata_table)
        story.append(Spacer(1, 20))
        
        # Failure description
        story.append(Paragraph("Failure Description", self.styles['SectionHeader']))
        story.append(Paragraph(rca_data.get('failure_description', 'N/A'), self.styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Root causes
        if rca_data.get('root_causes'):
            story.append(Paragraph("Identified Root Causes", self.styles['SectionHeader']))
            for idx, cause in enumerate(rca_data['root_causes'].split('\n'), 1):
                if cause.strip():
                    story.append(Paragraph(f"{idx}. {cause.strip()}", self.styles['Normal']))
            story.append(Spacer(1, 15))
        
        # Recommendations
        if rca_data.get('recommendations'):
            story.append(Paragraph("Recommendations", self.styles['SectionHeader']))
            for idx, rec in enumerate(rca_data['recommendations'].split('\n'), 1):
                if rec.strip():
                    story.append(Paragraph(f"{idx}. {rec.strip()}", self.styles['Normal']))
            story.append(Spacer(1, 15))
        
        # Footer
        story.append(Spacer(1, 30))
        footer_text = f"<i>Generated by APM-AI Platform on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
        story.append(Paragraph(footer_text, self.styles['Metadata']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def generate_bad_actor_report(self, analysis_data: dict, bad_actors: list) -> BytesIO:
        """Generate comprehensive Bad Actor PDF report"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        story = []
        
        # Title
        title = Paragraph("Bad Actor Analysis Report", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Metadata
        story.append(Paragraph("Analysis Information", self.styles['CustomSubtitle']))
        
        metadata_data = [
            ['Field', 'Value'],
            ['Analysis Title', analysis_data.get('title', 'N/A')],
            ['Analysis Type', analysis_data.get('analysis_type', 'N/A')],
            ['Time Period', f"{analysis_data.get('start_date', 'N/A')} to {analysis_data.get('end_date', 'N/A')}"],
            ['Created By', analysis_data.get('created_by', 'N/A')],
            ['Created At', analysis_data.get('created_at', 'N/A')]
        ]
        
        metadata_table = Table(metadata_data, colWidths=[3*inch, 3.5*inch])
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e67e22')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(metadata_table)
        story.append(Spacer(1, 20))
        
        # Bad actors list
        story.append(Paragraph("Identified Bad Actors", self.styles['CustomSubtitle']))
        
        if bad_actors:
            for idx, actor in enumerate(bad_actors, 1):
                story.append(Paragraph(f"<b>{idx}. {actor.get('equipment_tag', 'N/A')}</b>", self.styles['SectionHeader']))
                
                actor_data = [
                    ['Equipment Type', actor.get('equipment_type', 'N/A')],
                    ['Failure Count', str(actor.get('failure_count', 0))],
                    ['Total Cost', f"${actor.get('total_cost', 0):,.2f}"],
                    ['Total Downtime (hrs)', f"{actor.get('total_downtime', 0):.2f}"],
                    ['Priority Score', str(actor.get('priority_score', 0))]
                ]
                
                actor_table = Table(actor_data, colWidths=[2.5*inch, 4*inch])
                actor_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 0), (-1, -1), 10)
                ]))
                
                story.append(actor_table)
                story.append(Spacer(1, 10))
        else:
            story.append(Paragraph("No bad actors identified in this analysis.", self.styles['Normal']))
        
        # Summary
        story.append(Spacer(1, 20))
        story.append(Paragraph("Summary Statistics", self.styles['CustomSubtitle']))
        
        total_actors = len(bad_actors)
        total_cost = sum(actor.get('total_cost', 0) for actor in bad_actors)
        total_failures = sum(actor.get('failure_count', 0) for actor in bad_actors)
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Bad Actors', str(total_actors)],
            ['Total Failures', str(total_failures)],
            ['Total Cost Impact', f"${total_cost:,.2f}"]
        ]
        
        summary_table = Table(summary_data, colWidths=[3.5*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold')
        ]))
        
        story.append(summary_table)
        
        # Footer
        story.append(Spacer(1, 30))
        footer_text = f"<i>Generated by APM-AI Platform on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
        story.append(Paragraph(footer_text, self.styles['Metadata']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer
