# Contributing

Bug reports, corrections to the translations and ideas are welcome as an issue, or
through the [contact form](https://machar.at/kontakt.html) if you have no GitHub
account. Please use the form for security problems, not a public issue.

This repository is a copy; the original is on another server. An accepted pull request
is applied there and shows up here with the next update, so GitHub will list it as
closed, not merged. For anything larger than a fix, please open an issue first.

Comments and developer notes are in German, English is fine for yours. How the parts
fit together and which files are generated: [doku/ENTWICKLUNG.md](doku/ENTWICKLUNG.md).
Run the tests before you send a change (the second one needs `node` and `esbuild` on
the PATH):

    python3 server/test_server.py
    python3 werkzeuge/test_ausgabe_bauen.py

Contributions are under the same [licenses](README.md#license) as the part they change.

## Use of AI

Say in every pull request where AI was involved, as a Machart statement
(https://machar.at/): one line in the description, or in each commit the trailer

    Machart: https://machar.at/zeige.html#<code>

"No AI" is a statement too. Submit only what you understand and stand
behind; we do not review anything marked "unchecked".
