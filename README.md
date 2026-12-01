# Hay

Het raster telt 32 rijen en 32 kolommen. Elke PNG is 256×256 pixels. De
linkerbovenhoek van `rRR_cCC.png` ligt op `(256 × CC, 256 × RR)` in het
8192×8192-beeld.

- [Bovenste 512 crops, rijen 0–15](top/crops/)
- [Onderste 512 crops, rijen 16–31](bottom/crops/)
- [Tegels en detectorresultaten voor de linkerhelft](left/)
- [Tegels van de rechterhelft](right/tiles/)
- [Visueel verdachte crops](https://github.com/gabe-maxxing/hay-solver/issues)

Voer `python grid.py` uit om de PNG's opnieuw uit de JPEG-tegels te maken.
De Python-afhankelijkheden staan in [left/requirements.txt](left/requirements.txt).

Alle 1024 rastercrops zijn visueel bekeken op 2×. Het zichtbare oog
van de naald ligt rond `6163,7928`, in rastercrop `r30_c24`. De
[detailcrop van het oog](bottom/candidates/6163_7928-eye-8x.png) en de
[volledige schacht op 2×](bottom/candidates/6163_7928-shaft-2x.png) tonen de vondst.
De officiële antwoordpixel is nog onbevestigd.
