"""
astro_kit.py - telescope / satellite data analysis snippets (JD: "analysis of data from telescopes and satellites").
astropy + numpy + scipy + matplotlib (+ photutils optional). Tested 2026-12-19 (astropy 8.0, photutils 3.1).
A FITS read/write + header · B image stats, sigma-clip background, star detection, aperture photometry
C light curve: normalise, detrend, Lomb-Scargle period, phase fold, transit depth · D magnitudes, SNR
E coordinates/time (RA/Dec, alt-az, JD) · F synthetic data generators for practice
"""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from astropy.io import fits
from astropy.stats import sigma_clipped_stats
from astropy.timeseries import LombScargle

rng = np.random.default_rng(7)

# ---------------- F. synthetic data
def make_star_image(n=256, stars=25, bg=100.0, noise=5.0, fwhm=3.0):
    y, x = np.mgrid[:n, :n]; img = rng.normal(bg, noise, (n, n)); s = fwhm / 2.3548
    pos = rng.uniform(10, n - 10, (stars, 2)); flux = rng.uniform(500, 20000, stars)
    for (px, py), f in zip(pos, flux):
        img += f / (2 * np.pi * s * s) * np.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * s * s))
    return img, pos, flux

def make_light_curve(n=2000, period=2.7, depth=0.01, dur=0.12, noise=0.002, span=30.0):
    t = np.sort(rng.uniform(0, span, n)); f = 1 + 0.003 * np.sin(2 * np.pi * t / 11)  # slow variability
    phase = (t % period) / period; f[(phase < dur / period)] -= depth
    return t, f + rng.normal(0, noise, n)

# ---------------- A. FITS
def write_fits(path, img, **hdr):
    h = fits.Header(); [h.__setitem__(k.upper()[:8], v) for k, v in hdr.items()]
    fits.PrimaryHDU(img.astype(np.float32), header=h).writeto(path, overwrite=True)

def read_fits(path, ext=0):
    with fits.open(path) as hd:
        hd.info(); return hd[ext].data.astype(float), hd[ext].header

# ---------------- B. image analysis
def image_stats(img):
    """Sigma-clipped mean/median/std = robust background + noise (stars excluded by clipping)."""
    return sigma_clipped_stats(img, sigma=3.0)

def detect_stars(img, fwhm=3.0, nsigma=5.0):
    """DAOStarFinder on background-subtracted image. Returns table (xcentroid, ycentroid, flux...)."""
    from photutils.detection import DAOStarFinder
    mean, med, std = image_stats(img)
    return DAOStarFinder(fwhm=fwhm, threshold=nsigma * std)(img - med)

def aperture_photometry_simple(img, xy, r=6, r_in=9, r_out=13):
    """Aperture sum minus local-annulus background. SNR ~ F / sqrt(F + n_pix*(sky + read^2)) (CCD eq.)."""
    from photutils.aperture import CircularAperture, CircularAnnulus, aperture_photometry, ApertureStats
    ap = CircularAperture(xy, r=r); an = CircularAnnulus(xy, r_in=r_in, r_out=r_out)
    bkg = ApertureStats(img, an).median; tab = aperture_photometry(img, ap)
    tab["flux"] = tab["aperture_sum"] - bkg * ap.area
    return tab

def show_image(img, save="image.png", marks=None):
    from astropy.visualization import ZScaleInterval
    vmin, vmax = ZScaleInterval().get_limits(img)
    fig, ax = plt.subplots(figsize=(5, 5)); ax.imshow(img, origin="lower", cmap="gray", vmin=vmin, vmax=vmax)
    if marks is not None: ax.scatter(*np.asarray(marks).T, s=80, facecolors="none", edgecolors="r")
    ax.set_xlabel("x [pix]"); ax.set_ylabel("y [pix]"); fig.tight_layout(); fig.savefig(save, dpi=130); return fig

# ---------------- C. light curves
def period_search(t, f, pmin=0.5, pmax=15):
    """Lomb-Scargle periodogram (unevenly sampled data). For box-shaped transits BLS is better
    (astropy.timeseries.BoxLeastSquares)."""
    freq, power = LombScargle(t, f).autopower(minimum_frequency=1 / pmax, maximum_frequency=1 / pmin)
    return 1 / freq[np.argmax(power)], freq, power

