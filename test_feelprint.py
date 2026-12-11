"""Controlled clips + CLI regression. All generated assets stay in fixtures/."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import feelprint as fp

HERE = Path(__file__).resolve().parent
FIX = HERE / 'fixtures'

def cli(*args, ok=True):
    p = subprocess.run([sys.executable, str(HERE/'feelprint.py'), *map(str,args)], capture_output=True, text=True)
    result = json.loads(p.stdout)
    if (p.returncode == 0) != ok:
        raise AssertionError(result)
    return result


def fixtures():
    FIX.mkdir(exist_ok=True)
    for name, scale, offset in [('reference', 10, 0), ('build', 12, 2)]:
        folder=FIX/name
        folder.mkdir(exist_ok=True)
        for i in range(14):
            x=20+scale*max(0,i-offset)
            image=bytearray([16,24,28])*(240*120)
            for yy in range(56,65):
                for xx in range(x-4,x+5):
                    index=(yy*240+xx)*3
                    image[index:index+3]=bytes([255,255,255])
            (folder/f'{i:03}.ppm').write_bytes(b'P6\n240 120\n255\n'+image)
        fp.run([fp.FFMPEG,'-v','error','-y','-framerate','10','-i',folder/'%03d.ppm','-c:v','ffv1',FIX/f'{name}.mkv'])
    clips=[cli('import',FIX/f'{name}.mkv')['result'] for name in ('reference','build')]
    project={'schema':'feelprint-project-v1','event_name':'dash','unit':'marker-step'}
    for key,clip,scale,offset in zip(('reference','build'),clips,(10,12),(0,2)):
        project[key]={'clip':clip,'event':1+offset,'pixels_per_unit':scale,'landmark':'white square center','marks':{str(i+offset):[20+scale*i,60] for i in range(10)}}
    fp.write_json(FIX/'controlled-project.json',project)
    return project


class RuntimeSelectionTests(unittest.TestCase):
    def test_explicit_path_wins_and_incomplete_bundles_do_not_win(self):
        from tempfile import TemporaryDirectory
        import os
        with TemporaryDirectory() as path:
            root = Path(path)
            name = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
            packaged = root / 'tools' / 'ffmpeg' / name
            packaged.parent.mkdir(parents=True)
            packaged.touch()
            legacy = root / 'legacy' / name
            external = root / 'path' / name
            external.parent.mkdir()
            external.touch()
            fp.probe_for(external).touch()
            lookup = lambda _: str(external)
            self.assertEqual(fp.select_ffmpeg(root, None, legacy, lookup), external)
            fp.probe_for(packaged).touch()
            self.assertEqual(fp.select_ffmpeg(root, None, legacy, lookup), packaged)
            self.assertEqual(fp.select_ffmpeg(root, str(legacy), legacy, lookup), legacy)


class ControlledChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project=fixtures()

    def test_cli_known_offset_scale_and_travel(self):
        out=cli('compare',FIX/'controlled-project.json','--output',FIX/'known-report.json')['result']
        d=out['differences_build_minus_reference']
        self.assertAlmostEqual(d['event_video_offset_seconds'],.2)
        self.assertAlmostEqual(out['reference']['sampled_path_units'],9)
        self.assertAlmostEqual(d['sampled_path_units'],0)
        self.assertAlmostEqual(d['marked_span_seconds'],0)
        self.assertLess(max(r['separation_units'] for r in out['aligned_samples']),1e-12)
        self.assertEqual(out,fp.load(FIX/'known-report.json'))
        first=cli('compare',FIX/'controlled-project.json')
        self.assertEqual(first,cli('compare',FIX/'controlled-project.json'))

    def test_visible_pixels_match_annotations(self):
        for key in ('reference','build'):
            tr=self.project[key];c=tr['clip']
            for frame in (tr['event'],max(map(int,tr['marks']))):
                png=fp.DATA/c['id']/c['frames_folder']/f'frame_{frame+1:09}.png'
                p=subprocess.run([str(fp.FFMPEG),'-v','error','-i',str(png),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True)
                self.assertEqual(p.returncode,0)
                pixels=p.stdout
                centers=[(i//3%240,i//3//240) for i in range(0,len(pixels),3) if pixels[i:i+3]==b'\xff\xff\xff']
                self.assertEqual([sum(v[j] for v in centers)/len(centers) for j in (0,1)],tr['marks'][str(frame)])

    def test_changed_motion_and_interpolation(self):
        p=copy.deepcopy(self.project);p['build']['pixels_per_unit']=10
        out=fp.compare(p)
        self.assertAlmostEqual(out['differences_build_minus_reference']['sampled_path_units'],1.8)
        for k in ('reference','build'):
            event=str(p[k]['event']);end=str(max(map(int,p[k]['marks'])))
            p[k]['marks']={f:v for f,v in p[k]['marks'].items() if f in (event,end)}
        out=fp.compare(p)
        self.assertTrue(any(r['reference']['estimated'] for r in out['aligned_samples']))

    def test_vfr_presentation_time(self):
        listing=FIX/'vfr.txt'
        listing.write_text("file 'reference/000.ppm'\nduration 0.1\nfile 'reference/001.ppm'\nduration 0.3\nfile 'reference/002.ppm'\nduration 0.1\nfile 'reference/003.ppm'\n")
        fp.run([fp.FFMPEG,'-v','error','-y','-f','concat','-safe','0','-i',listing,'-fps_mode','vfr','-c:v','ffv1',FIX/'vfr.mkv'])
        clip=cli('import',FIX/'vfr.mkv')['result'];times=clip['times']
        self.assertEqual(len(times),4)
        self.assertGreater(max(b-a for a,b in zip(times,times[1:])),2*min(b-a for a,b in zip(times,times[1:])))

    def test_errors_are_json_and_nonzero(self):
        p=copy.deepcopy(self.project);p['build']['pixels_per_unit']=0
        fp.write_json(FIX/'invalid.json',p)
        self.assertIn('greater than zero',cli('compare',FIX/'invalid.json',ok=False)['error'])
        p['build']['pixels_per_unit']=10;p['build']['marks'].pop(str(p['build']['event']))
        with self.assertRaisesRegex(ValueError,'event frame'):
            fp.compare(p)
        self.assertFalse(cli('import',FIX/'missing.mp4',ok=False)['ok'])

if __name__=='__main__':
    unittest.main(verbosity=2)
