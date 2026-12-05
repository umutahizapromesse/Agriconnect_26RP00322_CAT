#!/usr/bin/env python3
"""Render the assessment Markdown report as a print-ready, dependency-free HTML file."""

from __future__ import annotations

import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "report.md"
OUTPUT = ROOT / "docs" / "report.html"


def inline(text: str) -> str:
    escaped = html.escape(text, quote=True)
    escaped = re.sub(
        r"!\[([^\]]+)\]\(([^)]+)\)",
        lambda match: render_image(match.group(1), match.group(2)),
        escaped,
    )
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda match: f'<a href="{match.group(2)}">{match.group(1)}</a>',
        escaped,
    )
    return escaped


def render_image(caption: str, source: str) -> str:
    image_path = (ROOT / "docs" / source).resolve()
    if image_path.is_relative_to(ROOT) and image_path.is_file():
        return (
            f'<figure><img src="{source}" alt="{caption}">'
            f"<figcaption>{caption}</figcaption></figure>"
        )
    return f'<div class="pending-image">Screenshot pending: {caption}</div>'


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def render(markdown: str) -> str:
    lines = markdown.splitlines()
    body: list[str] = []
    index = 0
    in_code = False
    code_lines: list[str] = []
    paragraph: list[str] = []
    list_type: str | None = None

    def close_paragraph() -> None:
        if paragraph:
            body.append(f"<p>{inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            body.append(f"</{list_type}>")
            list_type = None

    while index < len(lines):
        line = lines[index]
        if line.startswith("```"):
            close_paragraph()
            close_list()
            if in_code:
                body.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
                code_lines.clear()
                in_code = False
            else:
                in_code = True
            index += 1
            continue
        if in_code:
            code_lines.append(line)
            index += 1
            continue

        if line.startswith("|") and index + 1 < len(lines) and re.match(r"^\|?[\s|:-]+\|?$", lines[index + 1]):
            close_paragraph()
            close_list()
            headers = cells(line)
            body.append("<table><thead><tr>")
            body.extend(f"<th>{inline(cell)}</th>" for cell in headers)
            body.append("</tr></thead><tbody>")
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                body.append("<tr>")
                body.extend(f"<td>{inline(cell)}</td>" for cell in cells(lines[index]))
                body.append("</tr>")
                index += 1
            body.append("</tbody></table>")
            continue

        heading = re.match(r"^(#{1,3})\s+(.+)$", line)
        if heading:
            close_paragraph()
            close_list()
            level = len(heading.group(1))
            body.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif line.startswith("> "):
            close_paragraph()
            close_list()
            body.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif re.match(r"^\s*[-*]\s+", line):
            close_paragraph()
            if list_type != "ul":
                close_list()
                body.append("<ul>")
                list_type = "ul"
            item_text = re.sub(r"^\s*[-*]\s+", "", line)
            body.append(f"<li>{inline(item_text)}</li>")
        elif re.match(r"^\s*\d+\.\s+", line):
            close_paragraph()
            if list_type != "ol":
                close_list()
                body.append("<ol>")
                list_type = "ol"
            item_text = re.sub(r"^\s*\d+\.\s+", "", line)
            body.append(f"<li>{inline(item_text)}</li>")
        elif re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", line.strip()):
            close_paragraph()
            close_list()
            match = re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", line.strip())
            body.append(render_image(match.group(1), match.group(2)))
        elif not line.strip():
            close_paragraph()
            close_list()
        else:
            close_list()
            paragraph.append(line.strip())
        index += 1

    close_paragraph()
    close_list()
    if in_code:
        body.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AgriConnect Rwanda — DevOps Project Report</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 19mm; }}
* {{ box-sizing: border-box; }}
body {{ color: #17212b; font: 10pt/1.48 Arial, sans-serif; max-width: 190mm; margin: 0 auto; }}
h1 {{ color: #14532d; font-size: 23pt; border-bottom: 2px solid #2f855a; padding-bottom: 7px; }}
h2 {{ color: #14532d; font-size: 16pt; margin-top: 24px; break-after: avoid; }}
h3 {{ color: #1f5135; font-size: 12pt; margin-top: 15px; break-after: avoid; }}
p, li {{ orphans: 3; widows: 3; }}
table {{ border-collapse: collapse; width: 100%; margin: 10px 0 16px; font-size: 9pt; }}
th, td {{ border: 1px solid #aeb8bf; padding: 6px 8px; text-align: left; vertical-align: top; }}
th {{ background: #e8f2eb; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #f3f5f6; border-left: 3px solid #39815a; padding: 9px 11px; font: 8pt/1.35 "DejaVu Sans Mono", monospace; break-inside: avoid; }}
figure {{ margin: 14px 0 18px; break-inside: avoid; text-align: center; }}
figure img {{ max-width: 100%; max-height: 220mm; object-fit: contain; }}
figcaption {{ color: #43515a; font-size: 8.5pt; font-style: italic; margin-top: 5px; }}
.pending-image {{ border: 1px dashed #bb8135; background: #fff8e6; color: #6d4c1f; padding: 12px; margin: 10px 0 16px; }}
code {{ font: 0.92em "DejaVu Sans Mono", monospace; background: #f1f3f4; padding: 1px 3px; }}
blockquote {{ background: #fff7db; border-left: 3px solid #d6a934; margin: 10px 0; padding: 8px 11px; }}
li {{ margin: 3px 0; }}
a {{ color: #14532d; text-decoration: none; }}
@media print {{ body {{ max-width: none; }} h2 {{ break-before: auto; }} }}
</style>
</head>
<body>
{''.join(body)}
</body>
</html>"""


if __name__ == "__main__":
    OUTPUT.write_text(render(SOURCE.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Rendered {SOURCE.relative_to(ROOT)} -> {OUTPUT.relative_to(ROOT)}")
