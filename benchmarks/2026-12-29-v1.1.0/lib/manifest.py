"""Check package.blood: toolchain pin and capability ceilings.

usage: manifest.py <package-dir> [--pin X.Y.Z] [--caps A,B] [--dep NAME=A,B]... [--grant VIA/VIA=A,B]...
`--caps`, `--dep` and `--grant` are the widest capability lists allowed (empty list: `--caps ""`).
Exits 1 and prints the reasons when a limit is exceeded. An omitted `caps` means "all of them" for the package itself, and "none" for a fetched `Dep` or `Grant`.
"""
import argparse
import re
import sys

TOKEN = re.compile(r'\s+|//[^\n]*|"((?:[^"\\]|\\.)*)"|([A-Za-z_][A-Za-z0-9_]*)|(.)', re.S)


def tokens(text):
    out = []
    for match in TOKEN.finditer(text):
        if match.group(1) is not None:
            out.append(("str", match.group(1)))
        elif match.group(2):
            out.append(("id", match.group(2)))
        elif match.group(3):
            out.append(("op", match.group(3)))
    return out


class Reader:
    def __init__(self, text):
        self.toks, self.at = tokens(text), 0

    def peek(self):
        return self.toks[self.at] if self.at < len(self.toks) else ("end", "")

    def take(self, op=None):
        tok = self.peek()
        if op is not None and tok != ("op", op):
            raise ValueError(f"expected {op!r}, found {tok[1]!r}")
        self.at += 1
        return tok

    def value(self):
        kind, text = self.take()
        if kind == "str":
            return text
        if (kind, text) == ("op", "["):
            items = []
            while self.peek() != ("op", "]"):
                items.append(self.value())
                if self.peek() == ("op", ","):
                    self.take()
            self.take("]")
            return items
        name = ""
        while (kind, text) == ("op", ".") or kind == "id":
            name += text
            kind, text = self.peek()
            if (kind, text) == ("op", ".") or (kind == "id" and name.endswith(".")):
                self.take()
            else:
                break
        if (kind, text) == ("op", "("):
            self.take()
            args = []
            while self.peek() != ("op", ")"):
                args.append(self.value())
                if self.peek() == ("op", ","):
                    self.take()
            self.take(")")
            return {"": name, "args": args}
        if (kind, text) == ("op", "{"):
            self.take()
            fields = {"": name}
            while self.peek() != ("op", "}"):
                key = self.take()[1]
                self.take(":")
                fields[key] = self.value()
                if self.peek() == ("op", ","):
                    self.take()
            self.take("}")
            return fields
        return name


def names(caps):
    return {c.lstrip(".").split(".")[-1] for c in caps}


def limit(text):
    return {c.strip() for c in text.split(",") if c.strip()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package")
    parser.add_argument("--pin")
    parser.add_argument("--caps")
    parser.add_argument("--dep", action="append", default=[])
    parser.add_argument("--grant", action="append", default=[])
    args = parser.parse_args()
    with open(f"{args.package}/package.blood", encoding="utf-8") as handle:
        manifest = Reader(handle.read()).value()
    bad = []

    def ceiling(label, owner, allowed):
        if "caps" not in owner:
            if owner is not manifest:  # `blood pkg update` refuses a fetched package that needs more
                return
            bad.append(f"{label}: caps is missing, so it allows everything")
            return
        extra = names(owner["caps"]) - allowed
        if extra:
            bad.append(f"{label}: caps wider than needed: {', '.join(sorted(extra))}")

    if args.pin and manifest.get("toolchain") != args.pin:
        bad.append(f"toolchain is {manifest.get('toolchain')!r}, not {args.pin!r}")
    if args.caps is not None:
        ceiling("package", manifest, limit(args.caps))
    deps = {d.get("name"): d for d in manifest.get("deps", [])}
    for spec in args.dep:
        name, _, allowed = spec.partition("=")
        if name in deps:
            ceiling(f"dep {name}", deps[name], limit(allowed))
    if args.grant or args.dep:
        allowed = {via: limit(caps) for via, _, caps in (g.partition("=") for g in args.grant)}
        for grant in manifest.get("grants", []):
            via = "/".join(grant.get("via", []))
            if via not in allowed:
                bad.append(f"grant {via}: not needed")
            else:
                ceiling(f"grant {via}", grant, allowed[via])
    if bad:
        print("; ".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
