from config import Config
from mmu import VirtualAddress, PTE, PageTable, InvertedPageTable, TLB, FrameAllocator

class Simulator:
    def __init__(self, config: Config):
        self.config = config
        self.tlb = TLB(config)
        self.frame_allocator = FrameAllocator(config)
        
        # Per-process multi-level page tables: pid -> PageTable
        self.page_tables = {}
        
        # Shared global inverted page table (used if config.use_inverted is True)
        self.inverted_page_table = InvertedPageTable(config) if config.use_inverted else None
        
        self.active_pid = 0
        
        # Simulation Statistics
        self.total_accesses = 0
        self.tlb_hits = 0
        self.tlb_misses = 0
        self.page_faults = 0
        self.protection_faults = 0
        self.total_cycles = 0
        
        self.reads = 0
        self.writes = 0
        self.executes = 0
        self.evictions = 0
        self.writebacks = 0
        self.context_switches = 0

    def switch_process(self, pid: int) -> str:
        """Simulates a context switch to a new process."""
        if pid != self.active_pid:
            self.active_pid = pid
            self.context_switches += 1
            if not self.config.use_asid:
                # Without ASID, context switch flushes the TLB
                self.tlb.flush()
                return f"Context switch to PID {pid}: TLB flushed."
            return f"Context switch to PID {pid}: TLB retained (ASID active)."
        return f"Already running PID {pid}."

    def translate(self, vaddr: int, access_type: str = 'R') -> dict:
        """
        Translates a virtual address to a physical address.
        Applies protection checks, tracks cycles, updates stats,
        and triggers page faults/evictions.
        """
        # TODO: Implement the full address translation pipeline.
        # Make sure to update performance statistics appropriately.
        self.total_accesses += 1
        if access_type == 'R': self.reads += 1
        elif access_type == 'W': self.writes += 1
        elif access_type == 'X': self.executes += 1

        va = VirtualAddress(vaddr, self.config)
        p_indices, offset = va.decompose()
        vpn = va.vpn

        pte = self.tlb.lookup(vpn, self.active_pid)
        
        if pte:
            self.tlb_hits += 1
            self.total_cycles += self.config.tlb_hit_cost
        else:
            self.tlb_misses += 1
            pt = self.page_tables.setdefault(self.active_pid, PageTable(self.config))
            
            # Record cycle cost for traversing the page table
            self.total_cycles += self.config.page_table_level_cost * self.config.num_levels
            
            pte = pt.walk(p_indices)
            if not pte or not pte.valid:
                pte, _ = self._handle_page_fault(vpn, p_indices)
            
            self.tlb.insert(vpn, pte, self.active_pid)

        # Handle permissions and dirty tracking
        if access_type == 'W':
            pte.dirty = True

        self.frame_allocator.update_access(pte.frame_number)
        paddr = (pte.frame_number << self.config.offset_bits) | offset
        
        return {"vaddr": vaddr, "paddr": paddr, "pte": pte}

    def _handle_page_fault(self, vpn: int, p_indices: list[int]) -> tuple[PTE, bool]:
        """Resolves a page fault by allocating a frame and mapping the page."""
        # TODO: Implement page fault handling logic.
        self.page_faults += 1
        new_pte = PTE(valid=True)
        self._set_protection_bits(vpn, new_pte)
        
        frame_num, evicted_info = self.frame_allocator.allocate_frame(self.active_pid, vpn, new_pte)
        new_pte.frame_number = frame_num
        
        if evicted_info is not None:
            ev_pid, ev_vpn, ev_pte = evicted_info
            self.evictions += 1
            ev_pte.valid = False 
            self.tlb.remove(ev_vpn, ev_pid) 
            
            if ev_pte.dirty:
                self.writebacks += 1
                self.total_cycles += 2000000  # Penalty for writing back to disk
            else:
                self.total_cycles += 1000000  # Penalty for standard page load
        else:
            self.total_cycles += 1000000
            
        pt = self.page_tables.get(self.active_pid)
        pt.insert(p_indices, new_pte)
        
        return new_pte, True

    def _set_protection_bits(self, vpn: int, pte: PTE):
        """Sets reproducible default protection bits for testing."""
        rem = vpn % 3
        if rem == 0:
            pte.read = True
            pte.write = True
            pte.execute = True
        elif rem == 1:
            pte.read = True
            pte.write = False
            pte.execute = False
        elif rem == 2:
            pte.read = True
            pte.write = False
            pte.execute = True

    def get_stats(self) -> dict:
        """Returns the accumulated simulator stats."""
        tlb_hit_rate = (self.tlb_hits / self.total_accesses) if self.total_accesses > 0 else 0.0
        page_fault_rate = (self.page_faults / self.total_accesses) if self.total_accesses > 0 else 0.0
        eat = (self.total_cycles / self.total_accesses) if self.total_accesses > 0 else 0.0
        
        return {
            "total_accesses": self.total_accesses,
            "reads": self.reads,
            "writes": self.writes,
            "executes": self.executes,
            "tlb_hits": self.tlb_hits,
            "tlb_misses": self.tlb_misses,
            "tlb_hit_rate": tlb_hit_rate,
            "page_faults": self.page_faults,
            "page_fault_rate": page_fault_rate,
            "protection_faults": self.protection_faults,
            "evictions": self.evictions,
            "writebacks": self.writebacks,
            "context_switches": self.context_switches,
            "total_cycles": self.total_cycles,
            "effective_access_time": eat
        }

    def reset_stats(self):
        """Resets the statistics counters."""
        self.total_accesses = 0
        self.tlb_hits = 0
        self.tlb_misses = 0
        self.page_faults = 0
        self.protection_faults = 0
        self.total_cycles = 0
        self.reads = 0
        self.writes = 0
        self.executes = 0
        self.evictions = 0
        self.writebacks = 0
        self.context_switches = 0