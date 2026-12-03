# Towed side-scan line-planning strategy (deep tow near the seafloor)

How the **Plan** tab builds a survey: draw a polygon → 🧩 Auto-plan → ▶ Run this plan.
No circular or spiral patterns are used.

## Workflow: polygon → rectangles → straight lines → full coverage
1. **Evaluate the slope.** Sample the seabed gradient inside the polygon at a 250 m scale.
2. **Split into rectangles, only where the terrain changes.**
   - Cut first into strips across the main trend, so the lines stay long.
   - Cut a strip along its length only if the pieces stay at least the minimum line length (default 4 km, about 2 × layback).
   - Keep a split only if the parts need different line headings or a different roughness tier.
   - Merge neighbours back when their headings differ by ≤ 35° (default) and they share the same tier.
3. **Orient each rectangle to its own line heading.** The heading follows the local contour or trend, so lines never run up or down the slope.
4. **Fill each rectangle with straight lines.** Spacing gives full coverage on the slope: spacing = (downslope swath − nadir gap) × (1 − overlap).
5. **Assign a tier for rough ground.** The tier comes from the seabed slope along the lines (85th percentile) and sets altitude and range:

   | Tier | Slope along the lines | Settings |
   |---|---|---|
   | A | ≤ limit (default 10°) | 230 + 540 kHz, 15 % altitude |
   | B | ≤ 1.6 × limit | 230 kHz, 200 m range, ≥ 20 % altitude |
   | C | rougher | 230 kHz, 230 m range, ≥ 25 % altitude |

6. **Plan the fish depth per line.**
   - A per-line optimiser trades image quality (altitude near the target) against winch work, set by the Priority slider.
   - While recording, the altitude stays between the target and a ceiling (default 30 % of range).
   - In run-ins and run-outs the fish stays level, so depth changes happen before recording starts.
7. **Never tow the fish up a cliff.**
   - The rule is checked on the planned fish path, including run-ins and run-outs. The fish must not climb faster than the limit (default 15°) over 200 m.
   - A line that climbs only one way is run the other way.
   - A line that climbs both ways first tries a higher tow (altitude up to 50 % of range). It is dropped only if that still climbs.
8. **Fill every gap, with as few blocks as possible.**
   - Uncovered patches are cut into sectors, and each sector gets an infill block along its local contour.
   - Neighbouring infill blocks are merged whenever coverage drops by no more than 0.3 %.
9. **Sequence the survey.**
   - Each block starts on its shallow side.
   - Blocks are chained nearest-first from the ship's arrival point or direction, when one is set.
10. **Check coverage** of the whole polygon (the union of all towfish swaths). Gaps are shown in magenta.
11. **Judge safety on the towfish track**, taking into account the pursuit curve, current drift, turns and the winch reaction. Wind and current are optional.

## The main trade-off (deep tow)
Every line costs about 2 × (layback + 100 m) of run-in and run-out plus a turn, roughly 5–8 km at 1–1.5 km depth.

Ways to reduce survey time:
- Fly higher with a longer range in rough blocks.
- Accept small gaps on the steepest flanks.
- Use a shorter cable where possible.
- Leave steep summits to multibeam or AUV.

## Inputs to confirm before a mission
- **Current at towfish depth:** ADCP.
- **Winch:** real normal and emergency haul speeds, and the cable length.
- **Ship:** turn radius at survey speed.
- **Towfish:** minimum stable speed.
- **Layback:** check against USBL fixes.
- **Cliff limit:** the team's agreed maximum slope for towing the fish uphill.

## Related open tools
- CCOM CAMP / Project11 (ASV mission planning).
- QGIS Cruise Tools (parallel lines, RTZ export to the bridge).
- PosiView (live towfish tracking in QGIS).
- MB-System mbgrdviz (terrain-aware AUV routes).
- BathyGlobe GapFiller.

None of them models a deep-towed fish on a winch. The `lines.geojson` and `route.rtz` exports are meant to move plans into those tools and onto the bridge.
