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
