"""Let Wan2.2 run without flash-attn (used only if no flash-attn wheel installs on the pod).

Wan's attention() needs flash-attn. This adds a plain PyTorch fallback (scaled_dot_product_attention,
one sample at a time, honouring each sample's real length) so a missing wheel doesn't stop the job.
Slower than flash-attn, same result. Safe to run twice.  Usage: python wan_noflash.py /workspace/hov-Wan2.2
"""
import sys
from pathlib import Path

MARK = "# hov: no flash-attn"
FALLBACK = '''    elif not FLASH_ATTN_2_AVAILABLE:  # hov: no flash-attn: plain PyTorch attention, one sample at a time
        outs, qo, ko = [], 0, 0
        for ql, kl in zip(q_lens.tolist(), k_lens.tolist()):
            qi = q[qo:qo + ql].transpose(0, 1).unsqueeze(0)
            ki = k[ko:ko + kl].transpose(0, 1).unsqueeze(0)
            vi = v[ko:ko + kl].transpose(0, 1).unsqueeze(0)
            if ki.size(1) != qi.size(1):
                ki = ki.repeat_interleave(qi.size(1) // ki.size(1), dim=1)
                vi = vi.repeat_interleave(qi.size(1) // vi.size(1), dim=1)
            oi = torch.nn.functional.scaled_dot_product_attention(
                qi, ki, vi, dropout_p=dropout_p, is_causal=causal, scale=softmax_scale)
            outs.append(oi.squeeze(0).transpose(0, 1))
            qo, ko = qo + ql, ko + kl
        x = torch.cat(outs).unflatten(0, (b, lq))
'''
ANCHOR = "    else:\n        assert FLASH_ATTN_2_AVAILABLE\n"


def patch(root):
    p = Path(root) / "wan" / "modules" / "attention.py"
    s = p.read_text()
    if MARK in s:
        return "already patched"
    if s.count(ANCHOR) != 1:
        raise SystemExit("attention.py doesn't look like the expected Wan2.2 file; not patched.")
    p.write_text(s.replace(ANCHOR, FALLBACK + ANCHOR))
    return "patched"


if __name__ == "__main__":
    print("Wan attention:", patch(sys.argv[1] if len(sys.argv) > 1 else "/workspace/hov-Wan2.2"))
