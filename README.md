# quote-checked-extraction

Reads the website of an organisation with a language model and collects facts such as its address and opening hours.
The model has to quote the words behind every value. The program looks for that quote in the text of the page and rejects the value if it is not there.
If two pages disagree, the field gets no value and both candidates are listed.
It uses only the Python standard library.

## Example

Four invented pages of an invented bicycle workshop and hand-written model answers. No key, network or model is needed.

```
$ python run.py
address: 12 Sample Lane, 00000 Exampletown  [about, contact]
opening_hours: conflict
  - Monday to Friday, 10:00 to 17:00  [contact]
  - Monday to Friday, 9:00 to 18:00  [home]
ebike_repair: yes  [home, services]
pickup_service: missing
rejected: pickup_service on about, quote not in the page: "We collect your bike from your door."
```

One recorded answer contains a quote that is on no page, to show the rejection.

## How it works

```mermaid
flowchart LR
  A[HTML pages] --> B[to_text.py] --> C[model, one call per page] --> D[check.py] --> E[merge.py]
```

- `pages.py` downloads the home page and pages linked as contact, about or services, and respects `robots.txt`.
- `extract.py` and `prompt.md` hold the model call, the JSON schema and the rules.
- `check.py` compares quote and page text, ignoring upper/lower case and treating any run of whitespace as one space.

## With a real model

```
python run.py --live example.com
```

This needs the [Claude Code](https://claude.com/claude-code) command line tool, installed and signed in.
`extract.py` calls `claude -p` once per page with the model alias `sonnet`, a JSON schema, no tools and an empty working directory.
The page text is sent to Anthropic. Calls count against your plan or cost money.
This version was never run with a real model or a real website. The tests cover the redirect rule, but not the download or the model call.

## What the check does not show

The check only shows that the quoted words are in the text the program read.

It does not show that:

- the value follows from the quote (a model can quote a real sentence and draw a wrong conclusion),
- the sentence is about this organisation, or is still true,
- negations around the quote were read: "we repair e-bikes" is also inside "we no longer say we repair e-bikes",
- a missing value is really absent from the site.

## Limits

- A very short quote such as "yes" or "a" matches almost any page. There is no minimum length.
- Redirects to another site are refused. A redirect inside the site is followed without a second `robots.txt` check.
- Sites without working https are not downloaded unless you pass an `http://` address yourself.
- Text built by JavaScript is not read. Text inside `nav` and `form` elements is skipped.
- Values are compared as strings, so two spellings of the same address count as a conflict.
- Link detection is a simple pattern over English words.
- Page text is untrusted input and can contain instructions aimed at the model. The check does not prevent that.

## Tests

```
python -m unittest
```

## Use of AI

The code was written with AI coding assistants.

## Licence

MIT, see `LICENSE`.
