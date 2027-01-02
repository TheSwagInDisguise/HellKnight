"""lldb helper: after a crash, asks malloc_history who freed the memory the registers point at."""
import subprocess
def __lldb_init_module(debugger, _):
    p = debugger.GetSelectedTarget().GetProcess()
    t = p.GetSelectedThread()
    print('STOPPED', t.GetName(), t.GetStopDescription(300))
    seen = set()
    for n in range(0, 4):
        f = t.GetFrameAtIndex(n)
        print('FRAME', n, f.GetFunctionName())
        for r in (f.GetRegisters()[0] if f.GetRegisters().GetSize() else []):
            v = r.GetValueAsUnsigned()
            if n == 0: print('  ', r.GetName(), hex(v))
            if not (0x100000000 < v < 0x800000000000) or v in seen or r.GetName() in ('pc', 'lr', 'sp', 'fp'): continue
            seen.add(v)
    import lldb
    for v in sorted(seen):
        try:
            o = subprocess.run(['malloc_history', str(p.GetProcessID()), hex(v)], capture_output=True, text=True, timeout=60).stdout
        except Exception as e:
            print('malloc_history', hex(v), e); continue
        o = '\n'.join(l[:1800] for l in o.split('\n') if 'FREE' in l or 'ALLOC' in l)
        if o: print('HISTORY', hex(v)); print('\n'.join(o.split('\n')[-4:]))
