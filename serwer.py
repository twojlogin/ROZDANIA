#!/usr/bin/env python3
"""
ROZDANIA - serwer. Uruchom ./start.sh
Nie ma zaleznosci poza standardowa biblioteka. Zero Flask, zero npm.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import baza
import zrodla

PORT = 8770
KATALOG = Path(__file__).resolve().parent


class Obsluga(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass                      # bez smieci w terminalu

    def _json(self, dane, kod=200):
        body = json.dumps(dane, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        sciezka = urlparse(self.path).path
        if sciezka in ("/", "/ui.html"):
            return self._plik("ui.html")
        if sciezka == "/api/darmowe":
            con = baza.polacz()
            w = [dict(r) for r in con.execute(
                "SELECT zrodlo,tytul,adres,opis,stan FROM darmowe ORDER BY stan, tytul")]
            con.close()
            return self._json(w)
        if sciezka == "/api/pakiety":
            con = baza.polacz()
            qs = parse_qs(urlparse(self.path).query)
            plat = (qs.get("platforma") or [None])[0]
            q = (qs.get("q") or [""])[0].strip()
            if q:
                sql = ("SELECT p.* FROM pakiety p JOIN pakiety_fts f ON p.rowid = f.rowid "
                       "WHERE pakiety_fts MATCH ?")
                params = [q]
                if plat:
                    sql += " AND p.platforma = ?"
                    params.append(plat)
                sql += " ORDER BY p.bajty DESC"
                try:
                    w = [dict(r) for r in con.execute(sql, params)]
                except Exception:
                    like = f"%{q.lower()}%"
                    if plat:
                        w = [dict(r) for r in con.execute(
                            "SELECT * FROM pakiety WHERE platforma=? AND (lower(tytul) LIKE ? OR lower(opis) LIKE ?) ORDER BY bajty DESC",
                            (plat, like, like))]
                    else:
                        w = [dict(r) for r in con.execute(
                            "SELECT * FROM pakiety WHERE lower(tytul) LIKE ? OR lower(opis) LIKE ? ORDER BY platforma, bajty DESC",
                            (like, like))]
            elif plat:
                w = [dict(r) for r in con.execute(
                    "SELECT * FROM pakiety WHERE platforma=? ORDER BY bajty DESC", (plat,))]
            else:
                w = [dict(r) for r in con.execute(
                    "SELECT * FROM pakiety ORDER BY platforma, bajty DESC")]
            for r in w:
                r["kategoria"] = zrodla.klasyfikuj_wpis(r.get("tytul"), int(r.get("bajty") or 0))
                r["tytul_czysty"] = zrodla.czysty_tytul(r.get("tytul"))
            con.close()
            return self._json(w)
        if sciezka == "/api/gry":
            con = baza.polacz()
            plat = (parse_qs(urlparse(self.path).query).get("platforma") or [None])[0]
            q = (parse_qs(urlparse(self.path).query).get("q") or [""])[0].strip()
            if q:
                # FTS5: wyszukiwanie pelnotekstowe (tytul, gatunek, opis, platforma)
                sql = ("SELECT g.* FROM gry g JOIN gry_fts f ON g.rowid = f.rowid "
                       "WHERE gry_fts MATCH ?")
                params = [q]
                if plat:
                    sql += " AND g.platforma = ?"
                    params.append(plat)
                sql += " ORDER BY g.pobrania DESC"
                try:
                    w = [dict(r) for r in con.execute(sql, params)]
                except Exception:
                    # fallback gdy FTS nie dziala
                    w = [dict(r) for r in con.execute(
                        "SELECT * FROM gry WHERE lower(tytul) LIKE ?" + (" AND platforma=?" if plat else "") + " ORDER BY pobrania DESC",
                        [f"%{q.lower()}%"] + ([plat] if plat else []))]
            elif plat:
                w = [dict(r) for r in con.execute(
                    "SELECT * FROM gry WHERE platforma=? ORDER BY pobrania DESC", (plat,))]
            else:
                w = [dict(r) for r in con.execute(
                    "SELECT * FROM gry ORDER BY platforma, pobrania DESC")]
            con.close()
            return self._json(w)
        if sciezka == "/api/szukaj":
            con = baza.polacz()
            qs = parse_qs(urlparse(self.path).query)
            q = (qs.get("q") or [""])[0].strip()
            if not q:
                con.close()
                return self._json({"gry": [], "pakiety": [], "darmowe": []})
            like = f"%{q.lower()}%"
            try:
                gry = [dict(r) for r in con.execute(
                    "SELECT g.* FROM gry g JOIN gry_fts f ON g.rowid=f.rowid WHERE gry_fts MATCH ? ORDER BY g.pobrania DESC LIMIT 60", (q,))]
            except Exception:
                gry = [dict(r) for r in con.execute(
                    "SELECT * FROM gry WHERE lower(tytul) LIKE ? ORDER BY pobrania DESC LIMIT 60", (like,))]
            try:
                pakiety = [dict(r) for r in con.execute(
                    "SELECT p.* FROM pakiety p JOIN pakiety_fts f ON p.rowid=f.rowid WHERE pakiety_fts MATCH ? ORDER BY p.bajty DESC LIMIT 60", (q,))]
            except Exception:
                pakiety = [dict(r) for r in con.execute(
                    "SELECT * FROM pakiety WHERE lower(tytul) LIKE ? OR lower(opis) LIKE ? ORDER BY bajty DESC LIMIT 60", (like, like))]
            for r in pakiety:
                r["kategoria"] = zrodla.klasyfikuj_wpis(r.get("tytul"), int(r.get("bajty") or 0))
                r["tytul_czysty"] = zrodla.czysty_tytul(r.get("tytul"))
            darmowe = [dict(r) for r in con.execute(
                "SELECT zrodlo,tytul,adres,opis,stan FROM darmowe WHERE lower(tytul) LIKE ? OR lower(opis) LIKE ? ORDER BY stan, tytul LIMIT 60",
                (like, like))]
            con.close()
            return self._json({"gry": gry, "pakiety": pakiety, "darmowe": darmowe})
        if sciezka == "/api/summary":
            con = baza.polacz()
            s = baza.statystyki(con)
            con.close()
            return self._json(s)
        self._json({"error": "nie ma takiej trasy"}, 404)

    def _plik(self, nazwa):
        sciezka = (KATALOG / nazwa).resolve()
        if KATALOG not in sciezka.parents or sciezka.suffix.lower() != ".html":
            return self._json({"error": "nie ma takiej trasy"}, 404)
        body = sciezka.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src https://archive.org https://*.archive.org data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    con = baza.polacz()
    n = baza.statystyki(con)
    con.close()
    print(f"  ROZDANIA -> http://127.0.0.1:{PORT}")
    print(f"  baza: {n.get('gry_razem',0)} gier, {n['pakiety_razem']} paczek, {n['darmowe_razem']} darmowych ofert")
    if not n["pakiety_razem"] and not n["darmowe_razem"] and not n.get("gry_razem"):
        print("  baza pusta - najpierw ./pobierz.sh")
    try:
        HTTPServer(("127.0.0.1", PORT), Obsluga).serve_forever()
    except KeyboardInterrupt:
        print("\n  zatrzymane")
    except OSError as e:
        print(f"  ! nie da sie uruchomic serwera: {e}", file=sys.stderr)
        sys.exit(1)
