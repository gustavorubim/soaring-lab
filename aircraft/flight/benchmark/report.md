# JS3 and stock ASK 21 · Still-air comparison

![Sink polar and measured flight points](comparison.svg)

## Measured performance

Equivalent sink accounts for air density and reference mass. Negative differences indicate less sink than the XCSoar curve.

| Aircraft | Speed (km/h) | Measured TE sink (m/s) | Equivalent sink (m/s) | XCSoar (m/s) | Difference | Interval (s) |
|---|---:|---:|---:|---:|---:|---:|
| JS3 18 m | 106.8 | 0.605 | 0.546 | 0.568 | -3.9% | 46.2 |
| JS3 18 m | 130.3 | 0.847 | 0.765 | 0.723 | +5.8% | 59.1 |
| JS3 18 m | 153.6 | 1.267 | 1.145 | 1.015 | +12.8% | 70.7 |
| ASK 21 | 126.7 | 1.437 | 1.299 | 1.376 | -5.6% | 83.0 |

## Recorded glides

**JS3 18 m · js3-high-wing.json**
Starting at 22.2 s, the clean interval lasted 46.2 s at 398.0 kg. Total-energy sink was 0.605 m/s. At sea level and reference mass the estimate is **0.546 m/s at 106.8 km/h**. The XCSoar fit gives 0.568 m/s. The residual is -0.022 m/s (-3.9%).

**JS3 18 m · js3-speed-130.json**
Starting at 3.2 s, the clean interval lasted 59.1 s at 398.0 kg. Total-energy sink was 0.847 m/s. At sea level and reference mass the estimate is **0.765 m/s at 130.3 km/h**. The XCSoar fit gives 0.723 m/s. The residual is +0.042 m/s (+5.8%).

**JS3 18 m · js3-speed-154.json**
Starting at 3.5 s, the clean interval lasted 70.7 s at 398.0 kg. Total-energy sink was 1.267 m/s. At sea level and reference mass the estimate is **1.145 m/s at 153.6 km/h**. The XCSoar fit gives 1.015 m/s. The residual is +0.130 m/s (+12.8%).

**ASK 21 · ask21-glide.json**
Starting at 3.5 s, the clean interval lasted 83.0 s at 468.0 kg. Total-energy sink was 1.437 m/s. At sea level and reference mass the estimate is **1.299 m/s at 126.7 km/h**. The XCSoar fit gives 1.376 m/s. The residual is -0.077 m/s (-5.6%).

## Analytical estimates

These estimates use local aircraft data. They do not measure X-Plane’s flight model. Positive residuals mean faster descent than the reference.

| Aircraft | Mass (kg) | Speed (km/h) | XCSoar (m/s) | Estimate (m/s) | Residual (m/s) | Difference |
|---|---:|---:|---:|---:|---:|---:|
| JS3 18 m | 398 | 100 | 0.550 | 0.505 | -0.045 | -8.2% |
| JS3 18 m | 398 | 130 | 0.720 | 0.698 | -0.022 | -3.0% |
| JS3 18 m | 398 | 160 | 1.120 | 1.120 | +0.000 | +0.0% |
| ASK 21 | 468 | 74.1 | 0.670 | 0.643 | -0.027 | -4.0% |
| ASK 21 | 468 | 101.9 | 0.900 | 0.730 | -0.170 | -18.9% |
| ASK 21 | 468 | 166.7 | 2.680 | 2.359 | -0.321 | -12.0% |

## Both aircraft at the same speed

Each row uses the stated reference mass for each aircraft. Glide ratio is speed divided by sink. The table is a comparison of the two offline models, independent of the recorded point above.

| Speed (km/h) | JS3 sink (m/s) | JS3 glide ratio | ASK 21 sink (m/s) | ASK 21 glide ratio |
|---:|---:|---:|---:|---:|
| 100 | 0.505 | 55.0 | 0.713 | 39.0 |
| 110 | 0.545 | 56.1 | 0.822 | 37.2 |
| 120 | 0.609 | 54.7 | 0.978 | 34.1 |
| 130 | 0.698 | 51.7 | 1.179 | 30.6 |
| 140 | 0.813 | 47.8 | 1.431 | 27.2 |
| 150 | 0.952 | 43.8 | 1.733 | 24.0 |
| 160 | 1.120 | 39.7 | 2.089 | 21.3 |

## Method and limits

Reference curves are quadratic interpolations of the three [ASK 21](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L75) and [JS3 18 m](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L155) points in XCSoar 7.46.1. Each stops at its outer anchors.

The offline estimate uses the projected wing strips and root gap, one representative root-section drag table, body and fairing frontal areas, zero-lift tail drag and induced drag with the same assumed 0.94 span efficiency. Density is 1.225 kg/m³. Gear drag, interference, trim drag, local Reynolds variation and flap changes are omitted. The ASK 21 estimate may be optimistic, especially with its fixed wheel. The two reference masses differ.

Recorded points use a least-squares slope of altitude plus true airspeed squared divided by twice gravity. The IAS/TAS ratio approximates the density correction for sink. Both IAS and corrected sink scale by the square root of reference mass divided by measured mass. Each log contributes its longest clean interval of at least 30 seconds, at most 2 kt IAS spread and 5° bank, vertical wind within ±0.1 m/s, no tow, no pauses, no replay or position override, stowed airbrakes and neutral flap with gear up for JS3. The local vertical wind reading alone cannot rule out all atmospheric lift.

Repeat each speed in opposite directions under controlled weather before tuning. One glide cannot establish a complete measured polar. The [CSV](curves.csv) contains estimates only. [Evidence](evidence.json) includes source hashes and recorded results.
