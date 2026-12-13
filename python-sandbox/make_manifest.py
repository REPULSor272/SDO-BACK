import importlib.metadata as md
import json
import re
import sys


def canon(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def main(libs_txt: str, out_path: str) -> None:
    requested = []
    with open(libs_txt, encoding="utf-8") as f:
        for line in f:
            line = line.split("#")[0].strip()
            if not line:
                continue
            match = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", line)
            if match:
                requested.append(match.group(0))

    imports_by_dist: dict[str, set[str]] = {}
    for module, dists in md.packages_distributions().items():
        for dist in dists:
            imports_by_dist.setdefault(canon(dist), set()).add(module)

    items = []
    for name in requested:
        key = canon(name)
        items.append({
            "name": key,
            "title": md.metadata(name)["Name"],
            "version": md.version(name),
            "imports": sorted(m for m in imports_by_dist.get(key, {name}) if not m.startswith("_")),
        })

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"каталог библиотек: {len(items)} шт. -> {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
