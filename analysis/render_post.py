"""Render FINDINGS.md and its appendix documents (findings/A*.md) to HTML pages: a local preview, or a static site.

Usage, from the repository root:
    python3 analysis/render_post.py
        writes site/findings_preview.html and one page per appendix document in site/findings/, with figures and
        sketches embedded: a preview for local reading.
    python3 analysis/render_post.py --site DIR --repo-url https://github.com/USER/REPO [--back-url URL --back-text T]
        writes a static site for hosting, for example on a GitHub Pages homepage: DIR/index.html (the post),
        DIR/findings/A*.html, and the images as files under DIR/img/. Links to other files of the repository point
        at the repository on GitHub; --back-url adds a link back to the page that hosts the post.
Links between the post and its documents point at the rendered pages. Needs the `markdown` package.
Next read: FINDINGS.md, the post itself.
"""
import argparse
import base64
import html
import os
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
POST = ROOT / "FINDINGS.md"
DOCS = sorted((ROOT / "findings").glob("A*.md"))


# Set by main(): None for the preview; for a site, {"dir": Path, "repo": URL, "back": (URL, text) or None}.
TARGET = None


def out_path(md):
    """Where the rendered page of a Markdown file of the post goes, or None if it is not rendered."""
    base = TARGET["dir"] if TARGET else SITE
    if md == POST:
        return base / ("index.html" if TARGET else "findings_preview.html")
    if md in DOCS:
        return base / "findings" / (md.stem + ".html")
    return None


def image_src(path, dest_dir):
    """The preview embeds an image; a site copies it once under img/ and links to it."""
    if not TARGET:
        return data_uri(path)
    name = "-".join(path.relative_to(ROOT).parts)
    copy = TARGET["dir"] / "img" / name
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not copy.exists() or copy.read_bytes() != path.read_bytes():
        shutil.copyfile(path, copy)
    return os.path.relpath(copy, dest_dir)


def repo_link(full, is_dir):
    """A site links to a file of the repository that is not rendered at its page on GitHub."""
    rel = full.relative_to(ROOT).as_posix()
    return f"{TARGET['repo'].rstrip('/')}/{'tree' if is_dir else 'blob'}/main/{rel}"


def data_uri(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def rewrite(text, src):
    """Embed local PNGs; point links at rendered pages, or at the source files relative to the output page."""
    here, dest_dir = src.parent, out_path(src).parent

    def target(rel):
        path_part, _, anchor = rel.partition("#")
        if not path_part or re.match(r"^[a-z]+:", rel):
            return rel
        full = (here / path_part).resolve()
        rendered = out_path(full)
        if TARGET and not rendered:
            return repo_link(full, path_part.endswith("/") or full.is_dir()) + ("#" + anchor if anchor else "")
        new = rendered if rendered else full
        new_rel = os.path.relpath(new, dest_dir) + ("/" if path_part.endswith("/") else "")
        return new_rel + ("#" + anchor if anchor else "")

    def image(match):
        alt, rel = match.group(1), match.group(2)
        return f'<figure><img alt="{alt}" src="{image_src((here / rel).resolve(), dest_dir)}"></figure>'

    # HTML images first: the Markdown ones become <img> tags whose new src must not be rewritten again.
    text = re.sub(r'(<img[^>]*\ssrc=")([^"]+\.png)(")',
                  lambda m: m.group(1) + image_src((here / m.group(2)).resolve(), dest_dir) + m.group(3), text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+\.png)\)", image, text)
    return re.sub(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)", lambda m: f"[{m.group(1)}]({target(m.group(2))})", text)


