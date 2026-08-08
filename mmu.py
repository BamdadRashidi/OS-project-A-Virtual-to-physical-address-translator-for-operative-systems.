from config import Config

class VirtualAddress:
    def __init__(self, value: int, config: Config):
        self.value = value
        self.config = config
        
        # TODO: Calculate the offset and vpn based on self.value and config
        self.offset = self.value & ((1 << self.config.offset_bits) - 1)
        self.vpn = self.value >> self.config.offset_bits

    def decompose(self) -> tuple[list[int], int]:
        """
        Decomposes the virtual address into index levels and offset.
        Returns:
            (p_indices, offset) where p_indices is a list of indexes [p1, p2, ...]
            corresponding to the page table levels.
        """
        # TODO: Implement bit-decomposition of virtual address based on self.config.level_bits.
        temp_vpn = self.vpn
        p_indices = []
        for bits in reversed(self.config.level_bits):
            mask = (1 << bits) - 1
            p_indices.append(temp_vpn & mask)
            temp_vpn >>= bits
        p_indices.reverse()
        return p_indices, self.offset


class PTE:
    """Page Table Entry (Leaf node)"""
    def __init__(
        self,
        frame_number: int = -1,
        valid: bool = False,
        dirty: bool = False,
        reference: bool = False,
        read: bool = True,
        write: bool = True,
        execute: bool = True
    ):
        self.frame_number = frame_number
        self.valid = valid
        self.dirty = dirty
        self.reference = reference
        self.read = read
        self.write = write
        self.execute = execute

    def __repr__(self):
        return (
            f"PTE(Frame={self.frame_number}, Valid={self.valid}, "
            f"Dirty={self.dirty}, Ref={self.reference}, "
            f"Perm={'R' if self.read else '-'}{'W' if self.write else '-'}{'X' if self.execute else '-'})"
        )


class PageTable:
    """Multi-level page table structure with lazy allocation using nested dicts."""
    def __init__(self, config: Config):
        self.config = config
        self.root = {}

    def walk(self, p_indices: list[int]) -> PTE | None:
        """
        Traverses the multi-level page table using index list.
        Returns the leaf PTE if it exists, or None.
        """
        # TODO: Traverse the multi-level page table to find the leaf PTE.
        curr = self.root
        for idx in p_indices:
            if idx not in curr:
                return None
            curr = curr[idx]
        return curr if isinstance(curr, PTE) else None

    def insert(self, p_indices: list[int], pte: PTE):
        """
        Inserts a leaf PTE, lazily creating intermediate level tables.
        """
        # TODO: Insert the leaf PTE, lazily creating intermediate tables if necessary.
        curr = self.root
        for idx in p_indices[:-1]:
            if idx not in curr:
                curr[idx] = {}
            curr = curr[idx]
        curr[p_indices[-1]] = pte

    def get_allocated_tables_count(self) -> list[int]:
        """
        Counts the number of allocated tables at each level.
        Level 0 is always 1 (the root table).
        """
        # TODO: Implement a traversal to count allocated tables at each depth level.
        counts = [0] * self.config.num_levels
        counts[0] = 1 

        def count_levels(node, level):
            if level >= self.config.num_levels - 1:
                return
            for key, val in node.items():
                if isinstance(val, dict):
                    counts[level + 1] += 1
                    count_levels(val, level + 1)

        count_levels(self.root, 0)
        return counts


class InvertedPageTable:
    """Global Inverted Page Table mapped by Frame Number."""
    def __init__(self, config: Config):
        self.config = config
        self.table = [None] * config.num_frames

    def walk(self, pid: int, vpn: int) -> PTE | None:
        """Looks up a VPN for a specific PID. Returns PTE if found, else None."""
        # TODO: Search the inverted page table for the matching (pid, vpn) entry.
        for entry in self.table:
            if entry is not None and entry[0] == pid and entry[1] == vpn:
                return entry[2]
        return None

    def insert(self, pid: int, vpn: int, pte: PTE):
        """Associates the physical frame index of the PTE with the (pid, vpn)."""
        # TODO: Associate the frame number with this (pid, vpn) mapping.
        if 0 <= pte.frame_number < len(self.table):
            self.table[pte.frame_number] = (pid, vpn, pte)

    def remove(self, frame: int):
        """Removes the mapping from the inverted page table."""
        if 0 <= frame < len(self.table):
            self.table[frame] = None


class TLBEntry:
    def __init__(self, vpn: int, frame_number: int, pte: PTE, pid: int = 0):
        self.vpn = vpn
        self.frame_number = frame_number
        self.pte = pte
        self.pid = pid
        self.valid = True

    def __repr__(self):
        return f"TLBEntry(PID={self.pid}, VPN={self.vpn}, Frame={self.frame_number}, Valid={self.valid})"


