"""Make test hex with pipeline_kit + Python truth for r17_test.js"""
from _drill import *
import json, pipeline_kit as pk
s = pk.demo_stream(); stream = s[0] if isinstance(s, tuple) else s
pkts = list(pk.split_stream(stream)); stream2 = stream + pkts[5]          # append a replayed packet
import sqlite3; st = pk.ingest(stream2, sqlite3.connect(':memory:'))
json.dump({'hex': stream2.hex(), 'truth': st}, open(f'{OUT}/r17_case.json', 'w')); print(st, len(stream2), 'bytes')
