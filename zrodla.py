"""
ROZDANIA - jedyne miejsce, gdzie sa adresy zrodel danych.

Napisane od zera. Nic nie jest kopiowane z innego projektu.
Kazde zrodlo ma tu jedna funkcje i jeden docelowy katalog w bazie.

UWAGA: to jest lista zrodel, nie biblioteka gier. Co zrodlo realnie
oddaje, jest opisane w jego slowniku "co_daje" - nie obiecujemy
wiecej niz archiwum oddaje.
"""
import ipaddress
import socket
import urllib.parse

# ---------------------------------------------------------------- platformy
# Klucz wewnetrzny -> (etykieta, wzorce szukania w archive.org, rozszerzenia)
# Kolejnosc wazna: UI filtruje wg tego.
PLATFORMY = {
    "ps1": {
        "nazwa": "PlayStation",
        "zapytania": ["identifier:psx* AND mediatype:software",
                      "subject:PlayStation AND mediatype:software"],
        "rozszerzenia": (".bin", ".cue", ".pbp", ".ecm", ".iso", ".chd", ".m3u"),
    },
    "ps2": {
        "nazwa": "PlayStation 2",
        "zapytania": ["identifier:ps2* AND mediatype:software",
                      "title:(PlayStation 2) AND mediatype:software"],
        "rozszerzenia": (".iso", ".bin", ".cue"),
    },
    "ps3": {
        "nazwa": "PlayStation 3",
        "zapytania": ["identifier:ps3* AND mediatype:software",
                      "title:(PlayStation 3) AND mediatype:software"],
        "rozszerzenia": (".iso", ".pkg"),
    },
    "psp": {
        "nazwa": "PSP",
        "zapytania": ["identifier:psp* AND mediatype:software",
                      "title:(PlayStation Portable) AND mediatype:software"],
        "rozszerzenia": (".iso", ".cso", ".pbp"),
    },
    "xbox": {
        "nazwa": "Xbox",
        "zapytania": ["identifier:xbox* AND mediatype:software"],
        "rozszerzenia": (".iso", ".xex", ".bin", ".cue"),
    },
    "xbox360": {
        "nazwa": "Xbox 360",
        "zapytania": ["identifier:xbox360* AND mediatype:software",
                      "title:(Xbox 360) AND mediatype:software"],
        "rozszerzenia": (".iso", ".xex"),
    },
    "gc": {
        "nazwa": "GameCube",
        "zapytania": ["identifier:gamecube* AND mediatype:software"],
        "rozszerzenia": (".iso", ".gcm", ".gcz"),
    },
    "dc": {
        "nazwa": "Dreamcast",
        "zapytania": ["identifier:dreamcast* AND mediatype:software"],
        "rozszerzenia": (".iso", ".cdi", ".chd", ".gdi"),
    },
    "n64": {
        "nazwa": "Nintendo 64",
        "zapytania": ["identifier:n64* AND mediatype:software"],
        "rozszerzenia": (".z64", ".n64", ".v64", ".zip"),
    },
    "snes": {
        "nazwa": "SNES",
        "zapytania": ["identifier:snes* AND mediatype:software"],
        "rozszerzenia": (".sfc", ".smc", ".fig", ".swc"),
    },
    "nes": {
        "nazwa": "NES",
        "zapytania": ["identifier:nes* AND mediatype:software"],
        "rozszerzenia": (".nes", ".fds", ".unf", ".zip"),
    },
    "gba": {
        "nazwa": "Game Boy Advance",
        "zapytania": ["identifier:gba* AND mediatype:software"],
        "rozszerzenia": (".gba", ".zip", ".7z"),
    },
    "genesis": {
        "nazwa": "Mega Drive / Genesis",
        "zapytania": ["identifier:genesis* AND mediatype:software"],
        "rozszerzenia": (".md", ".gen", ".smd", ".bin", ".zip"),
    },
    "software": {
        "nazwa": "Archive.org Software (kolekcja)",
        "zapytania": ["collection:software AND mediatype:software"],
        "rozszerzenia": (".iso", ".img", ".zip", ".7z", ".exe", ".bin", ".chd", ".rom"),
    },
}

