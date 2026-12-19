# schild-genet-core

Proved SPARK network frame parsers and builders — the protocol-formatting
half of a GENET (Raspberry Pi 4) Ethernet driver, extracted into a
self-contained library. Every parser and builder is proved at SPARK
Level 4; two thin C-ABI shims are trusted (`SPARK_Mode => Off`).

## What is here

| Package | Purpose |
|---|---|
| `Schild_Net_Core` | IPv4 / ARP / UDP / DHCP / DNS / TCP parsers (`Parse_*`, `Find_Http_Body_End`) |
| `Schild_Net_Build` | frame builders (`Build_Arp`, `Build_Ipv4`, `Build_Udp`, `Build_Dhcp_Discover`, `Build_Dns_Query`, `Build_Tcp_Frame`) |
| `Schild_Net_Checksum` | RFC 1071 internet checksum (`Checksum_Inet`, `Checksum_Pseudo`) |
| `Schild_Net_Frame` | MAC / Ether_Type classification (`Is_Broadcast`, `Is_Multicast`, `Ether_Type`) |
| `Schild_Net_Bytes` | byte-window primitives (`U16_Of`, `U32_Of`, `Put_U16`, `Put_U32`) |

The parsers and builders are round-trip proved: `Build_X; Parse_X` restores
the original fields.

## Status

- **Proved at SPARK Level 4:** 382 checks, 0 unproved, 0 warnings
  (`gnatprove -P proof/prove_net.gpr --mode=all --level=4`;
  `proof/prove_kat.gpr` analyzes the same closure and confirms 0 unproved).

This crate covers P1–P4 (network parsers, builders, checksums, frame
classification). The MR and boot-arithmetic parts (P5/P6) remain in the main
Schild TCB repository and are not part of this crate.
- **KAT:** `ALL KAT PASS` (DHCP OFFER, DNS reply, TCP SYN-ACK).
- **Post non-vacuity:** machine-refuted where practical (`schild_net_build`,
  `schild_net_bytes`); the remaining Posts refuted by inspection — see
  `proof/refutation.md`. The full stub-refutation run takes ~30 min (the
  record parsers are slow to discharge).
- **Toolchain:** gnatprove **16.2.0** (for proofs only; not required to *use*
  the library). 14.1.1 does not handle `prove_net.gpr` (CVC5 stalls on a hard
  VC).

## Trusted seams

`Schild_Net_Core_C` and `Schild_Net_Build_C` are `SPARK_Mode => Off` and are
trusted assumptions, not proved. Their contracts are consumed by the proved
core. They exist only to expose the `System.Address` C ABI; the proved core
itself is pure SPARK with no platform dependencies.

## KAT

`proof/prove_kat.gpr` builds the host-side KAT (`tests/schild_net_core_kat.adb`)
which validates the parsers against fixed wire-format frames:

- DHCP OFFER (`yiaddr` extraction)
- DNS reply (`example.com` → `8.47.69.1` A record, with name compression)
- TCP SYN-ACK (flags / seq / ack bytes)

```
gprbuild -P proof/prove_kat.gpr && proof/obj/schild_net_core_kat   # ALL KAT PASS
```

## Build and prove

```
gprbuild -P schild_genet_core.gpr                      # the static library
gnatprove -P proof/prove_net.gpr --mode=all --level=4  # the Level-4 proof
```

## What this library is not

- Not a TCP/IP stack: no sockets, no retransmission, no connection state,
  no reassembly.
- No IPv6, no IPv4 fragmentation, no IPv4 options.
- The two C shims are trusted; their bodies are not proved.
- `Extract_Dns_A` does **not** resolve a name: a compressed answer NAME
  (`0xC0xx`) is skipped (2 bytes), not followed. Correct for extracting the
  A record (the RDATA lies right after the NAME), but not name resolution.
  Its `Post` guarantees only `not Valid => Ip = (0,0,0,0)`; the exact
  returned `Ip` is verified by the KAT, not by proof.

## License

GPL-2.0-only (see `LICENSE`).
