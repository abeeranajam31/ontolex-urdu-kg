# Urdu Emergency Speech-to-Knowledge-Graph Pipeline

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24899345.svg)](https://doi.org/10.5281/zenodo.24899345)

An open-science pipeline that turns Urdu emergency-domain speech (or pre-transcribed
text) into a real, valid **OntoLex-lemon** RDF knowledge graph — with genuine
morphosyntactic term extraction, live interlinking against Wikidata, and a queryable
SPARQL HTTP endpoint over the result.

> **Independent research pilot, not affiliated with any institution.** Built on the
> author's own [Urdu Emergency Communication Corpus](https://github.com/abeeranajam31/urdu-emergency-corpus)
> (60 researcher-constructed utterances) as sample input text, and on the author's
> fine-tuned Urdu Whisper checkpoint for the speech-to-text stage.

## Dataset: Urdu Emergency-Domain OntoLex-Lemon Lexicon (v1.0.0)

The lexicon this pipeline produces is released as a citable dataset on Zenodo:
[doi:10.5281/zenodo.24899345](https://doi.org/10.5281/zenodo.24899345).

| | |
|---|---|
| Lexical entries | 207 (121 nouns, 45 verbs, 30 adjectives, 9 adverbs, 2 proper nouns) |
| Forms | 275 (207 canonical, 68 inflected `otherForm`s) |
| Senses | 207 |
| RDF triples | 2,082 |
| Source | 60 Urdu emergency utterances (`data/sample_utterances.jsonl`), IDs `UEC-001` to `UEC-060` |
| Vocabularies | OntoLex-lemon core, LexInfo 3.0, Dublin Core Terms |
| License | Data CC BY 4.0 ([LICENSE-DATA](LICENSE-DATA)); code MIT ([LICENSE](LICENSE)) |

### Files

| File | Contents |
|---|---|
| `output/urdu_emergency_lexicon.ttl` | The lexicon in RDF/Turtle |
| `output/urdu_emergency_lexicon.csv` | One row per entry: lemma, POS, other forms, attesting utterances (UTF-8, `\|`-separated lists) |
| `output/urdu_emergency_lexicon.jsonl` | Same as the CSV, one JSON object per line |
| `data/sample_utterances.jsonl` | The 60 source utterances with English glosses and annotations |
| `docs/wikidata-enrichment/` | Records of the Wikidata lexeme contribution (see below) |

Each `ontolex:LexicalEntry` has a `lexinfo:partOfSpeech`, a canonical `ontolex:Form`
with `ontolex:writtenRep` in Urdu script (`@ur`), any inflected forms seen in the
corpus as `ontolex:otherForm`, one `ontolex:LexicalSense`, and one `dct:source` per
utterance the word is attested in. The release ships without Wikidata
`ontolex:reference` links (it was built with `--no-interlink`); links to the
contributed Wikidata lexemes are listed in `docs/wikidata-enrichment/`.

Regenerate the CSV/JSONL from the Turtle file with:

```bash
python -m scripts.export_tabular --ttl output/urdu_emergency_lexicon.ttl --out-dir output
```

Example query (all verbs with their inflected forms):

```sparql
PREFIX ontolex: <http://www.w3.org/ns/lemon/ontolex#>
PREFIX lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#>
SELECT ?lemma ?form WHERE {
  ?e lexinfo:partOfSpeech lexinfo:verb ;
     ontolex:canonicalForm/ontolex:writtenRep ?lemma ;
     ontolex:otherForm/ontolex:writtenRep ?form .
}
```

## Pipeline

```
  ┌────────────────────────────────────────────────────────┐
  │        Audio (Whisper ASR) OR pre-transcribed text      │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │   Morphosyntactic Term Extraction (Stanza Urdu UD)      │
  │   Real POS tagging + lemmatization — not a lexicon      │
  │   substring match                                       │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │   OntoLex-Lemon RDF Builder (rdflib)                    │
  │   LexicalEntry / Form / LexicalSense + LexInfo POS,     │
  │   with dct:source provenance per attestation            │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │   Wikidata Interlinking (live SPARQL query)             │
  │   ontolex:reference from sense -> matched Wikidata item │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │   SPARQL HTTP Endpoint (FastAPI + rdflib)               │
  └────────────────────────────────────────────────────────┘
```

## What's actually verified (not just designed)

Every stage below was run for real during development, not just written and assumed to work:

- **ASR**: `src/asr.py` wraps any Hugging Face Whisper checkpoint (default:
  [`abeeranajam31/whisper-small-urdu-v2`](https://huggingface.co/abeeranajam31/whisper-small-urdu-v2)).
  Verified against a synthesized test clip — exact transcript match.
- **Term extraction**: `src/term_extraction.py` uses Stanza's Urdu Universal
  Dependencies model for real tokenization, POS-tagging, and lemmatization.
  Verified on real corpus sentences — e.g. `آئیں` (imperative "come") correctly
  lemmatizes to `آنا` (infinitive).
- **OntoLex-lemon RDF**: `src/ontolex_builder.py` produces genuine
  `ontolex:LexicalEntry` / `Form` / `LexicalSense` triples with `lexinfo:partOfSpeech`
  and `dct:source` provenance. Verified via round-trip serialization (serialize to
  Turtle, re-parse, confirm identical triple count) and full pipeline runs — 60 sample
  utterances currently yield 207 distinct lexical entries and 2,082 triples.
- **Wikidata interlinking**: `src/wikidata_interlink.py` makes real, live SPARQL
  queries against `query.wikidata.org` (not a mock or fixture) and links a
  `LexicalSense` to a matched Wikidata item via `ontolex:reference`. A live query for
  `ڈاکٹر` ("doctor") correctly returned `wd:Q4618975`. **Caveat, observed directly
  during development**: Wikidata's public endpoint rate-limits aggressively and has
  real outages — the interlinker degrades to `None` per term on failure rather than
  crashing the pipeline, and this is unit-tested with a mocked failure response, not
  just hoped for.
- **SPARQL HTTP endpoint**: `src/sparql_service.py` is a real FastAPI service that
  loads the generated graph and answers arbitrary SPARQL `SELECT` queries over HTTP —
  tested end-to-end via `TestClient`, not just an in-process `Graph.query()` call.

16 tests across all four stages pass (`pytest tests/ -v`); see `.github/workflows/ci.yml`.

## Key Features
- **Speech-to-Text Ingestion**: pluggable Whisper checkpoint, defaulting to a
  fine-tuned Urdu model.
- **Real Morphosyntactic Analysis**: Stanza Urdu UD POS tagging and lemmatization,
  not a keyword/lexicon heuristic.
- **OntoLex Triplification**: maps extracted terms to `ontolex:LexicalEntry`,
  `ontolex:Form`, and `ontolex:LexicalSense`, with per-attestation provenance.
- **Linked Data Interlinking**: live SPARQL lookups against Wikidata, using the
  OntoLex-recommended `ontolex:reference` pattern rather than `owl:sameAs`.
- **Queryable Output**: a real SPARQL HTTP endpoint, not just a static file.

## Tech Stack
- **Speech & NLP**: PyTorch, Whisper (Transformers), Stanza
- **Semantic Web**: rdflib, SPARQLWrapper, OntoLex-lemon + LexInfo vocabularies
- **Service**: FastAPI

## How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Build the graph from the sample corpus (skip --no-interlink to attempt
# live Wikidata lookups, which may be rate-limited — see caveat above)
python -m scripts.build_pipeline --no-interlink

# Serve it over SPARQL
uvicorn src.sparql_service:app --port 8010
curl "http://localhost:8010/sparql?query=SELECT%20%3Fs%20WHERE%20%7B%3Fs%20a%20%3Chttp%3A%2F%2Fwww.w3.org%2Fns%2Flemon%2Fontolex%23LexicalEntry%3E%7D%20LIMIT%205"

# Run the tests
python -m pytest tests/ -v
```

## Contributing the lexicon to Wikidata

Lemmas come from automatic lemmatization, so each one is reviewed by hand
before it goes to Wikidata. To produce the review sheet (one row per
entry, with the Wikidata language and lexical-category items, other
forms, and an example sentence):

```bash
python -m scripts.export_wikidata_review --out output/wikidata_review.csv
```

Mark `keep=y` for real Urdu lemmas, check whether the lexeme already
exists on Wikidata, then add the new ones through Wikidata's new-lexeme
form and record each `L…` id in `lexeme_id`.

## Honest Limitations

- **Input is pre-transcribed text for the demonstrated pipeline runs**, reusing the
  author's own 60-utterance research corpus, not live audio — the ASR stage is real
  and tested independently (see above), but the two haven't been run together as one
  continuous audio-to-RDF demo in this repo yet.
- **The base RDF namespace (`example.org`) is a placeholder** (per RFC 2606) for a
  pilot that isn't hosted anywhere resolvable. Swap it for a real namespace before
  treating this as a published Linked Data resource.
- **Wikidata interlinking coverage is partial by nature** — it only finds a match when
  a term happens to exist as a Wikidata item with an exact Urdu label, and the public
  endpoint's rate-limiting means a full-corpus interlinking run may need to be spread
  out rather than done in one batch.
- **No DBnary interlinking is implemented** despite being architecturally compatible —
  Wikidata was chosen because it has a live, queryable public SPARQL endpoint; DBnary's
  Urdu Wiktionary coverage was not evaluated for this pilot.

## Wikidata lexicographical contribution

193 candidate lemmas were checked against Wikidata. 117 new lexemes were created (L1732271 to L1732387, user Abxxra) and 26 existing lexemes were enriched with 40 revisions. The edits are applied on Wikidata, not just proposed.

The enrichment added 26 senses (each with an English gloss), 12 concept links (P5137), 15 genders (P5185), 6 transitivity values (P9295), 32 sources (25 Platts page references via P1343 and 7 Urdu Lughat IDs via P11350) and 2 usage examples (فوراً and بخار, referenced to Urdu Lughat). All 93 planned changes were verified by re-fetching the lexemes; none were rejected.

The disputed words (بجلی, الرجی, زخمی as a noun, دورہ, گھسنا and the loanwords) were left out on purpose and remain review items.

### Contents of `docs/wikidata-enrichment/`

- `README.md`: summary and how the contribution was made
- `REPORT.md`: full report
- `final_wikidata_edits.csv`: the planned edits
- `applied_changes.csv`: the changes actually applied and verified
- `apply_edits.py`: script used to apply the edits
- `audit_117.csv`: audit of the 117 created lexemes
- `enriched-lexemes.csv`: the enriched lexemes
- `sparql/`: SPARQL queries against the Wikidata Query Service

### SPARQL queries

- `01_contributed_lexemes.rq`: the contributed lexemes (verified)
- `02_category_summary.rq`: summary by lexical category (verified)
- `03_senses_and_examples.rq`: senses and usage examples. It was rate-limited by the endpoint and has not been re-verified.
- `04_enriched_lexemes.rq`: the enriched lexemes (verified)

To run one, open https://query.wikidata.org/, paste the file contents and press Run. Or from a shell:

```bash
curl -G https://query.wikidata.org/sparql \
  -H "Accept: text/csv" -H "User-Agent: ontolex-urdu-kg" \
  --data-urlencode query@docs/wikidata-enrichment/sparql/01_contributed_lexemes.rq
```

If the endpoint returns HTTP 429, wait and retry.

## License

- **Data** (lexicon, exports, utterances, Wikidata contribution records): [CC BY 4.0](LICENSE-DATA)
- **Code**: [MIT](LICENSE)

## Citation

If you use the lexicon, please cite the dataset (see also [CITATION.cff](CITATION.cff)):

```bibtex
@dataset{najam_2026_urdu_ontolex_lexicon,
  author    = {Najam, Abeera},
  title     = {Urdu Emergency-Domain OntoLex-Lemon Lexicon},
  version   = {1.0.0},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24899345},
  url       = {https://doi.org/10.5281/zenodo.24899345}
}
```

## Contact

Abeera Najam — [abeeranajam@gmail.com](mailto:abeeranajam@gmail.com)
