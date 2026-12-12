# goodreads-bookshelf

Plugin Claude Code que transforma a exportação do Goodreads numa estante gráfica:
prateleira de cima com os livros lidos, prateleira de baixo com sugestões (e a tua
lista *to-read*). Ao clicar numa lombada, o livro abre-se com a sinopse, a tua nota
e, nas sugestões, o porquê.

## Instalação

Neste repositório já está ativo via `.claude/settings.json` (marketplace local
`estante-local`). Noutro projeto:

```
/plugin marketplace add djsarnaldo/WiFi_Kit_series
/plugin install goodreads-bookshelf@estante-local
```

## Uso

1. Goodreads → My Books → Import and export → **Export Library**.
2. Guarda o CSV em `bookshelf/goodreads_library_export.csv`.
3. No Claude Code: `/estante` (ou "atualiza a minha estante de livros").
4. Abre `bookshelf/estante.html`.

Sem Claude, só o script:

```
python3 plugins/goodreads-bookshelf/scripts/build_shelf.py all --csv bookshelf/goodreads_library_export.csv --dir bookshelf --enrich
```

## Ficheiros de contexto (`bookshelf/`)

| Ficheiro | Quem escreve | Para quê |
|---|---|---|
| `CONTEXT.md` | Claude (e tu) | perfil, preferências, rejeitados, histórico |
| `library.json` | script | livros do Goodreads + sinopses (preservadas entre importações) |
| `suggestions.json` | Claude | sugestões com `reason` e `synopsis` |
| `estante.html` | script | a estante |

`bookshelf/exemplo/` tem uma estante de demonstração.
