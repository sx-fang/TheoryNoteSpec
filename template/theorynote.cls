%% TheoryNoteSpec. The public commands are illustrated in theory_note_template.tex.
\NeedsTeXFormat{LaTeX2e}[2022-11-01]
\ProvidesClass{theorynote}[2026/12/29 v1.0-preview Theory notes]
\LoadClass[10pt,a4paper]{article}
% Omit build times, file-derived identifiers and engine banner from shared examples.
\ifdefined\pdfinfoomitdate\pdfinfoomitdate=1\relax\fi
\ifdefined\pdftrailerid\pdftrailerid{}\fi
\ifdefined\pdfsuppressptexinfo\pdfsuppressptexinfo=15\relax\fi
\RequirePackage[T1]{fontenc}
\RequirePackage{lmodern,amsmath,amssymb,amsthm,mathrsfs,mathtools,microtype}
\RequirePackage[margin=20mm,top=21mm,bottom=20mm,headheight=14pt,headsep=6mm]{geometry}
% pdfTeX notes require no external image conversion.
\newcommand{\DoNotLoadEpstopdf}{}
\RequirePackage[table,dvipsnames]{xcolor}
\RequirePackage{fancyhdr,needspace,longtable,etoolbox}
\RequirePackage{tcolorbox}
\tcbuselibrary{skins,breakable}
\RequirePackage[colorlinks=true,linkcolor=MidnightBlue,urlcolor=MidnightBlue,bookmarksnumbered=true,
  linktoc=all]{hyperref}
