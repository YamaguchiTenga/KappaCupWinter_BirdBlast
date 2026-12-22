"""固定道の再生成。Floor内の木橋・遺跡・野営地モデルを使う現行版へ委譲する。"""
from pathlib import Path
import sys,runpy
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]) if len(sys.argv)>1 else here.parents[5]
out=Path(sys.argv[2]) if len(sys.argv)>2 else here.parent
sys.argv=[str(here/'build_canyon_model_route.py'),str(root),str(out)]
runpy.run_path(sys.argv[0],run_name='__main__')
