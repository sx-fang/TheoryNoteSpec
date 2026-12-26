"""Regression tests for the grouped and flat premise formats."""
import copy
import unittest

from check_premises import check_rows


def reference(label):
    return (r'\hyperref[' + label + r']{A\ref*{' + label +
            r'}~{\color{black}(\nameref*{' + label + '})}}')


class NamedPremises(unittest.TestCase):
    def setUp(self):
        self.source = r'''\newtcolorbox{assumption}[1]{noteframe,nameref={#1}}
\begin{document}
\begin{assumption}{Shared data}
\begin{list}
\refstepcounter{logicentry}\label{sg:shared}
\setcounter{parententry}{\value{logicentry}}\setcounter{condition}{0}
\textbf{Assumption (\nameref*{sg:shared})}
\refstepcounter{condition}\label{sd:left}\textbf{Suppose} A.
\end{list}
\begin{list}
\refstepcounter{condition}\label{sd:right}\textbf{Suppose} B.
\end{list}
\end{assumption}
\begin{assumption}{Regularity}
\begin{list}
\refstepcounter{logicentry}\label{sd:reg}
\textbf{Assumption (\nameref*{sd:reg})}
\textbf{Suppose} C.
\end{list}
\end{assumption}
\begin{theorem}\label{start}
\settowidth{\hangindent}{\textbf{If} }\hangafter=1\relax
\textbf{If} ''' + reference('sg:shared') + r''',
''' + reference('sd:reg') + r''',~\textbf{then}
\label{end}\end{theorem}
\end{document}'''
        self.groups = [{'key':'shared','members':['left','right']},
                       {'key':'reg','members':['reg']}]
        self.clause = dict(name='result',start='start',end='end',
                           references=['shared','reg'],premises=['left','right','reg'])
        self.manifest = dict(groups=self.groups,clauses=[self.clause])

    def test_automatic_rename(self):
        original = check_rows(self.source, self.manifest)
        self.assertEqual(original, {'result':['left','right','reg']})
        edited = self.source.replace('Shared data', 'Initial data', 1)
        self.assertEqual(check_rows(edited, self.manifest), original)

    def test_member_is_not_the_whole_group(self):
        source = self.source.replace(reference('sg:shared'), reference('sd:right'))
        with self.assertRaises(ValueError):
            check_rows(source, self.manifest)
        self.clause.update(references=['right','reg'],premises=['right','reg'])
        self.assertEqual(check_rows(source, self.manifest)['result'], ['right','reg'])
        with self.assertRaises(ValueError):
            check_rows(source.replace(r'\nameref*{sd:right}',r'\nameref*{sg:shared}'),self.manifest)

    def test_declarations_as_members_and_singletons(self):
        start = r'\textbf{Suppose}'
        for marker in (r'\textbf{Let}', r'\textbf{For}~\(n \in N\), \textbf{let}'):
            with self.subTest(marker=marker):
                source = self.source.replace(start + ' A.', r'\EntryFormula{' + marker + '}{A.}')
                source = source.replace(start + ' C.', marker + ' C.')
                self.assertEqual(check_rows(source, self.manifest), {'result':['left','right','reg']})
                source = source.replace(r'\label{sd:right}', r'\label{sd:right}\textbf{Let}')
                with self.assertRaises(ValueError):
                    check_rows(source, self.manifest)

    def test_intervening_definition_keeps_its_own_role(self):
        entry = (r'\begin{list}\refstepcounter{logicentry}\label{sd:item}'
                 r'\textbf{Define} X.\end{list}')
        mark = r'\begin{list}' + '\n' + r'\refstepcounter{condition}\label{sd:right}'
        source = self.source.replace(mark, entry + mark).replace(r'\textbf{Suppose} A.', r'\textbf{Let} A.')
        self.groups[0]['entries'] = ['left', 'item', 'right']
        self.assertEqual(check_rows(source, self.manifest), {'result':['left','right','reg']})
        for bad in (r'\textbf{Let}', r'\textbf{Suppose}', r'\textbf{For} \(i\in I\), \textbf{let}'):
            with self.subTest(marker=bad), self.assertRaises(ValueError):
                check_rows(source.replace(r'\textbf{Define}', bad), self.manifest)

    def test_incomplete_or_conflicting_declaration_markers(self):
        for bad in (r'\textbf{For}', r'\textbf{let}', r'\textbf{For} \(\), \textbf{let}',
                    r'\textbf{For} \(i\in I\) \textbf{let}', r'\textbf{Let}\textbf{Suppose}',
                    r'\textbf{Define}', r'\textbf{Let}\textbf{Define}'):
            with self.subTest(marker=bad), self.assertRaises(ValueError):
                check_rows(self.source.replace(r'\textbf{Suppose}', bad, 1), self.manifest)

    def test_grouped_manifest_rejects_unregistered_data(self):
        for marker in (r'\textbf{Let}', r'\textbf{For} \(i\in I\), \textbf{let}', r'\textbf{Suppose}'):
            entry = r'\begin{list}\refstepcounter{logicentry}\label{sd:orphan}' + marker + r' X.\end{list}'
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, 'outside its registered group'):
                check_rows(self.source.replace(r'\begin{theorem}', entry + r'\begin{theorem}'), self.manifest)

    def test_natural_breaks(self):
        # Source formatting may change, but the output must be a single flowing paragraph.
        expected = check_rows(self.source, self.manifest)
        marker = ',\n' + reference('sd:reg')
        self.assertIn(marker, self.source)
        for sep in (' ', '  ', '\n  ', '\t'):
            edited = self.source.replace(marker, ',' + sep + reference('sd:reg'))
            self.assertEqual(check_rows(edited, self.manifest), expected)
        for sep in ('', '~', '\n\n', '\n \n', r'\\', r'\newline ', r'\linebreak[4] ',
                    r'\par ', r'\\\hphantom{\textbf{If} }', r'\hfill '):
            with self.subTest(sep=sep), self.assertRaises(ValueError):
                check_rows(self.source.replace(marker, ',' + sep + reference('sd:reg')), self.manifest)

    def test_subclause_indent(self):
        source = self.source.replace(r'\settowidth{\hangindent}{\textbf{If} }',
                                     r'\settowidth{\hangindent}{\textbf{(c)}\quad\textbf{If} }')
        self.assertEqual(check_rows(source, self.manifest), check_rows(self.source, self.manifest))

    def test_malformed(self):
        for old, new in [
            ('nameref={#1}', 'nameref={Data}'),
            ('{Shared data}', '{}'),
            (r'(\nameref*{sg:shared})}', '(Shared data)}'),
            (r'\hyperref[sg:shared]',r'\hyperref[sd:reg]'),
            (r'A\ref*{sg:shared}',r'A\ref*{sd:reg}'),
            (reference('sg:shared'),r'\hyperref[sg:shared]{A\ref*{sg:shared}}'),
            (reference('sg:shared'),reference('sg:shared').replace('sg:shared}', 'sd:reg}')),
            (reference('sd:reg'),reference('sd:reg').replace(r'\nameref*{sd:reg}', 'Regularity')),
            (reference('sg:shared'), r'\mbox{' + reference('sg:shared') + '}'),
            (r'}~{\color{black}', r'} {\color{black}'),
            (r',~\textbf{then}',r', \textbf{then}'),
            (r',~\textbf{then}',r',~ \textbf{then}'),
            (r'\begin{assumption}{Shared data}',r'\begin{lemma}\begin{assumption}{Shared data}'),
        ]:
            with self.subTest(old=old,new=new):
                self.assertIn(old,self.source)
                with self.assertRaises(ValueError):
                    check_rows(self.source.replace(old,new,1), self.manifest)
        bad = copy.deepcopy(self.manifest)
        bad['groups'][0]['title']='Shared data'
        with self.assertRaises(ValueError):
            check_rows(self.source, bad)

    def test_number_prefixes(self):
        source = self.source
        for key in ('sg:shared','sd:left','sd:right','sd:reg'):
            label = r'\label{' + key + '}'
            counter = r'\thecondition' if key in ('sd:left','sd:right') else r'\arabic{logicentry}'
            source = source.replace(label, label + r'\textbf{A' + counter + '}')
        extra = (r'\begin{list}\refstepcounter{logicentry}\label{sd:item}\textbf{D\arabic{logicentry}}'
                   r'\textbf{Define} X.\end{list}\hyperref[sd:item]{D\ref*{sd:item}}'
                   r'\hyperref[sd:left]{A\ref*{sd:left}}\hyperref[sd:item]{X} \(S_n\) \S10.2')
        source = source.replace(r'\end{document}',extra + r'\end{document}')
        self.assertEqual(check_rows(source,self.manifest), {'result':['left','right','reg']})
        for old,new in [(r'A\arabic',r'S\arabic'), (r'A\thecondition',r'D\thecondition'),
                        (r'A\ref*{sg:',r'S\ref*{sg:'), (r'D\ref*{sd:item}',r'A\ref*{sd:item}'),
                        (r'A\ref*{sd:left}',r'S\ref*{sd:left}'),(r'A\ref*{sd:left}',r'A\ref*{sd:right}')]:
            self.assertIn(old, source)
            with self.subTest(old=old,new=new), self.assertRaises(ValueError):
                check_rows(source.replace(old,new,1),self.manifest)

    def test_flat(self):
        source = (r'\label{sd:x}\label{start}\textbf{If} '
                  r'\hyperref[sd:x]{A\ref*{sd:x}}, \textbf{then}\label{end}')
        self.assertEqual(check_rows(source,[dict(self.clause,premises=['x'])]),{'result':['x']})


if __name__ == '__main__':
    unittest.main()
