# Prompt: adicionar a estante Goodreads ao Dashboard Casa (ESP32)

Copia tudo a partir da linha abaixo para uma nova conversa do Claude Code, aberta na pasta do
projeto do dashboard (`Dashboard_Casa_handoff`).

---

Quero adicionar ao meu projeto **Dashboard Casa (ESP32)**, na pasta onde estás, uma funcionalidade
nova: uma **estante de livros** com os livros que li e sugestões de leitura, a partir da minha
exportação do Goodreads. Já existe e funciona como plugin do Claude Code; falta integrá-la no
dashboard. Responde-me em português (pt-PT).

## O que já existe (fonte)

Repositório GitHub `djsarnaldo/WiFi_Kit_series`, ramo `claude/nifty-darwin-ofnuto`:

```
git clone -b claude/nifty-darwin-ofnuto --depth 1 https://github.com/djsarnaldo/WiFi_Kit_series /tmp/estante-src
```

Só interessam estas partes (o resto do repo é o ambiente Arduino da Heltec, ignora-o):

- `plugins/goodreads-bookshelf/scripts/build_shelf.py` — Python 3, só biblioteca padrão.
  - `import --csv goodreads_library_export.csv --dir <pasta> [--enrich]` → `library.json`
    (`--enrich` vai buscar sinopses/capas à Google Books e Open Library; mantém as sinopses
    que já existiam quando se volta a importar)
  - `profile --dir <pasta>` → resumo do perfil de leitura (para gerar sugestões)
  - `render --dir <pasta> [--out ficheiro.html]` → HTML autónomo da estante
- `plugins/goodreads-bookshelf/templates/shelf.html` — modelo da estante (~17 KB). Os dados
  entram no lugar de `__SHELF_DATA__` (JSON `{read:[...], suggestions:[...], generated, sample}`).
- `plugins/goodreads-bookshelf/skills/goodreads-bookshelf/SKILL.md` — fluxo completo e
  formato de `suggestions.json` (title, author, year, pages, genre, reason, synopsis).
- `bookshelf/exemplo/` — dados de exemplo (CSV, library.json, suggestions.json, estante.html).
- `bookshelf/CONTEXT.md` — contexto persistente (perfil, preferências, livros rejeitados,
  histórico de sugestões). Lê-o antes de sugerir livros e atualiza-o depois.

Como funciona a estante: prateleira de cima com os livros **lidos** (lombadas coloridas, nota em
pontos dourados), prateleira de baixo com as **sugestões** (marcador dourado) e os livros da
lista *to-read* (marcador claro). Ao clicar numa lombada, o livro **abre-se com a sinopse**:
página da esquerda com os dados, a nota e "porque te pode interessar", página da direita com a
sinopse. Navegação com ← → e Esc, pesquisa por título/autor, e no telemóvel abre como uma só
página. HTML gerado com 12 lidos e 10 sugestões: ~31 KB (~12 KB em gzip).

## O que quero

1. **Primeiro lê o projeto do dashboard** e explica-me em poucas linhas como está feito: placa e
   framework (Arduino/PlatformIO/ESP-IDF), como serve as páginas (LittleFS/SPIFFS, cartão SD,
   HTML embebido no firmware, ESPAsyncWebServer…), como está organizada a navegação
   (separadores/menu), a partição e o espaço livre. Lê também a documentação de handoff que lá
   existir.
2. Propõe a forma de integrar e espera pelo meu ok antes de mexer em ficheiros. Pontos a decidir:
   - **Onde vivem os dados:** o ESP32 não corre Python. A estante deve ser gerada no computador
     (`build_shelf.py render`) e enviada para o ESP32 (upload do sistema de ficheiros, cartão SD,
     ou um endpoint de upload no dashboard). Alternativa: o ESP32 serve o `shelf.html` e um
     `books.json` separado, e a página faz `fetch('/books.json')`, para atualizar os livros sem
     regenerar o HTML. Recomenda uma destas opções.
   - **Navegação:** a estante como separador/página nova do dashboard, com o mesmo cabeçalho/menu
     e o estilo do dashboard quando fizer sentido (a estante tem o seu visual de madeira; mantém-no
     dentro da página).
   - **Sem internet:** a estante carrega as fontes do Google Fonts e as capas de URLs externos. Na
     rede local sem internet isso tem de falhar sem estragar nada (os fallbacks Georgia/serif e as
     capas desenhadas já existem). Confirma.
   - **Memória/tamanho:** serve com gzip se o servidor o suportar (`Content-Encoding: gzip`);
     verifica se cabe na partição; com centenas de livros, o JSON pode crescer (~1 KB por livro
     com sinopse).
3. Implementa, compila (`pio run` ou o equivalente do projeto) e diz-me como testar: o URL no
   dashboard e o passo para atualizar a estante quando fizer uma nova exportação do Goodreads.
4. Acrescenta ao projeto um comando ou script para atualizar a estante de uma vez (importar o CSV
   → sugestões → render → enviar para o ESP32) e documenta-o no README/handoff do dashboard.
5. Mantém o contexto: copia `bookshelf/CONTEXT.md` para o projeto do dashboard (ou aponta para
   ele) e regista no `CLAUDE.md` do dashboard onde estão a estante, os dados e o fluxo de
   atualização.

Não faças commits nem push sem me perguntar.
