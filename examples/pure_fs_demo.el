# Demo for pure stdlib fs overlay
# Run with EL_PURE_STD_FS=1 (or EL_PURE_STDLIB=1) to use el/pure_stdlib/fs.el helpers

import fs


def show(title, value):
    print(title, '=', value)


def main():
    show('join(a,b,c)', fs.join('a', 'b', 'c'))
    show('join(/a/,/b,c)', fs.join('/a/', '/b', 'c'))
    show('basename(/a/b/c.txt)', fs.basename('/a/b/c.txt'))
    show('dirname(/a/b/c.txt)', fs.dirname('/a/b/c.txt'))
    show('ext(file.tar.gz)', fs.ext('file.tar.gz'))

main()
