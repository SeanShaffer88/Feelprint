"""Feelprint: local, manually annotated screen-motion comparison. Python stdlib only."""
import argparse
import bisect
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def probe_for(executable):
    return executable.with_name('ffprobe.exe' if executable.suffix.lower() == '.exe' else 'ffprobe')


def select_ffmpeg(root, override, legacy, path_lookup):
    # An explicit choice must report its own errors, not silently use a different build.
    if override is not None:
        return Path(override)
    filename = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
    packaged = root / 'tools' / 'ffmpeg' / filename
    if packaged.is_file() and probe_for(packaged).is_file():
        return packaged
    if legacy.is_file() and probe_for(legacy).is_file():
        return legacy
    found = path_lookup(filename)
    if found:
        path = Path(found)
        if path.is_file() and probe_for(path).is_file():
            return path
    return legacy


FFMPEG = select_ffmpeg(ROOT, os.environ.get('FEELPRINT_FFMPEG'),
                       Path(r'C:\FFmpeg\bin\ffmpeg.exe'), shutil.which)
PROBE = probe_for(FFMPEG)


def run(args):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if p.returncode:
        raise ValueError(p.stderr.strip() or p.stdout.strip() or 'Command failed')
    return p.stdout


def extract_frames(staged, dest):
    """Decode every frame of the staged clip to PNG files with FFmpeg.

    Returns the same result shape the former VideoToFrames JSON interface
    emitted: ok, folder and frames. Frame files are named frame_%09d.png,
    numbered from 1, in presentation order.
    """
    folder = dest / 'frames'
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    run([FFMPEG, '-hide_banner', '-nostdin', '-v', 'error', '-xerror', '-y', '-i', staged, '-map', '0:V:0', '-fps_mode', 'passthrough', '-start_number', '1', folder / 'frame_%09d.png'])
    count = sum(1 for _ in folder.glob('frame_*.png'))
    if not count:
        raise ValueError('FFmpeg extracted no frames from the clip.')
    return {'ok': True, 'video': str(staged), 'folder': str(folder), 'frames': count, 'format': 'png'}


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    temp.replace(path)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def import_clip(source):
    source = Path(source).resolve(strict=True)
    if source.stat().st_size > 100*1024*1024:
        raise ValueError('Clip exceeds the 100 MiB limit.')
    if not source.is_file():
        raise ValueError('Choose a local video file.')
    if not FFMPEG.is_file() or not PROBE.is_file():
        raise ValueError('FFmpeg and FFprobe are required. Set FEELPRINT_FFMPEG to the ffmpeg executable path. See README.')
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    dest = DATA / digest
    if (dest / 'clip.json').exists():
        return load(dest / 'clip.json')
    info = json.loads(run([PROBE, '-v', 'error', '-select_streams', 'V:0', '-show_frames', '-show_streams', '-show_entries', 'stream=width,height:frame=best_effort_timestamp_time', '-of', 'json', source]))
    frames = info.get('frames', [])
    streams = info.get('streams', [])
    if not frames or not streams:
        raise ValueError('No timed video frames found.')
    times = [float(f['best_effort_timestamp_time']) for f in frames]
    if len(times) > 1800 or times[-1] - times[0] > 60 or max(streams[0]['width'], streams[0]['height']) > 1920:
        raise ValueError('First version accepts clips up to 60 seconds, 1800 frames and 1920 pixels per side. Trim a local copy first.')
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Frame timestamps must increase strictly.')
    dest.mkdir(parents=True, exist_ok=True)
    staged = dest / ('source' + source.suffix)
    shutil.copyfile(source, staged)
    result = extract_frames(staged, dest)
    if not result['ok']:
        raise ValueError(result['error'])
    if result['frames'] != len(times):
        raise ValueError('Decoded frame count differs from timestamp count; comparison refused.')
    clip = {'id': digest, 'name': source.name, 'width': streams[0]['width'], 'height': streams[0]['height'], 'times': [t-times[0] for t in times], 'source_pts_seconds': times, 'frames_folder': Path(result['folder']).name, 'timestamp_basis': 'decoded presentation timestamp, relative to first frame'}
    write_json(dest / 'clip.json', clip)
    return clip


