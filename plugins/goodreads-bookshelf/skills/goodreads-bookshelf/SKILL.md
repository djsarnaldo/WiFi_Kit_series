---
name: goodreads-bookshelf
description: Builds and updates a graphical bookshelf from a Goodreads library export (CSV) - read books on the top shelf, reading suggestions on the shelf below, and clicking a book opens it with its synopsis. Use when the user mentions Goodreads, their bookshelf ("estante"), books they have read, or asks for book suggestions/recommendations ("sugestões de livros", "o que devo ler a seguir"), or wants to import a new Goodreads export.
---

# Estante Goodreads

Transforma a exportação do Goodreads numa estante gráfica (HTML autónomo) e mantém
sugestões de leitura personalizadas. Responde ao utilizador em português (pt-PT).

## Ficheiros

- Script: `${CLAUDE_PLUGIN_ROOT}/scripts/build_shelf.py` (só biblioteca padrão de Python 3)
- Modelo gráfico: `${CLAUDE_PLUGIN_ROOT}/templates/shelf.html`
- Pasta de dados do utilizador (por omissão `bookshelf/` na raiz do projeto):
  - `goodreads_library_export.csv` — exportação mais recente
  - `library.json` — gerado pelo `import`; guarda as sinopses já obtidas entre importações
  - `suggestions.json` — sugestões (escritas por ti)
  - `CONTEXT.md` — **contexto persistente**: lê-o sempre no início e atualiza-o no fim
  - `estante.html` — resultado final

Se `${CLAUDE_PLUGIN_ROOT}` não estiver definido, o plugin está em `plugins/goodreads-bookshelf/`.

## Fluxo

1. **Ler contexto.** Abre `bookshelf/CONTEXT.md` (preferências, livros rejeitados, histórico).
2. **Importar** (se houver CSV novo). Se o utilizador não tiver exportação, explica:
   Goodreads → *My Books* → *Import and export* (goodreads.com/review/import) → *Export Library*,
   e guardar o ficheiro em `bookshelf/goodreads_library_export.csv`.
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_shelf.py import --csv bookshelf/goodreads_library_export.csv --dir bookshelf --enrich
   ```
   `--enrich` procura sinopses e capas na Google Books e na Open Library. Se a rede falhar ou
   houver limite de pedidos, continua sem ele: escreves tu as sinopses (passo 4).
3. **Perfil.** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_shelf.py profile --dir bookshelf`
   mostra favoritos, autores, prateleiras, lista *to-read* e sugestões já feitas.
4. **Sinopses em falta.** Para livros de `library.json` com `synopsis` vazio, escreve uma
   sinopse original em português, 2 a 4 frases, sem spoilers do final, em parágrafos separados
   por `\n`. Edita o JSON com um pequeno script Python (não reescrevas o ficheiro à mão).
5. **Sugestões.** Escreve/atualiza `bookshelf/suggestions.json` (lista de objetos):
   ```json
   {"title": "Memorial do Convento", "author": "José Saramago", "year": 1982, "pages": 352,
    "genre": "Romance histórico",
    "reason": "Deste 5★ a Ensaio sobre a Cegueira; ...",
    "synopsis": "Parágrafo 1.\nParágrafo 2."}
   ```
   Regras: 8 a 12 sugestões; nunca um livro já lido nem um já sugerido/rejeitado em `CONTEXT.md`;
   `reason` cita livros concretos do utilizador e a nota que lhes deu; varia entre continuar
   autores favoritos e descobrir autores novos; usa títulos das edições portuguesas quando existem;
   só livros reais, com autor e ano corretos. Os livros da lista *to-read* do Goodreads entram
   automaticamente na prateleira de baixo (marcador claro), não os repitas.
6. **Gerar a estante.**
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_shelf.py render --dir bookshelf
   ```
   Indica o caminho de `bookshelf/estante.html` (abre num navegador; capas remotas carregam aí).
   Se o utilizador quiser ver/partilhar a estante no claude.ai e houver ferramenta de artefactos,
   publica o HTML gerado como artefacto (as capas remotas não carregam lá; as capas desenhadas sim).
7. **Atualizar `CONTEXT.md`.** Mantém as secções: *Perfil* (resumo em 3-5 linhas),
   *Preferências e pedidos*, *Rejeitados / não sugerir*, *Histórico* (data, nº de lidos,
   sugestões feitas). Regista feedback do utilizador ("já li", "não me interessa", "mais curtos").

## Pedidos comuns

- "Já li X" / "não quero X" → tira X de `suggestions.json`, regista em `CONTEXT.md`, propõe
  substituto e volta a gerar.
- "Mais sugestões de <género>" → acrescenta, sem repetir, e volta a gerar.
- Nova exportação → `import` (as sinopses antigas mantêm-se), revê sugestões que entretanto
  foram lidas (o `render` já as esconde) e substitui-as.
