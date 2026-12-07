%% =====================================================================
%% unireport.cls -- unified layout for university reports
%% Usage:  \documentclass[<options>]{unireport}
%%
%% Options:
%%   titlepage   full separate title page (default: compact header block)
%%   polish      Polish language (labels, date, hyphenation, decimal comma)
%%   draft       marks the document as DRAFT in the header
%%
%% Engine: LuaLaTeX recommended (needed for automatic Polish line-end
%% rule); pdfLaTeX and XeLaTeX also work.
%% =====================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{unireport}[2026/10/16 v1.0 Unified university report]

% ---------- Options ---------------------------------------------------
\newif\if@urtitlepage \@urtitlepagefalse
\newif\if@urpolish    \@urpolishfalse
\newif\if@urdraft     \@urdraftfalse
\DeclareOption{titlepage}{\@urtitlepagetrue}
\DeclareOption{polish}{\@urpolishtrue}
\DeclareOption{draft}{\@urdrafttrue}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
\ProcessOptions\relax
\LoadClass[11pt,a4paper]{article}

% ---------- Encoding, language, fonts --------------------------------
\RequirePackage{iftex}
\ifPDFTeX
  \RequirePackage[T1]{fontenc}
  \RequirePackage[utf8]{inputenc}
  \IfFileExists{lmodern.sty}{\RequirePackage{lmodern}}{}
\else
  \RequirePackage{fontspec}
\fi
\if@urpolish
  % Use babel-polish if installed, otherwise babel's built-in Polish locale
  \IfFileExists{polish.ldf}
    {\RequirePackage[polish]{babel}}
    {\RequirePackage{babel}\babelprovide[import,main]{polish}}
  \addto\captionspolish{\renewcommand{\tablename}{Tabela}}
  % Polish typesetting: no one-letter words (a, i, o, u, w, z) at line end.
  % Automatic under LuaLaTeX; under pdfLaTeX type them with a tie: w~tabeli
  \ifLuaTeX
    \directlua{
        local GLYPH, GLUE = node.id("glyph"), node.id("glue")
        local KERN, DISC = node.id("kern"), node.id("disc")
        local single = {[97]=true, [105]=true, [111]=true, [117]=true,
                        [119]=true, [122]=true, [65]=true, [73]=true,
                        [79]=true, [85]=true, [87]=true, [90]=true}
        local function ur_nobreak(head)
          for n in node.traverse_id(GLYPH, head) do
            local p, x = n.prev, n.next
            if single[n.char] and x and x.id == GLUE
               and (p == nil or not (p.id == GLYPH or p.id == KERN
                                     or p.id == DISC)) then
              local pen = node.new("penalty")
              pen.penalty = 10000
              head = node.insert_before(head, x, pen)
            end
          end
          return head
        end
        luatexbase.add_to_callback("pre_linebreak_filter", ur_nobreak,
                                   "unireport.nobreak")
      }
  \else
    \ClassWarningNoLine{unireport}{Compile with LuaLaTeX to keep one-letter
      words\MessageBreak (w, z, i, ...) off line ends automatically}
  \fi
\else
  \RequirePackage[english]{babel}
\fi
\RequirePackage{microtype}

% ---------- Page geometry & spacing ----------------------------------
\RequirePackage[a4paper,top=2.5cm,bottom=2.5cm,left=2.5cm,right=2.5cm,
                headheight=30pt]{geometry}
\RequirePackage{setspace}
\onehalfspacing
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.6em}
\setlength{\emergencystretch}{1.5em} % avoids overfull lines (esp. Polish ties)

% ---------- Colours ---------------------------------------------------
\RequirePackage[table]{xcolor}
\definecolor{urprimary}{HTML}{06356D}   % PK navy (from logo) -- change once -> all reports follow
\definecolor{uraccent}{HTML}{64A028}    % WIiM green (from logo)
\definecolor{urgray}{HTML}{6B6B6B}

