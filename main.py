import sys
import os

# Ensure the parent directory is in the path so we can import from src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from simulator import Simulator
from trace_generator import TraceGenerator

# Set a fixed seed for reproducible and gradable results
TraceGenerator.set_seed(42)

# TODO: Import matplotlib.pyplot for diagram generation
import matplotlib.pyplot as plt

def run_experiment():
    print("=" * 80)
    print(" Running Virtual Memory Simulator Experiment ")
    print("=" * 80)
    
    # 1. Setup Configuration
    # 2. Setup Trace (Assuming you have implemented trace_generator.py or are reading from a file)
    # 3. Run Simulation
    # 4. Get Statistics
    
    scenarios = {
        "Locality": lambda: TraceGenerator.generate_locality_trace(2000, 1048576),
        "Thrashing": lambda: TraceGenerator.generate_hot_loop_trace(0x1000, 24 * 4096, 100, stride=4096),
        "Random": lambda: TraceGenerator.generate_random_trace(2000, 1048576)
    }

    policies = ['FIFO', 'LRU']
    results = {policy: [] for policy in policies}

    hit_rates = {policy: [] for policy in policies}
    page_faults = {policy: [] for policy in policies}

    for scenario_name, trace_func in scenarios.items():
        print(f"\n--- Running Scenario: {scenario_name} ---")
        trace = trace_func()

        for policy in policies:
            config = Config(
                address_width=32,
                page_size=4096,
                level_bits=[10, 10],
                tlb_size=16,
                tlb_policy=policy,
                num_frames=16,
                replacement_policy=policy
            )
            
            sim = Simulator(config)
            
            for event in trace:
                if event["type"] == "ACCESS":
                    sim.translate(event["vaddr"], event["access_type"])
            
            stats = sim.get_stats()
            results[policy].append(stats['effective_access_time'])
            
            hit_rates[policy].append(stats['tlb_hit_rate'] * 100)
            page_faults[policy].append(stats['page_faults'])
            
            print(f"[{policy}] EAT: {stats['effective_access_time']:.2f} cycles | Page Faults: {stats['page_faults']} | TLB Hit Rate: {stats['tlb_hit_rate']*100:.2f}%")

    # TODO: Implement Diagram Generation
    # Run the scenarios (Locality, Thrashing, Random) as described in the project spec.
    # Collect the EAT results for FIFO and LRU in each scenario.
    # Use matplotlib to generate the required bar charts and save them to disk. Student response: Nah, i'm gonna show them instead lol :)
    
    x = range(len(scenarios))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.bar([i - width/2 for i in x], results['FIFO'], width, label='FIFO')
    ax.bar([i + width/2 for i in x], results['LRU'], width, label='LRU')

    ax.set_ylabel('Effective Access Time (Cycles)')
    ax.set_title('EAT: FIFO vs LRU in different Scenarios')
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios.keys())
    ax.legend()

    plt.tight_layout()
    plt.show()
    
    read_heavy_trace = TraceGenerator.generate_locality_trace(2000, 1048576, write_ratio=0.05)
    write_heavy_trace = TraceGenerator.generate_locality_trace(2000, 1048576, write_ratio=0.85)

    rw_results = {}
    
    for name, trc in [("Read-Heavy", read_heavy_trace), ("Write-Heavy", write_heavy_trace)]:
        config_rw = Config(
            address_width=32, page_size=4096, level_bits=[10, 10],
            tlb_size=16, tlb_policy='LRU', num_frames=16, replacement_policy='LRU'
        )
        sim_rw = Simulator(config_rw)
        for event in trc:
            if event["type"] == "ACCESS":
                sim_rw.translate(event["vaddr"], event["access_type"])
        
        rw_stats = sim_rw.get_stats()
        rw_results[name] = rw_stats['effective_access_time']
        print(f"[{name}] EAT: {rw_stats['effective_access_time']:.2f} cycles | Writebacks: {rw_stats['writebacks']}")

    fig2, ax2 = plt.subplots(figsize=(6, 5))
    ax2.bar(rw_results.keys(), rw_results.values(), color=['skyblue', 'salmon'], width=0.4)
    ax2.set_ylabel('Effective Access Time (Cycles)')
    ax2.set_title('Impact of Write-Back on EAT')
    plt.tight_layout()
    plt.show()
    
    fig3, (ax_hit, ax_fault) = plt.subplots(1, 2, figsize=(14, 5))
    
    ax_hit.bar([i - width/2 for i in x], hit_rates['FIFO'], width, label='FIFO', color='mediumseagreen')
    ax_hit.bar([i + width/2 for i in x], hit_rates['LRU'], width, label='LRU', color='coral')
    ax_hit.set_ylabel('TLB Hit Rate (%)')
    ax_hit.set_title('TLB Hit Rate across Scenarios')
    ax_hit.set_xticks(x)
    ax_hit.set_xticklabels(scenarios.keys())
    ax_hit.set_ylim(0, 100)
    ax_hit.legend()

    ax_fault.bar([i - width/2 for i in x], page_faults['FIFO'], width, label='FIFO', color='mediumpurple')
    ax_fault.bar([i + width/2 for i in x], page_faults['LRU'], width, label='LRU', color='goldenrod')
    ax_fault.set_ylabel('Page Fault Count')
    ax_fault.set_title('Page Faults across Scenarios')
    ax_fault.set_xticks(x)
    ax_fault.set_xticklabels(scenarios.keys())
    ax_fault.legend()

    plt.tight_layout()
    plt.show()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(script_dir, 'trace_locality.txt'), 'w') as f:
        for entry in scenarios["Locality"]():
            f.write(f"{entry['access_type']} {hex(entry['vaddr'])}\n")
    with open(os.path.join(script_dir, 'trace_random.txt'), 'w') as f:
        for entry in scenarios["Random"]():
            f.write(f"{entry['access_type']} {hex(entry['vaddr'])}\n")  
    with open(os.path.join(script_dir, 'trace_thrashing.txt'), 'w') as f:
        for entry in scenarios["Thrashing"]():
            f.write(f"{entry['access_type']} {hex(entry['vaddr'])}\n")  
    with open(os.path.join(script_dir, 'trace_write_heavy.txt'), 'w') as f:
        for entry in write_heavy_trace:
            f.write(f"{entry['access_type']} {hex(entry['vaddr'])}\n")

if __name__ == "__main__":
    run_experiment()