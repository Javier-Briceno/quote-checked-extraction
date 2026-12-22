"""Run the example, or a real website with --live."""
import argparse
import json
from pathlib import Path

from merge import merge
from to_text import html_to_text

EXAMPLE = Path(__file__).with_name("example")


def report(result, rejected):
    lines = []
    for name, field in result.items():
        if field["status"] == "accepted":
            pages = ", ".join(s["page"] for s in field["sources"])
            lines.append(f"{name}: {field['value']}  [{pages}]")
        else:
            lines.append(f"{name}: {field['status']}")
            for c in field["candidates"]:
                pages = ", ".join(s["page"] for s in c["sources"])
                lines.append(f"  - {c['value']}  [{pages}]")
    for r in rejected:
        lines.append(f"rejected: {r['field']} on {r['page']}, quote not in the page: \"{r['quote']}\"")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", metavar="WEBSITE",
                        help="download this website and call the model (needs Claude Code, costs money)")
    args = parser.parse_args()
    if args.live:
        from extract import extract
        from pages import download
        html_pages = download(args.live)
    else:
        html_pages = {p.stem: p.read_text(encoding="utf-8")
                      for p in sorted((EXAMPLE / "pages").glob("*.html"))}
    texts = {name: html_to_text(page) for name, page in html_pages.items()}
    if args.live:
        answers = {name: extract(text) for name, text in texts.items() if text}
    else:
        answers = json.loads((EXAMPLE / "answers.json").read_text(encoding="utf-8"))
    from extract import FIELDS
    print(report(*merge(answers, texts, FIELDS)))


if __name__ == "__main__":
    main()
