from dataclasses import dataclass, asdict
from enum import Enum


class Axis(Enum):
    ACCURACY = "accuracy"
    FPS = "fps"
    MEMORY = "memory_gb"
    WATT = "watt"
    TTFT = "ttft_ms"


@dataclass
class BenchmarkResult:
    model_name: str
    quantization: str
    accuracy: float      # mAP or VQA accuracy (0~1)
    fps: float           # tokens/s (LLM) or frames/s (detection)
    memory_gb: float     # peak memory usage (GB)
    watt: float          # average power consumption (W); -1.0 if not measured
    ttft_ms: float       # time to first token (ms)

    def to_dict(self) -> dict:
        return asdict(self)
