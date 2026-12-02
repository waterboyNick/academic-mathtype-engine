"""Compare the uncompressed OPC parts of two locally supplied acceptance documents."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile


def inventory(path):
    with ZipFile(path) as archive:
        parts = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}
        if len(parts) != len(archive.namelist()):
            raise ValueError("Duplicate OPC part")
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accepted", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    original, current = inventory(args.accepted), inventory(args.candidate)
    differences = sorted(n for n in original.keys() | current.keys() if original.get(n) != current.get(n))
    if differences:
        raise SystemExit("Different OPC parts: " + ", ".join(differences))
    rows = "".join(f"{current[n]}  {n}\n" for n in sorted(current))
    print(json.dumps({
        "accepted_docx_sha256": hashlib.sha256(args.accepted.read_bytes()).hexdigest(),
        "candidate_docx_sha256": hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
        "identical_parts": len(current), "ole_parts": sum(n.startswith("word/embeddings/") for n in current),
        "preview_parts": sum(n.startswith("word/media/") for n in current),
        "sorted_part_digest": hashlib.sha256(rows.encode()).hexdigest(),
    }, indent=2))


if __name__ == "__main__":
    main()
