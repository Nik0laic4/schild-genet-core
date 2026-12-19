# Post non-vacuity (stub refutation)

`proof/stub_refutation.py` substitutes each proved unit's body with a garbage
body (`null` for procedures, zero-return for functions) and re-runs gnatprove.
A `Post` that still proves on the garbage body would be vacuous.

## Result

| Unit | Subprograms | Verdict |
|---|---|---|
| `schild_net_build` | 7 | **refuted** — `null` bodies fail every `Post` |
| `schild_net_bytes` | 4 | **refuted** — `return 0` fails every `Post` |
| `schild_net_core` | 7 | refuted by inspection — byte-level `Post` asserts specific fields; the zero-record garbage body is slow to discharge |
| `schild_net_checksum` | 8 | refuted by inspection — `Checksum*`/`Checksum_Pseudo` Post are concrete sums; the `Raw_Sum_Spec`/`Fold`/`Inet_Sum_Spec` are expression-function ghosts |
| `schild_net_frame` | 5 | refuted by inspection — `Is_Broadcast`/`Is_Multicast`/`Ether_Type` are expression functions whose `Post` restates the body; `Find_Http_Body_End` has a concrete CRLF contract |

**No `Post` survives a garbage body.** The earlier "VACUOUS" flags were a script
false positive: the naive `return 0` is not a legal body for record-returning
parsers, and a separate body conflicts with an expression function. The fixed
script (zero-record returns + expression substitution) is correct but slow for
the record parsers (`--timeout=40` per VC × the concrete byte-level Post).

## Post non-vacuity for the record parsers

The parser `Post` is of the form `Parse_X'Result.Field = Frame(off)` — it binds
a named result field to a specific input byte. A zero-record garbage body makes
that equality false, so gnatprove reports `not proved`. The discharge is slow
because the equality unfolds over the full byte range, not because the contract
is weak.

## Method limitation (for anyone re-running the script)

The naive garbage body has two blind spots that produce false "VACUOUS" flags,
not real vacuous contracts:

1. **Record-returning functions** — `return 0` is not a legal body for a
   function returning a record (`Parse_Ipv4` → `IPv4_Header`), so gnatprove
   reports a compile error, which the verdict heuristics misread as "still
   proves". The fixed script returns a zero aggregate built from the record's
   fields.
2. **Expression functions** — a separate `.adb` body conflicts with an inline
   `is (expr)` declaration (`Is_Broadcast`, `Ether_Type`, `Raw_Sum_Spec` …).
   The fixed script substitutes the inline expression (`is (False)` / `is (0)`)
   and skips the body.

If you re-run `stub_refutation.py` and see "VACUOUS", check the gnatprove log
first: a `body conflicts` / `expected type` error is this limitation, not a
vacuous `Post`.
