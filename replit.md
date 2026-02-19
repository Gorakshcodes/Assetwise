# Overview

APM-AI is an Asset Performance Management platform that leverages artificial intelligence to optimize equipment reliability, maintenance strategies, and operational performance. The platform integrates industry-standard OREDA (Offshore & Onshore Reliability Data) failure modes with AI-powered analysis to provide comprehensive equipment management capabilities including FMEA generation, criticality analysis, preventive maintenance optimization, bad actor identification, and root cause analysis.

**Intelligent Reliabot Assistant**: The platform features an AI-powered conversational assistant that can intelligently fill any form on any page when directed by the user. Users can upload documents, ask Reliabot to analyze and extract data, and then conversationally request form filling (e.g., "fill this FMEA form with the document data"). Reliabot proposes the extracted data, asks for permission, and fills the form upon user confirmation.

**Reliability Chart Generation & Professional Reports**: Reliabot can generate professional reliability engineering charts and comprehensive analysis reports including:
- **Weibull Distribution Analysis** (reliability function, failure probability, PDF, hazard rate with configurable shape β and scale η parameters)
  - **Full Weibull Analysis Reports**: Professional industry-standard study reports following OREDA methodology with executive summary, parameter interpretation, B10/B50 life calculations, Remaining Useful Life (RUL) estimation, risk assessment, maintenance recommendations, and comprehensive appendices
  - **Report Features**: Automatic failure behavior classification (infant mortality/random/wear-out), confidence range analysis, actionable maintenance strategy recommendations, and professional PDF/Markdown export
- **Bathtub Curve** (product lifecycle failure rate showing infant mortality, useful life, and wear-out phases)
- **Reliability Growth Curves** (MTBF improvement over design iterations)
- **Failure Rate Trends** (equipment performance analysis with interactive Plotly visualizations)

All charts are fully interactive, downloadable as PDF/CSV, and displayed directly in the chat interface with mathematical precision. Weibull analysis reports provide complete professional documentation suitable for engineering review and decision-making.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Application Framework
- **Frontend**: Streamlit web application framework with modern ChatGPT/Replit-inspired sidebar chat interface
- **Sidebar Design**: 
  - Reliabot header with neon green glowing indicator when connected (red when offline)
  - ➕ button alongside Reliabot name for adding custom AI assistants
  - Chat messages container with clean, minimalist design
  - Control buttons inside chat interface (🗑️ clear chat, ⚡ FMEA, ⚡ RCM quick actions)
  - 📎 attachment button integrated directly with chat input (ChatGPT/Replit style)
  - Toggleable attachment panel for file uploads
- **Chat Interface**: Full-height chat container with inline controls, compact action buttons, and integrated file management
- **Backend**: Python-based modular architecture with separation of concerns across different analysis modules
- **Database Layer**: PostgreSQL with SQLAlchemy ORM for data persistence and modeling
- **AI Integration**: OpenAI GPT-5 API integration for intelligent analysis and recommendations
- **Document Upload**: Reliabot can receive file uploads (PDF, Word, Excel, CSV, Text up to 10MB) via integrated attachment button with modern drag-and-drop interface

## Data Architecture
- **Equipment Master Data**: Centralized equipment registry with technical specifications, operating conditions, and criticality scores
- **Failure Mode Library**: OREDA-based failure mode definitions with standardized codes and descriptions
- **Maintenance Records**: Historical maintenance data tracking for reliability analysis
- **FMEA Storage**: Generated Failure Mode and Effects Analysis documents with risk assessments

## Module Structure
The application follows a modular design with specialized analysis modules:
- **AI Assistant**: Natural language processing for user queries and intelligent recommendations
- **Reliabot CLI**: **Command-driven conversational interface** (lean design, no mode selection). Users issue natural language commands (e.g., "create a FMEA for pump P-101", "generate RCM analysis") and Reliabot conversationally gathers requirements, generates complete analysis reports directly in chat, and provides PDF downloads. Features: fullscreen chat mode, in-chat output rendering (Plotly charts, data tables, complete reports), integrated file upload support, chat export functionality, and thread-based conversation continuity powered by OpenAI Assistants API
- **Project Reliability Support**: End-to-end project asset management from P&ID uploads to SAP integration, including AI-generated asset master data (SAP-compliant), criticality analysis, maintenance strategies (FMEA/generic), spare parts recommendations, and material master with BOM extraction from OEM manuals. Features approval workflow at each deliverable and SAP routing integration
- **FMEA Generator**: Automated and manual FMEA creation with AI assistance and document upload capability
- **RCM Generator**: Reliability-Centered Maintenance analysis with AI assistance and failure history document analysis
- **Document Parser**: Multi-format document analysis (PDF, Word, Excel, Text) with AI-powered failure mode extraction
- **Criticality Analysis**: Equipment ranking based on safety, environmental, production, and cost impact
- **PM Optimization**: Preventive maintenance interval optimization using reliability data
- **Bad Actor Analysis**: Enhanced identification of problematic equipment with work order upload, AI-powered failure validation, financial impact ranking (top 10-50), damage/cause code matrix, and action assignment with categorization (Criticality/Strategy/RCA/Others)
- **RCA Analysis**: Systematic root cause analysis with multiple methodologies (5-Why, Fishbone, Fault Tree, Barrier Analysis) and **RCA Review Mode** where users can upload existing RCA reports for expert Reliabot analysis to identify gaps, wrong assumptions, hypothesis issues, execution problems, and recommendation quality with comprehensive review reports and export capabilities

