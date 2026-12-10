#!/usr/bin/env python3
"""Check redaction coverage and sample clinical text on the included fictional documents.

Ground truth: fictional entities planted in the example documents. Run from the
repo root:  python evaluate.py
"""
import re
import sys
import unicodedata
from pathlib import Path

from presidio_ro_anonymizer import anonymize_text, build_analyzer

HERE = Path(__file__).parent
EXAMPLES = HERE / "examples"

NAMES = {
    "01": ["Danila Maria-Ioana", "Rusu Andrei-Ionut", "Radu Irina", "Danila Sorin-Mihai",
            "Ursache Maria", "Cârstea Elena", "Popescu Georgiana"],
    "02": ["Danila Maria-Ioana", "Rusu Andrei-Ionut", "Cârstea Elena", "Danila Sorin-Mihai",
            "Ursache Maria", "Munteanu Vlad"],
    "03": ["Danila Maria-Ioana", "Popescu Georgiana", "Cârstea Elena"],
}
CNPS = {k: ["2850412220891"] for k in ("01", "02", "03")}
PHONES = {
    "01": ["0740 123 456", "0232 210 456", "0742.11.12.13"],
    "02": ["+40 740 123 456", "0742.11.12.13", "0753 999 111"],
    "03": ["0723 456 789"],
}
EMAILS = {"01": ["maria.danila@example.ro"], "02": ["munteanu.vlad@cabinet-exemplu.ro"], "03": []}
CARDS = {"01": ["6331 5410 0008 2345"], "02": [], "03": []}
INSURANCE_FILES = {"01": [], "02": ["FA 08/452311"], "03": []}
ADDRESSES = {
    "01": ["Str. Bisericii Latine nr. 4, Iași",
           "Str. Păcurari nr. 12, bl. C3, sc. B, ap. 7, Iași, județul Iași"],
    "02": ["B-dul Carol I nr. 34, ap. 2, Iași",
           "Str. Păcurari nr. 12, bl. C3, sc. B, ap. 7, Iași"],
    "03": [],
}
CLINICAL_TEXT = {
    "01": ["180/100 mmHg", "Perindopril 5 mg", "Paracetamol 500 mg"],
    "02": ["142/88 mmHg", "hipertensiune arterială grad II (cod I10)"],
    "03": ["138/86 mmHg", "Amlodipină 10 mg", "Perindopril 5 mg"],
}
IDENTIFIERS = {"CNPs": CNPS, "phones": PHONES, "emails": EMAILS, "cards": CARDS,
               "insurance files": INSURANCE_FILES, "addresses": ADDRESSES}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).lower().strip()


def uncovered_count(text, entities, values):
    uncovered = 0
    for value in values:
        matches = list(re.finditer(re.escape(value), text))
        if not matches:
            raise ValueError(f"Expected value missing from the test fixture: {value!r}")
        if any(not any(entity["start"] <= match.start() and entity["end"] >= match.end()
                       for entity in entities) for match in matches):
            uncovered += 1
    return uncovered


def main() -> int:
    analyzer = build_analyzer()
    ok = True
    for doc, names in NAMES.items():
        files = list(EXAMPLES.glob(f"{doc}_*.txt"))
        if len(files) != 1:
            sys.exit(f"Expected one example document for {doc}, found {len(files)}")
        text = files[0].read_text(encoding="utf-8")
        anonymized, entities = anonymize_text(analyzer, text)
        normalized = norm(anonymized)
        stats = []
        for label, identifiers in IDENTIFIERS.items():
            values = identifiers[doc]
            uncovered = uncovered_count(text, entities, values)
            stats.append(f"{label}: {uncovered}/{len(values)}")
            ok &= uncovered == 0

        name_tokens = [t for n in names for t in norm(n).replace("-", " ").split() if len(t) > 2]
        leaked_name_tokens = sum(1 for token in name_tokens
                                 if re.search(rf"\b{re.escape(token)}\b", normalized))
        missing_clinical_text = sum(1 for phrase in CLINICAL_TEXT[doc] if norm(phrase) not in normalized)
        stats.append(f"name tokens: {leaked_name_tokens}/{len(name_tokens)}")
        stats.append(f"missing clinical phrases: {missing_clinical_text}/{len(CLINICAL_TEXT[doc])}")
        print(f"[{doc}] " + " | ".join(stats))
        ok &= leaked_name_tokens == 0 and missing_clinical_text == 0

    print("\nAll checks passed on the included examples." if ok else "\nExample checks failed.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
