"""Build one program: build.py portrait|look|tests [--native]. Needs `make native`. Through the C back end unless --native."""
import subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=HERE/"build";sys.path.insert(0,str(HERE))
from sources import PROGRAMS
def go(*c): subprocess.run([str(x) for x in c],cwd=ROOT,check=True)
def build(name,native=False):
    OUT.mkdir(exist_ok=True);src=PROGRAMS[name]
    if native: go("build/capstanc-native","native","--strict","--release","--root",".","--rt","lib/native/rt.cap","-o",OUT/f"{name}-native",*src);(OUT/f"{name}-native").chmod(0o700);return
    if name=="tests": go("build/capstanc","test","--root",".","-o",OUT/"tests.c",*src)
    else: go("build/capstanc","build","--strict","--release","--root",".","-o",OUT/f"{name}.c",*src)
    go("cc","-O3","-w","-std=gnu11","-Iruntime",OUT/f"{name}.c","-o",OUT/name)
if __name__=="__main__": build(sys.argv[1],"--native" in sys.argv)
