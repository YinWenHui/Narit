"""Round 3 (19 Dec): event-rate sizing for MATCH, three levels.
Sources: ICRC PoS(2025)1357 sec 3.2-3.3 [S]: 'identified events' = enough dE in PSD1 AND PSD2 and fully
stopping in BGO; peak acceptance e 4-120, p 25-130, alpha 60-400 MeV; rates e 0.03 / p 0.003 / a 0.001 cps.
LISA Pathfinder RM (arXiv 1711.07427) [S]: GCR protons >70 MeV 0.329 (Mar 2016) .. 0.397 (Dec 2016) /cm2/sr/s.
Sullivan (1971) two-disc geometric factor [S formula]. Spacings below are ASSUMED (not published)."""
import numpy as np

def sullivan_discs(r1, r2, l):
    a = r1**2 + r2**2 + l**2
    return 0.5*np.pi**2*(a - np.sqrt(a**2 - 4*r1**2*r2**2))

def mc_squares(side, l, n=2_000_000, seed=0):
    """G (cm2 sr) for two coaxial squares (side cm) l cm apart, isotropic flux on the top plane."""
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-side/2, side/2, (2, n))
    cos_t = np.sqrt(rng.random(n))            # cos-weighted (flux through a plane)
    phi = rng.uniform(0, 2*np.pi, n); tan_t = np.sqrt(1 - cos_t**2)/cos_t
    x2, y2 = x + l*tan_t*np.cos(phi), y + l*tan_t*np.sin(phi)
    hit = (np.abs(x2) <= side/2) & (np.abs(y2) <= side/2)
    return np.pi*side**2*hit.mean()           # A * pi * P(hit)

def rate_levels(G, flux_p70=0.36, he_frac=0.15, e_frac=0.01):
    """penetrating raw coincidence rate = G * (p>70 MeV) * (1 + He + e) ; flux is a solar-min-ish mean [S LPF]."""
    return G*flux_p70*(1 + he_frac + e_frac)

def main():
    side = 3.2   # cm, ASR active area 32x32 mm [S]
    print("== Geometric factor of the PSD1->PSD2 / PSD1->BGO telescope (spacing ASSUMED)")
    print(" l_cm  G_squares_MC  G_discs_same_area(Sullivan)")
    for l in (0.5, 1.0, 2.0, 3.0, 7.0):
        r = side/np.sqrt(np.pi)
        print(f" {l:4.1f}  {mc_squares(side, l):8.3f}     {sullivan_discs(r, r, l):8.3f}")
    G0 = sullivan_discs(1, 1, 0.0)            # sanity: l=0 -> pi^2 r^2
    print(f" check l=0 discs r=1: {G0:.3f} = pi^2 = {np.pi**2:.3f}")
    print("\n== Three rate levels (G from l = 3 cm, assumed: PSD1 to BGO exit)")
    G = mc_squares(side, 3.0)
    raw = rate_levels(G)
    ident = 0.03 + 0.003 + 0.001
    print(f" G = {G:.2f} cm2 sr")
    print(f" (1) raw penetrating coincidences (MIP-like, pass through): {raw:.2f} cps  [I]")
    print(f" (2) ICRC 'identified' (stop in BGO, PSD1&PSD2): {ident:.3f} cps  [S]")
    print(f"     ratio raw/identified = {raw/ident:.0f}x -> most triggers are penetrating, not stopping")
    print(f"     implied mean flux in acceptance windows = {ident/G*1e3:.1f} e-3 /cm2/sr/s  [I]")
    drill = 4.0*1.87
    print(f" (3) drill R11.2 assumption 4 /cm2/s/sr x 1.87 = {drill:.1f} ev/s -> {drill/raw:.0f}x the raw estimate,"
          f" {drill/ident:.0f}x ICRC identified")
    for name, r in (("identified", ident), ("raw", raw), ("drill R11.2", drill)):
        mbd = r*56*86400/1e6                    # 56 B/event as drill R11.2 (14 ch x 3 B + 14 B header)
        print(f"   daily volume at 56 B/event, {name:11s}: {mbd:8.2f} MB/day")
    print(" Dead time at raw rate: loss = n*tau = {:.1e} (tau 100 us) -> negligible outside SEPs".format(raw*1e-4))
    return dict(G=G, raw=raw, ident=ident, drill=drill)

if __name__ == "__main__":
    main()