% ---------- Common packages ------------------------------------------
\RequirePackage{amsmath,amssymb}
\RequirePackage{graphicx}
\RequirePackage{booktabs}
\RequirePackage{siunitx}
\if@urpolish\sisetup{output-decimal-marker={,}}\fi
\RequirePackage{enumitem}
\setlist{itemsep=0.2em,topsep=0.3em}
\RequirePackage[font=small,labelfont={bf,color=urprimary}]{caption}
\RequirePackage{float}
\RequirePackage{lastpage}
\RequirePackage[numbers,sort&compress]{natbib}
\graphicspath{{figures/}{./}}

% ---------- Code listings --------------------------------------------
\RequirePackage{listings}
\lstset{
  basicstyle=\ttfamily\small,
  keywordstyle=\color{urprimary}\bfseries,
  commentstyle=\color{urgray}\itshape,
  stringstyle=\color{teal},
  numbers=left, numberstyle=\tiny\color{urgray},
  frame=single, rulecolor=\color{urgray!50},
  breaklines=true, showstringspaces=false, tabsize=4,
  captionpos=b,
  extendedchars=true,
}
% Polish characters in code
% (^^00 below must not be an invalid character when pdfLaTeX skips that branch)
\edef\ur@catzero{\the\catcode0}
\catcode0=12
\ifPDFTeX
  % pdfLaTeX: listings can't handle multi-byte UTF-8, map each letter
  \lstset{
    literate={ą}{{\k{a}}}1 {ć}{{\'c}}1 {ę}{{\k{e}}}1 {ł}{{\l}}1 {ń}{{\'n}}1
             {ó}{{\'o}}1 {ś}{{\'s}}1 {ź}{{\'z}}1 {ż}{{\.z}}1
             {Ą}{{\k{A}}}1 {Ć}{{\'C}}1 {Ę}{{\k{E}}}1 {Ł}{{\L}}1 {Ń}{{\'N}}1
             {Ó}{{\'O}}1 {Ś}{{\'S}}1 {Ź}{{\'Z}}1 {Ż}{{\.Z}}1
  }
\else
  % LuaLaTeX/XeLaTeX: each letter is one character above 255, which listings
  % doesn't know (literate never fires) and prints ahead of the buffered word
  % ("udziałów" -> "łudziaów"). Register the letters as listings letters.
  \lst@InputCatcodes
  \def\lst@DefEC{\lst@CCECUse\lst@ProcessLetter
    ąćęłńóśźżĄĆĘŁŃÓŚŹŻ^^00}
  \lst@RestoreCatcodes
\fi
\catcode0=\ur@catzero\relax

% ---------- Section headings -----------------------------------------
\RequirePackage{titlesec}
% Heading text + rule in one box, so the rule never ends up on the next page
\newcommand{\ur@secbox}[1]{%
  \parbox[t]{\linewidth}{\raggedright #1\par\vspace{0.2em}%
    {\color{urprimary}\titlerule[0.6pt]}}}
\newcommand{\ur@numsecbox}[1]{\ur@secbox{\thesection.\hspace{0.6em}#1}}
\titleformat{\section}[block]
  {\Large\bfseries\color{urprimary}}{}{0pt}{\ur@numsecbox}
\titleformat{name=\section,numberless}[block]
  {\Large\bfseries\color{urprimary}}{}{0pt}{\ur@secbox}
\titleformat{\subsection}
  {\large\bfseries\color{urprimary}}{\thesubsection.}{0.5em}{}
\titleformat{\subsubsection}
  {\normalsize\bfseries}{\thesubsubsection.}{0.5em}{}
\titlespacing*{\section}{0pt}{1.4em}{0.8em}
\titlespacing*{\subsection}{0pt}{1.1em}{0.5em}

% ---------- Metadata commands ----------------------------------------
\def\@university{University}
\def\@faculty{}
\def\@course{}
\def\@reportno{}
\def\@studentid{}
% Default logo by language: figures/logo_pl.* with [polish], else figures/logo_en.*
% (first found of .pdf, .png, .jpg, .jpeg). Override with \logo{file}, disable with \logo{}.
\def\@logo{}
\if@urpolish\def\ur@logobase{logo_pl}\else\def\ur@logobase{logo_en}\fi
\@for\ur@ext:=jpeg,jpg,png,pdf\do{%
  \IfFileExists{figures/\ur@logobase.\ur@ext}%
    {\xdef\@logo{\ur@logobase.\ur@ext}}{}}
\newcommand{\university}[1]{\def\@university{#1}}
\newcommand{\faculty}[1]{\def\@faculty{#1}}
\newcommand{\course}[1]{\def\@course{#1}}
\newcommand{\reportno}[1]{\def\@reportno{#1}}
\newcommand{\studentid}[1]{\def\@studentid{#1}}
\newcommand{\logo}[1]{\def\@logo{#1}}

% Labels (localised)
\if@urpolish
  \newcommand{\ur@lreport}{Raport}
  \newcommand{\ur@lauthor}{Autor}
  \newcommand{\ur@lstudentid}{Nr albumu}
  \newcommand{\ur@ldate}{Data}
  \newcommand{\ur@lcourse}{Przedmiot}
  \newcommand{\ur@lpage}{Strona}
  \newcommand{\ur@lof}{z}
  \newcommand{\ur@ldraft}{SZKIC}
\else
  \newcommand{\ur@lreport}{Report}
  \newcommand{\ur@lauthor}{Author}
  \newcommand{\ur@lstudentid}{Student ID}
  \newcommand{\ur@ldate}{Date}
  \newcommand{\ur@lcourse}{Course}
  \newcommand{\ur@lpage}{Page}
  \newcommand{\ur@lof}{of}
  \newcommand{\ur@ldraft}{DRAFT}
\fi

\newcommand{\ur@reportlabel}{%
  \ur@lreport\ifx\@reportno\@empty\else\ \#\@reportno\fi}

% ---------- Header & footer ------------------------------------------
\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\headrule}{\hbox to\headwidth{\color{urprimary}\leaders\hrule height \headrulewidth\hfill}}
\fancyhead[L]{\ifx\@logo\@empty\small\color{urgray}\@course
  \else\raisebox{-0.15\height}{\includegraphics[height=0.6cm]{\@logo}}\fi}
\fancyhead[R]{\small\color{urgray}\if@urdraft\textbf{\color{red}\ur@ldraft}\quad\fi
  \ifx\@logo\@empty\else\ifx\@course\@empty\else\@course\ \textbullet\ \fi\fi
  \ur@reportlabel}
\fancyfoot[L]{\small\color{urgray}\@author}
\fancyfoot[C]{\small\color{urgray}\@date}
\fancyfoot[R]{\small\color{urgray}\ur@lpage\ \thepage\ \ur@lof\ \pageref*{LastPage}}
% First page: logo is already in the title block, so header shows no logo
\fancypagestyle{urfirst}{%
  \fancyhead{}%
  \renewcommand{\headrulewidth}{0pt}%
  \renewcommand{\headrule}{}}
\fancypagestyle{plain}{} % other "plain" pages use the main style

% ---------- Title: compact header block (default) --------------------
\newcommand{\ur@metarow}[2]{%
  \ifx#2\@empty\else\textbf{#1:} & #2 \\ \fi}

\newcommand{\ur@compacttitle}{%
  \begingroup
  \setlength{\parskip}{0pt}%
  \ifx\@logo\@empty
    \noindent{\small\color{urgray}\MakeUppercase{\@university}%
      \ifx\@faculty\@empty\else\ \textbullet\ \@faculty\fi}\par\vspace{0.3em}%
  \else
    \thispagestyle{urfirst}%
    \noindent\includegraphics[height=1.9cm]{\@logo}\par\vspace{0.6em}%
    {\color{uraccent}\hrule height 1.2pt}\vspace{0.9em}%
  \fi
  \noindent{\LARGE\bfseries\color{urprimary}\@title}\par
  \vspace{0.8em}
  {\color{urprimary}\hrule height 1pt}\vspace{0.5em}
  \noindent\begin{tabular}{@{}ll@{}}
    \ur@metarow{\ur@lauthor}{\@author}
    \ur@metarow{\ur@lstudentid}{\@studentid}
    \ur@metarow{\ur@lcourse}{\@course}
    \textbf{\ur@ldate:} & \@date \\
  \end{tabular}\par\vspace{0.4em}
  {\color{urprimary}\hrule height 0.4pt}\vspace{1em}
  \endgroup}

% ---------- Title: full title page (option) --------------------------
\newcommand{\ur@fulltitle}{%
  \begin{titlepage}\centering
    \ifx\@logo\@empty % no logo -> print university / faculty as text
      {\Large\scshape \@university\par}
      \ifx\@faculty\@empty\else{\large \@faculty\par}\fi
      \vspace{2.5cm}%
    \else
      \includegraphics[width=0.85\textwidth]{\@logo}\par
      \vspace{0.5cm}{\color{uraccent}\rule{\textwidth}{1.2pt}\par}\vspace{3cm}%
    \fi
    {\color{urprimary}\rule{\textwidth}{1pt}\par}\vspace{0.4cm}
    {\huge\bfseries\color{urprimary}\@title\par}\vspace{0.3cm}
    {\color{urprimary}\rule{\textwidth}{1pt}\par}
    \vspace{2cm}
    \begin{tabular}{rl}
      \ur@metarow{\ur@lauthor}{\@author}
      \ur@metarow{\ur@lstudentid}{\@studentid}
      \ur@metarow{\ur@lcourse}{\@course}
    \end{tabular}
    \vfill
    {\large \@date\par}
  \end{titlepage}}

\renewcommand{\maketitle}{%
  \if@urtitlepage\ur@fulltitle\else\ur@compacttitle\fi}

% ---------- Handy environments ---------------------------------------
\newsavebox{\ur@sumbox}
\newenvironment{summary}%
  {\par\medskip\noindent
   \begin{lrbox}{\ur@sumbox}%
   \begin{minipage}{\dimexpr\linewidth-2\fboxsep\relax}%
   \setlength{\parskip}{0.4em}%
   \textbf{\color{urprimary}\if@urpolish Podsumowanie\else Summary\fi}\par}%
  {\end{minipage}\end{lrbox}%
   \colorbox{urprimary!8}{\usebox{\ur@sumbox}}\par\medskip}

% ---------- Hyperlinks (load last) -----------------------------------
\RequirePackage[hidelinks,unicode]{hyperref}
\RequirePackage[capitalise,noabbrev]{cleveref}
\if@urpolish % cleveref has no Polish names built in
  \Crefname{section}{Rozdział}{Rozdziały}
  \Crefname{subsection}{Podrozdział}{Podrozdziały}
  \Crefname{subsubsection}{Podrozdział}{Podrozdziały}
  \Crefname{figure}{Rysunek}{Rysunki}
  \Crefname{table}{Tabela}{Tabele}
  \Crefname{equation}{Wzór}{Wzory}
  \Crefname{lstlisting}{Listing}{Listingi}
  \Crefname{enumi}{Punkt}{Punkty}
  \Crefname{page}{Strona}{Strony}
  \def\crefpairconjunction{ i }
  \def\crefmiddleconjunction{, }
  \def\creflastconjunction{ i }
  \def\crefrangeconjunction{--}
\fi
\AtBeginDocument{\hypersetup{pdftitle={\@title},pdfauthor={\@author}}}

\endinput
