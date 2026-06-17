'''Aufgabe: Schreib eine Funktion count_words_in_file(path: str) -> int die:

Eine Datei öffnet (Pfad kommt als Parameter)
Den Inhalt liest
Die Anzahl der Wörter zählt (getrennt durch Leerzeichen)
Die Zahl zurückgibt
Eine klare Fehlermeldung wirft wenn die Datei nicht existiert'''

from pathlib import Path

def wortanzahl(path_string: str) -> int:
    datei = Path(path_string) # kann ma nicht was schreiben das der paht auf die oberste ebene guckt und ich nur data/dateiname schreiben kann?


    if not datei.exists():
        raise FileNotFoundError("Datei gibt es nicht") 
    
    inhalt = datei.read_text()
    return len(inhalt.split())