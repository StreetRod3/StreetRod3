# VW 1600 flat-four: reference notes

## Usage

| Reference | License | Use |
| --- | --- | --- |
| `1600.blend` (VW Beetle Luxus Edition by CloudHubOmniTeam, Sketchfab) | CC BY 4.0 as listed; the material names are SketchUp's, so the original author is unconfirmed | Proportions |
| `complete-package-1.snapshot.5.zip` (GrabCAD) | GrabCAD: private use; commercial use needs the designer's permission | Measurements only; do not commit |
| `beetle-carburetor.zip` (Mark Burhop, GrabCAD, https://grabcad.com/library/beetle-carburetor) | The same | Measurements only; do not commit |
| Product photos | The shop's | Look only |

## Measured from the CAD model

| | CAD model | Stock 1600 |
| --- | --- | --- |
| Bore | 94 mm pistons (about 1,915 cc) | 85.5 mm |
| Bore spacing | 126.6 mm | 112 mm |
| Stroke | 68-69 mm | 69 mm |
| Rod length | 137 mm | not checked |

Its carburetors are Keihins from a Harley, and it has no exhaust.

## Stock parts

- Intake manifold 113129701K: single port, one flange per head, for the 1965-70 Beetle 1300 to 1600 with the Solex 30 PICT-1. The thin pipe behind it is the exhaust-heated riser. Photo: https://www.autohausaz.com/pn/JP-113129701K, listing: https://www.heritagepartscentre.com/us/113129701k-inlet-manifold-for-single-port-1300-1600cc.html
- Muffler and heat exchanger stubs 113251053AK: the four `113251053AK-*.jpg` photos, https://www.jbugs.com/product/113251053AK.html. The heat riser's pipe runs up the side of one end.
- Carburetor: a Solex PICT on the manifold, drawn after `beetle-carburetor.zip`. The game's "One-barrel carburetor" part gets this shape on the VW.
- Air cleaner: a plain round one. The stock oil-bath cleaner is for later.

## Upgrade

- Dual Kadrons (Brosol / Solex 40-44 EIS, one single barrel over each head): exploded view in `s-l1600.jpg`, https://www.ebay.com/itm/114470504839

## Building it

`tools/make_vw.py` draws the engine from numbers. Done: the bare engine (case, cylinders, pistons, heads, rocker gear, covers, pushrod tubes, flywheel), shown in `review/bare-engine.png`.

| Choice | Why |
| --- | --- |
| Bores 112 mm apart | Volkswagen's spacing (https://en.wikipedia.org/wiki/Volkswagen_air-cooled_engine) |
| Left bank 37 mm nearer the flywheel | The CAD model's 42 mm, closed up in the same proportion; not checked against a real case |
| Pushrod tubes spaced evenly between the banks | Both heads are the same part, turned round |
| Stamped covers with a wire bail | The CAD model has bolt-on finned aluminum ones |
