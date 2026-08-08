import random

class TraceGenerator:
    @staticmethod
    def set_seed(seed: int):
        """Sets the random seed for deterministic trace generation."""
        random.seed(seed)

    @staticmethod
    def generate_random_trace(
        num_accesses: int,
        address_limit: int,
        write_ratio: float = 0.3,
        exec_ratio: float = 0.1,
        pid: int = 0
    ) -> list[dict]:
        """Generates a trace of uniformly random virtual addresses."""
        trace = []
        for _ in range(num_accesses):
            vaddr = random.randint(0, address_limit - 1)
            r = random.random()
            if r < exec_ratio:
                acc_type = 'X'
            elif r < exec_ratio + write_ratio:
                acc_type = 'W'
            else:
                acc_type = 'R'
            trace.append({"type": "ACCESS", "pid": pid, "vaddr": vaddr, "access_type": acc_type})
        return trace

    @staticmethod
    def generate_sequential_trace(
        start_address: int,
        num_accesses: int,
        stride: int = 4,
        write_ratio: float = 0.3,
        exec_ratio: float = 0.1,
        pid: int = 0
    ) -> list[dict]:
        """Generates a sequential trace representing linear scan (spatial locality)."""
        trace = []
        curr_addr = start_address
        for _ in range(num_accesses):
            r = random.random()
            if r < exec_ratio:
                acc_type = 'X'
            elif r < exec_ratio + write_ratio:
                acc_type = 'W'
            else:
                acc_type = 'R'
            trace.append({"type": "ACCESS", "pid": pid, "vaddr": curr_addr, "access_type": acc_type})
            curr_addr += stride
        return trace

    @staticmethod
    def generate_hot_loop_trace(
        loop_start: int,
        loop_size: int,
        iterations: int,
        stride: int = 4,
        write_ratio: float = 0.3,
        exec_ratio: float = 0.1,
        pid: int = 0
    ) -> list[dict]:
        """Generates a hot loop trace repeating accesses to a small set of pages."""
        trace = []
        for _ in range(iterations):
            curr_addr = loop_start
            while curr_addr < loop_start + loop_size:
                r = random.random()
                if r < exec_ratio:
                    acc_type = 'X'
                elif r < exec_ratio + write_ratio:
                    acc_type = 'W'
                else:
                    acc_type = 'R'
                trace.append({"type": "ACCESS", "pid": pid, "vaddr": curr_addr, "access_type": acc_type})
                curr_addr += stride
        return trace

    @staticmethod
    def generate_locality_trace(
        num_accesses: int,
        address_limit: int,
        chunk_size: int = 4096,  # Size of local working set
        jump_probability: float = 0.05,  # Prob of moving to a new cluster
        write_ratio: float = 0.3,
        exec_ratio: float = 0.1,
        pid: int = 0
    ) -> list[dict]:
        """
        Generates a trace exhibiting mixed spatial/temporal locality.
        Accesses stay mostly within a localized region, with occasional jumps.
        """
        trace = []
        # Choose initial base address
        base_addr = random.randint(0, address_limit - chunk_size)
        
        for _ in range(num_accesses):
            if random.random() < jump_probability:
                # Jump to a completely different working set
                base_addr = random.randint(0, address_limit - chunk_size)
            
            # Access within the current working set chunk
            vaddr = base_addr + random.randint(0, chunk_size - 1)
            
            r = random.random()
            if r < exec_ratio:
                acc_type = 'X'
            elif r < exec_ratio + write_ratio:
                acc_type = 'W'
            else:
                acc_type = 'R'
            trace.append({"type": "ACCESS", "pid": pid, "vaddr": vaddr, "access_type": acc_type})
        return trace

    @staticmethod
    def generate_multiprocess_trace(
        num_accesses_per_process: int,
        num_processes: int = 3,
        switch_interval: int = 50,
        address_limit: int = 1048576  # 1MB address space per process
    ) -> list[dict]:
        """
        Generates interleaved traces from multiple processes.
        Inserts SWITCH events periodically to simulate context switches.
        """
        # Generate independent traces for each process
        proc_traces = {}
        for p in range(num_processes):
            # Give each process a localized trace to demonstrate TLB hits
            proc_traces[p] = TraceGenerator.generate_locality_trace(
                num_accesses_per_process, address_limit, pid=p
            )
            
        combined_trace = []
        ptrs = [0] * num_processes
        active_proc = 0
        
        # Add initial switch to process 0
        combined_trace.append({"type": "SWITCH", "pid": active_proc})
        
        steps_since_switch = 0
        while any(ptrs[p] < len(proc_traces[p]) for p in range(num_processes)):
            # Check if we should context switch
            if steps_since_switch >= switch_interval:
                # Select a different process that still has accesses left
                active_candidates = [p for p in range(num_processes) if ptrs[p] < len(proc_traces[p])]
                if active_candidates:
                    # Switch process
                    new_proc = random.choice(active_candidates)
                    if new_proc != active_proc:
                        active_proc = new_proc
                        combined_trace.append({"type": "SWITCH", "pid": active_proc})
                steps_since_switch = 0
                
            # Emit access from active process
            if ptrs[active_proc] < len(proc_traces[active_proc]):
                access = proc_traces[active_proc][ptrs[active_proc]]
                combined_trace.append(access)
                ptrs[active_proc] += 1
                steps_since_switch += 1
            else:
                # If active process is done, switch immediately
                active_candidates = [p for p in range(num_processes) if ptrs[p] < len(proc_traces[p])]
                if active_candidates:
                    active_proc = random.choice(active_candidates)
                    combined_trace.append({"type": "SWITCH", "pid": active_proc})
                    steps_since_switch = 0
                else:
                    break
                    
        return combined_trace