def number(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError('All coordinates and scales must be finite numbers.')
    return x


def trace(track):
    clip = track['clip']
    times = clip['times']
    if not times or any(not math.isfinite(number(t)) for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Clip timestamps must increase strictly.')
    event = track['event']
    if type(event) is not int or not 0 <= event < len(times):
        raise ValueError('Event frame is outside the clip.')
    scale = number(track['pixels_per_unit'])
    if scale <= 0:
        raise ValueError('Scale must be greater than zero.')
    marks = track['marks']
    if len(marks) < 2:
        raise ValueError('Mark at least two frames per clip, including the event frame.')
    points = []
    for key, point in marks.items():
        frame = int(key)
        if not 0 <= frame < len(times) or len(point) != 2:
            raise ValueError('Invalid landmark frame or coordinate.')
        x, y = map(number, point)
        if not (0 <= x <= clip['width'] and 0 <= y <= clip['height']):
            raise ValueError('Landmark is outside the image.')
        points.append((frame, x, y))
    points.sort()
    if len({p[0] for p in points}) != len(points):
        raise ValueError('Duplicate frame marks.')
    anchor = next((p for p in points if p[0] == event), None)
    if anchor is None:
        raise ValueError('Mark the event frame to anchor the trace.')
    rows = [{'frame': f, 'video_seconds': times[f], 'aligned_seconds': round(times[f]-times[event], 9), 'x': (x-anchor[1])/scale, 'y': (anchor[2]-y)/scale} for f, x, y in points]
    distance = sum(math.hypot(b['x']-a['x'], b['y']-a['y']) for a, b in zip(rows, rows[1:]))
    return {'name': clip['name'], 'event_frame': event, 'event_video_seconds': times[event], 'pixels_per_unit': scale, 'landmark': str(track.get('landmark', 'manually selected point')), 'samples': rows, 'observed_span_seconds': rows[-1]['aligned_seconds']-rows[0]['aligned_seconds'], 'sampled_path_units': distance, 'net_travel_units': math.hypot(rows[-1]['x']-rows[0]['x'], rows[-1]['y']-rows[0]['y'])}


def interpolate(rows, t):
    ts = [r['aligned_seconds'] for r in rows]
    if t < ts[0]-1e-9 or t > ts[-1]+1e-9:
        return None
    j = bisect.bisect_left(ts, t)
    if j < len(ts) and abs(ts[j]-t) < 1e-9:
        return {'x': rows[j]['x'], 'y': rows[j]['y'], 'estimated': False}
    if j == 0 or j == len(ts):
        return None
    a, b = rows[j-1], rows[j]
    u = (t-ts[j-1])/(ts[j]-ts[j-1])
    return {'x': a['x']+(b['x']-a['x'])*u, 'y': a['y']+(b['y']-a['y'])*u, 'estimated': True}


def compare(project):
    if project.get('unit', '').strip() == '':
        raise ValueError('Name a shared scale unit (for example character-height).')
    a, b = [trace(project[k]) for k in ('reference', 'build')]
    start = max(a['samples'][0]['aligned_seconds'], b['samples'][0]['aligned_seconds'])
    end = min(a['samples'][-1]['aligned_seconds'], b['samples'][-1]['aligned_seconds'])
    times = sorted({round(t-track['clip']['times'][track['event']], 9) for track in (project['reference'], project['build']) for t in track['clip']['times'] if start-1e-9 <= t-track['clip']['times'][track['event']] <= end+1e-9})
    aligned = []
    for t in times:
        x, y = interpolate(a['samples'], t), interpolate(b['samples'], t)
        aligned.append({'aligned_seconds': t, 'reference': x, 'build': y, 'separation_units': math.hypot(y['x']-x['x'], y['y']-x['y'])})
    return {'schema': 'feelprint-report-v1', 'event': project.get('event_name', 'dash'), 'unit': project['unit'], 'reference': a, 'build': b, 'differences_build_minus_reference': {'event_video_offset_seconds': b['event_video_seconds']-a['event_video_seconds'], 'marked_span_seconds': b['observed_span_seconds']-a['observed_span_seconds'], 'sampled_path_units': b['sampled_path_units']-a['sampled_path_units'], 'net_travel_units': b['net_travel_units']-a['net_travel_units']}, 'aligned_samples': aligned, 'interpretation': ['Observable screen-space motion only; camera movement and perspective affect results.', 'Input timing, input latency, forces, collision rules and physics are unavailable from video.', 'Video time uses decoded presentation timestamps; playback speed changes viewing time only.', 'Marks are manual observations; estimated=true means linear interpolation across unmarked frames.', 'Path length is a lower bound between marks. Marked span is not inferred action duration.', 'Both traces use their own event landmark as origin; positive Y is up. Scales must describe the same unit.']}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, value, mime='application/json'):
        body = json.dumps(value, allow_nan=False).encode() if mime == 'application/json' else value
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            path = urllib.parse.urlparse(self.path).path
            if path == '/':
                html = (ROOT/'index.html').read_text(encoding='utf-8').replace('__TOKEN__', self.server.token)
                return self.send(200, html.encode(), 'text/html; charset=utf-8')
            if path in ['/app.js', '/style.css']:
                return self.send(200, (ROOT/path[1:]).read_bytes(), 'text/javascript' if path.endswith('.js') else 'text/css')
            if path == '/api/demo':
                return self.send(200, load(ROOT/'fixtures'/'controlled-project.json'))
            if path == '/api/project':
                return self.send(200, load(DATA/'project.json') if (DATA/'project.json').exists() else None)
            if path.startswith('/frame/'):
                _, _, ident, frame = path.split('/')
                if len(ident) != 64 or any(c not in '0123456789abcdef' for c in ident):
                    raise ValueError('Invalid clip identifier')
                clip = load(DATA/ident/'clip.json')
                n = int(frame)
                if not 0 <= n < len(clip['times']):
                    raise ValueError('Invalid frame')
                return self.send(200, (DATA/ident/clip['frames_folder']/f'frame_{n+1:09d}.png').read_bytes(), 'image/png')
            self.send(404, {'error': 'Not found'})
        except Exception as e:
            self.send(400, {'error': str(e)})

    def do_POST(self):
        try:
            if self.headers.get('X-Feelprint-Token') != self.server.token:
                return self.send(403, {'error': 'Invalid local session token'})
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 100*1024*1024:
                raise ValueError('Upload must be between 1 byte and 100 MiB.')
            body = self.rfile.read(size)
            if self.path.startswith('/api/import?'):
                name = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)['name'][0]
                suffix = Path(name).suffix
                if suffix.lower() not in ['.mp4','.mov','.avi','.mkv','.webm','.m4v']:
                    raise ValueError('Choose MP4, MOV, AVI, MKV, M4V or WebM.')
                upload = DATA / ('upload-'+secrets.token_hex(8)+suffix)
                DATA.mkdir(exist_ok=True)
                try:
                    upload.write_bytes(body)
                    with self.server.mutation_lock:
                        clip = import_clip(upload)
                    clip['name'] = Path(name).name
                    write_json(DATA/clip['id']/'clip.json', clip)
                    return self.send(200, clip)
                finally:
                    upload.unlink(missing_ok=True)
            value = json.loads(body)
            if self.path == '/api/compare':
                return self.send(200, compare(value))
            if self.path == '/api/save':
                with self.server.mutation_lock:
                    write_json(DATA/'project.json', value)
                return self.send(200, {'ok': True})
            self.send(404, {'error': 'Not found'})
        except Exception as e:
            self.send(400, {'error': str(e)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    server = sub.add_parser('serve')
    server.add_argument('--port', type=int, default=8767)
    server.add_argument('--open-browser', dest='open_browser', action='store_true')
    server.add_argument('--no-browser', dest='open_browser', action='store_false')
    imp = sub.add_parser('import')
    imp.add_argument('video')
    comp = sub.add_parser('compare')
    comp.add_argument('project')
    comp.add_argument('--output')
    args = parser.parse_args()
    try:
        if args.command == 'serve':
            httpd = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
            httpd.token = secrets.token_hex(32)
            httpd.mutation_lock = threading.Lock()
            print(f'Feelprint ready: http://127.0.0.1:{httpd.server_port}', flush=True)
            if args.open_browser:
                webbrowser.open(f'http://127.0.0.1:{httpd.server_port}')
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                httpd.server_close()
            return
        result = import_clip(args.video) if args.command == 'import' else compare(load(args.project))
        if getattr(args, 'output', None):
            write_json(args.output, result)
        print(json.dumps({'ok': True, 'result': result}, sort_keys=True, allow_nan=False))
    except Exception as e:
        print(json.dumps({'ok': False, 'error': str(e)}, sort_keys=True))
        sys.exit(1)

if __name__ == '__main__':
    main()
