import os
import json
import operator
from typing import Annotated, List, Literal, Optional, TypedDict

from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Internal imports
from .state import AgentState, HardwarePart
from .search_tools import search_parts, get_part_by_name
from .rules import check_cpu_socket, check_ram_type, calculate_psu_wattage, get_recommended_psu

load_dotenv()

# Initialize LLM
llm = ChatGoogleGenerativeAI(model="gemma-4-31b-it", temperature=0)

# --- Pydantic models for Structured Output ---

class SelectionReasoning(BaseModel):
    selected_index: int = Field(description="The index of the part selected from the list (0-based)")
    rationale: str = Field(description="Brief explanation of why this part is the best fit for this use case and budget")

# --- HELPER: LLM Selector ---

def llm_choose_part(category: str, parts: List[dict], state: AgentState) -> Optional[dict]:
    """Helper to let Gemini pick the best part from a filtered list."""
    if not parts:
        return None
    
    parts_summary = ""
    for i, p in enumerate(parts):
        parts_summary += f"[{i}] {p['name']} - ${p.get('price_num', 'N/A')}\n"
        # Include relevant specs for the LLM to see
        specs = {k: v for k, v in p.items() if k.startswith('spec_')}
        parts_summary += f"    Specs: {specs}\n"

    prompt = f"""
You are a professional PC Building Expert. 
Use Case: {state['use_case']}
Total Budget: ${state['budget']}
Remaining Budget: ${state['remaining_budget']}

Current Build:
CPU: {(state.get('cpu') or {}).get('name', 'Not selected')}
Cooler: {(state.get('cooler') or {}).get('name', 'Not selected')}
GPU: {(state.get('gpu') or {}).get('name', 'Not selected')}

Categories available for {category}:
{parts_summary}

Select the BEST {category} for this build. Consider price-to-performance and compatibility.
"""
    
    structured_llm = llm.with_structured_output(SelectionReasoning)
    prediction = structured_llm.invoke([SystemMessage(content="You pick the best hardware parts."), HumanMessage(content=prompt)])
    
    return parts[prediction.selected_index]

# --- NODES ---

def requirements_node(state: AgentState) -> AgentState:
    """Initial node to set up budget and verify inputs."""
    print("--- NODE: Requirements ---")
    state['remaining_budget'] = state['budget']
    state['total_cost'] = 0.0
    state['history'] = [f"Started build optimization for '{state['use_case']}' with budget ${state['budget']}"]
    state['warnings'] = []
    return state

