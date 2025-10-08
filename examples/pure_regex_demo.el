# Run with EL_PURE_STD_REGEX=1 (or EL_PURE_STDLIB=1) to prefer el/pure_stdlib/regex.el

from regex import match, search, findall, sub, split, fullmatch, escape, compile, IGNORECASE, MULTILINE, DOTALL

def main():
    s = 'abc 123 xyz 456'
    print('match ^abc:', match('^abc', s))
    print('search \\d+:', search('[0-9]+', s))
    print('findall words:', findall('[a-z]+', s))
    print('split spaces:', split(' +', 'a   b    c'))
    print('sub digits -> X:', sub('[0-9]+', 'X', s))
    print('fullmatch digits (12345):', fullmatch('[0-9]+', '12345') is not None)
    print('fullmatch digits (123a):', fullmatch('[0-9]+', '123a') is not None)
    print('escape .+*?:', escape('.+*?'))
    # Flags and shorthands
    print('IGNORECASE:', search('abc', 'ABC', IGNORECASE) is not None)
    print('MULTILINE ^:', search('^world', 'hello\nworld', MULTILINE) is not None)
    print('DOTALL . across newline:', search('a.b', 'a\nb', DOTALL) is not None)
    print('shorthand \\d:', search('^\d+$', '123') is not None)
    print('class negation [^a]:', search('[^a]', 'bbb') is not None)
    # compiled flags
    p = compile('^abc$', IGNORECASE)
    print('compiled IGNORECASE:', fullmatch(p, 'ABC') is not None)

if __name__ == '__main__':
    main()