class TLB:
    """Associative TLB cache supporting FIFO and LRU eviction policies."""
    def __init__(self, config: Config):
        self.config = config
        self.entries = []  # List of TLBEntry

    def lookup(self, vpn: int, pid: int = 0) -> PTE | None:
        """
        Looks up virtual page in TLB.
        On hit, returns PTE (and moves to end of list for LRU).
        On miss, returns None.
        """
        # TODO: Search for a matching valid TLB entry. Update MRU state if policy is LRU.
        for i, entry in enumerate(self.entries):
            if entry.vpn == vpn and (not self.config.use_asid or entry.pid == pid):
                if self.config.tlb_policy == 'LRU':
                    self.entries.append(self.entries.pop(i))
                return entry.pte
        return None

    def insert(self, vpn: int, pte: PTE, pid: int = 0):
        """
        Inserts mapping into TLB. Evicts victim entry using LRU/FIFO if full.
        """
        # TODO: Insert a new TLB entry or update an existing one. Handle eviction if the TLB is full.
        self.remove(vpn, pid)
        if len(self.entries) >= self.config.tlb_size:
            self.entries.pop(0)
        self.entries.append(TLBEntry(vpn, pte.frame_number, pte, pid))

    def remove(self, vpn: int, pid: int = 0):
        """Removes a specific VPN translation from TLB."""
        self.entries = [
            e for e in self.entries
            if not (e.vpn == vpn and (not self.config.use_asid or e.pid == pid))
        ]

    def flush(self):
        """Clears all entries in the TLB."""
        self.entries.clear()

    def flush_pid(self, pid: int):
        """Clears entries belonging to a specific process ID."""
        self.entries = [e for e in self.entries if e.pid != pid]


class ReplacementPolicy:
    """Base class for page replacement policies."""
    def allocate(self, frame_number: int):
        """Called when a new frame is allocated and loaded."""
        raise NotImplementedError("Students must implement this method")
        
    def access(self, frame_number: int):
        """Called when an existing frame is accessed."""
        raise NotImplementedError("Students must implement this method")
        
    def evict(self) -> int:
        """Called when a frame needs to be evicted. Returns the victim frame number."""
        raise NotImplementedError("Students must implement this method")


class FIFOReplacement(ReplacementPolicy):
    def __init__(self):
        self.queue = []
        
    def allocate(self, frame_number: int):
        # TODO: Implement FIFO allocation (e.g., append to queue)
        self.queue.append(frame_number)
        
    def access(self, frame_number: int):
        # TODO: Implement FIFO access (does it need to do anything?)
        pass
        
    def evict(self) -> int:
        # TODO: Implement FIFO eviction (e.g., pop from front of queue)
        return self.queue.pop(0) if self.queue else -1


class LRUReplacement(ReplacementPolicy):
    def __init__(self):
        self.history = []
        
    def allocate(self, frame_number: int):
        # TODO: Implement LRU allocation
        self.history.append(frame_number)
        
    def access(self, frame_number: int):
        # TODO: Implement LRU access (move accessed frame to most-recently-used position)
        if frame_number in self.history:
            self.history.remove(frame_number)
            self.history.append(frame_number)
        
    def evict(self) -> int:
        # TODO: Implement LRU eviction (evict least-recently-used frame)
        return self.history.pop(0) if self.history else -1


class FrameAllocator:
    """Manages physical frames and evictions using a ReplacementPolicy."""
    def __init__(self, config: Config):
        self.config = config
        self.num_frames = config.num_frames
        
        # Maps frame_number -> (pid, vpn, pte) or None
        self.frames = [None] * self.num_frames
        
        if config.replacement_policy == 'FIFO':
            self.policy = FIFOReplacement()
        elif config.replacement_policy == 'LRU':
            self.policy = LRUReplacement()
        else:
            raise ValueError(f"Unknown page replacement policy: {config.replacement_policy}")

    def allocate_frame(self, pid: int, vpn: int, pte: PTE) -> tuple[int, tuple[int, int, PTE] | None]:
        """
        Allocates a physical frame.
        Returns:
            (frame_number, evicted_info) where evicted_info is (evicted_pid, evicted_vpn, evicted_pte)
            or None if a free frame was allocated.
        """
        # TODO: Allocate a free frame if available. If memory is full, use self.policy to evict a frame.
        # Return (frame_number, evicted_info) where evicted_info is (evicted_pid, evicted_vpn, evicted_pte) or None.
        free_frame = next((i for i, f in enumerate(self.frames) if f is None), None)
        
        if free_frame is not None:
            self.frames[free_frame] = (pid, vpn, pte)
            self.policy.allocate(free_frame)
            return free_frame, None
            
        victim_frame = self.policy.evict()
        evicted_info = self.frames[victim_frame]
        self.frames[victim_frame] = (pid, vpn, pte)
        self.policy.allocate(victim_frame)
        
        return victim_frame, evicted_info

    def update_access(self, frame_number: int):
        """Updates access metadata of the frame."""
        entry = self.frames[frame_number]
        if entry is not None:
            _, _, pte = entry
            pte.reference = True

        self.policy.access(frame_number)