"""pytest -q test_arch.py"""
import arch
def test_sizing_payload():
    p = dict(arch.PROFILES["payload"]); lines, ratio = arch.sizing(p)
    assert abs(ratio - (1000 * 16 + 64) * 86400 / (50e3 / 8 * 8 * 3600)) < 1e-9 and "does not fit" in lines[-1]
def test_fits():
    p = dict(arch.PROFILES["payload"], rate=10, downlink_kbps=1000); _, r = arch.sizing(p); assert r < 1
def test_all_profiles_render():
    for k, p in arch.PROFILES.items():
        sz, r = arch.sizing(p); md = arch.render(p, sz, r, [])
        assert "```mermaid" in md and "Edge" in md and "Failure modes" in md
