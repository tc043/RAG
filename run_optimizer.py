"""
Hardware Optimizer Runner
==========================
Triggers the LangGraph agent to generate an optimal PC build.
"""

import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from agent.graph import app
from agent.state import AgentState

def run_optimization(budget: float, use_case: str):
    print(f"\n🚀 Launching Optimizer...")
    print(f"💰 Budget: ${budget}")
    print(f"🎯 Goal: {use_case}")
    print("-" * 50)
    
    # Initialize state
    initial_state = {
        "budget": budget,
        "currency": "USD",
        "use_case": use_case,
        "cpu": None,
        "motherboard": None,
        "ram": None,
        "gpu": None,
        "storage": None,
        "psu": None,
        "case": None,
        "cooler": None,
        "total_cost": 0.0,
        "remaining_budget": budget,
        "compatibility_rules": [],
        "warnings": [],
        "history": [],
        "next_node": "requirements"
    }
    
    # Run graph
    for output in app.stream(initial_state):
        # State updates per node are printed here if needed
        pass

if __name__ == "__main__":
    # Example 1: High-end Gaming Build
    run_optimization(budget=1500.0, use_case="1080p 60fps Gaming, prefer intel cpu with amd gpu, with at least 16gb ram")
    
    # Example 2: Budget Developer Machine
    # run_optimization(budget=800.0, use_case="Web Development (Local LLM testing)")
