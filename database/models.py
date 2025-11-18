from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import os

Base = declarative_base()

class Equipment(Base):
    __tablename__ = 'equipment'
    
    id = Column(Integer, primary_key=True)
    tag_number = Column(String(50), unique=True, nullable=False)
    equipment_type = Column(String(100), nullable=False)
    manufacturer = Column(String(100))
    model = Column(String(100))
    installation_date = Column(DateTime)
    operating_conditions = Column(JSON)  # Temperature, pressure, flow rate, etc.
    criticality_score = Column(Float)
    location = Column(String(200))
    status = Column(String(50), default='Active')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    failure_modes = relationship("EquipmentFailureMode", back_populates="equipment")
    fmeas = relationship("FMEA", back_populates="equipment")
    maintenance_records = relationship("MaintenanceRecord", back_populates="equipment")

class FailureMode(Base):
    __tablename__ = 'failure_modes'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False)  # e.g., FTS, ELP, VIB
    name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(String(100))  # Critical, Degraded, Incipient
    typical_causes = Column(Text)
    detection_methods = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    equipment_failure_modes = relationship("EquipmentFailureMode", back_populates="failure_mode")

class EquipmentFailureMode(Base):
    __tablename__ = 'equipment_failure_modes'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'), nullable=False)
    failure_mode_id = Column(Integer, ForeignKey('failure_modes.id'), nullable=False)
    failure_rate = Column(Float)  # failures per year
    mttr = Column(Float)  # Mean Time To Repair (hours)
    consequence_safety = Column(Integer)  # 1-5 scale
    consequence_environmental = Column(Integer)  # 1-5 scale
    consequence_production = Column(Integer)  # 1-5 scale
    consequence_cost = Column(Float)
    probability = Column(Float)
    risk_priority_number = Column(Integer)
    
    # Relationships
    equipment = relationship("Equipment", back_populates="failure_modes")
    failure_mode = relationship("FailureMode", back_populates="equipment_failure_modes")

class FMEA(Base):
    __tablename__ = 'fmeas'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'), nullable=False)
    title = Column(String(200), nullable=False)
    analysis_date = Column(DateTime, default=datetime.utcnow)
    analyst = Column(String(100))
    
    # Primary Details
    plant = Column(String(100))
    functional_location = Column(String(200))
    equipment_tag = Column(String(100))
    equipment_class = Column(String(100))
    production_loss_per_hour = Column(Float)  # $/hr
    average_mttr = Column(Float)  # hours
    
    # Enhanced Scoring
    severity_scores = Column(JSON)  # Detailed severity analysis
    occurrence_scores = Column(JSON)  # Occurrence probability scores
    detection_scores = Column(JSON)  # Detection difficulty scores
    recommended_actions = Column(Text)
    status = Column(String(50), default='Draft')
    ai_generated = Column(Boolean, default=False)
    
    # Approval Workflow
    approval_status = Column(String(50), default='Pending')
    discipline_lead_approval = Column(String(50))
    discipline_lead_approved_by = Column(String(100))
    discipline_lead_approved_at = Column(DateTime)
    operation_lead_approval = Column(String(50))
    operation_lead_approved_by = Column(String(100))
    operation_lead_approved_at = Column(DateTime)
    maintenance_lead_approval = Column(String(50))
    maintenance_lead_approved_by = Column(String(100))
    maintenance_lead_approved_at = Column(DateTime)
    operation_head_approval = Column(String(50))
    operation_head_approved_by = Column(String(100))
    operation_head_approved_at = Column(DateTime)
    
    # Relationships
    equipment = relationship("Equipment", back_populates="fmeas")
    failure_modes = relationship("FMEAFailureMode", back_populates="fmea")

class FMEAFailureMode(Base):
    __tablename__ = 'fmea_failure_modes'
    
    id = Column(Integer, primary_key=True)
    fmea_id = Column(Integer, ForeignKey('fmeas.id'), nullable=False)
    component = Column(String(200))
    failure_mode = Column(String(200))
    failure_mode_type = Column(String(100))
    failure_effect = Column(Text)
    failure_cause = Column(Text)
    
    # Severity scoring (multiple categories as per Excel format)
    severity_safety = Column(Integer)  # 1-10 scale
    severity_environment = Column(Integer)  # 1-10 scale
    severity_production = Column(Integer)  # 1-10 scale
    severity_overall = Column(Integer)  # Overall severity (SEV)
    
    # Standard FMEA scoring
    occurrence = Column(Integer)  # 1-10 scale (OCC)
    detection = Column(Integer)  # 1-10 scale (DET)
    unmitigated_rpn = Column(Integer)  # Risk Priority Number
    
    # Task assignments
    task_type = Column(String(100))
    task_discipline = Column(String(100))
    task_detail = Column(Text)
    task_frequency = Column(String(100))
    
    # Relationships
    fmea = relationship("FMEA", back_populates="failure_modes")

class MaintenanceRecord(Base):
    __tablename__ = 'maintenance_records'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'), nullable=False)
    maintenance_type = Column(String(50))  # Preventive, Corrective, Predictive
    date_performed = Column(DateTime, nullable=False)
    work_description = Column(Text)
    parts_replaced = Column(JSON)
    cost = Column(Float)
    downtime_hours = Column(Float)
    technician = Column(String(100))
    failure_mode_addressed = Column(String(100))
    effectiveness_rating = Column(Integer)  # 1-5 scale
    
    # Relationships
    equipment = relationship("Equipment", back_populates="maintenance_records")