## Database Schema Design
- **Equipment Table**: Core equipment master data with relationships to failure modes and maintenance records
- **Failure Modes Table**: OREDA standard failure mode definitions
- **Equipment-Failure Mode Junction**: Many-to-many relationship mapping equipment to applicable failure modes
- **FMEA Records**: Generated analysis results with risk prioritization
- **Maintenance Records**: Historical maintenance data for trend analysis
- **Work Orders Table**: PM01 and corrective maintenance work orders with AI-validated failure classification
- **Bad Actor Candidates Table**: Ranked equipment with accept/decline decisions and damage/cause code analysis
- **Bad Actor Actions Table**: Assigned corrective actions with categorization and tracking
- **Reliability Projects Table**: Project master data for end-to-end asset management workflows
- **Project Documents Table**: Uploaded P&ID, O&M manuals, and OEM documentation references
- **Project Deliverables Table**: AI-generated deliverables (asset master data, criticality analysis, strategies, spares, BOM) with approval workflow and SAP routing status
- **User Table**: User authentication and profile data with bcrypt password hashing, email verification status, and session management
- **Email Verification Tokens Table**: SHA-256 hashed verification tokens for email confirmation with expiry tracking and one-time use enforcement

## Authentication System
- **Security**: Industry-standard bcrypt password hashing with auto-generated secure passwords
- **User Registration**: Simplified one-step registration that auto-generates strong passwords (12 characters with mixed case, digits, and special characters)
- **Credential Delivery**: Login credentials automatically sent via email after registration (SendGrid or Resend supported)
- **Session Management**: Streamlit session-based authentication with helper functions for auth checks and user data retrieval
- **Access Control**: Authentication guard on main app protecting all modules - unauthenticated users are redirected to landing page
- **Test Mode**: EMAIL_TEST_MODE enabled by default - displays credentials on-screen for testing without external email service
- **Production Ready**: Supports SendGrid and Resend for production email delivery - simply add API keys to send credentials via email
- **User Registration Flow**: Register → Receive auto-generated credentials → Login (streamlined for ease of use)
- **Professional Landing Page**: Clean, emoji-free design with standard corporate styling

## File Processing
- **Excel Integration**: Comprehensive Excel import/export capabilities for bulk data operations
- **Data Validation**: Input validation and data quality checks during import processes
- **Template Generation**: Standardized Excel templates for data collection
- **Document Upload & Analysis**: Multi-format document parsing (PDF, Word, Excel, CSV, Text) with AI-powered failure mode extraction
- **Failure History Integration**: Automated extraction of failure modes, causes, effects, and maintenance recommendations from historical documents
- **Validation Workflow**: User review and selection interface for AI-extracted information before incorporation into FMEA/RCM analyses

# External Dependencies

## AI Services (Dual-AI Architecture)
- **OpenAI API**: GPT-5 model integration for intelligent assistant thinking, query processing, and conversational interactions (via OpenAI Assistants API)
- **Anthropic Claude API**: Claude Sonnet model for professional report generation, enhanced analysis narratives, and structured output formatting (FMEA, RCM, Weibull, Bad Actor, RCA reports)
- **AI Role Separation**: OpenAI handles thinking/chat/assistant tasks; Claude handles report content generation for Excel, PDF, and chat outputs
- **Natural Language Processing**: Intent analysis and contextual understanding for user queries
- **Report Service Module**: `utils/anthropic_report_service.py` - Centralized Claude integration for all report generation across the platform

## Database Systems
- **PostgreSQL**: Primary database for persistent data storage
- **SQLAlchemy**: Object-relational mapping and database abstraction layer
- **Connection Pooling**: Efficient database connection management for concurrent users

## Enterprise Integration
- **SAP BTP Integration**: Planned integration with SAP Business Technology Platform for enterprise data synchronization and process automation
- **REST API Framework**: Integration capabilities for external system connectivity

## Data Visualization
- **Plotly**: Interactive charts and graphs for analytics dashboards
- **Streamlit Components**: Web interface components and user interaction elements

## File Processing Libraries
- **OpenPyXL**: Excel file processing for import/export operations
- **Pandas**: Data manipulation and analysis for bulk operations
- **NumPy**: Numerical computations for statistical analysis
- **PyPDF2**: PDF document parsing and text extraction
- **python-docx**: Word document (DOCX) processing and content extraction
- **ReportLab**: Professional PDF report generation for Reliabot CLI outputs and analytics exports
- **Document Parser Module**: Custom multi-format document analysis with AI integration

## Industry Standards
- **OREDA Database**: Offshore & Onshore Reliability Data standards for failure mode definitions
- **FMEA Standards**: Industry-standard Failure Mode and Effects Analysis methodologies
- **Reliability Engineering**: Statistical methods for equipment reliability assessment