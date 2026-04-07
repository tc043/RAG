from typing import Annotated, List, Optional, TypedDict
import operator

class HardwarePart(TypedDict):
    name: str
    price: float
    url: str
    specs: dict

class AgentState(TypedDict):
    # Initial inputs
    budget: float
    currency: str
    use_case: str
    
    # Selected parts
    cpu: Optional[HardwarePart]
    motherboard: Optional[HardwarePart]
    ram: Optional[HardwarePart]
    gpu: Optional[HardwarePart]
    storage: Optional[HardwarePart]
    psu: Optional[HardwarePart]
    case: Optional[HardwarePart]
    cooler: Optional[HardwarePart]
    
    # Running state
    total_cost: float
    remaining_budget: float
    compatibility_rules: List[str]
    warnings: List[str]
    
    # Decisions & Logs
    history: List[str]
    next_node: str