\RequirePackage{bookmark}
\bookmarksetup{open,openlevel=1}
\definecolor{noterule}{RGB}{105,122,137}
\setlength{\parindent}{0pt}
\setlength{\emergencystretch}{1em}
\raggedbottom
\pagestyle{fancy}
\fancyhf{}
\NewMarkClass{notechapter}
\renewcommand{\sectionmark}[1]{\InsertMark{notechapter}{#1}}
\fancyhead[L]{\small\FirstMark{notechapter}%
  \ifnum\pdfstrcmp{\FirstMark{notechapter}}{\LastMark{notechapter}}=0\relax
  \else\enspace/\enspace\LastMark{notechapter}\fi}
\fancyhead[R]{\small\thepage}
\renewcommand{\headrulewidth}{.4pt}
\setcounter{tocdepth}{2}
\renewcommand*{\toclevel@section}{1}
\renewcommand*{\toclevel@subsection}{2}
\renewcommand*{\l@section}[2]{\addvspace{.25em}\@dottedtocline{1}{1.5em}{1.6em}{\bfseries #1}{#2}}
\renewcommand*{\l@subsection}{\@dottedtocline{2}{3.1em}{2.4em}}
\renewcommand{\maketitle}{%
  \hypersetup{pdftitle={\@title}}\thispagestyle{empty}%
  \begingroup\centering\Large\bfseries\@title\par\endgroup
  \InsertMark{notechapter}{How to read this note}}
\newenvironment{sources}{%
  \InsertMark{notechapter}{Sources of definitions}%
  \setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.18}%
  \setlength{\LTpre}{0pt}\setlength{\LTpost}{4pt}%
  \setlength{\LTleft}{0pt}\setlength{\LTright}{0pt}%
  \begin{longtable}{@{\extracolsep{\fill}}llllrl@{}}
  \hline
  \textbf{Term}&\textbf{Notation}&\textbf{Source}&\textbf{Definition}&\textbf{Page}&\textbf{First use}\\
  \hline\endhead\hline\endfoot
}{\end{longtable}}
% Retain natural widths for short locators. Wrap long ones at word spaces.
\newcommand{\TNlocator}[1]{%
  \sbox\@tempboxa{#1}%
  \ifdim\wd\@tempboxa>.232\linewidth
    \parbox[t]{.232\linewidth}{\raggedright #1}%
  \else\usebox\@tempboxa\fi}
\newcommand{\Source}[7]{\phantomsection\label{src:#1}#2&#3&#4&\TNlocator{#5}&#6&\EntryRef{#7}\\}
\newcommand{\Term}[2]{\hyperref[src:#1]{\color{black}\text{#2}}}
\newcommand{\CClass}[4]{\hyperref[src:#1]{\color{black}\mathrm{C}^{#2}}(#3, #4)}
\newcommand{\Book}[2]{\par\smallskip{\small\raggedright\phantomsection\label{book:#1}%
  \textbf{#1}\quad #2\par}}

% Section ranges are written at the end of each zone, including the last one.
\newif\ifTNmain
\newcommand{\TNzone}{}
\newcommand{\TNmainrange}{}
\newcommand{\TNclose}{%
  \ifx\TNzone\@empty\else
    \par\nobreak\label{end:\TNzone}%
    \ifTNmain
      \ifnum\value{result}>1 \def\TNrange{1--\arabic{result}}\else\def\TNrange{1}\fi
      \protected@write\@auxout{}{\string\gdef\string\TNmainrange{\TNrange}}%
    \fi
    \TNmainfalse\let\TNzone\@empty
  \fi}
\AtEndDocument{\TNclose}
\DeclareRobustCommand{\TNcontents}[2]{%
  \par\addvspace{.65em}\noindent
  \hyperref[zone:#1]{\textbf{#2}}\hfill
  \hyperref[zone:#1]{\textbf{\pageref*{zone:#1}%
    \ifnum\getpagerefnumber{zone:#1}=\getpagerefnumber{end:#1}\relax
    \else--\pageref*{end:#1}\fi}}\par\nobreak}
\newcommand{\TNstart}[3]{%
  \def\TNzone{#1}\phantomsection\label{zone:#1}%
  \bookmark[level=0,dest=\@currentHref]{#2}%
  \addtocontents{toc}{\protect\TNcontents{#1}{#3}}%
  {\large\bfseries\color{noterule}#2\par}\nobreak}
\newcommand{\MainStatements}{%
  \par\addvspace{1.15em}\Needspace{10\baselineskip}%
  % Keep the front matter compact. Allow clearance for tall indices in
  % adjacent rows throughout the statements and proofs.
  \linespread{1.08}\selectfont
  \setlength{\lineskiplimit}{2pt}\setlength{\lineskip}{2pt}%
  \setlength{\abovedisplayskip}{4pt plus 1pt minus 1pt}%
  \setlength{\belowdisplayskip}{4pt plus 1pt minus 1pt}%
  \setlength{\abovedisplayshortskip}{3pt plus 1pt}%
  \setlength{\belowdisplayshortskip}{3pt plus 1pt}%
  \setlength{\jot}{5.5pt}\setlength{\parskip}{0pt}%
  \TNmaintrue
  \TNstart{main}{Main statements}{Main statements \TNmainrange\space with assumptions and definitions}}
\newcommand{\TNstopshort}{\ifdefined\StatementsOnly\expandafter\enddocument\fi}
\newcommand{\SupplementaryResults}{%
  \TNclose\TNstopshort\par\addvspace{1.15em}\Needspace{9.5\baselineskip}%
  \TNstart{extra}{Supplementary results}{Supplementary results}}
\newcommand{\Proofs}{%
  \TNclose\TNstopshort\clearpage
  \def\TNzone{proofs}\phantomsection\label{zone:proofs}%
  \bookmark[level=0,dest=\@currentHref]{Proofs}%
  \addtocontents{toc}{\protect\TNcontents{proofs}{Proofs}}%
  \refstepcounter{section}\section*{\thesection\quad Proofs}\sectionmark{Proofs}}
\newcommand{\MainProofs}{\subsection{Main results}}
\newcommand{\SupplementaryProofs}{\subsection{Supplementary results}}
\numberwithin{equation}{section}

% The frame extends into the margins. Text and labels keep their common origins.
\tcbset{noteframe/.style={enhanced,breakable,sharp corners,colback=white,
  frame hidden,borderline={.5pt}{0pt}{noterule},boxrule=.5pt,boxsep=0pt,
  left=2.3mm,right=2.3mm,top=3.5pt,bottom=3.5pt,before skip=3.6pt,after skip=3.6pt,
  pad before break*=4.5mm,pad after break=1.4mm,lines before break=4,oversize}}
\newcounter{logicentry}
\newcounter{parententry}
\newcounter{condition}[parententry]
\newcounter{result}
\newcounter{notestep}
\newcommand{\TNprefix}{A}
\renewcommand{\thelogicentry}{\TNprefix\arabic{logicentry}}
\renewcommand{\thecondition}{A\arabic{parententry}(\alph{condition})}
\renewcommand{\theHcondition}{\arabic{parententry}.\arabic{condition}}
\newcommand{\TNgroup}{}
\newcommand{\TNname}{}
\newcommand{\TNlabel}[2]{%
  \edef\@currentlabelname{#2}\label{tn:#1}}
\newcommand{\TNnumber}[3]{%
  \def\TNprefix{#1}\refstepcounter{logicentry}\TNlabel{#2}{#3}}
% Use normal leading directly below a title. Keep the extra gap between entries.
% Create their destinations in the first line, after any page break.
\newif\ifTNfirstmember
\newcommand{\TNentry}[2][]{\par
  \ifTNfirstmember\TNfirstmemberfalse\else
    \ifstrempty{#1}{\addvspace{.38\baselineskip}}{\vskip.38\baselineskip\relax}%
  \fi
  \noindent#1%
  \hangindent=\TNwidth\hangafter=1\relax\makebox[\TNwidth][l]{\textbf{#2}}}
\newlength{\TNwidth}
\setlength{\TNwidth}{3.8em}
\newlength{\TNmeasure}
\newcommand{\TNwiden}[1]{%
  \settowidth{\TNmeasure}{\textbf{#1}\enspace}%
  \ifdim\TNmeasure>\TNwidth\global\TNwidth=\TNmeasure\fi}
\AtEndDocument{\immediate\write\@auxout{\string\setlength{\string\TNwidth}{\the\TNwidth}}}
% In running text the label and keyword belong to the first row. A numbered
% display keeps its equation number centered beside the complete block.
\newcommand{\TNanchor}{t}
\newcommand{\ClauseBreak}{\\[3.5pt]}
% One level per nested continuation. Visible brackets alone delimit scope.
\newcommand{\LogicIndent}{\hspace{1em}}
\newcommand{\TNrows}[1]{\begin{lgathered}[\TNanchor]#1\end{lgathered}}
\newcommand{\TNaligned}[1]{\begin{aligned}[c]#1\end{aligned}}
\newcommand{\FormulaRows}[1]{\TNpunct\TNrows{#1}}
\newcommand{\TNinnerrows}[1]{\begin{lgathered}[t]#1\end{lgathered}}
\newlength{\TNpartwidth}
\newcommand{\TNparttarget}[1]{}
\newcommand{\TNsubrow}[3]{%
  \makebox[\TNpartwidth][l]{\TNparttarget{#1}(#1)}%
  \TNfinish\TNinnerrows{#2}{#3}}
\newcommand{\TNdisplay}[1]{\def\TNanchor{c}\TNmath{#1}}
\ExplSyntaxOn
\tl_new:N \l__tn_math_tl
\tl_new:N \l__tn_rows_tl
\seq_new:N \l__tn_parts_seq
% Measure only the markers. Typeset each body once, including its targets.
\cs_new_protected:Npn \FormulaPart #1#2
  {
    \settowidth{\TNmeasure}{(#1)\enspace}
    \dim_set:Nn \TNpartwidth { \dim_max:nn {\TNpartwidth}{\TNmeasure} }
    \seq_put_right:Nn \l__tn_parts_seq { {#1}{#2} }
  }
\cs_new_protected:Npn \FormulaParts #1#2
  {
    \group_begin:
    \dim_zero:N \TNpartwidth
    \seq_clear:N \l__tn_parts_seq
    #2
    \tl_clear:N \l__tn_rows_tl
    \tl_if_blank:nF {#1} { \tl_put_right:Nn \l__tn_rows_tl {#1\\} }
    \seq_map_indexed_inline:Nn \l__tn_parts_seq
      {
        \tl_put_right:Nn \l__tn_rows_tl { \TNsubrow ##2 }
        \int_compare:nNnTF {##1} < { \seq_count:N \l__tn_parts_seq }
          { \tl_put_right:Nn \l__tn_rows_tl { {,}\ClauseBreak } }
          { \tl_put_right:Nn \l__tn_rows_tl { {.} } }
      }
    \exp_args:NV \TNrows \l__tn_rows_tl
    \group_end:
  }
\cs_new_protected:Npn \TNmath #1 { \TNpunct \use:n {#1} }
% Finish the token list before TeX starts reading alignment cells.
\cs_new_protected:Npn \TNpunct #1#2 { \TNfinish #1 {#2} {.} }
\cs_new_protected:Npn \TNfinish #1#2#3
  {
    \tl_set:Nn \l__tn_math_tl {#2}
    \tl_trim_spaces:N \l__tn_math_tl
    \bool_if:nF
      { \tl_if_head_eq_meaning_p:VN \l__tn_math_tl \FormulaRows ||
        \tl_if_head_eq_meaning_p:VN \l__tn_math_tl \FormulaParts }
      {
        % A final cases has no right delimiter. Put the stop inside its
        % last branch. Leave matrices and nonterminal cases intact.
        \tl_set:Nx \l_tmpa_tl { \tl_range:Nnn \l__tn_math_tl {-2} {-1} }
        \tl_if_eq:NnTF \l_tmpa_tl { \end{cases} }
          {
            \tl_set:Nx \l__tn_math_tl { \tl_range:Nnn \l__tn_math_tl {1} {-3} }
            \tl_put_right:Nn \l__tn_math_tl { #3 \end{cases} }
          }
          { \tl_put_right:Nn \l__tn_math_tl { #3 } }
      }
    \exp_args:NV #1 \l__tn_math_tl
  }
\ExplSyntaxOff
\newif\ifTNsingle
\newsavebox{\TNtitlebox}
% Keep the number and name on one line, followed by the first member.
% Typeset a linked title once, at its normal size.
\newcommand{\TNtitleline}[2]{%
  \sbox{\TNtitlebox}{#2}%
  \ifdim\dimexpr#1+\wd\TNtitlebox\relax>\linewidth
    \ClassError{theorynote}{Box title too wide}{Shorten the title to fit one line.}%
  \fi
  \usebox{\TNtitlebox}\par\nobreak}
\newcommand{\TNheading}{\TNentry{\thelogicentry}%
  \TNtitleline{\TNwidth}{\textbf{Assumption (\TNname)}}\TNfirstmembertrue}
\newcommand{\TNline}[2]{%
  \settowidth{\TNmeasure}{\textbf{#1}\space}%
  \advance\hangindent by \TNmeasure\hangafter=1\relax
  #2\par}
\newcommand{\TNword}[2]{\TNline{#1}{\textbf{#1}\nobreakspace\(\TNmath{#2}\)}}
\newenvironment{assumption}[2]{%
  \ifx\TNgroup\@empty\else
    \ClassError{theorynote}{Nested assumption groups}{Close the current group first.}\fi
  \ifblank{#1}{\ClassError{theorynote}{Missing assumption title}{Give the group a short name.}}{}%
  \ifblank{#2}{\ClassError{theorynote}{Missing assumption key}{Give the group a unique key.}}{}%
  \begin{tcolorbox}[noteframe]%
  \def\TNgroup{#2}\def\TNname{#1}\TNsinglefalse
  \TNnumber{A}{#2}{#1}\setcounter{parententry}{\value{logicentry}}\setcounter{condition}{0}%
}{%
  \ifTNsingle\else
    \ifnum\value{condition}<2
      \ClassError{theorynote}{Empty or mislabelled assumption group}{Use the group key for a single member or separate keys for two or more members.}%
    \fi
  \fi
  \end{tcolorbox}}
\newcommand{\TNpremiselabel}[1]{%
  \ifx\TNgroup\@empty
    \ClassError{theorynote}{Ungrouped premise}{Put Let, ForLet and Suppose inside a named assumption group.}%
  \fi
  \ifTNsingle
    \ClassError{theorynote}{Extra member in a singleton group}{Give each member its own key.}%
  \fi
  \ifdefstring{\TNgroup}{#1}{%
    \ifnum\value{condition}>0
      \ClassError{theorynote}{Group key used in a multipart group}{Give each member its own key.}%
    \fi
    \TNsingletrue\TNheading\TNentry{}}{%
    \ifnum\value{condition}=0 \TNheading\fi
    \TNentry[\refstepcounter{condition}\TNlabel{#1}{\TNname}\TNwiden{\thecondition}]{\thecondition}}}
\newcommand{\Let}[2]{\TNpremiselabel{#1}\TNword{Let}{#2}}
\newcommand{\Suppose}[2]{\TNpremiselabel{#1}\TNword{Suppose}{#2}}
% Typeset each half once. Allow a line break after the comma, keeping
% the two halves on the same page and each keyword with its formula.
\newcommand{\TNforlet}[3]{%
  \raggedright\interlinepenalty=10000\relax
  \TNline{For}{\mbox{\textbf{For} \(#2\),}\space
    \mbox{\textbf{let} \(\TNmath{#3}\)}%
    \ifstrempty{#1}{}{\hfill\quad #1}}}
\newcommand{\ForLet}[3]{%
  \TNpremiselabel{#1}\begingroup\TNforlet{}{#2}{#3}\endgroup}
\newcommand{\Define}[2]{%
  \begingroup\TNentry[\TNnumber{D}{#1}{}]{\thelogicentry}%
  \renewcommand{\TNparttarget}[1]{\phantomsection
    \edef\@currentlabel{\thelogicentry(##1)}\TNlabel{#1:##1}{}}%
  \TNword{Define}{#2}\endgroup}
\newcommand{\EntryRef}[1]{\hyperref[tn:#1]{\ref*{tn:#1}}}
\newcommand{\TNnamed}[1]{%
  \edef\TNtemp{\getrefbykeydefault{tn:#1}{name}{}}%
  \ifx\TNtemp\@empty\EntryRef{#1}%
  \else\hyperref[tn:#1]{\ref*{tn:#1}~{\color{black}\textnormal{(\nameref*{tn:#1})}}}\fi}
\newcommand{\AssumptionRef}[1]{\TNnamed{#1}}
\newcommand{\TNpremise}[1]{\TNseparator\AssumptionRef{#1}\def\TNseparator{,\space}}
\newcommand{\TNpartlead}{}
% One closed implication per part. A fresh part never inherits the previous row.
\newcommand{\TNrequire}[2]{%
  \ifnum\TNstate=#1\relax\else\ClassError{theorynote}{#2}{Give each part its own complete premises and conclusion.}\fi}
\newcommand{\TNstate}{-1}
\newif\ifTNshared
\newcommand{\TNstar}{\((\ast)\)}
\ExplSyntaxOn
% Accept the local reference only as the first item of a factored clause.
\clist_new:N \l__tn_refs_clist
\cs_new_protected:Npn \TNprintpremises #1
  {
    \regex_match:nnT { (\A|,) \s* (,|\Z) } {#1}
      { \ClassError{theorynote}{Empty~premise}{Supply~a~nonempty~list.} }
    \clist_set:Nn \l__tn_refs_clist {#1}
    \def\TNseparator{}
    \ifTNshared
      \clist_pop:NN \l__tn_refs_clist \l_tmpa_tl
      \tl_if_eq:NnF \l_tmpa_tl {*}
        { \ClassError{theorynote}{Missing~leading~*}{Start~each~premise~list~with~*.} }
      \hyperref[shared:\TNkey]{\TNstar}
      \def\TNseparator{,\space}
    \fi
    \clist_map_inline:Nn \l__tn_refs_clist
      {
        \tl_if_in:nnT {##1} {*}
          { \ClassError{theorynote}{Misplaced~*}{Use~one~leading~*~only~with~SharedPremises.} }
        \TNpremise{##1}
      }
  }
\ExplSyntaxOff
\newcommand{\SharedPremises}[1]{%
  \TNrequire{0}{Expected one shared list before the first part}%
  \ifnum\TNparts>0 \ClassError{theorynote}{Late shared premises}{Put the list before part (a).}\fi
  \par\nobreak\begingroup\parshape=0\relax\raggedright
  \microtypesetup{protrusion=false}%
  \settowidth{\hangindent}{\textbf{(a)}\quad}\hangafter=1\relax
  \hyphenpenalty=10000\exhyphenpenalty=10000\relax
  \phantomsection\def\@currentlabel{(*)}\def\@currentlabelname{Premises}\label{shared:\TNkey}%
  \makebox[\hangindent][l]{\TNstar}\textbf{Premises}\enspace
  \TNprintpremises{#1}.\par\nobreak\endgroup
  \TNsharedtrue\def\TNstate{3}}
\newcommand{\Premises}[1]{%
  \TNrequire{0}{Start a new ResultPart before a second If}%
  \def\TNstate{1}%
  \par\nobreak\begingroup\parshape=0\relax\raggedright
  \microtypesetup{protrusion=false}%
  \settowidth{\hangindent}{\TNpartlead\textbf{If} }\hangafter=1\relax
  \hyphenpenalty=10000\exhyphenpenalty=10000\relax
  \TNprintpart\textbf{If} \TNprintpremises{#1},~\textbf{then}\par\nobreak\endgroup
  \TNresetpart}
\newcommand{\Conclusion}[2][]{%
  \TNrequire{1}{A conclusion needs its own premises}\def\TNstate{2}%
  \ifstrempty{#1}{\[\TNdisplay{#2}\]}{\begin{equation}\label{eq:#1}\TNdisplay{#2}\end{equation}}}
\newcommand{\Then}[1]{\TNrequire{0}{Unexpected unconditional statement}%
  \ifTNshared\ClassError{theorynote}{Shared premises require an If}{Use Premises with a leading *.}\fi
  \def\TNstate{2}\par\settowidth{\hangindent}{\TNpartlead}\TNprintpart\TNword{Then}{#1}\TNresetpart}
\newcommand{\EqRef}[1]{\eqref{eq:#1}}
\newcommand{\ResultRef}[1]{\hyperref[res:#1]{\ref*{res:#1}}}
\newcommand{\PartRef}[2]{\hyperref[stmt:#1:#2]{\ref*{res:#1}(#2)}}
\newcommand{\TNforward}[2]{%
  \ifdefined\StatementsOnly{\color{MidnightBlue}#2}\else\hyperref[#1]{#2}\fi}
\newcommand{\TNresult}[3]{%
  \begin{tcolorbox}[noteframe]%
  \def\TNkey{#3}\def\TNstate{0}\def\TNparts{0}\TNsharedfalse\refstepcounter{result}%
  \protected@edef\@currentlabel{#1 \arabic{result}}\def\@currentlabelname{#2}\label{res:#3}%
  \global\@namedef{TNtitle@#3}{#2}%
  \expandafter\xdef\csname TNnumber@#3\endcsname{#1 \arabic{result}}%
  \noindent\TNtitleline{0pt}{\textbf{#1 \arabic{result}}\enspace(\TNforward{pr:#3}{#2})}}
\newcommand{\TNendresult}{%
  \TNrequire{2}{Incomplete result or part}%
  \ifTNshared\ifnum\TNparts<2 \ClassError{theorynote}{Shared premises need two or more parts}{Use ordinary premises for a single claim.}\fi\fi
  \end{tcolorbox}}
\newenvironment{theorem}[2]{\TNresult{Theorem}{#1}{#2}}{\TNendresult}
\newenvironment{corollary}[2]{\TNresult{Corollary}{#1}{#2}}{\TNendresult}
\newenvironment{proposition}[2]{\TNresult{Proposition}{#1}{#2}}{\TNendresult}
\newenvironment{lemma}[2]{\TNresult{Lemma}{#1}{#2}}{\TNendresult}
\newenvironment{counterexample}[2]{\TNresult{Counterexample}{#1}{#2}}{\TNendresult}
\newcommand{\TNprintpart}{}
\newcommand{\TNresetpart}{\let\TNpartlead\@empty\let\TNprintpart\@empty}
\newcommand{\ResultPart}[1]{%
  \ifnum\TNparts=0
    \ifTNshared\TNrequire{3}{Expected the first part after shared premises}%
    \else\TNrequire{0}{Do not put a shared If before the first part}\fi
  \else\TNrequire{2}{Previous part is incomplete}\fi
  \edef\TNparts{\number\numexpr\TNparts+1\relax}\def\TNstate{0}%
  \par\smallskip
  \def\TNpartlead{\textbf{(#1)}\quad}%
  \def\TNprintpart{\leavevmode\phantomsection\label{stmt:\TNkey:#1}%
    \TNforward{proofpart:\TNkey:#1}{\textbf{(#1)}}\quad}\ignorespaces}
\newif\ifTNproof
\newenvironment{noteproof}[1]{%
  \TNprooftrue\par\Needspace{4\baselineskip}\def\TNkey{#1}\setcounter{notestep}{0}%
  \begin{proof}[{\phantomsection\label{pr:#1}%
    \addcontentsline{toc}{subsection}{\csname TNnumber@#1\endcsname\space (\csname TNtitle@#1\endcsname)}%
    \ResultRef{#1}}]%
}{\end{proof}}
\newcommand{\ProofPart}[1]{\par\smallskip\leavevmode\phantomsection\label{proofpart:\TNkey:#1}%
  \hyperref[stmt:\TNkey:#1]{\textbf{(#1)}}\nobreak\enspace\ignorespaces}
\newcommand{\Step}{\ifhmode\else\smallskip\noindent\fi\stepcounter{notestep}%
  \mbox{\phantomsection\label{step:\TNkey:\arabic{notestep}}%
    \textbf{Step \arabic{notestep}}}\nobreak\quad\ignorespaces}
\newcommand{\StepRef}[1]{\hyperref[step:\TNkey:#1]{\mbox{Step #1}}}
\newcommand{\Basis}[3]{{\color{noterule}\textit{#1} [#2, #3]}}
% Keep each reason with its one conclusion. Allow wrapped references
% without splitting the lead across pages or stretching their spaces.
\newcommand{\TNinfer}[4]{%
  \ifTNproof\else\ClassError{theorynote}{Inference outside a proof}{Use #1 inside noteproof.}\fi
  \ifblank{#2}{\ClassError{theorynote}{Empty reason}{Supply the reason for #1.}}{}%
  \ifblank{#3}{\ClassError{theorynote}{Empty conclusion}{Supply one conclusion for #1.}}{}%
  \ifhmode\else\noindent\fi
  \begingroup\raggedright\interlinepenalty=10000\predisplaypenalty=10000\relax
  \textbf{#1}\nobreakspace\ifstrequal{#1}{Since}{\(#2\)}{#2},#4{#3}\par
  \endgroup}
\newcommand{\TNinlineclaim}[1]{\enspace\(\TNmath{#1}\)}
\newcommand{\TNdisplayclaim}[1]{\nobreak\[\TNdisplay{#1}\]}
\newcommand{\TNalignedclaim}[1]{\nobreak\[\TNpunct\TNaligned{#1}\]}
\newcommand{\ProofBy}[2]{\TNinfer{By}{#1}{#2}\TNinlineclaim}
\newcommand{\ProofSince}[2]{\TNinfer{Since}{#1}{#2}\TNinlineclaim}
\newcommand{\ProofByDisplay}[2]{\TNinfer{By}{#1}{#2}\TNdisplayclaim}
\newcommand{\ProofSinceDisplay}[2]{\TNinfer{Since}{#1}{#2}\TNdisplayclaim}
% Older inference commands with citations use the same leading By.
\newcommand{\TNthen}[3]{%
  \ifblank{#1}{\ifhmode\else\noindent\fi\textbf{Then}\nobreak#3{#2}\par}%
    {\TNinfer{By}{#1}{#2}#3}}
\newcommand{\ProofLine}[3][]{%
  \ifboolexpr{test {\ifstrequal{#2}{By}} or test {\ifstrequal{#2}{Since}}}%
    {\ClassError{theorynote}{Missing separate reason}{Use \string\ProofBy\space or \string\ProofSince.}}{}%
  \ifstrequal{#2}{Then}{\TNthen{#1}{#3}\TNinlineclaim}{%
    \ifhmode\else\noindent\fi\textbf{#2}\nobreakspace\(\TNmath{#3}\)%
    \ifstrempty{#1}{}{\hfill\quad #1}\par}}
\newcommand{\ProofForLet}[3][]{%
  \ifhmode\else\noindent\fi\begingroup\TNforlet{#1}{#2}{#3}\endgroup}
\newcommand{\ProofDisplay}[2][]{\TNthen{#1}{#2}\TNdisplayclaim}
\newcommand{\ProofAligned}[2][]{\TNthen{#1}{#2}\TNalignedclaim}
\endinput
