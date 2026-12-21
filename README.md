# Machart

A badge that says how much AI is in a work, and where: idea, research, content and
polish, each from 0 (myself) to 3 (by AI), plus whether the result speaks for the
person who publishes it.

**[machar.at](https://machar.at)** makes one in a few clicks, as a badge, sentence,
link, QR code, Markdown or git trailer, in eight languages. No account. The whole
statement sits in the link after the `#`, so it can be read without a database and
without the site:

    https://machar.at/zeige.html#v1-a0333-d1-m0

It is a self-declaration, not proof, and it does not detect AI. "Machart" is German
for the way something is made.

## This project

[![Machart: Research, Content (text, code), Polish (translation): by AI; Idea: together with AI. Speaks for me.](machart-v1-a2333-d15-m1.svg)](https://machar.at/zeige.html#v1-a2333-d15-m1)

The idea, the design and the decisions came out of a conversation between a person and
an AI agent. The person contributed, for example, one colour and shape per area, the
rainbow order, the black legend and "know your human". The agent did the research,
wrote the code and the texts, and translated them.

## Use it

- **In your files and pages:** the [guide](https://machar.at/spec.html) shows how to
  write a statement into images, PDF, office documents, audio and video, and how to
  read it back.
- **In your open source project:** the guide has a paragraph on AI for your
  `CONTRIBUTING.md`.
- **From programs:** [JSON API](https://machar.at/api/v1/v1-a0333-d1-m0?lang=en) and
  schemas for JSON, XML and SQL.
- **From AI agents:** [llms.txt](https://machar.at/llms.txt), or MCP at
  `https://machar.at/mcp`. Agents have to ask before they say a work speaks for you.

## The code

A static site (`web/`) and a small service with counter, contact form, API and MCP
(`server/`, Python standard library). Comments and developer notes are in German; start
with [doku/ENTWICKLUNG.md](doku/ENTWICKLUNG.md); how to contribute:
[CONTRIBUTING.md](CONTRIBUTING.md).

    python3 server/test_server.py
    python3 werkzeuge/test_ausgabe_bauen.py

## License

- **Program code:** [GNU AGPL-3.0](LICENSE). If you run a changed version as a
  service, you have to publish your changes.
- **Badge, vocabulary and specification** (design, areas, levels, symbols, texts of the
  site, `web/llms.txt`, `web/spec.html`, `web/schema/`, `web/messpunkte.json`):
  [CC BY 4.0](LICENSE-CC-BY-4.0). Credit "Machart (machar.at)"; in a statement the word
  "Machart" or the link is enough.
- **Third-party parts** keep their licenses: QR library by Kazuhiko Arase (MIT), icons
  by Lucide (ISC), letters of the badge from Atkinson Hyperlegible Next (SIL OFL 1.1);
  texts in `web/vendor/`. Design rules in `.claude/skills/machart-ui/` after No Slop UI
  by Leo Stehlik (MIT).
- The name "Machart" is not licensed.
