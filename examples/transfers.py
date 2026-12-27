import torch

import copyscope as cs

if not torch.cuda.is_available():
    print("SKIP GPU example requires CUDA")
else:
    x = torch.arange(16, dtype=torch.float32)
    with cs.trace() as report:
        gpu = report.call(x.to, "cuda")
        cpu = report.call(gpu.cpu)
    assert torch.equal(cpu, x) and report.transfer_bytes == 128
    report.show()
