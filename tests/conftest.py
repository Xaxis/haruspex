import os
import sys
from pathlib import Path

# The shared machine runs at high load; library defaults (one thread per core) make small tensor
# operations crawl from contention. Same limit as the experiments (D-004).
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

import torch  # noqa: E402

torch.set_num_threads(4)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
