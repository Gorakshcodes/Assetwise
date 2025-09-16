"""
OREDA (Offshore & Onshore Reliability Data) Failure Modes
Based on OREDA database standards for oil, gas, and petrochemical equipment

This module contains failure mode definitions based on the OREDA reliability database,
which is the premier source for equipment reliability data in the oil & gas industry.
"""

OREDA_FAILURE_MODES = [
    # Critical Failure Modes
    {
        'code': 'FTS',
        'name': 'Fail to Start on Demand',
        'description': 'Equipment fails to start when demanded to do so',
        'category': 'Critical',
        'typical_causes': 'Control system failure, power supply issues, mechanical binding, lubrication problems, starter motor failure',
        'detection_methods': 'Functional testing, automatic start-up monitoring, control system alarms, periodic testing'
    },
    {
        'code': 'STP',
        'name': 'Fail to Stop on Demand', 
        'description': 'Equipment fails to stop when commanded to stop',
        'category': 'Critical',
        'typical_causes': 'Control valve failure, brake system malfunction, control signal failure, hydraulic system failure',
        'detection_methods': 'Shutdown testing, emergency stop testing, control system monitoring, safety system testing'
    },
    {
        'code': 'FTR',
        'name': 'Fail to Run Continuously',
        'description': 'Equipment stops unexpectedly during normal operation',
        'category': 'Critical', 
        'typical_causes': 'Bearing failure, seal failure, overheating, vibration, electrical fault, process upset',
        'detection_methods': 'Continuous monitoring, vibration analysis, temperature monitoring, process parameters'
    },
    {
        'code': 'ELP',
        'name': 'External Leakage - Process Medium',
        'description': 'Uncontrolled release of process fluid to the environment',
        'category': 'Critical',
        'typical_causes': 'Gasket failure, seal degradation, corrosion, fatigue cracking, over-pressurization, thermal cycling',
        'detection_methods': 'Visual inspection, leak detection systems, pressure monitoring, gas detection systems'
    },
    {
        'code': 'ELU', 
        'name': 'External Leakage - Utility Medium',
        'description': 'Leakage of utility fluids (lube oil, cooling water, etc.)',
        'category': 'Degraded',
        'typical_causes': 'Seal wear, gasket deterioration, pipe corrosion, fitting looseness, thermal expansion',
        'detection_methods': 'Visual inspection, fluid level monitoring, pressure monitoring, routine inspection'
    },
    {
        'code': 'INL',
        'name': 'Internal Leakage',
        'description': 'Leakage between process stages or past isolation barriers',
        'category': 'Degraded',
        'typical_causes': 'Valve seat damage, piston ring wear, seal deterioration, erosion, corrosion',
        'detection_methods': 'Performance monitoring, pressure testing, efficiency monitoring, flow measurement'
    },
    
    # Mechanical Failure Modes
    {
        'code': 'VIB',
        'name': 'High Vibration',
        'description': 'Abnormal vibration levels affecting equipment operation',
        'category': 'Degraded',
        'typical_causes': 'Misalignment, unbalance, bearing wear, foundation issues, resonance, cavitation',
        'detection_methods': 'Vibration monitoring, accelerometers, velocity sensors, spectrum analysis'
    },
    {
        'code': 'NOI',
        'name': 'Abnormal Noise',
        'description': 'Unusual noise indicating potential equipment problems',
        'category': 'Incipient',
        'typical_causes': 'Bearing wear, gear tooth damage, loose parts, cavitation, aerodynamic noise',
        'detection_methods': 'Acoustic monitoring, sound level measurement, frequency analysis, operator observation'
    },
    {
        'code': 'OHE',
        'name': 'Overheating',
        'description': 'Equipment operating temperature exceeds design limits',
        'category': 'Degraded',
        'typical_causes': 'Insufficient cooling, fouling, friction, electrical overload, process upset, bearing failure',
        'detection_methods': 'Temperature monitoring, thermal imaging, RTD sensors, thermocouple monitoring'
    },
    {
        'code': 'BRD',
        'name': 'Breakdown/Mechanical Failure',
        'description': 'Catastrophic mechanical failure requiring major repair',
        'category': 'Critical',
        'typical_causes': 'Fatigue failure, overload, material defect, inadequate maintenance, design inadequacy',
        'detection_methods': 'Condition monitoring, visual inspection, non-destructive testing, failure analysis'
    },
    
    # Performance Degradation Modes
    {
        'code': 'ERO',
        'name': 'Erratic Output/Performance',
        'description': 'Inconsistent or unstable equipment performance',
        'category': 'Degraded',
        'typical_causes': 'Control system issues, wear, fouling, instability, process variations, sensor drift',
        'detection_methods': 'Performance monitoring, control system data, trend analysis, statistical process control'
    },
    {
        'code': 'HIO',
        'name': 'High Output',
        'description': 'Equipment output exceeds normal operating range',
        'category': 'Degraded',
        'typical_causes': 'Control malfunction, sensor error, process upset, overspeed, excessive demand',
        'detection_methods': 'Process monitoring, control system alarms, performance trending, output measurement'
    },
    {
        'code': 'LOO',
        'name': 'Low Output/Capacity',
        'description': 'Equipment output below required performance level',
        'category': 'Degraded',
        'typical_causes': 'Fouling, wear, blockage, cavitation, process limitations, component degradation',
        'detection_methods': 'Performance monitoring, flow measurement, efficiency calculation, capacity testing'
    },
    {
        'code': 'PDE',
        'name': 'Parameter Deviation',
        'description': 'Operating parameters outside normal range',
        'category': 'Incipient',
        'typical_causes': 'Sensor drift, process variations, equipment wear, environmental changes, calibration error',
        'detection_methods': 'Process monitoring, trend analysis, statistical monitoring, calibration checks'
    },
    
    # Structural and Integrity Modes
    {
        'code': 'STD',
        'name': 'Structural Deficiency',
        'description': 'Structural integrity problems affecting safe operation',
        'category': 'Critical',
        'typical_causes': 'Fatigue cracking, corrosion, erosion, material degradation, design inadequacy, overload',
        'detection_methods': 'Visual inspection, non-destructive testing, structural monitoring, integrity assessment'
    },
    {
        'code': 'COR',
        'name': 'Corrosion',
        'description': 'Material degradation due to chemical or electrochemical attack',
        'category': 'Degraded',
        'typical_causes': 'Chemical exposure, moisture, temperature, pH, galvanic action, stress corrosion',
        'detection_methods': 'Corrosion monitoring, ultrasonic testing, visual inspection, coupon monitoring'
    },
    {
        'code': 'ERN',
        'name': 'Erosion',
        'description': 'Material loss due to mechanical wear from fluid flow',
        'category': 'Degraded',
        'typical_causes': 'High velocity flow, abrasive particles, cavitation, impingement, turbulence',
        'detection_methods': 'Ultrasonic testing, visual inspection, performance monitoring, material analysis'
    },
    {
        'code': 'FOU',
        'name': 'Fouling',
        'description': 'Accumulation of unwanted deposits affecting performance',
        'category': 'Degraded',
        'typical_causes': 'Precipitation, scaling, biological growth, particle deposition, polymerization',
        'detection_methods': 'Performance monitoring, pressure drop measurement, heat transfer monitoring, inspection'
    },
    
    # Control and Instrumentation Modes
    {
        'code': 'SDF',
        'name': 'Sensor Drift/Failure',
        'description': 'Measurement sensor provides incorrect readings',
        'category': 'Degraded',
        'typical_causes': 'Calibration drift, sensor aging, environmental effects, electrical interference, fouling',
        'detection_methods': 'Calibration checks, redundant sensor comparison, range checks, trend monitoring'
    },
    {
        'code': 'CSF',
        'name': 'Control System Failure',
        'description': 'Control system malfunction affecting equipment operation',
        'category': 'Critical',
        'typical_causes': 'Software errors, hardware failure, communication loss, power supply issues, configuration errors',
        'detection_methods': 'Control system diagnostics, alarm monitoring, communication monitoring, system testing'
    },
    {
        'code': 'ACF',
        'name': 'Actuator Failure',
        'description': 'Control valve or actuator fails to respond properly',
        'category': 'Critical',
        'typical_causes': 'Air supply failure, mechanical binding, seal failure, spring failure, positioner malfunction',
        'detection_methods': 'Valve testing, position monitoring, air pressure monitoring, stroke time testing'
    },
    
    # Electrical System Modes
    {
        'code': 'ELF',
        'name': 'Electrical Fault',
        'description': 'Electrical system malfunction affecting equipment',
        'category': 'Critical',
        'typical_causes': 'Insulation failure, short circuit, ground fault, overload, voltage variations, connection failure',
        'detection_methods': 'Electrical testing, insulation monitoring, current monitoring, voltage monitoring'
    },
    {
        'code': 'MOF',
        'name': 'Motor Failure',
        'description': 'Electric motor malfunction or failure',
        'category': 'Critical',
        'typical_causes': 'Winding failure, bearing failure, overheating, electrical fault, mechanical overload',
        'detection_methods': 'Motor current analysis, vibration monitoring, temperature monitoring, electrical testing'
    },
    {
        'code': 'PSF',
        'name': 'Power Supply Failure',
        'description': 'Loss or degradation of electrical power supply',
        'category': 'Critical',
        'typical_causes': 'Grid failure, transformer failure, breaker trip, voltage variations, frequency variations',
        'detection_methods': 'Power monitoring, voltage monitoring, current monitoring, frequency monitoring'
    },
    
    # Auxiliary System Modes
    {
        'code': 'LUB',
        'name': 'Lubrication System Problem',
        'description': 'Lubrication system malfunction affecting equipment reliability',
        'category': 'Degraded',
        'typical_causes': 'Oil pump failure, filter blockage, oil contamination, low oil level, oil temperature issues',
        'detection_methods': 'Oil analysis, pressure monitoring, temperature monitoring, flow monitoring, level monitoring'
    },
    {
        'code': 'COO',
        'name': 'Cooling System Problem',
        'description': 'Cooling system malfunction causing overheating',
        'category': 'Degraded',
        'typical_causes': 'Coolant pump failure, heat exchanger fouling, thermostat failure, coolant leakage, fan failure',
        'detection_methods': 'Temperature monitoring, flow monitoring, pressure monitoring, coolant analysis'
    },
    {
        'code': 'SEA',
        'name': 'Seal System Failure',
        'description': 'Mechanical seal or packing system failure',
        'category': 'Degraded',
        'typical_causes': 'Seal face wear, O-ring failure, spring failure, contamination, misalignment, dry running',
        'detection_methods': 'Leakage monitoring, seal pressure monitoring, temperature monitoring, visual inspection'
    },
    
    # Process-Related Modes
    {
        'code': 'CAV',
        'name': 'Cavitation',
        'description': 'Formation and collapse of vapor bubbles causing damage',
        'category': 'Degraded',
        'typical_causes': 'Low suction pressure, high fluid temperature, high suction lift, blocked suction',
        'detection_methods': 'Vibration monitoring, acoustic monitoring, performance monitoring, suction pressure monitoring'
    },
    {
        'code': 'SUG',
        'name': 'Surge',
        'description': 'Flow instability in compressors causing damage',
        'category': 'Critical',
        'typical_causes': 'Low flow operation, blocked discharge, control system malfunction, process upset',
        'detection_methods': 'Flow monitoring, pressure monitoring, vibration monitoring, surge detection systems'
    },
    {
        'code': 'BLO',
        'name': 'Blockage/Plugging',
        'description': 'Flow restriction due to foreign material or deposits',
        'category': 'Degraded',
        'typical_causes': 'Solid precipitation, debris accumulation, ice formation, polymer formation, scale buildup',
        'detection_methods': 'Pressure drop monitoring, flow monitoring, inspection, cleaning effectiveness monitoring'
    },
    
    # Equipment-Specific Modes for Pumps
    {
        'code': 'IMP',
        'name': 'Impeller Damage',
        'description': 'Impeller wear, erosion, or mechanical damage',
        'category': 'Degraded',
        'typical_causes': 'Cavitation, erosion, corrosion, foreign object damage, fatigue, unbalance',
        'detection_methods': 'Performance monitoring, vibration analysis, visual inspection, efficiency testing'
    },
    {
        'code': 'VOL',
        'name': 'Volute/Casing Wear',
        'description': 'Pump casing internal wear affecting performance',
        'category': 'Degraded',
        'typical_causes': 'Erosion, corrosion, cavitation damage, abrasive service, material selection',
        'detection_methods': 'Performance testing, internal inspection, ultrasonic testing, efficiency monitoring'
    },
    
    # Equipment-Specific Modes for Compressors
    {
        'code': 'BLA',
        'name': 'Blade/Impeller Failure',
        'description': 'Compressor blade or impeller damage',
        'category': 'Critical',
        'typical_causes': 'Foreign object damage, fatigue, surge damage, erosion, manufacturing defect',
        'detection_methods': 'Vibration monitoring, performance monitoring, boroscope inspection, acoustic monitoring'
    },
    {
        'code': 'DIF',
        'name': 'Diffuser Problems',
        'description': 'Compressor diffuser damage or fouling',
        'category': 'Degraded',
        'typical_causes': 'Fouling, erosion, corrosion, manufacturing tolerance, flow instability',
        'detection_methods': 'Performance monitoring, pressure measurement, efficiency calculation, internal inspection'
    },
    
    # Equipment-Specific Modes for Heat Exchangers
    {
        'code': 'TUB',
        'name': 'Tube Failure',
        'description': 'Heat exchanger tube leakage or blockage',
        'category': 'Critical',
        'typical_causes': 'Corrosion, erosion, fatigue, vibration, thermal stress, manufacturing defect',
        'detection_methods': 'Pressure testing, leak detection, tube inspection, performance monitoring'
    },
    {
        'code': 'SHE',
        'name': 'Shell-Side Problems',
        'description': 'Heat exchanger shell-side flow or structural issues',
        'category': 'Degraded',
        'typical_causes': 'Fouling, corrosion, flow maldistribution, baffling problems, support failure',
        'detection_methods': 'Pressure drop monitoring, temperature monitoring, visual inspection, cleaning effectiveness'
    },
    
    # Equipment-Specific Modes for Valves
    {
        'code': 'STM',
        'name': 'Stem Problems',
        'description': 'Valve stem binding, wear, or failure',
        'category': 'Degraded',
        'typical_causes': 'Corrosion, galling, packing problems, misalignment, contamination, overload',
        'detection_methods': 'Stroke testing, force monitoring, position feedback, visual inspection'
    },
    {
        'code': 'SEA',
        'name': 'Seat Leakage',
        'description': 'Internal valve leakage past seat',
        'category': 'Degraded',
        'typical_causes': 'Seat damage, foreign material, wear, thermal distortion, improper closure',
        'detection_methods': 'Leak testing, acoustic testing, downstream pressure monitoring, performance testing'
    },
    
    # Safety System Specific Modes
    {
        'code': 'SPF',
        'name': 'Spurious Trip/Operation',
        'description': 'Safety system activates without valid demand',
        'category': 'Critical',
        'typical_causes': 'Sensor malfunction, control logic error, electrical noise, vibration, environmental effects',
        'detection_methods': 'Trip analysis, sensor monitoring, logic testing, environmental monitoring'
    },
    {
        'code': 'FTT',
        'name': 'Fail to Trip on Demand',
        'description': 'Safety system fails to activate when required',
        'category': 'Critical',
        'typical_causes': 'Sensor failure, control logic failure, actuator failure, power supply failure, communication failure',
        'detection_methods': 'Functional testing, proof testing, diagnostic monitoring, bypass monitoring'
    },
    
    # Environmental and External Modes
    {
        'code': 'ENV',
        'name': 'Environmental Effect',
        'description': 'Equipment affected by environmental conditions',
        'category': 'Incipient',
        'typical_causes': 'Temperature extremes, humidity, salt spray, UV radiation, wind, vibration from external sources',
        'detection_methods': 'Environmental monitoring, condition assessment, protective system monitoring'
    },
    {
        'code': 'EXT',
        'name': 'External Damage',
        'description': 'Equipment damage from external forces or events',
        'category': 'Critical',
        'typical_causes': 'Impact damage, dropped objects, crane contact, vehicle collision, weather damage',
        'detection_methods': 'Visual inspection, structural assessment, damage evaluation, incident investigation'
    },
    
    # Human Factor Related Modes
    {
        'code': 'HUM',
        'name': 'Human Error',
        'description': 'Equipment problems caused by human actions',
        'category': 'Critical',
        'typical_causes': 'Incorrect operation, maintenance error, procedure violation, inadequate training, fatigue',
        'detection_methods': 'Incident investigation, procedure review, training assessment, human factor analysis'
    },
    
    # Design and Manufacturing Modes
    {
        'code': 'DES',
        'name': 'Design Deficiency',
        'description': 'Equipment problems due to design inadequacies',
        'category': 'Critical',
        'typical_causes': 'Inadequate design margins, material selection error, stress concentration, thermal design issues',
        'detection_methods': 'Design review, stress analysis, failure analysis, performance evaluation'
    },
    {
        'code': 'MFG',
        'name': 'Manufacturing Defect',
        'description': 'Equipment failure due to manufacturing problems',
        'category': 'Critical',
        'typical_causes': 'Material defect, welding defect, machining error, assembly error, quality control failure',
        'detection_methods': 'Quality inspection, non-destructive testing, material analysis, manufacturing review'
    },
    
    # Aging and Life-Cycle Modes
    {
        'code': 'AGI',
        'name': 'Aging/Wear-out',
        'description': 'Equipment degradation due to normal aging process',
        'category': 'Degraded',
        'typical_causes': 'Material aging, fatigue accumulation, creep, stress relaxation, natural deterioration',
        'detection_methods': 'Condition monitoring, life assessment, inspection, testing, trending analysis'
    },
    {
        'code': 'FAT',
        'name': 'Fatigue Failure',
        'description': 'Component failure due to cyclic loading',
        'category': 'Critical',
        'typical_causes': 'Cyclic stress, vibration, thermal cycling, pressure cycling, inadequate design life',
        'detection_methods': 'Crack detection, fatigue analysis, cycle counting, stress monitoring'
    }
]

