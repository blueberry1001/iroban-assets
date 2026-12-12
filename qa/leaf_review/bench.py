"""Run from normal Python on Linux: python bench.py IROBAN-Assets.blend benchmark.json

Each run starts a new Blender 4.3.2 process. The launcher uses only the Python
standard library. Blender receives a copy of the frozen library in a temp folder.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time


EXPECTED = "8480d8bcfd12cd343b6a950e912ef89aed405a67623d9ec0cb7ff3f001eb2058"
ASSET = "IROBAN • 配置用 06 葉のパッチ"
CASES = {"1x0": (1,0), "1x8": (1,8), "1x16": (1,16), "1x25": (1,25), "10x16": (10,16)}
REPEATS = 4
WARMUPS = 6
BLOCKS = 48


def summarize(data):
    ordered = sorted(data)
    return {"median": round(statistics.median(ordered), 4),
            "p95": round(ordered[math.ceil(len(ordered)*.95)-1], 4),
            "min": round(ordered[0], 4), "max": round(ordered[-1], 4)}


def cpu_stat():
    return {k:int(v) for k,v in (line.split() for line in Path("/sys/fs/cgroup/cpu.stat").read_text().splitlines())}


def resources(start, end):
    return {k:end[k]-v for k,v in start.items() if k in end}


def worker(source, dest, seed):
    import bpy
    assert bpy.app.version_string == "4.3.2", bpy.app.version_string
    assert hashlib.sha256(source.read_bytes()).hexdigest() == EXPECTED
    bpy.ops.wm.read_factory_settings(use_empty=True)
    single = bpy.context.scene
    many = bpy.data.scenes.new("10 distinct patch objects")
    directory = str(source/"Object") + os.sep
    assert bpy.ops.wm.append(directory=directory, filename=ASSET, link=False) == {"FINISHED"}
    template = bpy.data.objects[ASSET]
    if template.name not in single.objects:
        single.collection.objects.link(template)
    batch = []
    for i in range(10):
        host = template.copy()
        host.data = template.data.copy()
        host.location = ((i%5)*6, (i//5)*6, 0)
        many.collection.objects.link(host)
        batch.append(host)
    assert len({b.data.as_pointer() for b in batch}) == 10
    assert len({b.modifiers[0].as_pointer() for b in batch}) == 10
    assert len({b.modifiers[0].node_group.as_pointer() for b in batch}) == 1
    key = next(s.identifier for s in template.modifiers[0].node_group.interface.items_tree if s.name == "密度")
    observed = {}
    rng = random.Random(seed)

    def edit(objects, count, graph):
        density = count / 25
        for obj in objects:
            obj.modifiers[0][key] = density
            obj.update_tag()
        bpy.context.view_layer.update()
        verts = faces = 0
        for obj in objects:
            mesh = obj.evaluated_get(graph).data
            verts += len(mesh.vertices)
            faces += len(mesh.polygons)
        return verts, faces

    def trial(label):
        n,count = CASES[label]
        scene, objects = (single,[template]) if n == 1 else (many,batch)
        bpy.context.window.scene = scene
        graph = bpy.context.evaluated_depsgraph_get()
        before = 1 if count == 0 else count - 1
        assert edit(objects, before, graph) == (77*n*before,64*n*before)
        start_cpu = time.process_time_ns()
        start = time.perf_counter_ns()
        geom = edit(objects, count, graph)
        wall_ns = time.perf_counter_ns() - start
        cpu_ns = time.process_time_ns() - start_cpu
        assert geom == (77*n*count,64*n*count), (label,geom)
        observed[label] = geom
        return [round(wall_ns/1e6,5),round(cpu_ns/1e6,5)]

    samples = {k: [] for k in CASES}
    for i in range(WARMUPS + BLOCKS):
        order = list(CASES)
        rng.shuffle(order)
        for label in order:
            clocks = trial(label)
            if i >= WARMUPS:
                samples[label].append(clocks)
    result = {"order_seed":seed,"vertices_faces":observed,"samples_wall_cpu_ms":samples,
              "per_case":{k:{"wall_ms":summarize([s[0] for s in v]),
                             "process_cpu_ms":summarize([s[1] for s in v])} for k,v in samples.items()}}
    dest.write_text(json.dumps(result))


def run(source, dest):
    assert hashlib.sha256(source.read_bytes()).hexdigest() == EXPECTED
    cpu_model = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                     if line.startswith("model name"))
    env = {**os.environ, "LP_NUM_THREADS":"2", "OMP_NUM_THREADS":"2",
           "OPENBLAS_NUM_THREADS":"1"}
    runs = []
    with tempfile.TemporaryDirectory(prefix="iroban-leaf-bench-") as tmp:
        folder = Path(tmp)
        copied = folder / source.name
        copied.write_bytes(source.read_bytes())
        env.update(XDG_CONFIG_HOME=str(folder/"config"), XDG_CACHE_HOME=str(folder/"cache"))
        for i in range(REPEATS):
            out = folder / f"run-{i}.json"
            # Cgroup utilization shortly before each launch captures other activity
            # here, independent of unrelated services outside the container.
            baseline = cpu_stat()
            wall = time.perf_counter_ns()
            time.sleep(1)
            quiet = resources(baseline,cpu_stat())
            baseline_sec = (time.perf_counter_ns()-wall)*1e-9
            run_pre = cpu_stat()
            cmd = ["blender","-b","--factory-startup","--offline-mode","-t","2","--python-exit-code","1",
                   "-P",str(Path(__file__).resolve()),"--",str(copied),str(out),str(7103+i)]
            subprocess.run(cmd,env=env,check=True)
            run_delta = resources(run_pre,cpu_stat())
            r = json.loads(out.read_text())
            r["idle_probe"] = {"seconds":round(baseline_sec,4),
                                "mean_cpu_cores_used":round(quiet["usage_usec"]/(1e6*baseline_sec),4)}
            r["cgroup_delta_full_blender_process"] = run_delta
            runs.append(r)
    aggregate = {}
    for label, (patches,leaves) in CASES.items():
        samples = [s for run in runs for s in run["samples_wall_cpu_ms"][label]]
        medians = [r["per_case"][label]["wall_ms"]["median"] for r in runs]
        tails = [r["per_case"][label]["wall_ms"]["p95"] for r in runs]
        aggregate[label] = {"patch_objects":patches, "total_leaves":leaves*patches,
                            "vertices_faces":runs[0]["vertices_faces"][label], "n":len(samples),
                            "wall_ms":summarize([s[0] for s in samples]),
                            "process_cpu_ms":summarize([s[1] for s in samples]),
                            "between_run_median_wall_ms_range":[min(medians),max(medians)],
                            "between_run_p95_wall_ms_range":[min(tails),max(tails)]}
    report = {"result":"PASS","library_sha256":EXPECTED,"version":"Blender 4.3.2 Linux CLI",
              "system":{"cpu":cpu_model,"kernel":platform.release(),
                        "cpu_affinity":sorted(os.sched_getaffinity(0)),
                        "cpu_quota_period_us":Path("/sys/fs/cgroup/cpu.max").read_text().strip(),
                        "blender_command_threads":2,"OMP_NUM_THREADS":2,"background_mode":True},
              "method":{"fresh_blender_processes":REPEATS,"warmup_shuffled_blocks_per_process":WARMUPS,
                        "measured_shuffled_blocks_per_process":BLOCKS, "cases_in_each_block":list(CASES),
                        "percentile":"nearest rank p95; linear median; pooled and per-process results",
                        "timed":"Wall time for native per-object density writes, update_tag(), one synchronous view_layer.update(), evaluated mesh vertex and polygon count reads. Process CPU time covers the same operation plus two wall-clock calls.",
                        "before_each_sample":"Untimed one-leaf step to 1 for target 0, otherwise target-1. Evaluated source counts verified. Scene activation is untimed.",
                        "many_object_case":"Ten separate mesh objects and ten independent modifiers sharing the leaf node group; all density writes are followed by one dependency graph update.",
                        "excluded":"Cold import, scene switching, viewport/GPU drawing, render, interactive event handling, user hardware."},
              "aggregate":aggregate,"runs":runs}
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    if "--" in sys.argv:
        source,dest,seed = sys.argv[sys.argv.index("--")+1:]
        worker(Path(source),Path(dest),int(seed))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("source",type=Path)
        parser.add_argument("output",type=Path)
        options = parser.parse_args()
        run(options.source.resolve(),options.output.resolve())
