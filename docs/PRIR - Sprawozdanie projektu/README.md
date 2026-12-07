# unireport — university report template

LaTeX template for reports at Politechnika Krakowska, Wydział Informatyki i Matematyki.
One class file (`unireport.cls`) defines the layout; every report only contains its own content.

```
unireport/
├── unireport.cls      layout, colours, fonts, labels (EN/PL)
├── report-en.tex      English starter report
├── report-pl.tex      Polish starter report
├── latexmkrc          makes latexmk build with LuaLaTeX
└── figures/
    ├── logo_en.jpeg   English PK / WIiM logo (used by default)
    └── logo_pl.jpeg   Polish logo (used with the `polish` option)
```

## Starting a new report

1. Copy the whole `unireport/` folder and rename it, e.g. `XYZ – Report 1`.
2. Keep the `.tex` file for your language and delete the other one. Rename it to `Śliwiński Krzysztof - Sprawozdanie - Laboratorium N.tex`, where `N` is the lab number (e.g. `... - Laboratorium 2.tex`), so the built PDF gets the same name.
3. Fill in the metadata at the top of the file and replace the sample content.
4. Build with **LuaLaTeX** (see [Building](#building)).

For the next report in the same course, copy the previous report's folder, bump `\reportno{}` and replace the content.

**Overleaf:** zip the folder and upload it once (*New Project → Upload Project*), set *Menu → Compiler → LuaLaTeX*, then use *Menu → Copy Project* for every new report.

## Metadata

```latex
\documentclass[polish]{unireport}   % options below
\university{Politechnika Krakowska}
\faculty{Wydział Informatyki i Matematyki}
\course{XYZ}
\title{Report title}
\reportno{1}
\author{First Last}
\studentid{161239}   % numer albumu (Nr albumu / Student ID); omit to hide
\date{\today}
% \logo{other.png}   % different logo from figures/
% \logo{}            % no logo
```

The first page shows the logo, title, author, student ID (numer albumu), course and date. Following pages carry a small logo, `Course • Report #N` in the header, and author / date / `Page X of Y` in the footer.

## Class options

| Option      | Effect                                                                      |
|-------------|-----------------------------------------------------------------------------|
| *(none)*    | English, compact title block at the top of page 1                           |
| `polish`    | Polish logo, labels, date, hyphenation, decimal comma, Polish `\cref` names |
| `titlepage` | separate full title page instead of the compact block                       |
| `draft`     | red DRAFT / SZKIC marker in the header                                      |

Options combine: `\documentclass[polish,titlepage,draft]{unireport}`.

## What's available in the document

- **Summary box** — `\begin{summary} ... \end{summary}` (titled *Summary* / *Podsumowanie*).
- **Cross-references** — `\cref{tab:x}` → "Table 1" / "Tabela 1"; works for figures, tables, equations, listings, sections. In Polish, `\cref` always gives the nominative ("Tabela 1"), so use it as the subject ("Wyniki zawiera \cref{tab:x}") or write the case yourself: `w~tabeli~\ref{tab:x}`.
- **Units and numbers** — `\SI{9.81}{\meter\per\second\squared}`, `\num{1.23}` (siunitx; decimal comma in Polish).
- **Tables** — `booktabs` rules (`\toprule`, `\midrule`, `\bottomrule`); `[H]` placement via `float`.
- **Figures** — put files in `figures/` and use `\includegraphics{name}` (no path needed).
- **Code** — `\begin{lstlisting}[language=Python, caption={...}]`; Polish letters work inside code.
- **Bibliography** — create `references.bib`, cite with `\cite{key}`, and uncomment the two lines at the end of the starter file (`natbib`, numeric style).

## Page layout

Sections split across pages mid-content are hard to read, so lay out the pages deliberately:

- Start each top-level `\section` on a new page with `\clearpage` (the first section can follow the title block and summary on page 1).
- If a section is longer than a page, also put `\clearpage` before subsections, so each subsection (or group of short ones) sits on its own page instead of breaking mid-paragraph.
- Never split a table, figure, code listing or a short block like a worked calculation. Tables and figures use `[H]`. Wrap each listing in a minipage:
  ```latex
  \noindent\begin{minipage}{\linewidth}
  \begin{lstlisting}[language=Python, caption={...}]
  ...
  \end{lstlisting}
  \end{minipage}
  ```
  Don't use `float=H` on listings — it breaks the build with this class.
- Don't leave a heading at the bottom of a page with its content on the next one.
- If a section runs only a few lines past a page, tighten the wording (one-line list items, shorter sentences) so it fits, rather than leaving a fragment on the next page.
- Some empty space at the end of a page is fine; it's better than a split section.
- After building, look through every page for bad breaks (e.g. render them with `pdftoppm -r 40 -png report.pdf page`).

## Building

LuaLaTeX is recommended. It is required for the Polish rule that keeps one-letter words (*a, i, o, u, w, z*) off line ends; with pdfLaTeX the document still builds, the log shows a reminder, and you can add ties by hand (`w~tabeli`).

| Tool                         | What to do                                                        |
|------------------------------|-------------------------------------------------------------------|
| VS Code + LaTeX Workshop     | nothing — `% !TEX program = lualatex` at the top of the file      |
| latexmk (command line)       | `latexmk report-pl.tex` — `latexmkrc` selects LuaLaTeX            |
| Overleaf                     | *Menu → Compiler → LuaLaTeX* (once per project)                   |
| Manual                       | run `lualatex` twice so *Page X of Y* and references resolve      |

Requires a full TeX distribution (MacTeX / TeX Live) — all packages are standard.

## Changing the layout

All layout lives in `unireport.cls`. Copies of the class inside existing report folders keep their old look, so old reports don't change unexpectedly.

| What            | Where in `unireport.cls`                                                  |
|-----------------|---------------------------------------------------------------------------|
| Colours         | `\definecolor{urprimary}` (navy), `uraccent` (green), `urgray`            |
| Font            | `\RequirePackage{lmodern}` (pdfLaTeX); fontspec default (LuaLaTeX)        |
| Margins/spacing | `geometry` options, `\onehalfspacing`, `\parskip`                         |
| Headings        | `\titleformat{...}` block                                                 |
| Header/footer   | `\fancyhead` / `\fancyfoot` lines                                         |
| Labels          | `\ur@l...` commands in the *Labels (localised)* block                     |
| Default logo    | replace `figures/logo_en.*` / `logo_pl.*` (`.pdf` > `.png` > `.jpg` > `.jpeg`) |

## Troubleshooting

- **No logo** — `figures/logo_en.*` / `figures/logo_pl.*` must sit next to the `.tex` file.
- **`Page 1 of ??` or `??` references** — build once more.
- **Polish one-letter words at line ends** — you're building with pdfLaTeX; switch to LuaLaTeX.
- **Error on a special character in code** — only Polish letters are mapped in listings; replace symbols like `→` with ASCII (`->`).
- **Polish letters jump to the start of a word in code** (`udziałów` → `łudziaów`, LuaLaTeX) — the report folder has an old copy of `unireport.cls`; copy the *Code listings* block (or the whole class) from `reports/unireport/`.