class CriticalityAnalysis(Base):
    __tablename__ = 'criticality_analyses'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'), nullable=False)
    analysis_date = Column(DateTime, default=datetime.utcnow)
    safety_score = Column(Integer)  # 1-10 scale
    environmental_score = Column(Integer)  # 1-10 scale
    production_score = Column(Integer)  # 1-10 scale
    cost_score = Column(Integer)  # 1-10 scale
    total_criticality = Column(Float)
    criticality_ranking = Column(String(20))  # High, Medium, Low
    analysis_method = Column(String(100))
    recommendations = Column(Text)
    analyst = Column(String(100))

class BadActorAnalysis(Base):
    __tablename__ = 'bad_actor_analyses'
    
    id = Column(Integer, primary_key=True)
    analysis_date = Column(DateTime, default=datetime.utcnow)
    time_period_start = Column(DateTime)
    time_period_end = Column(DateTime)
    criteria_used = Column(JSON)  # Frequency, cost, downtime thresholds
    identified_bad_actors = Column(JSON)  # List of equipment IDs and scores
    total_cost_impact = Column(Float)
    total_downtime_impact = Column(Float)
    recommendations = Column(Text)
    analyst = Column(String(100))

class RootCauseAnalysis(Base):
    __tablename__ = 'root_cause_analyses'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'))
    incident_date = Column(DateTime, nullable=False)
    failure_description = Column(Text, nullable=False)
    immediate_causes = Column(JSON)
    root_causes = Column(JSON)
    contributing_factors = Column(JSON)
    corrective_actions = Column(JSON)
    preventive_actions = Column(JSON)
    analysis_method = Column(String(100))  # 5-Why, Fishbone, FTA
    analyst = Column(String(100))
    status = Column(String(50), default='Open')
    cost_of_failure = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

class PMOptimization(Base):
    __tablename__ = 'pm_optimizations'
    
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey('equipment.id'), nullable=False)
    current_pm_interval = Column(Integer)  # Current interval in days/hours
    recommended_pm_interval = Column(Integer)  # Optimized interval
    optimization_method = Column(String(100))  # RCM, CBM, Statistical
    reliability_target = Column(Float)
    cost_savings_potential = Column(Float)
    risk_assessment = Column(JSON)
    implementation_plan = Column(Text)
    analyst = Column(String(100))
    analysis_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default='Proposed')

class SAPIntegration(Base):
    __tablename__ = 'sap_integrations'
    
    id = Column(Integer, primary_key=True)
    equipment_tag = Column(String(50))
    sap_equipment_number = Column(String(50))
    last_sync_date = Column(DateTime)
    sync_status = Column(String(50))
    data_mapping = Column(JSON)
    error_log = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class ReliabilityProject(Base):
    __tablename__ = 'reliability_projects'
    
    id = Column(String(50), primary_key=True)
    project_name = Column(String(200), nullable=False)
    project_code = Column(String(50), unique=True, nullable=False)
    plant_location = Column(String(200), nullable=False)
    project_type = Column(String(100))
    industry_sector = Column(String(100))
    criticality_context = Column(Text)
    auto_route_sap = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    documents = relationship("ProjectDocument", back_populates="project")
    deliverables = relationship("ProjectDeliverable", back_populates="project")

class ProjectDocument(Base):
    __tablename__ = 'project_documents'
    
    id = Column(Integer, primary_key=True)
    project_id = Column(String(50), ForeignKey('reliability_projects.id'), nullable=False)
    filename = Column(String(255), nullable=False)
    document_type = Column(String(50))
    file_size = Column(Integer)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    project = relationship("ReliabilityProject", back_populates="documents")

class ProjectDeliverable(Base):
    __tablename__ = 'project_deliverables'
    
    id = Column(String(50), primary_key=True)
    project_id = Column(String(50), ForeignKey('reliability_projects.id'), nullable=False)
    deliverable_type = Column(String(100), nullable=False)
    deliverable_data = Column(JSON, nullable=False)
    status = Column(String(50), default='Pending Approval')
    ai_confidence = Column(Float)
    approval_feedback = Column(Text)
    sap_status = Column(String(50))
    sap_response = Column(JSON)
    routed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("ReliabilityProject", back_populates="deliverables")

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    full_name = Column(String(200), nullable=False)
    phone = Column(String(20))
    email = Column(String(255), unique=True, nullable=False, index=True)
    company = Column(String(200))
    company_email = Column(String(255))
    password_hash = Column(String(255))
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)  # Admin privilege flag
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login_at = Column(DateTime)
    password_updated_at = Column(DateTime)  # Track last password change
    
    # Relationships
    verification_tokens = relationship("EmailVerificationToken", back_populates="user", cascade="all, delete-orphan")
    password_reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")

class EmailVerificationToken(Base):
    __tablename__ = 'email_verification_tokens'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    consumed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="verification_tokens")

class PasswordResetToken(Base):
    __tablename__ = 'password_reset_tokens'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    consumed_at = Column(DateTime)
    requested_from_ip = Column(String(50))  # Track IP for security
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="password_reset_tokens")

def get_engine():
    """Get database engine using environment variables"""
    database_url = os.getenv('DATABASE_URL')
    if database_url:
        return create_engine(database_url)
    else:
        # Fallback to individual PostgreSQL parameters
        pg_host = os.getenv('PGHOST', 'localhost')
        pg_port = os.getenv('PGPORT', '5432')
        pg_database = os.getenv('PGDATABASE', 'apm_ai')
        pg_user = os.getenv('PGUSER', 'postgres')
        pg_password = os.getenv('PGPASSWORD', '')
        
        database_url = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_database}"
        return create_engine(database_url)

def get_session():
    """Get database session"""
    engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()
