# Pure EL Names Module — random name generator
import random_pure

def _parts():
    return _build_parts()

def _build_parts():
    p = {}
    p["prefixes"] = ["Al", "An", "Ar", "Ber", "Bri", "Cal", "Cyn", "Dal", "Eli", "El", "Em", "Eri", "Fa", "Ga", "Gri", "Ha", "He", "Id", "I", "Io", "Ja", "Je", "Ka", "Ke", "La", "Li", "Lu", "Ma", "Me", "Na", "Ne", "Ni", "Ol", "On", "Or", "Pa", "Pe", "Qui", "Ra", "Re", "Ro", "Sa", "Se", "Si", "Ta", "Te", "Tho", "Ty", "Ul", "Um", "Va", "Ve", "Vi", "Wa", "We", "Wil", "Wy", "Xa", "Yo", "Za"]
    p["middles"] = ["a", "e", "i", "o", "la", "li", "lo", "na", "ni", "no", "ra", "ri", "ro", "ma", "mi", "mo"]
    p["suffixes"] = ["a", "e", "i", "o", "us", "ia", "on", "an", "en", "ar", "is", "os", "um", "or"]
    p["last_prefixes"] = ["Black", "Brown", "Green", "Grey", "White", "Stone", "Wood", "Meadow", "River", "Lake", "Hill", "Ford", "Bri", "Ca", "Du", "Fa", "Fi", "Ga", "Ha", "Jo", "Ke", "La", "Ma", "Mo", "No", "Pa", "Pen", "Qui", "Ra", "Re", "Ro", "Sa", "Si", "St", "Ta", "Va", "Wa"]
    p["last_suffixes"] = ["son", "ton", "ley", "ford", "wood", "field", "dale", "gate", "bury", "wick", "ham", "shaw", "more", "well", "worth", "land", "holm", "beck", "by", "thorpe"]
    return p

def first_name(rng):
    p = _parts()
    pre = random_pure.choice(rng, p["prefixes"])
    mid = random_pure.choice(rng, p["middles"])
    suf = random_pure.choice(rng, p["suffixes"])
    return pre + mid + suf

def last_name(rng):
    p = _parts()
    pre = random_pure.choice(rng, p["last_prefixes"])
    suf = random_pure.choice(rng, p["last_suffixes"])
    return pre + suf

def full_name(rng):
    return first_name(rng) + " " + last_name(rng)
