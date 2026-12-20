# Experimental source and units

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
