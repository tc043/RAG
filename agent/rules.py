from typing import Dict, List, Optional

def check_cpu_socket(cpu_specs: dict, mobo_specs: dict) -> bool:
    """Check if CPU socket matches Motherboard."""
    cpu_socket = cpu_specs.get('Socket', '').strip().lower()
    mobo_socket = mobo_specs.get('Socket / CPU', mobo_specs.get('Socket', '')).strip().lower()
    
    if not cpu_socket or not mobo_socket:
        return True # Default to pass if data is missing, will warn later
    
    return cpu_socket == mobo_socket

def check_ram_type(mobo_specs: dict, ram_specs: dict) -> bool:
    """Check if RAM type (DDR4/DDR5) matches Motherboard."""
    mobo_ram_type = mobo_specs.get('Memory Type', '').strip().upper()
    ram_type = ram_specs.get('Type', '').strip().upper()
    
    if 'DDR4' in mobo_ram_type and 'DDR4' in ram_type:
        return True
    if 'DDR5' in mobo_ram_type and 'DDR5' in ram_type:
        return True
        
    return False

def calculate_psu_wattage(components: List[dict]) -> float:
    """Calculate estimated total TDP."""
    total_tdp = 0.0
    for comp in components:
        tdp_str = str(comp.get('TDP', '0')).lower()
        if 'w' in tdp_str:
            tdp_val = float(tdp_str.replace('w', '').strip())
            total_tdp += tdp_val
    
    return total_tdp

def get_recommended_psu(total_tdp: float) -> int:
    """Recommend PSU wattage based on total TDP (with 50-100W buffer)."""
    if total_tdp == 0:
        return 500
    
    # 20% efficiency head-room + 100W buffer
    recommended = (total_tdp * 1.2) + 100
    
    # Rounded to nearest 50
    return int((recommended // 50 + 1) * 50)