# ---------------------------------------------------------------- archiwum.org
# UWAGA KRYTYCZNE: advancedsearch.php zwraca ZBIORY, nie tytuly gier.
# Jeden zbior to zwykle jedna paczka .zip z cala platforma, np.
# "psp-roms-dvd" -> 2 paczki po 4.4 GB, 6 plikow. Tytul gry w srodku
# NIE jest osobnym polem. Ten katalog pokazuje paczki, nie gry.
ARCHIWUM = {
    "nazwa": "archive.org",
    "co_daje": "zbiory ROM-ow (paczki) per platforma: identyfikator, tytul zbioru, "
               "rok, rozmiar calkowity, liczba plikow. NIE tytuly gier.",
    "co_nie_daje": "listy gier, okladek, osobnych wpisow na tytul gry",
    "szukaj": "https://archive.org/search?query={q}",
    "opisy": "https://archive.org/details/{ident}",
    "api_szukaj": "https://archive.org/advancedsearch.php",
    "api_meta": "https://archive.org/metadata/{ident}",
}

# ---------------------------------------------------------------- giveaway
# Publiczne strony z promocjami. Nie wymagaja konta, nie wymagaja klucza API.
# To sa linki do promocji - nic wiecej. Czy cos jest naprawde darmowe,
# da sie sprawdzic tylko prosac o strone sklepu (to robi pobierz.py --
# i dlatego kolumna "stan" w bazie nie jest zgadywana).
GIVEAWAY = [
    {
        "nazwa": "GamerPower",
        "adres": "https://www.gamerpower.com/api/giveaways",
        "strona": "https://www.gamerpower.com",
    },
    {
        "nazwa": "IndieGala",
        "adres": "https://freebies.indiegala.com/",
        "strona": "https://freebies.indiegala.com",
    },
    {
        "nazwa": "Epic Games Store",
        "adres": "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions",
        "strona": "https://store.epicgames.com",
    },
]

# ---------------------------------------------------------------- filtry tytulow
# Odrzucamy tytuly ktore udaja darmowa gre, a sa kosmetyka/moneta/klucz.
# Kazde slowo ma byc konkretne. NIE usuwamy slowa "pack" ani "bundle"
# bez kontekstu - "Witcher 3" to nie dodatek, a "Dying Light Weapon Pack" tak.
ODRZUC_SLOWA = (
    "skin", "armor", "armour", "outfit", "weapon skin", "costume",
    "avatar", "wallpaper", "soundtrack", "ost ", "artbook", "art book",
    "credit", "credits", "prime", "in-game item", "season pass",
    "dungeons and dragons", "patron", "tip jar", "supporter",
    "early access", "demo", "soundtrack edition", "virtual currency",
    "gems", "primogems", "coins", "koen", "credits key",
)

# Slowa ktore NA PEWNO sa gra, mimo zawieraja slowo odrzucane
# (np. "Soundfall", "Skin Deep"). Sprawdzane przed odrzuceniem.
ZAWSZE_GRA = (
    "soundfall", "skin deep", "bundle of", "package of",
)

# Klucz do kosmetyki/monety - NIE jest gra, nawet jesli slowo "armor" czy
# "skin" wystepuje wylacznie jako dopisek po myślniku albo w "Outfit".
# Te wzorce trzeba lapac w calosci tytulu, nie jako slowo w srodku zdania:
#   "007 First Light: Ops Radiant Outfit Key Giveaway"  -> klucz, nie gra
#   "The Witcher 3: Wild Hunt Remastered - Scarlet Crest Armor Giveaway" -> klucz
# Sprawdzone na 4 realnych tytulach z bazy, wszystkie 4 to klucze do monet.
KOSMETYKA_W_TYTULE = (
    "key giveaway", "armor giveaway", "outfit giveaway", "skin giveaway",
    "pack giveaway", "bundle giveaway", "bundle key", "pack key",
    "outfit key", "armor key", "skin key", "code giveaway",
    "credits key", "primogems", "gems code", "bonus pack key",
    "weapon skin", "costume key", "battle pass key", "dlc key",
    "premature key", "starter pack key", "welcome pack",
)


def czy_oferta_jest_gra(tytul):
    """Czy tytul wyglada na gre, a nie na klucz do skina.

    Kolejnosc jest istotna:
      1. ZAWSZE_GRA - wyjatki, np. "Soundfall" zawiera "sound"
      2. KOSMETYKA_W_TYTULE - konkretne wzorce kluczy, lapieja caly ogon
         tytulu ("... - Scarlet Crest Armor Giveaway"), gdzie samo slowo
         "armor" w srodku zdania nie wystarczy
      3. ODRZUC_SLOWA - pojedyncze slowa

    Zwraca 1 dla gry, 0 dla klucza do kosmetyki.
    """
    t = (tytul or "").lower()
    if not t:
        return False
    for wyjatek in ZAWSZE_GRA:
        if wyjatek in t:
            return True
    for wzorzec in KOSMETYKA_W_TYTULE:
        if wzorzec in t:
            return False
    for slowo in ODRZUC_SLOWA:
        if slowo in t:
            return False
    return True


