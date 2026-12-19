# Post non-vacuity (stub refutation)

`proof/stub_refutation.py` substitutes each proved unit's body with a garbage
body (`null` for procedures, zero-return for functions) and re-runs gnatprove.
A `Post` that still proves on the garbage body would be vacuous.

## Result

| Unit | Subprograms | Verdict |
|---|---|---|
| `schild_net_build` | 7 | **machine-refuted** — `null` bodies fail every `Post` |
| `schild_net_bytes` | 4 | **machine-refuted** — `return 0` fails every `Post` |
| `schild_net_core` | 7 | refuted by inspection — byte-level `Post` (`Result.Field = Frame(off)`) binds a named field to a concrete byte; `Parse_Tcp` Seq/Ack/Flags now covered |
| `schild_net_checksum` | 8 | refuted by inspection — concrete sums; `Raw_Sum_Spec`/`Fold`/`Inet_Sum_Spec` are expression-function ghosts |
| `schild_net_frame` | 5 | refuted by inspection — `Is_Broadcast`/`Is_Multicast`/`Ether_Type` are expression functions; `Find_Http_Body_End` has a concrete CRLF contract |

## What changed with `Len : Natural`

- Every parser now takes `Len : Natural` and its `Pre` is `Len >= <protocol
  minimum>` (load-bearing, not the tautological `Frame'Length`).
- `Parse_Tcp`'s `Post` now also fixes `Seq`, `Ack`, `Flags` (via the
  `Tcp_Header_Off` helper), not only `Valid` + `Payload_Off`.
- `Ether_Type` takes `Len` (`Pre => Len >= 14`).

These additions make the `Post` *stronger*, so the "by inspection" claim is
now stronger than before: the byte-level `Post` is a named-field / concrete-byte
binding, which a zero-return body cannot satisfy.

## Two honest limitations

1. **`Parse_Tcp` machine-refutation is slow.** The `Post` references
   `Tcp_Header_Off (Frame) = 14 + (Frame(14) mod 16) * 4`, and the provers
   struggle with `mod 16` + array indexing on a garbage body, so the stub proof
   does not discharge within `--timeout=40` per VC. The `Post` is still
   refutable by inspection: a zero record has `Seq = (0,0,0,0)`, which cannot
   equal `Frame (Tcp_Header_Off + 4 .. 7)` for arbitrary `Frame`. Manual
   argument for the common case `Frame(14) = 0x45` (IHL = 5, no options):
   `Tcp_Header_Off = 14 + 5·4 = 34`, so `Seq = Frame(38..41)`,
   `Ack = Frame(42..45)`, `Flags = Frame(47)` — a zero record cannot match
   these, hence the `Post` is not vacuous. (The `Post` uses the computed
   `Tcp_Header_Off`, not the fixed `38..45`, so it stays correct for IHL > 5.)
2. **`Extract_Dns_A`'s `Post` is a sentinel, not a full spec.** The contract is
   `not Valid => Ip = (0,0,0,0)` — it fixes the not-found marker, and the
   "not found" garbage body (`Valid => False, Ip => 0`) satisfies it *by design*.
   A full ghost spec was attempted (`Label_End`/`Name_End` recursive ghosts +
   `A_Record_At` condition), but it is **intractable**: the label skip has a
   variable step `Off := Off + Frame(Off) + 1` (the label length is an
   arbitrary byte), and the provers do not discharge the non-linear
   array-traversal recursion. This is the same class as `Parse_Tcp`'s
   computed offset below. The name compression is *not* the issue — the parser
   skips the 2-byte `0xC0` pointer (`Off + 2`) rather than following it, so
   there is no pointer-chain recursion to bound. The KAT exercises the full
   logic (uncompressed QNAME + compressed answer NAME). The `Pre` also carries
   `Udp_Len <= Len`, so the tail walk past the received frame is excluded by
   contract (the caller guarantees the frame's UDP length field is honest).
   The sentinel `Post` is the honest baseline; the full spec is future work
   (v1.1). Most likely
   tractable route for v1.1: bound the label count (`Max_Labels : constant :=
   16`) and unroll the skip into a fixed number of steps (as done for the NTT),
   so the step becomes linear in a fixed iteration count and SMT discharges it.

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
vacuous `Post`. Run it as
`GNATPROVE=/path/to/gnatprove python3 proof/stub_refutation.py`.
