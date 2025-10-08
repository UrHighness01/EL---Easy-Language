# Consolidated demonstration of pure stdlib overlays
# Run with EL_PURE_STDLIB=1 (or per-module flags) to prefer el/pure_stdlib/*

# math
print('math.median_low([1,3,2,4]) =', median_low([1,3,2,4]))
print('math.median_high([1,3,2,4]) =', median_high([1,3,2,4]))
print('math.gcd(54,24) =', gcd(54,24))

# text
print('text.partition:', partition('key:value:rest', ':'))
print('text.center:', center('EL', 6, '-'))

# fs
sep = '/'
try:
    sep = get_os_sep()
except:
    sep = '/'
print('fs.join:', join('a', 'b', 'c.txt'))
print('fs.with_suffix:', with_suffix('a' + sep + 'b' + sep + 'c.txt', '.md'))

# datetime
print('datetime.date_diff_ymd:', date_diff_ymd(2025,10,1, 2025,10,7))
print('datetime.date_range_ymd:', date_range_ymd(2025,10,1, 2025,10,3))

# regex
pat = compile('^foo.*bar$', IGNORECASE | DOTALL)
print('regex.match:', match(pat, 'FoO\nxxbar') is not None)