# ---------------------------------------------------------------- smieci
# Rzeczy, ktore archiwum ma, ale ktore NIE sa paczka gier. Bez tego filtru
# 481 pozycji zawiera trenerki, skanery ROM-ow, konsole homebrew i puste
# placeholdery. Puste zbiory (0 bajtow) to 40+ rekordow smieci.
# Sprawdzone na realnych tytulach z pobrania, nie zgadywane.
# Rzeczy, ktore archiwum ma, ale ktore NIE sa paczka gier.
#
# UWAGA - tu juz bylo 18 wzorcow i wiekszosc byla ZLYM FILTREM.
# Odrzucalem "1g1r", "complete list", "collection no intro" i "redump
# 2024 individual" - a to sa prawdziwe paczki:
#   "Sony PlayStation 2 1G1R Part 2"            1136 GB, prawdziwe gry PS2
#   "Complete List of OG Xbox GAMES"             1100 GB, prawdziwy dump
#   "snes-collection-no-intro"                    4121 plikow, prawdziwe ROM-y
# Filtr skrocil baza z 481 do 373 rekordow, z czego czesc byla dobrymi
# paczkami. Teraz tylko to, co naprawde NIE jest gra:
NIE_GRA_TYTUL = (
    # narzedzia, nie gry
    "scanner", "trainer", "trainers", "cheat", "cheats",
    "rgh", "homebrew", "devkit", "firmware", "bios",
    "sdk", "jailbreak", "hen ", "ps3hen", "cfw", "webman", "multiman",
    "crack", "keygen", "ubuntu", "linux",
    "emulator", "mame", "retroarch", "mechacon", "dump",
    # aktualizacje/dodatki same w sobie (nie paczki gier)
    "update", "updates", "dlc pack", "patch pack",
    # same listy i bazy, bez gier
    "link list", "links for", "gamelist", "game list", "title list",
    "database", ".dat", "savestate", "save states", "save game",
)

# Rozmiar ponizej ktorego to na pewno nie gra. Najmniejsza pelna gra ROM-ow
# waży kilka MB, wiec 1 MB to juz granica sensu.
MIN_BAJTY = 2 * 1024 * 1024


def czy_zbior_jest_paczka_gier(tytul, bajty):
    """True gdy zbior wyglada na paczke gier.

    Odrzuca: smieci (trenerki, skanery), puste placeholdery, pelne listy
    tytulow bez gier. Nie odrzuca 'PS2 Redump' ani 'Redump ISO', bo to
    sa prawdziwe paczki - tylko ich rozmiar jest kosmiczny.
    """
    t = (tytul or "").lower()

    # 0 bajtow = placeholder albo zbior usuniety
    if bajty is None or bajty < MIN_BAJTY:
        return False

    import re
    for smiec in NIE_GRA_TYTUL:
        # Krótkie/tokenowe wzorce dopasowuj jako słowa, żeby nie łapać "bioshock"
        if smiec.replace(" ", "").isalnum() and len(smiec) <= 8:
            if re.search(rf"(?<![a-z]){re.escape(smiec)}(?![a-z])", t):
                return False
        elif smiec in t:
            return False

    return True


def czy_gra_individualna(tytul, subject, bajty, rok=None):
    """True gdy wpis to pojedyncza gra (nie paczka/kolekcja/magazyn)."""
    import re
    t = (tytul or "").lower()
    s = (subject or "").lower() if isinstance(subject, str) else " ".join(subject or []).lower()

    # kolekcje/paczki/magazyny/narzedzia - odrzuc
    for smiec in ("complete", "roms", "pack", "collection", "compilation",
                  "all games", "full set", "rom set", "romset", "magazine",
                  "cd-rom", "cdrom", "cover cd", "coverdisc", "cover disc",
                  "demo disc", "sampler", "promo", "preview", "emulator",
                  "sdk", "devkit", "firmware", "prototype", "recompiled",
                  "undub", "uncut", "ciso", "soft", "catalog", "machine guide",
                  "archive", "remaster", "rom hack", "hack", "translation",
                  "essential", "score", "cover", "demo", "tool", "utility",
                  "extractor", "converter", "editor"):
        if smiec in t:
            return False

    # ROM-dumpy z tagami [!] [b] itp. - odrzuc
    if re.search(r"\[[!bh]\]", tytul or ""):
        return False

    # musi wygladac jak gra: rok z pola year LUB rok w nawiasach tytulu
    rok_ok = False
    if rok is not None:
        try:
            y = int(rok)
            if 1970 <= y <= 2010:
                rok_ok = True
        except (ValueError, TypeError):
            pass
    if not rok_ok:
        m = re.search(r"\((\d{4})\)", tytul or "")
        if m:
            y = int(m.group(1))
            if 1970 <= y <= 2010:
                rok_ok = True
    if not rok_ok:
        return False

    # odrzuc jesli subject zawiera "magazine" lub "cover"
    if "magazine" in s or "cover" in s:
        return False

    return True


