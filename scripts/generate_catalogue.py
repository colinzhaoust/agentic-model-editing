"""Generate or check all component pages; next read docs/catalogue.md."""
import argparse
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from agentic_model_editing.catalogue import documents


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    stale=[]
    for name,text in documents().items():
        path=root/name
        if args.check:
            if not path.exists() or path.read_text()!=text:
                stale.append(name)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(text)
    if stale:
        print('Stale generated docs: '+', '.join(stale))
    return bool(stale)


if __name__=='__main__':
    raise SystemExit(main())
