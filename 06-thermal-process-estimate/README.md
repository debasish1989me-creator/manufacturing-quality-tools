# Tool 6: Thermal-process estimate

`thermal_estimate.py` gives first-order thermal estimates for a heat source moving at constant speed: a laser
track in additive manufacturing or an arc weld pass. It answers two practical questions without a simulation
package.

| Command | Question | What it reports |
|---|---|---|
| `meltpool` | Roughly how big is the melt pool at these settings, and how fast does it cool? | Melt-pool length, width and depth, and the cooling rate at a chosen temperature |
| `weld` | How much heat goes into this weld, and how long does it take to cool from 800 to 500 °C? | Net heat input (kJ/mm), the t8/5 cooling time, and whether thick-plate or thin-plate heat flow applies |

## What it is based on

The classical point-source conduction solution for a moving heat source (Rosenthal, 1946), in the frame that
moves with the source:

    T − T0 = q / (2π k R) · exp(−v (R + ξ) / (2α)),   R = √(ξ² + y² + z²)

with absorbed power `q`, speed `v`, conductivity `k`, diffusivity `α = k/(ρc)`, and `ξ` the distance ahead of
the source. From it follow the centreline cooling rates

    thick body:   2π k v (T − T0)² / q
    thin plate:   2π k ρ c (v h / q)² (T − T0)³

and, by integrating those from 800 to 500 °C, the t8/5 cooling times. The regime is chosen from the relative
plate thickness `h·√(ρc(550 − T0)/q′)`: the thick-plate relation above about 0.9, the thin-plate relation
below about 0.6, and neither in between, where the tool reports both and says so.

## Use

```
python thermal_estimate.py meltpool --power 200 --absorptivity 0.4 --speed 0.8 --k 20 --rho 8000 --cp 500 --t0 300 --tmelt 1700
python thermal_estimate.py weld --voltage 25 --current 200 --speed 5 --efficiency 0.8 --k 40 --rho 7800 --cp 500 --thickness 12 --t0 20
python -m unittest -v
```

`meltpool` takes SI units (W, m/s, W/(m·K), kg/m³, J/(kg·K)); `weld` takes travel speed in mm/s, thickness in
mm and temperatures in °C. **You supply the material properties.** The numbers in the examples are round
illustrative values, not a property database, and no material data are bundled with the tool.

## Why it is useful for monitoring

A monitoring signal is easier to trust when it moves the way the physics says it should. If a change in power
or speed should widen the melt pool by a tenth and the signal does not move, something is wrong with the
signal. These estimates give that expectation, and features built on them, such as line energy and estimated
cooling rate, can be passed to [Tool 7](../07-transparent-risk-score/) alongside measured readings.

## Limits

- Point source, constant properties, conduction only. No latent heat, no fluid flow in the pool, no
  evaporation, no keyhole. Expect the right trend and order of magnitude, not a prediction of a specific pool.
- The depth is half the width by construction. Real pools are deeper at high energy density.
- The plate is treated as thick for `meltpool`. For thin walls and overhangs heat cannot escape downward and
  the pool is larger than estimated.
- The `weld` estimate is not a welding procedure. Preheat, interpass temperature and cooling-time limits come
  from the code of construction and the qualified procedure, not from this tool.
- Thirteen unit tests check the formulas against limits with known answers (a stationary source gives a
  hemisphere; the fast-source width limit; the cooling rate equals the derivative of the solution; t8/5
  equals the integral of the cooling rate). Version 0.1 has not been compared with measurements.