def cpu_node(state: AgentState) -> AgentState:
    print("--- NODE: CPU ---")
    # CPUs usually take ~25-35% of budget
    target_price = state['budget'] * 0.20
    all_candidates = search_parts('cpu', top_n=100)
    
    # Filter by price and get the most premium parts within budget
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= target_price]
    valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('CPU', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['cpu'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ CPU: {selected['name']} (${price})")
    return state

def motherboard_node(state: AgentState) -> AgentState:
    print("--- NODE: Motherboard ---")
    socket = state['cpu']['specs'].get('spec_Socket', '')
    all_candidates = search_parts('motherboard', filters={'spec_Socket / CPU': socket}, top_n=100)
    
    # Most expensive board isn't always needed, but let's give the LLM top 8 options within ~15% budget
    mobo_budget = state['budget'] * 0.15
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= mobo_budget]
    if not valid:
        # Fallback: Just grab the cheapest compatible
        valid = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('Motherboard', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['motherboard'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ Mobo: {selected['name']} (${price})")
    return state

def ram_node(state: AgentState) -> AgentState:
    print("--- NODE: RAM ---")
    # Identify DDR4 or DDR5 from Mobo specs
    mobo_specs = state['motherboard']['specs']
    ram_type = "DDR5" if "DDR5" in str(mobo_specs) else "DDR4"
    
    all_candidates = search_parts('memory', filters={'spec_Speed': ram_type}, top_n=100)
    ram_budget = state['budget'] * 0.10
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= ram_budget]
    if not valid:
        valid = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('RAM', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['ram'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ RAM: {selected['name']} (${price})")
    return state

def cooler_node(state: AgentState) -> AgentState:
    print("--- NODE: CPU Cooler ---")
    all_candidates = search_parts('cpu-cooler', top_n=100)
    cooler_budget = state['budget'] * 0.10
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= cooler_budget]
    if not valid:
        valid = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('CPU Cooler', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['cooler'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ Cooler: {selected['name']} (${price})")
    return state

def gpu_node(state: AgentState) -> AgentState:
    print("--- NODE: GPU ---")
    use_case_lower = state['use_case'].lower()
    if "game" in use_case_lower or "gaming" in use_case_lower or "render" in use_case_lower or "ai" in use_case_lower:
        gpu_allocation = 0.45
    else:
        gpu_allocation = 0.15
        
    all_candidates = search_parts('video-card', top_n=100)
    gpu_budget = state['budget'] * gpu_allocation
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= gpu_budget]
    if not valid:
        valid = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('GPU', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['gpu'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ GPU: {selected['name']} (${price})")
    return state

def storage_node(state: AgentState) -> AgentState:
    print("--- NODE: Storage ---")
    all_candidates = search_parts('storage', top_n=100)
    storage_budget = state['budget'] * 0.10
    valid = [c for c in all_candidates if (c.get('price_num') or 9999) <= storage_budget]
    if not valid:
        valid = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid.sort(key=lambda x: x.get('price_num', 0), reverse=True)
    candidates = valid[:8]
    
    selected = llm_choose_part('Storage', candidates, state)
    if selected:
        price = selected.get('price_num', 0)
        state['storage'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ Storage: {selected['name']} (${price})")
    return state

def case_node(state: AgentState) -> AgentState:
    print("--- NODE: Case ---")
    # Identify Mobo form factor
    mobo_form = state['motherboard']['specs'].get('spec_Form Factor', 'ATX')
    
    all_candidates = search_parts('case', top_n=100)
    case_budget = state['budget'] * 0.10
    valid_cases = []
    for c in all_candidates:
        if (c.get('price_num') or 9999) > case_budget:
            continue
        supported = str(c.get('spec_Type', '')).lower()
        if 'itx' in supported and 'itx' not in mobo_form.lower():
            continue
        valid_cases.append(c)
        
    if not valid_cases:
        valid_cases = sorted(all_candidates, key=lambda x: x.get('price_num', 9999))
    else:
        valid_cases.sort(key=lambda x: x.get('price_num', 0), reverse=True)
        
    selected = llm_choose_part('Case', valid_cases[:8], state)
    if selected:
        price = selected.get('price_num', 0)
        state['case'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ Case: {selected['name']} (${price})")
    return state

def psu_node(state: AgentState) -> AgentState:
    print("--- NODE: PSU ---")
    components = [state['cpu']['specs']]
    if state['gpu']:
        components.append(state['gpu']['specs'])
    
    total_watts = calculate_psu_wattage(components)
    recommended = get_recommended_psu(total_watts)
    
    all_candidates = search_parts('power-supply', top_n=100)
    psu_budget = state['remaining_budget']  # Spend whatever is left if needed
    valid_psus = []
    for p in all_candidates:
        if (p.get('price_num') or 9999) > psu_budget:
            continue
        w_str = str(p.get('spec_Wattage', '0')).replace('W', '').strip()
        if w_str.isdigit() and int(w_str) >= recommended:
            valid_psus.append(p)
            
    if not valid_psus:
        # Fallback: grab any PSU that fits wattage, ignoring budget
        valid_psus = [p for p in all_candidates if str(p.get('spec_Wattage', '0')).replace('W', '').strip().isdigit() and int(str(p.get('spec_Wattage', '0')).replace('W', '').strip()) >= recommended]
        valid_psus.sort(key=lambda x: x.get('price_num', 9999))
    else:
        valid_psus.sort(key=lambda x: x.get('price_num', 0), reverse=True)
        
    selected = llm_choose_part('PSU', valid_psus[:8], state)
    if selected:
        price = selected.get('price_num', 0)
        state['psu'] = {'name': selected['name'], 'price': price, 'url': selected.get('url', ''), 'specs': selected}
        state['total_cost'] += price
        state['remaining_budget'] -= price
        state['history'].append(f"✅ PSU: {selected['name']} ({selected.get('spec_Wattage')}, ${price})")
    return state

def final_summary_node(state: AgentState) -> AgentState:
    print("--- NODE: Summary ---")
    print("\n" + "="*55)
    print("🎯 OPTIMAL HARDWARE BUILD COMPLETE")
    print("="*55)
    for line in state['history']:
        print(line)
    print(f"\n💰 Total Build Price: ${state['total_cost']:.2f}")
    print(f"💵 Remaining Budget: ${state['remaining_budget']:.2f}")
    print("="*55)
    return state

# --- GRAPH ---

builder = StateGraph(AgentState)

builder.add_node("requirements", requirements_node)
builder.add_node("cpu", cpu_node)
builder.add_node("motherboard", motherboard_node)
builder.add_node("ram", ram_node)
builder.add_node("cooler", cooler_node)
builder.add_node("gpu", gpu_node)
builder.add_node("storage", storage_node)
builder.add_node("case", case_node)
builder.add_node("psu", psu_node)
builder.add_node("summary", final_summary_node)

builder.set_entry_point("requirements")
builder.add_edge("requirements", "cpu")
builder.add_edge("cpu", "motherboard")
builder.add_edge("motherboard", "ram")
builder.add_edge("ram", "cooler")
builder.add_edge("cooler", "gpu")
builder.add_edge("gpu", "storage")
builder.add_edge("storage", "case")
builder.add_edge("case", "psu")
builder.add_edge("psu", "summary")
builder.add_edge("summary", END)

app = builder.compile()
