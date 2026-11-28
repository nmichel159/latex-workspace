"""Convert an abstract matrix (absa.py output) into a gen.py design JSON.  Usage: tojson.py MATRIX.json OUT.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from real import realize  # noqa: E402

o = json.load(open(sys.argv[1]))
d = realize(o["cell"])
json.dump(d.to_json(), open(sys.argv[2], "w"))
print("written", sys.argv[2])
