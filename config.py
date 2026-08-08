import math

class Config:
    def __init__(
        self,
        address_width: int = 32,
        page_size: int = 4096,
        level_bits: list[int] = None,
        tlb_size: int = 16,
        tlb_policy: str = 'LRU',  # 'LRU' or 'FIFO'
        num_frames: int = 64,
        replacement_policy: str = 'LRU',  # 'LRU', 'FIFO'
        tlb_hit_cost: int = 1,
        page_table_level_cost: int = 100,
        page_fault_cost: int = 1000000,
        use_inverted: bool = False,
        use_asid: bool = False,
        enable_protection: bool = False
    ):
        self.address_width = address_width
        self.page_size = page_size
        
        # Calculate offset bits
        self.offset_bits = int(math.log2(self.page_size))
        if 2 ** self.offset_bits != self.page_size:
            raise ValueError(f"Page size must be a power of 2, got {self.page_size}")
            
        self.vpn_bits = self.address_width - self.offset_bits
        if self.vpn_bits <= 0:
            raise ValueError("Page size is larger than or equal to address space size")

        # Configure level bits if not provided
        if level_bits is None:
            # Default to 2 levels of equal size (or as equal as possible)
            lvl1 = self.vpn_bits // 2
            lvl2 = self.vpn_bits - lvl1
            self.level_bits = [lvl1, lvl2]
        else:
            self.level_bits = level_bits
            
        if sum(self.level_bits) != self.vpn_bits:
            raise ValueError(
                f"Sum of level bits ({sum(self.level_bits)}) must equal "
                f"Virtual Page Number bits ({self.vpn_bits})"
            )
            
        self.num_levels = len(self.level_bits)
        self.tlb_size = tlb_size
        
        if tlb_policy.upper() not in ['LRU', 'FIFO']:
            raise ValueError(f"Invalid TLB policy: {tlb_policy}. Must be 'LRU' or 'FIFO'")
        self.tlb_policy = tlb_policy.upper()
        
        self.num_frames = num_frames
        
        if replacement_policy.upper() not in ['LRU', 'FIFO']:
            raise ValueError(f"Invalid page replacement policy: {replacement_policy}. Must be 'LRU', or 'FIFO'")
        self.replacement_policy = replacement_policy.upper()
        
        self.tlb_hit_cost = tlb_hit_cost
        self.page_table_level_cost = page_table_level_cost
        self.page_fault_cost = page_fault_cost
        
        self.use_inverted = use_inverted
        self.use_asid = use_asid
        self.enable_protection = enable_protection

    def __repr__(self):
        return (
            f"Config(AddrWidth={self.address_width}, PageSize={self.page_size}B, "
            f"Levels={self.level_bits}, TLBSize={self.tlb_size} ({self.tlb_policy}), "
            f"Frames={self.num_frames}, PagePolicy={self.replacement_policy}, "
            f"Inverted={self.use_inverted}, ASID={self.use_asid}, Protection={self.enable_protection})"
        )
