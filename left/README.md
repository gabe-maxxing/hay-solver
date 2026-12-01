# Linkerhelft van Hay

De 128 JPEG-tegels vormen een NumPy-array van 8192 rijen bij 4096 kolommen.
`candidates.txt` bevat de tien kandidaatcoördinaten, hun heuristische score
en de dominante detectie. De overeenkomstige 128×128-crops staan in
`candidates/`. Deze scores geven detectorrang weer.

```sh
python -m pip install -r requirements.txt
SSL_CERT_FILE="$(python -m certifi)" python download.py
swift ocr.swift tiles > text.tsv
python solve.py
```

De OCR-stap gebruikt Apple Vision op macOS en is optioneel voor de andere
detectoren.