def bls_period(t, f, durations=(0.08, 0.12, 0.16), pmin=0.5, pmax=15):
    from astropy.timeseries import BoxLeastSquares
    r = BoxLeastSquares(t, f).autopower(list(durations), minimum_period=pmin, maximum_period=pmax)
    i = int(np.argmax(r.power)); return dict(period=float(r.period[i]), depth=float(r.depth[i]),
                                             t0=float(r.transit_time[i]), duration=float(r.duration[i]))

def detrend(t, f, window=1.0):
    """Divide by running median over `window` (days) to remove slow variability; keeps short transits."""
    out = np.empty_like(f)
    for i, ti in enumerate(t):
        m = np.abs(t - ti) < window / 2; out[i] = f[i] / np.median(f[m])
    return out

def fold(t, period, t0=0.0):
    return ((t - t0) / period + 0.5) % 1 - 0.5

# ---------------- D. magnitudes
def mag(flux, zp=25.0):
    """m = -2.5 log10(F) + ZP ; Δm = -2.5 log10(F1/F2); 5 mag = factor 100 in flux."""
    return -2.5 * np.log10(flux) + zp

def snr_ccd(F, npix, sky, dark=0.0, read=5.0):
    """CCD equation (electrons): SNR = F / sqrt(F + npix (sky + dark + read^2))."""
    return F / np.sqrt(F + npix * (sky + dark + read ** 2))

# ---------------- E. coordinates / time
def altaz_example():
    """Alt/Az of a target from Thai National Observatory (Doi Inthanon) — site coords approximate (assumed)."""
    from astropy.coordinates import SkyCoord, EarthLocation, AltAz
    from astropy.time import Time
    import astropy.units as u
    site = EarthLocation(lat=18.573 * u.deg, lon=98.482 * u.deg, height=2457 * u.m)  # lat/lon approx (assumed); altitude 2457 m per NARIT
    t = Time("2026-12-21T15:00:00")  # UTC = 22:00 Bangkok
    target = SkyCoord(ra=83.633 * u.deg, dec=22.0145 * u.deg)  # Crab Nebula M1 (catalog coords)
    aa = target.transform_to(AltAz(obstime=t, location=site))
    return dict(jd=t.jd, mjd=t.mjd, alt_deg=float(aa.alt.deg), az_deg=float(aa.az.deg))

if __name__ == "__main__":
    img, pos, flux = make_star_image(); write_fits("/tmp/test.fits", img, object="SYNTH", exptime=30.0)
    d, h = read_fits("/tmp/test.fits"); print("header OBJECT/EXPTIME:", h["OBJECT"], h["EXPTIME"])
    print("bg stats mean/med/std:", np.round(image_stats(d), 2))
    st = detect_stars(d); print("stars found", len(st), "of", len(pos))
    ph = aperture_photometry_simple(d, np.column_stack([st["xcentroid"], st["ycentroid"]]))
    print("brightest flux", round(float(np.max(ph["flux"]))), "true max", round(float(flux.max())))
    show_image(d, "/mnt/project-files/exam-kit/out/stars.png", np.column_stack([st["xcentroid"], st["ycentroid"]]))
    t, f = make_light_curve(); fd = detrend(t, f)
    p_ls, *_ = period_search(t, fd); print("LS period", round(p_ls, 3), "(sine-based, may pick harmonic)")
    b = bls_period(t, fd); print("BLS", {k: round(v, 4) for k, v in b.items()}, "true P 2.7 depth 0.01")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.5)); ax[0].plot(t, f, ".", ms=2); ax[0].set_xlabel("t [d]"); ax[0].set_ylabel("rel. flux")
    ax[1].plot(fold(t, b["period"], b["t0"]), fd, ".", ms=2); ax[1].set_xlabel("phase"); fig.tight_layout()
    fig.savefig("/mnt/project-files/exam-kit/out/lightcurve.png", dpi=130)
    print("mag diff 100x", mag(100) - mag(10000), "SNR", round(snr_ccd(10000, 50, 100), 1))
    print("altaz", altaz_example())
