"""Small real CUDA operation and Triton compile, before any Hi3D model transfer."""
import torch
import triton
import triton.language as tl


@triton.jit
def smoke(x, y, N: tl.constexpr):
    index = tl.arange(0, N)
    tl.store(y + index, tl.load(x + index) + 1)


if torch.__version__ != '2.11.0+cu130' or torch.version.cuda != '13.0' or not torch.cuda.is_available():
    raise RuntimeError('The expected CUDA 13 runtime could not access the selected NVIDIA GPU.')
x = torch.ones(256, device='cuda')
assert (x.reshape(16, 16) @ x.reshape(16, 16)).sum().item() == 4096
y = torch.empty_like(x)
smoke[(1,)](x, y, N=256)
torch.cuda.synchronize()
if not torch.equal(y, x * 2):
    raise RuntimeError('The selected GPU did not return the expected CUDA result.')
print('Hi3D PyTorch CUDA and Triton smoke tests passed.', flush=True)
