# Dein Endtest unter Windows

Öffne PowerShell im Projektordner und führe genau diesen Befehl aus.

```powershell
py scripts/acceptance.py
```

Der Test benötigt Python 3.11 bis 3.14 mit venv und eine Verbindung zum
Paketindex für NumPy, sofern es nicht im Cache liegt. Unter Linux und macOS
lautet der Befehl `python3 scripts/acceptance.py`. Eine Aktivierung entfällt.

Das Skript prüft das lokale Wheel in dist gegen evidence.json, wenn vorhanden.
Fehlt das Wheel, kennzeichnet es einen neuen, isolierten Build ausdrücklich.
Dieser hat einen eigenen Prüfstand. Die temporäre Umgebung wird entfernt.
Die Berichte bleiben unter acceptance-output in einem eigenen Ordner erhalten.

Erwarte zweimal 523776, zuerst 12288 und dann 8192 Zielbytes. Der absichtlich
zu knappe Grenzwert 12287 muss Exitcode 3 ergeben. Der Gesamttest endet mit
`PASS CopyScope 0.1.0 · Lokaler Endtest bestanden` und Exitcode 0.
Bei FAIL enthält Endtest.txt die Diagnose. Die Option `--full` prüft zusätzlich
die CPU-Integrationen und benötigt größere Downloads. Dieser Test ist von
den Entwicklertests getrennt. Nur du erteilst die spätere Release-Freigabe.
