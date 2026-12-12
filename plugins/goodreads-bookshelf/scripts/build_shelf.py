#!/usr/bin/env python3
"""Estante Goodreads: importa a exportação CSV do Goodreads e gera a estante em HTML.

Uso:
  build_shelf.py import  --csv goodreads_library_export.csv [--dir bookshelf] [--enrich]
  build_shelf.py profile [--dir bookshelf]          # resumo do perfil de leitura (para sugerir livros)
  build_shelf.py render  [--dir bookshelf] [--out bookshelf/estante.html]
  build_shelf.py all     --csv ... [--dir bookshelf] [--enrich]   # import + render

Ficheiros na pasta de dados (--dir):
  library.json      livros importados do Goodreads (gerado; preserva sinopses já obtidas)
  suggestions.json  sugestões (escritas pelo Claude através da skill; editável à mão)
  CONTEXT.md        contexto persistente: perfil, preferências, histórico de sugestões
  estante.html      a estante gráfica (gerada)
"""
import argparse, csv, json, re, sys, time, urllib.parse, urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "shelf.html"


def clean_isbn(v):
    return re.sub(r"[^0-9Xx]", "", v or "")


def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    books = []
    for r in rows:
        shelf = (r.get("Exclusive Shelf") or "").strip() or "read"
        books.append({
            "id": (r.get("Book Id") or "").strip(),
            "title": (r.get("Title") or "").strip(),
            "author": (r.get("Author") or "").strip(),
            "isbn": clean_isbn(r.get("ISBN13")) or clean_isbn(r.get("ISBN")),
            "my_rating": to_int(r.get("My Rating")) or 0,
            "avg_rating": to_float(r.get("Average Rating")),
            "pages": to_int(r.get("Number of Pages")),
            "year": to_int(r.get("Original Publication Year")) or to_int(r.get("Year Published")),
            "publisher": (r.get("Publisher") or "").strip(),
            "date_read": (r.get("Date Read") or "").strip(),
            "date_added": (r.get("Date Added") or "").strip(),
            "shelf": shelf,
            "shelves": [s.strip() for s in (r.get("Bookshelves") or "").split(",") if s.strip()],
            "review": (r.get("My Review") or "").strip(),
            "synopsis": "",
            "cover": "",
        })
    return books


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "goodreads-bookshelf/1.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.load(resp)


def google_books(book):
    """Sinopse e capa da Google Books API (sem chave)."""
    q = f"isbn:{book['isbn']}" if book["isbn"] else f"intitle:{book['title']} inauthor:{book['author']}"
    data = get_json("https://www.googleapis.com/books/v1/volumes?maxResults=1&q=" + urllib.parse.quote(q))
    info = ((data.get("items") or [{}])[0]).get("volumeInfo", {})
    desc = re.sub(r"<[^>]+>", "", info.get("description", "")).strip()
    cover = (info.get("imageLinks") or {}).get("thumbnail", "").replace("http://", "https://")
    return desc, cover


def open_library(book):
    """Sinopse e capa da Open Library (alternativa)."""
    q = urllib.parse.urlencode({"title": book["title"], "author": book["author"], "limit": 1})
    docs = get_json("https://openlibrary.org/search.json?" + q).get("docs") or []
    if not docs:
        return "", ""
    d = docs[0]
    cover = f"https://covers.openlibrary.org/b/id/{d['cover_i']}-M.jpg" if d.get("cover_i") else ""
    work = get_json(f"https://openlibrary.org{d['key']}.json") if d.get("key") else {}
    desc = work.get("description", "")
    desc = desc.get("value", "") if isinstance(desc, dict) else desc
    return re.sub(r"\s*\(\[source\].*$", "", desc, flags=re.S).strip(), cover


def enrich(book):
    desc, cover = "", ""
    for source in (google_books, open_library):
        try:
            d, c = source(book)
        except Exception as e:  # rede indisponível, limite de pedidos, etc.
            print(f"  ! {source.__name__}: {e}", file=sys.stderr)
            continue
        desc, cover = desc or d, cover or c
        if desc and cover:
            break
    time.sleep(0.4)
    return desc, cover


