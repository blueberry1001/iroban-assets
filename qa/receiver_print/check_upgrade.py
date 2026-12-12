"""Verify replacing an append source in place in a project already using v1.7."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import bpy

NAME='IROBAN • 04 網点'
GROUP='IROBAN • 影の網点'


def run(old_zip, new_source, output):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=root/'IROBAN-Assets.blend'
        with ZipFile(old_zip) as package:
            entry,=(n for n in package.namelist() if n.endswith('.blend'))
            source.write_bytes(package.read(entry))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add()
        obj=bpy.context.object
        def append(reuse):
            return bpy.ops.wm.append(filename=NAME,directory=str(source)+'/Material/',
                                     do_reuse_local_id=reuse,use_recursive=True)
        assert append(True)=={'FINISHED'}
        old=bpy.data.materials[NAME]
        obj.data.materials.append(old)
        assert old.node_tree.nodes[GROUP].inputs.get('実寸で揃える') is None
        path=root/'Existing.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
        shutil.copyfile(new_source,source)
        bpy.ops.wm.open_mainfile(filepath=str(path))
        obj=bpy.context.scene.objects[0]
        old=obj.data.materials[0]
        previous=set(bpy.data.materials)
        assert append(True)=={'FINISHED'}
        reuse_added = list(set(bpy.data.materials)-previous)
        reuse_has_new_control=any(m.node_tree.nodes[GROUP].inputs.get('実寸で揃える') is not None for m in reuse_added)
        assert obj.data.materials[0]==old
        before=set(bpy.data.materials)
        assert append(False)=={'FINISHED'}
        added,=set(bpy.data.materials)-before
        assert added.node_tree.nodes[GROUP].inputs['実寸で揃える'].default_value
        obj.data.materials[0]=added
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Updated.blend'))
        source.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(root/'Updated.blend'))
        assert bpy.context.scene.objects[0].data.materials[0].node_tree.nodes[GROUP].inputs['実寸で揃える'].default_value
        assert bpy.data.materials[NAME].node_tree.nodes[GROUP].inputs.get('実寸で揃える') is None
        report={'result':'PASS','blender':bpy.app.version_string,'reuse_new_materials':len(reuse_added),
                'reuse_new_material_exposes_new_control':reuse_has_new_control,
                'plain_append_new_material_available':True,'legacy_material_retained':True,'reopen_without_library':True}
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(report,indent=2)+'\n')
        print(report)


if __name__=='__main__':
    run(*(Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]))
