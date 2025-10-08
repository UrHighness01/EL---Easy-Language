# Demonstration of pure stdlib fs overlay (path helpers)
# Run with EL_PURE_STD_FS=1 (or EL_PURE_STDLIB=1) to prefer el/pure_stdlib/fs.el

sep = '/'
try:
    sep = get_os_sep()
except:
    sep = '/'

p = join('a', 'b', 'c.txt')
print('join:', p)
print('basename:', basename(p))
print('dirname:', dirname(p))
print('ext:', ext(p))
print('split:', split(p))
print('splitext:', splitext(p))
print('stem:', stem(p))
print('isabs("' + p + '"):', isabs(p))

dupe = sep + sep + 'root' + sep + sep + 'file.txt'
print('normalize("' + dupe + '"):', normalize(dupe))

list1 = 'a' + sep + 'b' + sep + 'c'
list2 = 'a' + sep + 'b' + sep + 'd'
print('commonprefix([list1, list2]) =', commonprefix([list1, list2]))
print('commonpath([list1, list2]) =', commonpath([list1, list2]))
print('relpath(list1, a/b) =', relpath(list1, 'a' + sep + 'b'))

print('normalize(a/./b/../c) =', normalize('a' + sep + '.' + sep + 'b' + sep + '..' + sep + 'c'))

print('splitdrive("C:' + sep + 'a' + sep + 'b") =', splitdrive('C:' + sep + 'a' + sep + 'b'))
print('with_suffix("a' + sep + 'b' + sep + 'c.txt", ".md") =', with_suffix('a' + sep + 'b' + sep + 'c.txt', '.md'))
print('with_stem("a' + sep + 'b' + sep + 'c.txt", "name") =', with_stem('a' + sep + 'b' + sep + 'c.txt', 'name'))