# Equipment type to failure mode mapping based on OREDA data
EQUIPMENT_FAILURE_MODE_MAPPING = {
    'Centrifugal Pump': [
        'FTS', 'FTR', 'ELP', 'ELU', 'INL', 'VIB', 'NOI', 'OHE', 'ERO', 'LOO', 
        'CAV', 'IMP', 'SEA', 'BRD', 'LUB', 'MOF', 'ELF'
    ],
    'Reciprocating Pump': [
        'FTS', 'FTR', 'ELP', 'ELU', 'VIB', 'NOI', 'OHE', 'ERO', 'LOO',
        'SEA', 'BRD', 'LUB', 'MOF', 'ELF', 'ACF'
    ],
    'Centrifugal Compressor': [
        'FTS', 'FTR', 'ELP', 'ELU', 'VIB', 'NOI', 'OHE', 'ERO', 'LOO', 'SUG',
        'BLA', 'DIF', 'SEA', 'BRD', 'LUB', 'MOF', 'ELF', 'COO'
    ],
    'Reciprocating Compressor': [
        'FTS', 'FTR', 'ELP', 'ELU', 'VIB', 'NOI', 'OHE', 'ERO', 'LOO',
        'SEA', 'BRD', 'LUB', 'MOF', 'ELF', 'COO', 'ACF'
    ],
    'Gas Turbine': [
        'FTS', 'STP', 'FTR', 'VIB', 'NOI', 'OHE', 'ERO', 'HIO', 'LOO',
        'BLA', 'BRD', 'LUB', 'ELF', 'COO', 'CSF', 'FOU'
    ],
    'Heat Exchanger': [
        'ELP', 'ELU', 'INL', 'LOO', 'FOU', 'TUB', 'SHE', 'COR', 'ERN',
        'STD', 'OHE', 'BLO'
    ],
    'Pressure Vessel': [
        'ELP', 'STD', 'COR', 'ERN', 'FAT', 'DES', 'MFG', 'AGI'
    ],
    'Control Valve': [
        'FTS', 'STP', 'ELP', 'ELU', 'INL', 'STM', 'SEA', 'BLO', 'ACF',
        'CSF', 'SDF', 'ERO', 'COR'
    ],
    'Safety Valve': [
        'FTT', 'SPF', 'ELP', 'STM', 'SEA', 'BLO', 'SDF', 'STD', 'COR'
    ],
    'Electric Motor': [
        'FTS', 'STP', 'FTR', 'VIB', 'NOI', 'OHE', 'MOF', 'ELF', 'BRD',
        'LUB', 'COO', 'PSF'
    ],
    'Pipeline': [
        'ELP', 'STD', 'COR', 'ERN', 'BLO', 'FAT', 'EXT', 'DES', 'MFG'
    ],
    'Separator': [
        'ELP', 'ELU', 'INL', 'LOO', 'FOU', 'COR', 'ERN', 'STD', 'BLO',
        'SDF', 'CSF'
    ]
}

