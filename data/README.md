# Wind-tunnel data and provenance

## NACA TN 1594

Harry L. Runyan and John L. Sewall, *Experimental Investigation of the Effects of Concentrated Weights on Flutter Characteristics of a Straight Cantilever Wing* (June 1948). [NASA record and public-use notice](https://ntrs.nasa.gov/citations/19930082244) · [Original NASA scan](https://ntrs.nasa.gov/api/citations/19930082244/downloads/19930082244.pdf) · [Local copy](raw/naca-tn-1594.pdf)

Downloaded 2026-12-19 in Toronto. The following manually transcribed excerpts were checked visually against the scan. [config.json](../config.json) pins the PDF and excerpts by SHA-256. Hashes detect subsequent changes. Transcription and interpretation errors remain possible.

| File | Source location | Fields |
|---|---|---|
| [Wing](raw/tn1594_wing.json) | [Printed p. 4](raw/naca-tn-1594.pdf#page=5) and [Fig. 2](raw/naca-tn-1594.pdf#page=18) | 48 in span, 8 in chord, 3.48 lbf weight, 0.0384 in·lbf·s² inertia about the elastic axis, EI and GJ in lbf·in², elastic axis and center of gravity in percent chord from the leading edge |
| [Attachments](raw/tn1594_weights.csv) | [Table I, p. 8](raw/naca-tn-1594.pdf#page=9) and [symbols, p. 2](raw/naca-tn-1594.pdf#page=3) | Twelve attachment configurations. Weight ratio, signed center offset from elastic axis in half chords and inertia ratio about that axis |
| [Runs](raw/tn1594_runs.csv) | [Table II, pp. 9–13](raw/naca-tn-1594.pdf#page=10) | Numbered runs 1–17, 18–40, 41–61, 62–76 and 77–96 on successive pages. One event row per run. Station in inches, true speed in ft/s, density in slug/ft³, flutter frequency in cycles/s and coded observations |

### Reading the tables

- Table I footnote a and the symbol definition use the elastic axis. The apparatus prose on p. 4 also mentions the wing center of gravity. The analysis follows the explicit definition and footnote. A negative offset means forward. Wing CG offset is $(0.454-0.437)c$. The weight's reported inertia already includes eccentricity.
- Use the stated distance from the root even when the label “tip” appears beside 47 in. Other weights have stations at 48 in. A bare wing has blank station and offset, with zero attached mass and inertia.
- Use the **true** speed column $v$, distinct from indicated speed $v_i$. Use $f_f$, separate from the zero-flow natural frequencies. A zero frequency printed for divergence is preserved as a source code. Dashes and “No record” remain blank. No speed or frequency is inferred from a curve. Table II also includes pre/post natural-frequency readings, gas composition, Mach and Reynolds numbers. Those columns were omitted from the excerpt.
- One foot equals 0.3048 m. One slug equals one lbf·s²/ft, so the density conversion factor is lbf/ft⁴ using SciPy SI constants. Multiply lbf by 4.4482216152605 and divide by standard gravity to obtain kg of mass. Multiply in·lbf·s² by 0.0254 × 4.4482216152605 to obtain kg·m². Cycles/s equal Hz.
- Observations are compact summaries of the remarks. First, second and both refer to bending descriptions. Keep the published speed–frequency pairs even if the reported mode is outside the solver basis. Preserve probable mode, near-divergence, intermittent, potential extra nodes, small-amplitude, unspecified and damage flags. Run 7 involved damage followed by repair. Runs 56–57 have a tabulated pair and no mode remark.
- The test procedure on [p. 5](raw/naca-tn-1594.pdf#page=6) describes approximately 1 mph increments near flutter and cautions about visual judgments. This is no formal uncertainty interval. No per-run confidence bounds or structural damping fractions were taken from these tables. Gas composition varied, including Freon-12 mixtures. Density alone cannot capture all differences.

### Selection before fitting

| Disposition | Runs | Reason |
|---|---|---|
| End plate | 43, 44, 46–53 | Different tip flow. Run 53 is treated as a repeat of 52 based on its remark. Run 45 explicitly has no end plate. |
| Divergence | 24 other runs in [the manifest](../results/splits.json) | Speed represents a non-flutter observation. Keep these cases for solver classification. |
| Missing frequency | 10 | No oscillograph frequency recorded. |
| Ambiguous for a single onset | 34, 42, 94 | Multiple bending regimes, a reported flutter speed band, or a debatable event. Keep the published pairs for audit only. |
| Study | 58 | A usable single speed and frequency pair under these selection rules. |

These are selection decisions, including conservative interpretations of 34 and 42. All 96 rows remain in [cases.csv](../results/cases.csv). The calculations use the density recorded at each event, held constant in each speed sweep. Table I and the wing inputs are shared across runs. The 96 records do not represent independent wings.

## NACA TR 1390

C. H. Wilts, *Incompressible Flutter Characteristics of Representative Aircraft Wings* (1958), NACA TR 1390, printed page 1391, Tables III–IV. [NASA NTRS record and public-use notice](https://ntrs.nasa.gov/citations/19930092369) · [Archived scan, PDF page 7](raw/naca-tr-1390.pdf#page=7).

The scan was downloaded from [NASA](https://ntrs.nasa.gov/api/citations/19930092369/downloads/19930092369.pdf) on 2026-12-19 Toronto time. The following excerpts were manually transcribed and checked visually against the scan. Table IV attributes the underlying data to references 9 and 11 of the report. The paper contains both calculations and experiments. Only the experimental columns supply observations here.

| Local source | Included fields |
|---|---|
| [Table III excerpt](raw/table_iii.json) | Half-chord, span, mass per length, flexural rigidity and torsional rigidity in the original units. This is a subset of the properties. |
| [Table IV excerpt](raw/table_iv.csv) | All 11 mass stations, experimental speed in mph, frequency in cycles per second and applicable footnote. The per-unit speed and theoretical columns are omitted. |

### Interpretation

- The mass station is distance along the span divided by span. Each station describes a configuration of the same wing with a concentrated mass. The table does not provide 11 independent wing designs.
- Eight rows contain one experimental speed–frequency pair each. For these rows compute $k=\pi f c/U$, with full chord $c$, frequency $f$ in Hz and speed $U$ in m/s.
- Footnote **b** at 0.354 describes possible near-simultaneous divergence and flutter at two frequencies. Preserve both numbers as separate fields, mark the row ambiguous and leave $k$ blank.
- Footnote **d** at 0.625 and 0.938 reports observed divergence. Keep the published 261 mph at 0.938 as a reported speed only. Both frequencies and the speed at 0.625 are missing. No missing value is replaced with zero or estimated.
- These flags summarize source annotations. No eigenvalue solver has classified these records. They are excluded from training, validation and testing of the proposed wing family.

### Conversion and review

Use [NIST SI conversion factors](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9) via SciPy constants. One inch is 0.0254 m, one mph is 0.44704 m/s and one cycle per second is one Hz. Double the half-chord to obtain chord. In Table III the force unit is pound-force. Multiply the line mass by $4.4482216152605/0.0254^2$ to get kg/m and the rigidities by $4.4482216152605\times0.0254^2$ to get N·m². Additional digits in the output reflect conversion arithmetic only.

Keep originals separate from outputs. [The configuration](../config.json) pins the scan and excerpt hashes. To review a change, compare the source location, units, footnotes and all edited fields with the scan before updating the hashes and [history](../STATUS.md). The text excerpts use UTF-8 with LF line endings.

```powershell
Get-FileHash -Algorithm SHA256 -Path data/raw/*
```
