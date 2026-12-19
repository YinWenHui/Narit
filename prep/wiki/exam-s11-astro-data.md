---
type: topic
tags: [narit, exam, astronomy, fits, photometry, light-curve, rank-new]
sources: [p-job286, kit-astro, p-tno]
updated: 2026-12-19
---
# S11 Telescope / satellite data analysis (added rank, score 36: L3 W4 R3)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] [[LLM-Wiki/wiki/topics/job-ace-286]]
Why: JD context line names "telescope/satellite data analysis" ‹V› [p-job286]; NARIT is an astronomy institute; owner has no astro-data experience ‹U›. Code `exam-kit/code/astro_kit.py` (astropy 8.0 + photutils 3.1, run 2026-12-19).

## Kit results (synthetic)
FITS write/read with header (OBJECT, EXPTIME) · sigma-clipped background 100.0 ± 5.0 (true 100 ± 5) · DAOStarFinder 23/25 stars (2 faint/edge missed) · aperture photometry brightest 19 292 vs true 19 364 (−0.4 %) · light curve: Lomb–Scargle picks 0.675 d (harmonic, wrong for box transit) vs BLS 2.698 d, depth 0.0096 (true 2.7 d, 0.01) → use BLS for transits · Δm for ×100 flux = 5.0 mag · CCD SNR(F=10 000 e⁻, 50 px, sky 100) = 78.4

## Key concepts ‹G›
- FITS = astronomy standard: HDUs (header + data), header keywords (OBJECT, EXPTIME, DATE-OBS, FILTER, WCS: CRVAL/CRPIX/CD); `astropy.io.fits`
- CCD reduction: science = (raw − bias − dark·t)/normalised flat; then astrometry (WCS) + photometry
- background: sigma-clipped median; noise: sigma-clipped std
- detection: threshold n·σ above background + PSF/FWHM matching (DAOStarFinder, SExtractor)
- photometry: aperture sum − annulus sky × area; magnitudes m = −2.5 log10 F + ZP; 1 mag = ×2.512, 5 mag = ×100
- SNR (CCD equation) = F / √(F + n_pix (sky + dark + read²))
- light curves: normalise, detrend (running median), period search: Lomb–Scargle (sinusoidal variables), BLS (transits), phase-fold to show shape; transit depth ≈ (Rp/R*)²
- time: JD/MJD (MJD = JD − 2 400 000.5), UTC vs TDB, barycentric correction for precise timing
- coordinates: RA/Dec (ICRS) → Alt/Az needs site + time (`SkyCoord.transform_to(AltAz)`); airmass ≈ sec(z)
- big data: survey archives (Gaia, TESS, ZTF) via astroquery/VO; store as Parquet/HDF5; ML: CNN for image classification (galaxy morphology, artefacts), RF/GBM for variable-star classification, anomaly detection for transients ‹G›
- NARIT Thai National Observatory (TNO): 2.4 m Ritchey–Chrétien ("largest and most modern in Southeast Asia") + 1 m telescope; Doi Inthanon National Park, Chiang Mai, 2,457 m altitude; instruments: focal reducer, ULTRASPEC high-speed imager (~200 fps, Sheffield + Warwick), MRES echelle spectrograph (with Nanjing NIAOT), LRS long-slit 400–800 nm, ARC 4K camera (16 Mpx), EXOhSPEC under construction ‹V› [p-tno] chk:2026-12-19
- Telescope-data AI tasks to mention: ULTRASPEC high-cadence light curves (transients, eclipsing binaries), spectral classification, image artefact/cosmic-ray removal, scheduling ‹G›

## Practice
Q. Given a FITS image, count stars and measure brightest star magnitude. A: read → sigma_clipped_stats → DAOStarFinder(threshold 5σ) → aperture photometry with annulus sky → m = −2.5log10(F/EXPTIME) + ZP. (`astro_kit`)
Q. Given time + flux, find the period of a planet transit. A: detrend → BoxLeastSquares → period, depth, t0 → fold plot; note LS can return harmonics for non-sinusoidal signals.
Q. Star A is 3 mag brighter than B. Flux ratio? A: 10^(0.4·3) = 15.85.