# Typical failure rates (failures per million hours) based on OREDA data
OREDA_TYPICAL_FAILURE_RATES = {
    'Centrifugal Pump': {
        'FTS': 2.5,
        'FTR': 8.2,
        'ELP': 12.1,
        'VIB': 5.8,
        'SEA': 15.3,
        'CAV': 3.2,
        'IMP': 4.7
    },
    'Centrifugal Compressor': {
        'FTS': 1.8,
        'FTR': 6.5,
        'ELP': 8.9,
        'VIB': 12.4,
        'SUG': 2.1,
        'BLA': 1.2,
        'SEA': 9.8
    },
    'Gas Turbine': {
        'FTS': 3.2,
        'FTR': 15.6,
        'VIB': 8.9,
        'OHE': 7.3,
        'BLA': 2.8,
        'LUB': 5.4
    },
    'Heat Exchanger': {
        'ELP': 4.2,
        'INL': 3.8,
        'FOU': 18.5,
        'TUB': 6.7,
        'COR': 12.3
    }
}

def get_failure_modes_for_equipment_type(equipment_type: str) -> list:
    """
    Get applicable failure modes for a specific equipment type
    
    Args:
        equipment_type: Type of equipment (e.g., 'Centrifugal Pump')
        
    Returns:
        List of failure mode codes applicable to the equipment type
    """
    return EQUIPMENT_FAILURE_MODE_MAPPING.get(equipment_type, [])