CSS = """
:root{--fg:#1f1f1f;--muted:#5c5c5c;--bg:#fcfcfa;--rule:#e2e0da;--accent:#2a78d6}
@media (prefers-color-scheme: dark){:root{--fg:#e6e4df;--muted:#a3a19b;--bg:#161615;--rule:#34332f;--accent:#6aa6ee}
 figure img, p img{background:#fff;border-radius:6px}}
body{margin:0;background:var(--bg);color:var(--fg);font:18px/1.6 Georgia,'Times New Roman',serif}
main{max-width:46rem;margin:0 auto;padding:2.5rem 1rem 5rem}
h1{font:700 2rem/1.2 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:0 0 1rem}
h2,h3{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;line-height:1.25;margin:2.4rem 0 .6rem}
h2{font-size:1.45rem;border-top:1px solid var(--rule);padding-top:1.6rem} h3{font-size:1.12rem}
a{color:var(--accent)} code{font-size:.88em} blockquote{margin:1.2rem 0;padding:.2rem 1rem;border-left:3px solid var(--rule);color:var(--fg);font-size:.95em}
figure{margin:1.8rem 0 .4rem} figure img, p img{max-width:100%;height:auto;display:block;margin:0 auto}
.caption{color:var(--muted);font-size:.9rem;line-height:1.45;margin:.2rem 0 1.8rem}
.topline{font:.85rem/1.4 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;color:var(--muted);margin:0 0 1.6rem}
.topline a{color:var(--muted)}
table{border-collapse:collapse;font:.85rem/1.4 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:1.2rem 0;display:block;overflow-x:auto}
th,td{border-bottom:1px solid var(--rule);padding:.4rem .6rem;text-align:left;vertical-align:top}
details{border:1px solid var(--rule);border-radius:6px;padding:.5rem .9rem;margin:1rem 0;font-size:.92em}
summary{cursor:pointer;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
"""


def head(title, description):
    """The page head: the title, and for a site the description a search engine or a link preview shows."""
    meta = ""
    if TARGET:
        d = html.escape(description, quote=True)
        meta = (f'<meta name="description" content="{d}"><meta property="og:title" content="{html.escape(title, quote=True)}">'
                f'<meta property="og:description" content="{d}"><meta property="og:type" content="article">')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">{meta}'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head>')


def topline(src):
    """For a site: a link back to the hosting page, the code, and from an appendix page, the post."""
    if not TARGET:
        return ""
    links = []
    if TARGET["back"]:
        links.append(f'<a href="{TARGET["back"][0]}">{html.escape(TARGET["back"][1])}</a>')
    if src != POST:
        links.append(f'<a href="{os.path.relpath(out_path(POST), out_path(src).parent)}">the post</a>')
    links.append(f'<a href="{TARGET["repo"]}">code on GitHub</a>')
    return '<p class="topline">' + " · ".join(links) + "</p>"


def page_title(text, fallback):
    """The text of the first heading, without Markdown emphasis."""
    first = re.search(r"^# (.+)$", text, re.M)
    return re.sub(r"[*_`]", "", first.group(1)).strip() if first else fallback


def first_paragraph(text):
    """The first paragraph after the heading, as plain text, cut to about 300 characters."""
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("#", "<", "!", "|"))]
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(paragraphs[0].split())) if paragraphs else ""
    plain = re.sub(r"[*_`]", "", plain)
    return plain if len(plain) <= 300 else plain[:297].rsplit(" ", 1)[0] + "..."


def render(src, title):
    source = src.read_text(encoding="utf-8")
    if TARGET:
        title = page_title(source, title)
    text = rewrite(source, src)
    # Markdown inside <details> is only parsed when the block is marked for it (preview-only change).
    text = text.replace("<details>", '<details markdown="1">')
    body = markdown.markdown(text, extensions=["tables", "md_in_html", "toc"])
    # A caption is the italic paragraph that directly follows a figure.
    body = re.sub(r"(</figure>)\s*<p><em>(Figure [A0-9]+\..*?)</em></p>",
                  r'\1<p class="caption">\2</p>', body, flags=re.S)
    body = re.sub(r"<p>(<summary>.*?</summary>)</p>", r"\1", body, flags=re.S)
    page = f'{head(title, first_paragraph(source))}<body><main>{topline(src)}{body}</main></body></html>'

    out = out_path(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out, len(page) // 1024


def main(argv=None):
    global TARGET
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--site", type=Path, help="write a static site into this folder instead of the local preview")
    ap.add_argument("--repo-url", help="the repository on GitHub; needed with --site")
    ap.add_argument("--back-url", help="with --site: a link back to the page that hosts the post")
    ap.add_argument("--back-text", default="home", help="the text of that link")
    args = ap.parse_args(argv)
    if args.site and not args.repo_url:
        ap.error("--site needs --repo-url")
    if args.site:
        TARGET = {"dir": args.site.resolve(), "repo": args.repo_url,
                  "back": (args.back_url, args.back_text) if args.back_url else None}
    for src in [POST] + DOCS:
        out, size = render(src, "Findings draft" if src == POST else f"Findings draft, {src.stem}")
        print("written", out, size, "kB")


if __name__ == "__main__":
    main()
