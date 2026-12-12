"""Run IROBAN's Blender checks from a normal Python interpreter."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blend', type=Path)
    parser.add_argument('output', type=Path, help='New output directory')
    parser.add_argument('--blender', default='blender', help='Blender executable')
    parser.add_argument('--suite', choices=['all', 'materials', 'outputs', 'knobs', 'lights', 'halftone', 'motion', 'array'], default='all')
    args = parser.parse_args()
    source = args.blend.resolve(strict=True)
    if not source.is_file():
        parser.error("Select a saved .blend file.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    checksum = hashlib.sha256(source.read_bytes()).hexdigest()
    cases = [
        ('materials', 'check_kit.py', [output/'materials'], output/'materials/verification.json'),
        ('outputs', 'check_outputs.py', [output/'outputs'], output/'outputs/verification.json'),
        ('knobs', 'check_knob.py', [output/'knobs.json', output/'knobs.png'], output/'knobs.json'),
        ('lights', 'check_lights.py', [output/'lights'], output/'lights/verification.json'),
        ('halftone', 'check_halftone.py', [output/'halftone', output/'halftone.png'], output/'halftone/verification.json'),
        ('array', 'check_array.py', [output/'array', output/'array.png'], output/'array/verification.json'),
        ('motion', 'check_motion.py', [output/'motion.json', output/'motion.mp4'], output/'motion.json')]
    for key, script, paths, report_path in cases:
        if args.suite not in ('all', key):
            continue
        log = output / f'{key}.log'
        print(f'{key}  {log}', flush=True)
        command = [args.blender, '-b', '--factory-startup', str(source), '--python-exit-code', '1',
                   '-P', str(HERE / script), '--', *map(str, paths)]
        with log.open('wb') as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            raise SystemExit(f'{key} failed. See {log}')
        report = json.loads(report_path.read_text(encoding='utf-8'))
        if report.get('result') != 'PASS' or report.get('source_sha256') != checksum:
            raise SystemExit(f'{key} report refers to a different file: {report_path}')
    if hashlib.sha256(source.read_bytes()).hexdigest() != checksum:
        raise RuntimeError('The input file changed during verification.')
    print('PASS', source.name, checksum)


if __name__ == '__main__':
    main()
