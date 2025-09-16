import os
from sqlalchemy import create_engine
from database.models import Base, FailureMode, Equipment, get_engine
from data.oreda_failure_modes import OREDA_FAILURE_MODES
from utils.database import DatabaseManager
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def initialize_database(db_manager=None):
    """Initialize database with tables and seed data"""
    try:
        if db_manager is None:
            db_manager = DatabaseManager()
        
        engine = get_engine()
        
        # Create all tables
        Base.metadata.create_all(engine)
        logger.info("Database tables created successfully")
        
        # Check if failure modes already exist
        existing_count = db_manager.count_records("SELECT COUNT(*) FROM failure_modes")
        
        if existing_count == 0:
            # Seed failure modes data
            seed_failure_modes(db_manager)
            logger.info("Failure modes seeded successfully")
        else:
            logger.info(f"Database already contains {existing_count} failure modes")
            
        return True
        
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        return False

def seed_failure_modes(db_manager):
    """Seed the database with OREDA failure modes"""
    try:
        for fm_data in OREDA_FAILURE_MODES:
            query = """
            INSERT INTO failure_modes (code, name, description, category, typical_causes, detection_methods)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (code) DO NOTHING
            """
            
            db_manager.execute_query(query, (
                fm_data['code'],
                fm_data['name'],
                fm_data['description'],
                fm_data['category'],
                fm_data['typical_causes'],
                fm_data['detection_methods']
            ))
            
        logger.info(f"Successfully seeded {len(OREDA_FAILURE_MODES)} failure modes")
        
    except Exception as e:
        logger.error(f"Error seeding failure modes: {str(e)}")
        raise

def create_sample_equipment(db_manager):
    """Create sample equipment for demonstration"""
    sample_equipment = [
        {
            'tag_number': 'P-001',
            'equipment_type': 'Centrifugal Pump',
            'manufacturer': 'Flowserve',
            'model': 'Mark 3',
            'operating_conditions': {
                'flow_rate': '500 m3/h',
                'head': '120 m',
                'temperature': '80°C',
                'pressure': '16 bar'
            },
            'location': 'Process Unit 1'
        },
        {
            'tag_number': 'C-001', 
            'equipment_type': 'Centrifugal Compressor',
            'manufacturer': 'Solar Turbines',
            'model': 'Centaur 50',
            'operating_conditions': {
                'suction_pressure': '2.5 bar',
                'discharge_pressure': '45 bar',
                'temperature': '45°C',
                'gas_flow': '15000 m3/h'
            },
            'location': 'Compression Station'
        },
        {
            'tag_number': 'GT-001',
            'equipment_type': 'Gas Turbine',
            'manufacturer': 'GE',
            'model': 'LM2500+',
            'operating_conditions': {
                'power_output': '32 MW',
                'exhaust_temperature': '540°C',
                'fuel_flow': '2800 kg/h',
                'ambient_temperature': '35°C'
            },
            'location': 'Power Generation'
        }
    ]
    
    try:
        for eq_data in sample_equipment:
            query = """
            INSERT INTO equipment (tag_number, equipment_type, manufacturer, model, 
                                 operating_conditions, location, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (tag_number) DO NOTHING
            """
            
            db_manager.execute_query(query, (
                eq_data['tag_number'],
                eq_data['equipment_type'],
                eq_data['manufacturer'],
                eq_data['model'],
                eq_data['operating_conditions'],
                eq_data['location'],
                'Active'
            ))
            
        logger.info(f"Successfully created {len(sample_equipment)} sample equipment records")
        
    except Exception as e:
        logger.error(f"Error creating sample equipment: {str(e)}")