def get_failure_mode_details(failure_mode_code: str) -> dict:
    """
    Get detailed information about a specific failure mode
    
    Args:
        failure_mode_code: OREDA failure mode code (e.g., 'FTS')
        
    Returns:
        Dictionary containing failure mode details
    """
    for fm in OREDA_FAILURE_MODES:
        if fm['code'] == failure_mode_code:
            return fm
    return None

def get_typical_failure_rate(equipment_type: str, failure_mode_code: str) -> float:
    """
    Get typical failure rate for equipment type and failure mode
    
    Args:
        equipment_type: Type of equipment
        failure_mode_code: OREDA failure mode code
        
    Returns:
        Typical failure rate in failures per million hours
    """
    equipment_rates = OREDA_TYPICAL_FAILURE_RATES.get(equipment_type, {})
    return equipment_rates.get(failure_mode_code, 0.0)

def get_all_failure_modes_by_category(category: str = None) -> list:
    """
    Get all failure modes, optionally filtered by category
    
    Args:
        category: Optional category filter ('Critical', 'Degraded', 'Incipient')
        
    Returns:
        List of failure modes matching the category
    """
    if category:
        return [fm for fm in OREDA_FAILURE_MODES if fm['category'] == category]
    return OREDA_FAILURE_MODES

def get_equipment_types() -> list:
    """
    Get all equipment types that have failure mode mappings
    
    Returns:
        List of equipment type names
    """
    return list(EQUIPMENT_FAILURE_MODE_MAPPING.keys())
