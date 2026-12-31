"""Regression checks for exported scope, subdivision and reader components."""
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from pathlib import Path
from copy import deepcopy
import json
import portable as p
import review_data as review
from components import read_components, assemble
from outlines import locate

SRC=p.BASE/'template'/'theory_note_template.tex'


class EvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=SRC.with_suffix('.json')
        cls.pdf=SRC.with_suffix('.pdf')
        cls.doc=p.load_json(cls.manifest)
        cls.note=p.audit_note(SRC.read_text(encoding='utf8'),cls.doc)
        cls.record=review.export_review(cls.note,SRC,cls.manifest,cls.pdf)

    def test_verified_and_standard_routes_agree(self):
        a=p.extract(SRC,self.doc,self.pdf,p.Budget())
        b=p.extract(SRC,self.doc,self.pdf,p.Budget(),self.record,self.manifest)
        self.assertEqual(a[1],b[1])
        self.assertEqual(a[4],b[4])

    def test_review_dictionary_order_is_not_declaration_order(self):
        a=p.extract(SRC,self.doc,self.pdf,p.Budget())
        record=json.loads(json.dumps(self.record,sort_keys=True))
        b=p.extract(SRC,self.doc,self.pdf,p.Budget(),record,self.manifest)
        self.assertEqual(list(a[1]),list(b[1]))
        self.assertEqual(a[4],b[4])
        for k,row in a[1].items():
            self.assertEqual(row['symbols'],b[1][k]['symbols'])
            self.assertCountEqual(row['needs'],b[1][k]['needs'])

    def test_damaged_review_fields_are_rejected(self):
        for field,value in [('version',True),('labels',{'a':[]}),('labels',{}),
                            ('shared',{'r':'x'}),('parts',None)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                review.load_review(dict(self.record,**{field:value}),SRC,self.manifest,self.pdf,self.doc)

    def test_mismatched_certificate_preserves_output(self):
        with TemporaryDirectory() as d:
            cert,out=Path(d)/'evidence.json',Path(d)/'note.html'
            out.write_text('preserved')
            for field in ('pdf','tex','manifest'):
                obj=deepcopy(self.record)
                obj['files'][field]='0'*64
                cert.write_text(json.dumps(obj))
                with self.assertRaisesRegex(ValueError,'Stale review'):
                    p.generate(SRC,out,review_path=cert)
                self.assertEqual(out.read_text(),'preserved')

    def test_missing_inventory_or_unknown_extension(self):
        for field in ('bindings','extensions'):
            obj=deepcopy(self.record)
            obj[field]={} if field=='bindings' else {'unverified':[]}
            with self.assertRaises(ValueError):
                review.load_review(obj,SRC,self.manifest,self.pdf,self.doc)

    def test_proofs_same_and_next_page(self):
        def line(s,y):return [dict(text=t,top=y,bottom=y+9) for t in s]
        head=line('12Proofs',220)
        self.assertEqual(p.before_proofs(head,'12Proofs',218),[])
        self.assertEqual(p.before_proofs(line('Q',180)+head,'12Proofs',215),line('Q',180))
        for wrong in (head+head,line('12Notes',220),line('12Proofs',300),line('Q',215)+head):
            with self.assertRaises(ValueError):p.before_proofs(wrong,'12Proofs',220)

    def test_cycle_and_missing_target(self):
        row=lambda n:dict(needs=n,marks=[],symbols={})
        for bad in (['a'],['b'],['wrong'],['b','b']):
            with self.assertRaises(ValueError):
                review.validate_graph({'a':row(bad),'b':row(['a'])},[])

    def test_only_checked_parts_and_statement_roots(self):
        node=lambda i,role,needs,marks:dict(id=i,role=role,needs=needs,marks=marks,symbols={})
        rows={'a':node('A7','Let',[],['x']),'d':node('D8','Define',['a'],['y','z']),
              'r':dict(node('Lemma 1','Clause',[],[]),refs=['a'])}
        note=SimpleNamespace(entries={'a':'Let','d':'Define'},clauses={'r':{}},
                             labels={k:[v,''] for k,v in [('a','A7'),('d:a','D8(a)'),('d:b','D8(b)')]})
        layers=[dict(node=i,key=k,heads=[s],inputs=ins) for i,k,s,ins in
                 [('7','a','x',[]),('8a','d','y',['7']),('8b','d','z',['8a'])]]
        record=dict(parts=layers,roots={'r':['8a']})
        graph,blocks=review.part_graph(rows,note,record)
        self.assertEqual(review.closure(graph,['r']),{'a','d:a','r'})
        self.assertEqual(blocks['d'],['d:a','d:b'])
        note.labels=dict(reversed(note.labels.items()))
        self.assertEqual(review.part_graph(rows,note,record),(graph,blocks))
        wrong=deepcopy(note)
        wrong.labels['d:a'][0]='D8(b)'
        with self.assertRaisesRegex(ValueError,'Part label'):
            review.part_graph(rows,wrong,record)
        for bad in [layers[:-1],layers[::-1],layers[:1]+[dict(layers[1],inputs=[])]+layers[2:]]:
            with self.assertRaises(ValueError):review.part_graph(rows,note,dict(record,parts=bad))

    def test_missing_and_duplicated_modules(self):
        assets=read_components()
        for code in (assets['automatic.js'].replace('/*DRAG*/',''),assets['automatic.js']+'/*DRAG*/'):
            with self.assertRaises(ValueError):assemble(code,assets)

    def test_script_position_is_significant(self):
        cs=[dict(p=1,text=t,fontname='LMMathItalic',matrix=[0]*5+[y],top=120-y,height=10)
            for t,y in [('x',110),('n',108)]]
        self.assertTrue(locate('x_n',None,[(0,2)],cs,{}))
        self.assertIsNone(locate('x^n',None,[(0,2)],cs,{}))
        self.assertIsNone(locate(r'\unknown{x}',None,[(0,2)],cs,{}))

if __name__=='__main__':main()