def cmd_import(a):
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    books = read_csv(a.csv)
    lib_path = d / "library.json"
    old = {}
    if lib_path.exists():
        old = {b["id"] or b["title"]: b for b in json.loads(lib_path.read_text(encoding="utf-8"))}
    for b in books:
        prev = old.get(b["id"] or b["title"])
        if prev:  # não perder sinopses/capas obtidas ou escritas antes
            b["synopsis"] = prev.get("synopsis", "")
            b["cover"] = prev.get("cover", "")
        if a.enrich and not b["synopsis"]:
            b["synopsis"], cover = enrich(b)
            b["cover"] = b["cover"] or cover
            print(f"  {'✓' if b['synopsis'] else '·'} {b['title']}")
    lib_path.write_text(json.dumps(books, ensure_ascii=False, indent=1), encoding="utf-8")
    c = Counter(b["shelf"] for b in books)
    print(f"library.json: {len(books)} livros ({', '.join(f'{k}: {v}' for k, v in c.items())})")
    missing = sum(1 for b in books if not b["synopsis"])
    if missing:
        print(f"{missing} sem sinopse (usa --enrich, ou pede ao Claude para as escrever).")


def load(d):
    d = Path(d)
    lib = json.loads((d / "library.json").read_text(encoding="utf-8")) if (d / "library.json").exists() else []
    sp = d / "suggestions.json"
    sug = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else []
    return lib, sug


def cmd_profile(a):
    lib, sug = load(a.dir)
    read = [b for b in lib if b["shelf"] == "read"]
    if not read:
        sys.exit("Sem livros lidos. Corre primeiro: build_shelf.py import --csv ...")
    print(f"# Perfil de leitura ({len(read)} lidos)\n")
    rated = [b for b in read if b["my_rating"]]
    if rated:
        print(f"Nota média dada: {sum(b['my_rating'] for b in rated)/len(rated):.2f}")
    print("\n## Favoritos (5★/4★)")
    for b in sorted(rated, key=lambda b: -b["my_rating"]):
        if b["my_rating"] >= 4:
            print(f"- {'★'*b['my_rating']} {b['title']} — {b['author']} ({b['year'] or '?'})")
    print("\n## Menos apreciados (≤2★)")
    for b in rated:
        if b["my_rating"] <= 2:
            print(f"- {b['title']} — {b['author']}")
    print("\n## Autores mais lidos")
    for au, n in Counter(b["author"] for b in read).most_common(10):
        print(f"- {au}: {n}")
    tags = Counter(s for b in lib for s in b["shelves"] if s not in ("read", "to-read", "currently-reading"))
    if tags:
        print("\n## Prateleiras pessoais")
        print(", ".join(f"{t} ({n})" for t, n in tags.most_common(15)))
    queue = [b for b in lib if b["shelf"] in ("to-read", "currently-reading")]
    if queue:
        print("\n## Na lista para ler / a ler")
        for b in queue:
            print(f"- [{b['shelf']}] {b['title']} — {b['author']}")
    if sug:
        print("\n## Já sugeridos (não repetir)")
        for s in sug:
            print(f"- {s['title']} — {s['author']}")


def cmd_render(a):
    lib, sug = load(a.dir)
    read = [b for b in lib if b["shelf"] == "read"]
    read.sort(key=lambda b: b["date_read"] or b["date_added"] or "", reverse=True)
    known = {(b["title"].lower(), b["author"].lower()) for b in read}
    queue = [b for b in lib if b["shelf"] in ("to-read", "currently-reading")]
    suggestions = [dict(s, kind="suggestion") for s in sug
                   if (s.get("title", "").lower(), s.get("author", "").lower()) not in known]
    sugg_titles = {s["title"].lower() for s in suggestions}
    for b in queue:  # livros da lista "to-read" também vão para a prateleira de baixo
        if b["title"].lower() not in sugg_titles:
            suggestions.append(dict(b, kind="queue"))
    data = {"read": read, "suggestions": suggestions, "generated": date.today().isoformat(),
            "sample": bool(getattr(a, "sample", False))}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__SHELF_DATA__", payload)
    out = Path(a.out or Path(a.dir) / "estante.html")
    out.write_text(html, encoding="utf-8")
    print(f"{out}: {len(read)} lidos, {len(suggestions)} sugestões")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    for name in ("import", "profile", "render", "all"):
        s = sp.add_parser(name)
        s.add_argument("--dir", default="bookshelf")
        if name in ("import", "all"):
            s.add_argument("--csv", required=True)
            s.add_argument("--enrich", action="store_true", help="obter sinopses/capas da Google Books")
        if name in ("render", "all"):
            s.add_argument("--out")
            s.add_argument("--sample", action="store_true", help="marcar a estante como dados de exemplo")
    a = p.parse_args()
    if a.cmd in ("import", "all"):
        cmd_import(a)
    if a.cmd == "profile":
        cmd_profile(a)
    if a.cmd in ("render", "all"):
        cmd_render(a)


if __name__ == "__main__":
    main()
