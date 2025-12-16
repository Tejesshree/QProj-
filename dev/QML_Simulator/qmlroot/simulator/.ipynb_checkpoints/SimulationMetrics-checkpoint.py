import time
import psutil
import os

class SimulationMetrics:
    def __init__(self):
        self.gate_times = {}        # Track time per gate type
        self.gate_count = 0         # Total gates executed

        self._proc = psutil.Process(os.getpid())
        self._rss_samples_mb = []
        self.state_bytes = 0
    
        self.start_time = None      # Overall simulation start
        self.qubit_count = 0        # Number of qubits

        self.memory_usage = []      # old: list of RSS samples (MB)
        self.avg_memory = 0.0       # old: computed later
        self.peak_memory = 0.0      # old: computed later
        

    def start(self, n_qubits):
        self.start_time = time.perf_counter()
        self.qubit_count = n_qubits
        self._snapshot_rss()

    def set_state(self, state):
        try:
            self.state_bytes = int(getattr(state, "nbytes", 0))
        finally:
            self._snapshot_rss()
        
    def record_gate(self, gate_type: str, duration_sec: float):
        self.gate_times.setdefault(gate_type, []).append(duration_sec)
        self.gate_count += 1
        self._snapshot_rss()
        
    def record_memory(self):
        self._snapshot_rss()
        
    def _snapshot_rss(self):
        rss_mb = self._proc.memory_info().rss / (1024 * 1024)
        self._rss_samples_mb.append(rss_mb)
        self.memory_usage.append(rss_mb)
        
    def summary(self):
        total_time = time.perf_counter() - (self.start_time or time.perf_counter())
        avg_rss = sum(self._rss_samples_mb)/len(self._rss_samples_mb) if self._rss_samples_mb else 0.0
        peak_rss = max(self._rss_samples_mb) if self._rss_samples_mb else 0.0
        self.avg_memory = avg_rss
        self.peak_memory = peak_rss
        
        amps = 1 << self.qubit_count  # 2**n
        
        '''print(f"\n\n===== SIMULATION METRICS =====\n")
        print(f"Qubits: {self.qubit_count}")
        print(f"State dimension: {amps} amplitudes")
        print(f"State memory (bytes): {self.state_bytes} ({self.state_bytes/1024:.1f} KB)")
        print(f"Total gates: {self.gate_count}")
        print(f"Total time: {total_time:.4f}s")
        print(f"Process memory (RSS): avg {avg_rss:.2f} MB, peak {peak_rss:.2f} MB")
        
        print(f"\nGate performance:")
        for gate_type, times in self.gate_times.items():
            avg_time = sum(times) / len(times)
            print(f"  {gate_type}: {avg_time:.6f}s/gate ({len(times)} gates)")'''