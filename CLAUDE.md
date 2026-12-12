# Notas para o Claude

Este repositório é o ambiente Arduino da Heltec (ESP32/ESP8266). Contém também o plugin
pessoal `plugins/goodreads-bookshelf` (estante de livros a partir do Goodreads):

- Comando `/estante` e skill `goodreads-bookshelf` (ativos via `.claude/settings.json`).
- Dados e contexto persistente em `bookshelf/`: ler `bookshelf/CONTEXT.md` antes de sugerir
  livros e atualizá-lo depois.
