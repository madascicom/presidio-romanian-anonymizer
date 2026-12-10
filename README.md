# Romanian text anonymizer

A local tool for pseudonymizing Romanian medical and administrative text. It uses
[Microsoft Presidio](https://github.com/microsoft/presidio) and
[spaCy's Romanian model](https://spacy.io/models/ro). Setup downloads the model
(about 540 MB). Document processing runs offline and needs no account or API key.

**În română.** Instrumentul maschează date personale din fișiere `.txt`. Poate
detecta nume, date, CNP-uri, telefoane, e-mailuri, IBAN-uri, adrese în formate
uzuale, numere de card de sănătate și numere de fișă de asigurat de tip `FA`.
După instalare, documentele sunt procesate local. Pentru instrucțiuni, vezi
[Instalare și folosire](#instalare-și-folosire).

## Quick start

Download the source from [GitHub Releases](https://github.com/madascicom/presidio-romanian-anonymizer/releases)
and unzip it. Open a terminal in the folder. Python 3.12 is a good starting point.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m spacy download ro_core_news_lg

# Try an included fictional example (prints the redacted text)
python presidio_ro_anonymizer.py examples/03_consult_ambulatoriu.txt

# Save one UTF-8 text file
python presidio_ro_anonymizer.py document.txt -o redacted.txt

# Process every .txt file directly inside a folder
python presidio_ro_anonymizer.py examples/ -o redacted/
```

On Windows, run `py -m venv .venv` and `.venv\Scripts\activate.bat` in Command
Prompt for setup, then continue with the `pip install` line. On macOS/Linux,
use `python3 -m venv .venv` if `python` is unavailable. Use a separate output
folder for a batch.

## What it detects

| Information | Coverage |
| --- | --- |
| Names, locations, organizations and dates | Recognized by the Romanian spaCy model. |
| Romanian CNPs | Structure, date and checksum checks. Supports resident prefixes, spaced or hyphenated fields, and the [national code 70](https://depabd.mai.gov.ro/comunicate/2024/2024-comunicat-17.pdf#page=2). |
| Phone numbers, email addresses and IBANs | Format-based recognition, with Romanian phone formats enabled. |
| Addresses | Single-line fields such as `Adresă:` or `Domiciliu:`, and address lines starting with a street type and containing `nr.`. |
| Health-card-style numbers and insurance files | Groups of four digits and references of the form `FA NN/NNNNNN`. |

Identical detected values of the same type share a placeholder within one
document, for example `<CNP_RO_1>`. Each document starts its own numbering.

## Optional replacement report

```bash
python presidio_ro_anonymizer.py document.txt -o redacted.txt --json
```

`redacted_entities.json` lists the type, score, placeholder, and character offsets
in the source text for each replacement. Overlapping matches appear as a single
replacement. The report omits original values by default. Add
`--include-original` only if you need a private audit copy containing the
original values. Python callers using `anonymize_text()` receive those values in
the returned entity list and should handle it as sensitive data.

## Evaluation and limitations

Run `python evaluate.py` to check the three included fictional medical documents.
It verifies that all planted CNPs, phone numbers, emails, card numbers,
insurance-file references, and addresses are covered. It also checks the planted
name tokens and eight selected clinical phrases. Run
`python -m unittest discover -s tests` for regression tests.

Coverage varies with the wording and layout of the input. Free-form or
multiline addresses, misspelled identifiers, and some names can be missed. The
model can also mask ordinary words, including medication names. Review the
output before sharing sensitive documents.

## Instalare și folosire

1. Descarcă arhiva de la [Releases](https://github.com/madascicom/presidio-romanian-anonymizer/releases)
   și dezarhiveaz-o. Deschide terminalul în folderul rezultat.
2. Creează și activează mediul Python conform pașilor din [Quick start](#quick-start).
   Rulează `python -m pip install -r requirements.txt`, apoi
   `python -m spacy download ro_core_news_lg`.
3. Rulează `python presidio_ro_anonymizer.py document.txt -o document_mascat.txt`.
   Înlocuiește `document.txt` cu numele fișierului tău.
4. Adaugă `--json` dacă vrei un raport al înlocuirilor. Folosește
   `--include-original` doar pentru un raport privat care trebuie să conțină
   valorile originale.

Verifică rezultatul înainte să distribui un document sensibil. Pentru a testa
instrumentul cu exemplele fictive incluse, rulează `python evaluate.py`.

## License

This repository uses the [MIT license](LICENSE). Presidio, spaCy, and the spaCy
model use their respective licenses.
