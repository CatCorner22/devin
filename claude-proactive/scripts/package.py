import argparse
import io
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[a-z0-9-]{1,64}")
LIMIT = 30_000_000


def normalize_line_endings(data):
    return data.replace(b"\r\n", b"\n")


def validate_skill(data, expected_name):
    first, _, rest = normalize_line_endings(data).decode("utf-8").partition("\n")
    header, separator, body = rest.partition("\n---\n")
    if first != "---" or not separator or not body.strip():
        raise ValueError(f"{expected_name}: missing frontmatter or skill body")
    fields = {}
    for line in header.splitlines():
        key, _, value = line.partition(": ")
        if key not in {"name", "description"} or key in fields or not value.startswith('"'):
            raise ValueError(f"{expected_name}: expected unique, double-quoted metadata")
        fields[key] = json.loads(value)
    name = fields.get("name", "")
    description = fields.get("description", "")
    if name != expected_name or not NAME.fullmatch(name) or any(word in name for word in ("anthropic", "claude")):
        raise ValueError(f"{expected_name}: invalid skill name")
    if not description.strip() or len(description) > 200 or "<" in description or ">" in description:
        raise ValueError(f"{expected_name}: invalid skill description")


def validate_archive(archive, name, source):
    member = f"{name}/SKILL.md"
    with ZipFile(archive) as bundle:
        if bundle.namelist() != [member] or bundle.getinfo(member).file_size >= LIMIT or bundle.testzip() is not None:
            raise ValueError(f"{name}: invalid ZIP layout, size or CRC")
        data = bundle.read(member)
        validate_skill(data, name)
        if normalize_line_endings(data) != normalize_line_endings(source):
            raise ValueError(f"{name}: ZIP is out of sync with SKILL.md")


def main():
    parser = argparse.ArgumentParser(description="Build or verify the Claude skill ZIPs.")
    parser.add_argument("--check", action="store_true", help="verify the ZIPs without changing them")
    args = parser.parse_args()
    sources = sorted((ROOT / "skills").glob("*/SKILL.md"))
    if not sources:
        parser.error("no skills found")
    dist = ROOT / "dist"
    if not args.check:
        dist.mkdir(exist_ok=True)
    for skill in sources:
        name, source = skill.parent.name, normalize_line_endings(skill.read_bytes())
        archive = dist / f"{name}.zip"
        if not args.check:
            validate_skill(source, name)
            if len(source) >= LIMIT:
                parser.error(f"{name}: exceeds uncompressed upload limit")
            buffer = io.BytesIO()
            with ZipFile(buffer, "w") as bundle:
                member = ZipInfo(f"{name}/SKILL.md")
                bundle.writestr(member, source, compress_type=ZIP_DEFLATED)
            archive.write_bytes(buffer.getvalue())
        validate_archive(archive, name, source)
        print(f"{archive.relative_to(ROOT)}: {name}/SKILL.md; frontmatter, CRC and source match")


if __name__ == "__main__":
    main()