def url_szukaj_archiwum(q):
    return ARCHIWUM["szukaj"].format(q=urllib.parse.quote_plus(q))


def url_opis(ident):
    return ARCHIWUM["opisy"].format(ident=ident)

def bezpieczny_url_http(url: str, dozwolone_domeny: tuple[str, ...] | None = None) -> str:
    """Zwraca URL tylko gdy jest bezpieczny do pobrania przez klienta HTTP.
    Blokuje: nie-http(s), localhost, prywatne/loopback/link-local IP.
    Jeśli podano dozwolone_domeny, host musi się kończyć jedną z nich."""
    u = (url or "").strip()
    if not u:
        raise ValueError("pusty URL")
    p = urllib.parse.urlparse(u)
    if p.scheme not in ("http", "https"):
        raise ValueError("niedozwolony schemat URL")
    if not p.hostname:
        raise ValueError("brak hosta")
    host = p.hostname.lower().rstrip('.')
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        raise ValueError("niedozwolony host")
    if dozwolone_domeny and not any(host == d or host.endswith("." + d) for d in dozwolone_domeny):
        raise ValueError("host poza dozwoloną listą")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None:
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise ValueError("niedozwolony adres IP")
        return p.geturl()
    port = p.port or (443 if p.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        raise ValueError(f"nie mozna rozwiazac hosta: {e}")
    for info in infos:
        addr = info[4][0]
        ip = ipaddress.ip_address(addr)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise ValueError("host wskazuje na adres lokalny/prywatny")
    return p.geturl()



# ---------------------------------------------------------------- klasyfikacja
RYZYKO_WZORCE = (
    "crack", "keygen", "warez", "pirat", "jailbreak", "cfw", "hen ",
    "ps3hen", "webman", "multiman", "rgh", "xboxmod", "modchip",
)
SYSTEM_NARZEDZIA_WZORCE = (
    "bios", "firmware", "sdk", "devkit", "mechacon", "dump", "emulator",
    "mame", "retroarch", "ubuntu", "linux", "scanner", "trainer", "cheat",
    "savestate", "save state", "gamelist", "game list", "title list",
    "database", ".dat",
)
PACZKA_WZORCE = (
    "collection", "rom set", "romset", "rom pack", "rom-pack", "compilation",
    "complete", "full set", "all games", "1g1r", "no-intro", "nointro",
    "redump", "archive", "set", "bundle", "pack",
)


def czysty_tytul(tytul: str | None) -> str:
    """Czytelniejszy tytuł do eksportu/UI (bez agresywnej zmiany znaczenia)."""
    import re
    from urllib.parse import unquote

    t = unquote(tytul or "")
    t = t.replace("_", " ")
    t = re.sub(r"\s+", " ", t).strip()
    # usuń długie śmieciowe sekwencje typu 25d25d...
    t = re.sub(r"(?:[0-9a-f]{2}d){3,}[0-9a-f]*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s{2,}", " ", t).strip(" -_")
    return t or (tytul or "")


def klasyfikuj_wpis(tytul: str | None, bajty: int = 0, jest_gra: bool = False) -> str:
    """Zwraca: gra | paczka | system_narzedzia | ryzyko."""
    import re
    t = (tytul or "").lower()
    for w in RYZYKO_WZORCE:
        if len(w) <= 8 and w.replace(" ", "").isalnum():
            if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", t):
                return "ryzyko"
        elif w in t:
            return "ryzyko"
    for w in SYSTEM_NARZEDZIA_WZORCE:
        if len(w) <= 8 and w.replace(" ", "").isalnum():
            if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", t):
                return "system_narzedzia"
        elif w in t:
            return "system_narzedzia"
    if jest_gra:
        return "gra"
    for w in PACZKA_WZORCE:
        if w in t:
            return "paczka"
    # Heurystyka: bardzo duże zbiory to zwykle paczki
    if bajty and bajty > 2 * 1024 * 1024 * 1024:
        return "paczka"
    return "paczka"
