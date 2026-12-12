---
description: Importa a exportação do Goodreads, gera sugestões de leitura e abre a estante gráfica
argument-hint: "[caminho/para/goodreads_library_export.csv]"
---

Usa a skill `goodreads-bookshelf` para atualizar a estante.

Exportação indicada pelo utilizador (pode estar vazia): $ARGUMENTS

Segue o fluxo completo da skill: importar (se houver CSV novo), ler `bookshelf/CONTEXT.md`, gerar ou atualizar sugestões em `bookshelf/suggestions.json`, escrever sinopses em falta, gerar `bookshelf/estante.html` e atualizar `bookshelf/CONTEXT.md`.
