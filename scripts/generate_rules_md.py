from el.linter import get_rule_reference

def main():
    rules = get_rule_reference()
    print("# Lint Rules\n")
    print("Code | Default | Description")
    print("--- | --- | ---")
    for r in rules:
        code = r.get('code','')
        default = r.get('default_level','')
        desc = r.get('description','').replace('\n',' ')
        print(f"{code} | {default} | {desc}")
        hint = r.get('hint')
        if hint:
            print(f"\n> Hint: {hint}\n")

if __name__ == '__main__':
    main()
