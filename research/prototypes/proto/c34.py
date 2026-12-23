"""C34 (research/prereg_c34.md): the scripts of C26 and C27 as they are, on ContinuLoc's Swiss scenes. The data module visloc_zero is
replaced by swiss.py, and nothing else changes. Run it in a directory of its own for every ZOOM.
usage there: ZOOM=1|2 FL=zurich_01_same PART=0/4 c34.py p_c26.py      ZOOM=2 SET=p0of4 KEY=zurich_01_same c34.py p_c27.py
             c34.py queue WORKERS JOB ...     a job is  c26:FLIGHT:k/n[:EVERY]  or  c27:FLIGHT:k/n ; every job writes its own file, done jobs are skipped
             DEV=n: the runs use n training photos per scene in place of the test photos
SET=pKofN gives the second pass the share K of N of the photos that C27 processes again; the width comes from all photos, as in C27."""
import os, re, runpy, subprocess, sys, time
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P)


def queue(workers, jobs):
    run, todo = [], list(jobs)
    while run or todo:
        while todo and len(run) < workers:
            kind, fl, part, *ev = todo.pop(0).split(":"); k, n = part.split("/"); env = dict(os.environ); e = f"_every{ev[0]}" if ev else ""
            if kind == "c26":
                env.update(FL=fl, PART=part, **({"EVERY": ev[0]} if ev else {})); out = f"c26_{fl}{e}" + (f"_part{k}of{n}" if int(n) > 1 else "")
            else:
                env.update(SET=f"p{k}of{n}", KEY=fl); out = f"c27_p{k}of{n}_{fl}"
            if not os.path.exists(out + ".json"):
                run.append((out, subprocess.Popen([sys.executable, os.path.abspath(__file__), f"p_{kind}.py"], env=env, stdout=open(out + ".log", "w"), stderr=subprocess.STDOUT)))
        for o, p in [x for x in run if x[1].poll() is not None]:
            run.remove((o, p)); print(time.strftime("%H:%M:%S"), o, "done" if p.returncode == 0 else f"FAILED {p.returncode}", len(todo), "waiting", flush=True)
        time.sleep(2)


if sys.argv[1] == "queue":
    queue(int(sys.argv[2]), sys.argv[3:])
else:
    import swiss
    sys.modules["visloc_zero"] = swiss; m = re.fullmatch(r"p(\d+)of(\d+)", os.environ.get("SET", ""))
    if m:
        import c27
        k, n, again, seen = int(m[1]), int(m[2]), c27.again, [0]

        def share(r):
            if not again(r):
                return False
            seen[0] += 1; return (seen[0] - 1) % n == k
        c27.again = share
    sys.argv = sys.argv[1:]; runpy.run_path(os.path.join(P, sys.argv[0]), run_name="__main__")
