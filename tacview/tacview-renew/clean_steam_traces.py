import glob, os, re, sys

# Steam trace cleaner: removes AppID 1174860 / Tacview mentions
# 1. strip matching lines from D:\Steam\logs\*.txt
# 2. remove empty "1174860"{} block from config.vdf
# 3. localconfig.vdf: remove playtime block, language line, appticket
#    line, and neutralize nAppId inside the escaped-JSON UI state
# Byte-safe: everything is read/written as latin-1 (1 byte = 1 char)
# exit codes: 0 ok, 1 some files locked (rerun with Steam closed)

steam = sys.argv[1] if len(sys.argv) > 1 else 'D:\\Steam'
locked = 0

# ---- 1. logs ----
print('[logs] stripping lines mentioning 1174860/Tacview...')
for f in glob.glob(os.path.join(steam, 'logs', '*.txt')):
    try:
        data = open(f, 'rb').read().decode('latin-1')
    except Exception as e:
        print('    skip (locked?): %s (%s)' % (os.path.basename(f), e))
        locked += 1
        continue
    lines = data.split('\n')
    kept = [l for l in lines if '1174860' not in l and 'acview' not in l.lower()]
    if len(kept) != len(lines):
        try:
            open(f, 'wb').write('\n'.join(kept).encode('latin-1'))
            print('    stripped %4d lines: %s' % (len(lines) - len(kept), os.path.basename(f)))
        except Exception as e:
            print('    WRITE FAILED (Steam running?): %s (%s)' % (os.path.basename(f), e))
            locked += 1

# ---- 2. config.vdf ----
print('[config.vdf] removing empty app block...')
cv = os.path.join(steam, 'config', 'config.vdf')
try:
    data = open(cv, 'rb').read().decode('latin-1')
    new, n_cfg = re.subn(r'"1174860"\s*\{\s*\}', '', data)
    if new != data:
        open(cv, 'wb').write(new.encode('latin-1'))
        print('    removed %d empty block(s) "1174860"{ }' % n_cfg)
    else:
        print('    nothing to remove')
except Exception as e:
    print('    FAILED: %s' % e)
    locked += 1

# ---- 3. localconfig.vdf ----
print('[localconfig.vdf] removing playtime block, language and appticket lines...')
lc = None
for p in glob.glob(os.path.join(steam, 'userdata', '*', 'config', 'localconfig.vdf')):
    lc = p
if not lc:
    print('    localconfig.vdf not found')
else:
    try:
        data = open(lc, 'rb').read().decode('latin-1')
        orig_len = len(data)

        def remove_block(text, key):
            needle = '"%s"' % key
            i = text.find(needle)
            while i != -1:
                k = i + len(needle)
                while k < len(text) and text[k] in ' \t\r\n':
                    k += 1
                if k < len(text) and text[k] == '{':
                    depth = 0
                    in_str = False
                    esc = False
                    m = k
                    ok = False
                    while m < len(text):
                        c = text[m]
                        if in_str:
                            if esc:
                                esc = False
                            elif c == '\\':
                                esc = True
                            elif c == '"':
                                in_str = False
                        else:
                            if c == '"':
                                in_str = True
                            elif c == '{':
                                depth += 1
                            elif c == '}':
                                depth -= 1
                                if depth == 0:
                                    ok = True
                                    break
                        m += 1
                    if ok:
                        end = m + 1
                        while end < len(text) and text[end] in ' \t\r\n':
                            end += 1
                        return text[:i] + text[end:]
                i = text.find(needle, i + 1)
            return text

        data = remove_block(data, '1174860')
        # simple key-value lines: language string + appticket
        data, n1 = re.subn(r'"1174860"\s+"[0-9A-Fa-f]+"', '', data)
        # neutralize nAppId inside escaped-JSON UI state
        data, n2 = re.subn(r'\\"nAppId\\":1174860', '\\"nAppId\\":0', data)
        if len(data) != orig_len or n1 or n2:
            open(lc, 'wb').write(data.encode('latin-1'))
            print('    block removed, %d kv-lines removed, %d nAppId neutralized' % (n1, n2))
        else:
            print('    nothing to remove')
        # sanity: brace balance
        bal = data.count('{') - data.count('}')
        print('    brace balance check: %d (0 = valid)' % bal)
    except Exception as e:
        print('    FAILED: %s' % e)
        locked += 1

print('done. locked/failed files: %d' % locked)
sys.exit(1 if locked else 0)
