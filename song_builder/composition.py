"""Deterministic composition primitives and standards-compliant MIDI export."""
import json
import math
import struct
from pathlib import Path

from .brief import SongBrief

NOTES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
MAJOR = [0,2,4,5,7,9,11]
MINOR = [0,2,3,5,7,8,10]
PROGRESSIONS = {"uplifting":[0,4,5,3],"emotional":[5,3,0,4],"romantic":[0,5,3,4],
"dark":[0,5,2,6],"energetic":[0,5,3,4],"calm":[0,3,0,4],"epic":[0,5,3,4],"hopeful":[0,4,5,3]}

def make_arrangement(brief: SongBrief):
    scale = MINOR if brief.mood in {"emotional","dark"} else MAJOR
    root = NOTES.index(brief.key)
    bars = max(4, math.ceil(brief.duration_seconds * brief.bpm / 240))
    chords, melody = [], []
    for bar in range(bars):
        degree = PROGRESSIONS[brief.mood][bar % 4]
        triad = [scale[(degree+i)%7] for i in (0,2,4)]
        chords.append({"bar":bar,"notes":[60+root+n-12 for n in triad]})
        for beat in range(4):
            melody.append({"beat":bar*4+beat,"note":72+root+scale[(degree+beat*2)%7]})
    return {"title":brief.title,"bpm":brief.bpm,"bars":bars,"chords":chords,"melody":melody}

def _vlq(value):
    out=[value & 127]; value >>= 7
    while value: out.insert(0,(value & 127)|128); value >>= 7
    return bytes(out)

def write_midi(data, path):
    ppq=480; tempo=round(60000000/data["bpm"])
    events=[(0,b"\xff\x51\x03"+tempo.to_bytes(3,"big"))]
    for chord in data["chords"]:
        start=chord["bar"]*ppq*4
        for note in chord["notes"]:
            events += [(start,bytes([0x90,note,62])),(start+ppq*3,bytes([0x80,note,0]))]
    for item in data["melody"]:
        start=item["beat"]*ppq; note=item["note"]
        events += [(start,bytes([0x90,note,78])),(start+ppq,bytes([0x80,note,0]))]
    events.sort(key=lambda x:x[0]); track=bytearray(); previous=0
    for tick,payload in events:
        track.extend(_vlq(tick-previous)); track.extend(payload); previous=tick
    track.extend(b"\x00\xff\x2f\x00")
    Path(path).write_bytes(b"MThd"+struct.pack(">IHHH",6,0,1,ppq)+b"MTrk"+struct.pack(">I",len(track))+track)

def save_arrangement(data,path):
    Path(path).write_text(json.dumps(data,indent=2),encoding="utf-8")
