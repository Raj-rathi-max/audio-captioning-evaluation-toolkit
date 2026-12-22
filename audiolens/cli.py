import argparse,json
from pathlib import Path
from .engine import benchmark
def main():
    p=argparse.ArgumentParser(description="Reproduce all 30 AudioLens fixtures")
    p.add_argument("--out",default="artifacts/benchmark.json");a=p.parse_args()
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(benchmark(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(benchmark()["summary"],indent=2))
if __name__=="__main__":main()
