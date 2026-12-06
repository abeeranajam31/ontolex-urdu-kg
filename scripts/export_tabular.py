"""Export the OntoLex-lemon lexicon to flat CSV and JSONL.

One row per lexical entry, for users who do not work with RDF.

    python -m scripts.export_tabular \
        --ttl output/urdu_emergency_lexicon.ttl --out-dir output
"""

import argparse
import csv
import json
from pathlib import Path

import rdflib
from rdflib.namespace import DCTERMS, RDF

ONTOLEX = rdflib.Namespace("http://www.w3.org/ns/lemon/ontolex#")
LEXINFO = rdflib.Namespace("http://www.lexinfo.net/ontology/3.0/lexinfo#")


def _written(g: rdflib.Graph, form) -> str:
    rep = g.value(form, ONTOLEX.writtenRep)
    return str(rep) if rep is not None else ""


def rows(g: rdflib.Graph):
    for entry in sorted(g.subjects(RDF.type, ONTOLEX.LexicalEntry), key=str):
        pos = g.value(entry, LEXINFO.partOfSpeech)
        canonical = g.value(entry, ONTOLEX.canonicalForm)
        other = sorted(_written(g, f) for f in g.objects(entry, ONTOLEX.otherForm))
        sense = g.value(entry, ONTOLEX.sense)
        ref = g.value(sense, ONTOLEX.reference) if sense is not None else None
        sources = sorted(str(s) for s in g.objects(entry, DCTERMS.source))
        yield {
            "entry_iri": str(entry),
            "lemma": _written(g, canonical) if canonical is not None else "",
            "part_of_speech": str(pos).split("#")[-1] if pos is not None else "",
            "other_forms": other,
            "sense_iri": str(sense) if sense is not None else "",
            "wikidata_reference": str(ref) if ref is not None else "",
            "attested_in": sources,
            "attestation_count": len(sources),
        }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ttl", default="output/urdu_emergency_lexicon.ttl")
    ap.add_argument("--out-dir", default="output")
    args = ap.parse_args()

    g = rdflib.Graph()
    g.parse(args.ttl, format="turtle")
    data = list(rows(g))

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "urdu_emergency_lexicon.jsonl", "w", encoding="utf-8") as f:
        for r in data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with open(out / "urdu_emergency_lexicon.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader()
        for r in data:
            w.writerow({**r,
                        "other_forms": "|".join(r["other_forms"]),
                        "attested_in": "|".join(r["attested_in"])})

    print(f"{len(data)} entries, {len(g)} triples")


if __name__ == "__main__":
    main()
