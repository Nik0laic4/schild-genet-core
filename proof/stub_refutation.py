#!/usr/bin/env python3
"""Stub-refutation for schild-genet-core: replace a proved unit's body with a
garbage body (null / zero-return) and run gnatprove. A Post that still proves
on the garbage body is vacuous."""
import os, re, shutil, subprocess, sys

CRATE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(CRATE, "src")
GNATPROVE = os.environ.get("GNATPROVE", shutil.which("gnatprove") or "gnatprove")
TMP = "/tmp/schild_genet_core_stub"

def read(p): return open(p, encoding="utf-8", errors="ignore").read()

def all_specs():
    return {f[:-4]: read(os.path.join(SRC, f)) for f in os.listdir(SRC) if f.endswith(".ads")}

def parse_types(specs):
    """Return {TypeName: kind}, kind in ('array','record','scalar','boolean')."""
    types = {}
    alltext = "\n".join(specs.values())
    for m in re.finditer(r"type\s+([A-Za-z0-9_]+)\s+is\s+(array[^;]*?)\s*of\s+([A-Za-z0-9_\.]+)", alltext, re.S):
        types[m.group(1)] = ("array",)
    for m in re.finditer(r"type\s+([A-Za-z0-9_]+)\s+is\s+record(.*?)end\s+record", alltext, re.S):
        fields = re.findall(r"(\w+)\s*:\s*([A-Za-z0-9_\.]+)\s*;", m.group(2))
        types[m.group(1)] = ("record", fields)
    # scalars: subtypes of Interfaces
    for m in re.finditer(r"subtype\s+(\w+)\s+is\s+([A-Za-z0-9_\.]+)", alltext):
        base = m.group(2)
        if "Unsigned" in base or base == "Integer" or "Natural" in base:
            types[m.group(1)] = ("scalar",)
    return types

def zero(type_name, types, depth=0):
    if depth > 8: return "0"
    k = types.get(type_name)
    if type_name == "Boolean" or k == ("boolean",): return "False"
    if k and k[0] == "array": return "(others => 0)"
    if k and k[0] == "record":
        return "(" + ", ".join(f"{f} => {zero(t, types, depth+1)}" for f, t in k[1]) + ")"
    return "0"

def unit_pkg(spec):
    m = re.search(r"\bpackage\s+([A-Za-z0-9_]+)\s+with", spec) or re.search(r"\bpackage\s+([A-Za-z0-9_]+)\s+is", spec)
    return m.group(1) if m else None

def extract_subprograms(spec):
    spec = re.sub(r"--.*$", "", spec, flags=re.M)
    out = []
    for m in re.finditer(r"\b(procedure|function)\s+([A-Za-z0-9_]+)\s*(\([^)]*\))?\s*(return\s+[A-Za-z0-9_\.]+)?(\s+is\s*\()?", spec):
        if m.group(5) is None:   # skip expression functions (is (...) inline)
            out.append((m.group(1), m.group(2), (m.group(3) or "").strip(), (m.group(4) or "").strip()))
    return out

def garbage_body(kind, name, params, ret, types):
    if kind == "function":
        rt = ret.split()[-1] if ret else "Natural"
        return f"   function {name}{params} return {rt} is begin return {zero(rt, types)}; end {name};\n"
    return f"   procedure {name}{params} is begin null; end {name};\n"

def garbage_spec(spec):
    def repl(m):
        ret = m.group(1).strip()
        val = "False" if ret.endswith("Boolean") else "0"
        return f"return {ret} is ({val})"
    return re.sub(r"return\s+([A-Za-z0-9_\.]+)\s+is\s*\(.*?\)(?=\s*(?:with|;))", repl, spec, flags=re.S)

def build_stub(name, types):
    spec = read(os.path.join(SRC, name + ".ads"))
    pkg = unit_pkg(spec)
    subs = extract_subprograms(spec)
    lines = [f"package body {pkg} with SPARK_Mode => On is"]
    for kind, sn, params, rest in subs:
        lines.append(garbage_body(kind, sn, params, rest, types))
    lines.append(f"end {pkg};")
    return ("\n".join(lines) + "\n"), len(subs)

def prove_with_stub(name, types):
    stub, n = build_stub(name, types)
    if os.path.exists(TMP): shutil.rmtree(TMP)
    os.makedirs(os.path.join(TMP, "src"))
    for f in os.listdir(SRC):
        if f.endswith(".adb") and f == name + ".adb":
            continue
        if f == name + ".ads":
            open(os.path.join(TMP, "src", f), "w").write(garbage_spec(read(os.path.join(SRC, f))))
        else:
            shutil.copy2(os.path.join(SRC, f), os.path.join(TMP, "src", f))
    open(os.path.join(TMP, "src", name + ".adb"), "w").write(stub)
    open(os.path.join(TMP, "stub.gpr"), "w").write(
        'project Stub is\n   for Source_Dirs use ("src");\n   for Object_Dir use "obj";\n'
        '   package Prove is\n      for Proof_Switches ("Ada") use ("--report=all", "--level=4", "--mode=all", "--timeout=40");\n'
        '   end Prove;\nend Stub;\n')
    os.makedirs(os.path.join(TMP, "obj"), exist_ok=True)
    r = subprocess.run([GNATPROVE, "-P", os.path.join(TMP, "stub.gpr"), "-u", name, "--warnings=continue"],
                       capture_output=True, text=True, cwd=TMP, timeout=900)
    return (r.stdout + r.stderr), n

def main():
    units = sys.argv[1:] or ["schild_net_core", "schild_net_build", "schild_net_checksum", "schild_net_frame", "schild_net_bytes"]
    types = parse_types(all_specs())
    vacuous = 0
    for u in units:
        name = u.lower()
        text, n = prove_with_stub(name, types)
        ok = ("not proved" in text) or ("might fail" in text) or ("unproved" in text)
        if (not ok) and n > 0:
            print(f"VACUOUS : {name}  (garbage body still proves)")
            vacuous += 1
        else:
            print(f"refuted OK: {name}  ({n} subprograms)")
    return 1 if vacuous else 0

if __name__ == "__main__":
    sys.exit(main())
