"""Check that every edge plug faces outwards: python check_plugs.py board.kicad_pcb J1 J2 ... (KiCad's Python)."""
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); m=pcbnew.ToMM
for f in b.GetFootprints():
    if f.GetReference() in sys.argv[2:]:
        c=f.GetPosition(); s=[p.GetPosition() for p in f.Pads() if p.GetNumber() in("1","2","3","4","A4","B4","A9")]
        x=sum(m(p.x) for p in s)/len(s)-100; y=100-sum(m(p.y) for p in s)/len(s); print(f.GetReference(),"centre (%.1f,%.1f) pins (%.1f,%.1f)"%(m(c.x)-100,100-m(c.y),x,y),"OK" if abs(x)+abs(y)<abs(m(c.x)-100)+abs(100-m(c.y)) or max(abs(x),abs(y))<max(abs(m(c.x)-100),abs(100-m(c.y))) else "WRONG WAY")
