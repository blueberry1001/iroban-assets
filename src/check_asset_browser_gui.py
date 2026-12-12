"""Test the actual Asset Browser index in a disposable foreground Blender session.

Run Blender with a temporary BLENDER_USER_CONFIG and --factory-startup, then
-P this script -- LIBRARY_FOLDER REPORT.json. The test exits Blender when done.
"""
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import bpy


def run():
    folder, output = (Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:])
    if bpy.data.filepath or bpy.app.background or '--factory-startup' not in sys.argv or not os.environ.get('BLENDER_USER_CONFIG'):
        raise RuntimeError('Use a new, foreground --factory-startup process with a temporary BLENDER_USER_CONFIG.')
    libfile = folder/'IROBAN-Assets.blend'
    with bpy.data.libraries.load(str(libfile), assets_only=True) as (source, _):
        expected = {n for attr in ('objects', 'materials', 'collections', 'node_groups') for n in getattr(source,attr)}
    with bpy.data.libraries.load(str(libfile), assets_only=True) as (source, destination):
        destination.objects = list(source.objects)

    catalog = next(line.split(':')[0] for line in (folder/'blender_assets.cats.txt').read_text(encoding='utf-8').splitlines()
                   if ':色版/配置用:' in line)
    placeables = {obj.name for obj in destination.objects if obj.asset_data.catalog_id == catalog}
    prefs = bpy.context.preferences
    prefs.use_preferences_save = False
    prefs.view.show_splash = False
    prefs.view.language = 'ja_JP'
    prefs.view.use_translate_interface = True
    bpy.ops.preferences.asset_library_add(directory=str(folder))
    lib = next(a for a in prefs.filepaths.asset_libraries if Path(a.path) == folder)
    lib.name = 'IROBAN'
    lib.import_method = 'APPEND_REUSE'
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type=='VIEW_3D')
    area.type = 'FILE_BROWSER'
    area.ui_type = 'ASSETS'
    started = time.monotonic()
    state = {'stage': 0, 'source_sha256': hashlib.sha256(libfile.read_bytes()).hexdigest()}

    def update():
        try:
            if time.monotonic()-started > 90:
                raise TimeoutError('The asset index or catalog did not finish loading.')
            params = area.spaces.active.params
            if params is None:
                return .5
            if state['stage']==0:
                params.asset_library_reference = lib.name
                params.display_size = 128
                state['stage'] = 1
                return 1.0
            region = next(r for r in area.regions if r.type=='WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                if state['stage'] in (1, 2):
                    bpy.ops.file.select_all(action='SELECT')
                    names = {asset.name for asset in bpy.context.selected_assets}
                    if state['stage']==1:
                        if names != expected:
                            return .5
                        state['visible'] = sorted(names)
                        bpy.ops.file.select_all(action='DESELECT')
                        params.catalog_id = catalog
                        state['stage'] = 2
                        return 1.0
                    if names != placeables:
                        return .5
                    state['filtered'] = sorted(names)
                    bpy.ops.file.select_all(action='DESELECT')
                    state['stage'] = 3
                    area.tag_redraw()
                    return 5.0
                state.update(result='PASS', blender=bpy.app.version_string)
        except Exception:
            state.update(result='FAIL', error=traceback.format_exc())
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        # Allow a test harness to capture the live display, then close this
        # isolated process without saving its project or preferences.
        def quit_test_session():
            bpy.ops.wm.quit_blender()

        bpy.app.timers.register(quit_test_session, first_interval=3)
        return None

    bpy.app.timers.register(update, first_interval=1)


if __name__ == '__main__':
    run()
