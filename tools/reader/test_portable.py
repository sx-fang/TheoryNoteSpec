"""Run from any folder with the same Python as portable.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch
import json
import subprocess
import sys
import portable as p

SRC=p.BASE/'template'/'theory_note_template.tex'

class SafetyTests(TestCase):
    def test_relocated_unicode_paths_and_embedded_input(self):
        with TemporaryDirectory() as directory:
            name=Path(directory)/'数学 & graphs'/'例题 one'
            name.parent.mkdir()
            for ext in ('.tex','.pdf','.json'):
                name.with_suffix(ext).write_bytes(SRC.with_suffix(ext).read_bytes())
            out=name.with_suffix('.reader.html')
            p.generate(name.with_suffix('.tex'),out)
            page=out.read_text(encoding='utf8')
            self.assertIn('download="例题 one.pdf"',page)
            self.assertIn(p.base64.b64encode(SRC.with_suffix('.pdf').read_bytes()).decode(),page)
            self.assertNotIn(directory,page)
            self.assertNotIn('<script src=',page)
            self.assertNotIn('<!--PROGRAM-->',page)

    def test_cli_failures_preserve_export(self):
        with TemporaryDirectory() as directory:
            dest=Path(directory)/'reader.html'
            old=b'previous reader'
            dest.write_bytes(old)
            broken=dest.with_suffix('.json')
            broken.write_text('{"entries":{},"entries":{}}')
            pdf=dest.with_suffix('.pdf')
            pdf.write_bytes(b'invalid document')
            command=[sys.executable,'-B','-X','utf8',p.__file__,str(SRC),'-o',str(dest)]
            for flag,value,code,msg in [
                ('--manifest',str(broken),2,'duplicate JSON field'),
                ('--pdf',str(pdf),2,'READER_INPUT'),
                ('--pdf',str(dest),2,'Cannot overwrite input'),
                ('--review',str(dest),2,'Cannot overwrite input'),
                ('--max-links','0',2,'must be positive'),
                ('--max-nodes','1',3,'READER_CAPACITY')]:
                with self.subTest(flag=flag,value=value):
                    r=subprocess.run(command+[flag,value],capture_output=True,encoding='utf8',timeout=25)
                    self.assertEqual(r.returncode,code,r.stderr)
                    self.assertIn(msg,r.stderr)
                    self.assertNotIn('Traceback',r.stderr)
                    self.assertEqual(dest.read_bytes(),old)

    def test_changed_inputs_block_commit(self):
        with TemporaryDirectory() as directory:
            dest=Path(directory)/'reader.html'
            dest.write_bytes(b'old')
            with patch.object(p,'hashes',side_effect=[{'pdf':'before'},{'pdf':'after'}]),self.assertRaisesRegex(ValueError,'Input changed'):
                p.generate(SRC,dest)
            self.assertEqual(dest.read_bytes(),b'old')

    def test_literal_script_end_is_data(self):
        row={'title':'</script> & <text> "alpha"'}
        literal=p.script_data(row)
        self.assertNotIn('<',literal)
        self.assertEqual(json.loads(literal),row)

    def test_oversize_rejected_before_audit(self):
        with TemporaryDirectory() as directory,patch.object(p,'audit_note',side_effect=AssertionError('late rejection')):
            out=Path(directory)/'reader.html'
            out.write_bytes(b'original')
            for option in ('max_nodes','max_links','max_work','memory_mib'):
                with self.subTest(option=option),self.assertRaises(p.CapacityError):
                    p.generate(SRC,out,budget=p.Budget(**{option:1}))
                self.assertEqual(out.read_bytes(),b'original')
    def test_exact_limit(self):
        b=p.Budget(max_nodes=20,max_links=44,max_work=17600)
        b.graph(20,44)
        with self.assertRaises(p.CapacityError):b.graph(21,44)
    def test_late_timeout_preserves_original(self):
        with TemporaryDirectory() as directory:
            out=Path(directory)/'reader.html'
            out.write_bytes(b'intact')
            b=p.Budget()
            with patch.object(b,'check',side_effect=[None,p.CapacityError('timeout')]):
                with self.assertRaises(p.CapacityError):p.commit_output(out,'other data',b)
            self.assertEqual([out],list(out.parent.iterdir()))
            self.assertEqual(out.read_bytes(),b'intact')
    def test_insufficient_free_ram(self):
        with patch.object(p,'available_memory',return_value=9*p.MIB):
            with self.assertRaises(p.CapacityError):p.Budget().graph(1,0)
    def test_dense_graph_and_node_ceiling(self):
        with patch.object(p,'available_memory',return_value=4096*p.MIB):
            b=p.Budget()
            b.graph(200,300)
            with self.assertRaisesRegex(p.CapacityError,'routing work'):b.graph(200,801)
            with self.assertRaisesRegex(p.CapacityError,'nodes 601'):b.graph(601,0)
            with self.assertRaisesRegex(p.CapacityError,'links 3201'):b.graph(100,3201)
    def test_expanded_svg_is_budgeted_before_parsing(self):
        def render(*args,stdout,**kwargs):
            stdout.write(bytes([255]) * (256*1024))
        with patch.object(p.subprocess,'run',side_effect=render):
            with self.assertRaisesRegex(p.CapacityError,'estimated bytes'):
                p.artwork(SRC.with_suffix('.pdf'),1,p.Budget(memory_mib=41))
    def test_elapsed(self):
        b=p.Budget(seconds=3)
        b.start-=4
        with self.assertRaises(p.CapacityError):b.remaining()
    def test_bad_pdf(self):
        with TemporaryDirectory() as directory:
            out=Path(directory)/'reader.html'
            with patch.object(p,'PdfReader') as pdf:
                pdf.return_value.named_destinations={}
                with self.assertRaisesRegex(ValueError,'Missing PDF anchors'):p.generate(SRC,out)
            self.assertFalse(out.exists())

if __name__=='__main__':main()
