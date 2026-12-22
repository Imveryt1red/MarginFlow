"""Иконки 16x16: артефакты, предметы, характеристики и кнопки (плюс их серые версии)."""
import math

import numpy as np

from px import INDEX, NONE, OUTLINE, RGB, Cv, c, m_ellipse, m_line, m_path, m_poly, ramp

S = 16

KEY = {
    "W": "U1", "w": "U5", "g": "U9", "G": "U14", "d": "U19", "D": "U24", "k": "U30",
    "Y": "L4", "y": "L9", "o": "L13", "O": "L17",
    "R": "K5", "r": "K10", "p": "K16",
    "B": "A15", "b": "A13", "C": "A18", "c": "A21",
    "N": "N12", "n": "N20", "M": "N30",
    "T": "E4", "t": "E11", "e": "E18", "E": "E25",
    "V": "A3", "v": "A7", "u": "A11",
    "Q": "R4", "q": "R10", "K": "R17",
}


def art(rows):
    cv = Cv(S, S)
    w, h = max(len(r) for r in rows), len(rows)
    cv.stamp(rows, (S - w) // 2, (S - h) // 2, KEY)
    return cv.outline()


# --- артефакты -----------------------------------------------------------

def warm_stone():
    cv = Cv(S, S)
    cv.shade(m_ellipse(S, S, 7.5, 8, 6.4, 5.8), ramp("B", 14, 40, 5))
    cv.mask(m_path(S, S, [(3, 8), (6, 7), (8, 10), (12, 8)], 1), "L14")
    cv.mask(m_path(S, S, [(6, 7), (7, 3)], 1), "L14")
    cv.mask(m_path(S, S, [(8, 10), (8, 13)], 1), "K9")
    for x, y in ((6, 7), (8, 10), (7, 8)):
        cv.px(x, y, "L3")
    return cv.outline()


def thunder_tear():
    cv = Cv(S, S)
    m = m_ellipse(S, S, 7.5, 9.5, 4.6, 4.6) | m_poly(S, S, [(7.5, 0.5), (12, 9), (3, 9)])
    cv.shade(m, ["A18", "A17", "A15", "A13", "A12"])
    cv.stamp(["..W", ".W.", "WWW", ".W.", "W.."], 6, 7, {"W": "L2"})
    cv.px(6, 6, "U1")
    return cv.outline()


def hollow_nut():
    cv = Cv(S, S)
    cv.shade(m_ellipse(S, S, 7.5, 8, 6.4, 6), ramp("E", 6, 26, 5))
    cv.ellipse(9, 8, 3.6, 4, "E29")
    cv.ellipse(9, 8, 2.6, 3, "A9")
    cv.ellipse(9.4, 8.4, 1.6, 2, "U32")
    cv.px(8, 6, "A2")
    cv.mask(m_path(S, S, [(3, 5), (4, 8), (4, 11)], 1), "E20")
    return cv.outline()


def glass_moss():
    cv = Cv(S, S)
    cv.shade(m_ellipse(S, S, 7.5, 12, 6, 2.4), ramp("N", 20, 36, 3))
    for x, top, col in ((4, 6, 0), (11, 5, 0), (7.5, 1.5, 0), (9.5, 8, 1), (5.8, 8, 1)):
        cv.shade(m_poly(S, S, [(x - 1.8, 12), (x - 1.6, top + 2), (x, top), (x + 1.8, top + 2.4), (x + 1.8, 12)]),
                 ["X1", "X2", "X3", "N18", "N26"], depth=1.6)
    return cv.outline()


def quiet_note():
    return art([
        "...VV......", "...vv......", "..VVvv.....", ".VVVvvv....", ".VWVvvu....", ".VWVvvu....",
        ".VVVvvu....", "VVVvvvvu...", "VVVvvvvuu..", "vuuuuuuuu..", "...yy......", "...oo......"])


def bloodstone():
    cv = Cv(S, S)
    m = m_poly(S, S, [(7, 1), (13, 5), (14, 10), (9, 15), (3, 13), (1, 7)])
    cv.shade(m, ["K2", "K6", "K10", "K14", "K19"], depth=1.5)
    cv.mask(m_path(S, S, [(7, 1), (6, 7), (9, 14)], 1), "K15")
    cv.mask(m_path(S, S, [(2, 7), (6, 7), (13, 6)], 1), "K14")
    cv.px(4, 5, "U1")
    cv.px(5, 4, "K1")
    return cv.outline()


def rusty_heart():
    cv = Cv(S, S)
    m = m_ellipse(S, S, 4.8, 6, 3.6, 3.6) | m_ellipse(S, S, 10.2, 6, 3.6, 3.6) | m_poly(S, S, [(1.4, 7), (13.8, 7), (7.5, 14.6)])
    cv.shade(m, ["L15", "L18", "E12", "E17", "E22", "E26"])
    cv.stamp([".mm.", "mkkm", "mkkm", ".mm."], 6, 5, {"m": "M7", "k": "K9"})
    for x, y in ((3, 4), (11, 4), (4, 9), (10, 10)):
        cv.px(x, y, "M12")
    cv.rect(9, 1, 2, 2, "M14")
    return cv.outline()


def wormwood_eye():
    cv = Cv(S, S)
    cv.shade(m_ellipse(S, S, 7.5, 7.5, 6.2, 6.2), ["N1", "N4", "N9", "N16", "N24"])
    cv.ellipse(8.5, 8, 3.4, 3.4, "R12")
    cv.ellipse(8.5, 8, 2.4, 2.8, "L6")
    cv.rect(8, 5, 1, 6, "U32")
    cv.px(5, 4, "U1")
    cv.px(6, 4, "U1")
    return cv.outline()


ARTIFACTS = dict(warm_stone=warm_stone, thunder_tear=thunder_tear, hollow_nut=hollow_nut, glass_moss=glass_moss,
                 quiet_note=quiet_note, bloodstone=bloodstone, rusty_heart=rusty_heart, wormwood_eye=wormwood_eye)


# --- предметы -------------------------------------------------------------

ITEMS = {
    "detector": [
        "........gg", "........gg", "........G.", ".wwwwwwwG.", ".wDDDDDgG.", ".wDqDDDgG.", ".wDDqDqgG.",
        ".wDDDqDgG.", ".wDDDDDgG.", ".wggggggG.", ".wgrgyygG.", ".gggggggG.", "..GGGGGG.."],
    "rifle": [
        "............ww", "...........wg.", "..........wg..", ".........wg...", "....G...wgt...", ".....GGwgt....",
        "......GGt.....", "....tGGG......", "...ttGdG......", "..tte..d......", ".ttee.........", "ttee..........", ".ee..........."],
    "shotgun": [
        "............ww", "...........wgg", "..........wgg.", ".........wgg..", "........wgt...", ".......wtt....",
        "......wGte....", "....tGGGe.....", "...ttGd.......", "..tte.d.......", ".ttee.........", ".tee.........."],
    "jacket": [
        "...TT..TT...", "..TTtTTttt..", ".TTtttttttt.", "TTtttttttttt", "Tttttytttett", "Tt.tttttt.et",
        "Tt.ttyttt.et", "tt.eeeeee.ee", "tt.tttttt.ee", "...tttyte...", "...tttttee..", "...eeeeee..."],
    "vest": [
        "..GG....GG..", "..GGg..gGd..", "..GgggggGd..", ".GgggggGGGd.", ".GgWggggGGd.", ".GggggGGGGd.",
        ".dddddddddd.", ".nMnMGnMnMd.", ".nnnnGnnnnd.", ".GGGGGGGGGd.", ".GGGGGGGGdd.", "..dddddddd.."],
    "medkit": [
        "....dddd....", "...d....d...", ".WWWWWWWWWW.", "WWWWWnnWWWWw", "WWWWWnnWWWww", "WWWnnnnnnWww",
        "WWWnnnnnnWww", "WWWWWnnWWwww", "WWWWWnnWwwwg", "WWWwwwwwwwgg", ".gggggggggg."],
    "food": [
        "...wwwwww...", "..wgggggGw..", "..gwwwwwGG..", "..OyyyyyoO..", "..OyyyyyoO..", "..OyrryyoO..",
        "..OyrryroO..", "..OyyrryoO..", "..OyyyyyoO..", "..gwwwwgGG..", "..gggggGGG..", "...GGGGGG..."],
    "bolt": [
        "...wWww.....", "..wWwwgg....", ".wWwGGwgg...", ".wwG..Gwg...", ".wwG..Ggg...", ".wgwGGggG...",
        "..ggggGGwg..", "...ggGG.wgG.", ".......w.gG.", "........wgGG", ".........gG."],
    "ammo_box": [
        "............", ".yo.yo.yo...", ".yo.yo.yo...", ".OO.OO.OO...", "nnnnnnnnnnn.", "nNNNNNNNnnM.",
        "nNyyyyyNnnM.", "nNNNNNNNnMM.", "nnnnnnnnnMM.", "MMMMMMMMMMM."],
}

# --- характеристики ---------------------------------------------------------

STATS = {
    "health": [
        "..RRR..RRr..", ".RRRRRRRRrr.", "RRWWRRRRrrrp", "RWWRRRRRrrrp", "RRRRRRRrrrrp", "RRRRRRrrrrpp",
        ".RRRRrrrrpp.", "..RRrrrrpp..", "...rrrrpp...", "....rrpp....", ".....pp....."],
    "stamina": [
        "......YYY.", ".....YYy..", "....YYy...", "...YYy....", "..YYyyyyy.", ".YYyyyyo..", "....Yyo...", "...Yyo....",
        "...yo.....", "..yo......", "..o......."],
    "hunger": [
        ".......ttt..", ".....tttttt.", "....Tttttte.", "...TTttttee.", "...Tttttteee", "...tttttteee",
        "...tttteeee.", "..Wwteeeee..", ".Ww..eee....", "WWw.........", "WWWw........", ".Ww........."],
    "money": [
        "....yyyy....", "..yYYYYYyo..", ".yYyyyyyyoO.", ".yYyyyyyyoO.", "yYyyOOOOyyoO", "yYyyOkkkYyoO",
        "yYyyOkkkYyoO", "yYyyOkkkYyoO", ".yyyyYYYYoO.", ".yyyyyyyyoO.", "..oyyyyooO..", "....OOOO...."],
    "ammo": [
        "..T....T....", ".tte..tte...", ".tte..tte...", ".yyo..yyo...", ".Yyo..Yyo...", ".Yyo..Yyo...", ".Yyo..Yyo...",
        ".Yyo..Yyo...", ".Yyo..Yyo...", ".Yyo..Yyo...", ".OOO..OOO...", ".yyo..yyo..."],
    "day": [
        "..d......d..", "..w......w..", "rrrrrrrrrrrp", "rRrrrrrrrrrp", "WWWWWWWWWWWw", "WWWWYyyWWWWw", "WWWYyyyoWWWw",
        "WWWyyyyoWWWw", "WWWyyyooWWWw", "WWWWyooWWWww", "WWWWWWWWWwww", "wwwwwwwwwwww"],
}

# --- кнопки -------------------------------------------------------------------

BUTTONS = {
    "explore": [
        "...wwww.....", "..wCCCCw....", ".wCWCCCCw...", "wCWCCCCCCw..", "wCCCCCCCBw..", "wCCCCCCBBw..", "wCCCCCCBBw..",
        ".wCCCBBBw...", "..wBBBBwwt..", "...wwww.ttt.", ".........tte", "..........e."],
    "inventory": [
        "....eeee....", "...e....e...", "..TTTTTttt..", "..eeeeeeee..", ".NNNnnnnnnM.", ".NNnnnnnnnM.", ".NnttttttnM.",
        ".NntyyttenM.", ".NnttttteMM.", ".nneeeeeeMM.", ".nnnnnnnMMM.", "..MMMMMMMM.."],
    "leave": [
        "eeeeeee.....", "eEEEEEe.....", "eEEEEEe..Y..", "eEEEEEe..YY.", "eEEYYYYYYYYY", "eEEyyyyyyyyo", "eEEEEEe..yo.",
        "eEEEEEe..o..", "eEEEEEe.....", "eeeeeee....."],
    "left": [
        ".....W......", "....WW......", "...WWW......", "..WWWWWWWWW.", ".WWWWWWWWWw.", "WWWWWWWWWWw.", ".wwwwwwwwww.",
        "..wwgggggg..", "...wwg......", "....wg......", ".....g......"],
    "right": [
        "......W.....", "......WW....", "......WWW...", ".WWWWWWWWW..", ".WWWWWWWWWW.", ".WWWWWWWWWWw", ".wwwwwwwwww.",
        "..ggggggww..", "......www...", "......wg....", "......g....."],
    "take": [
        "...T.T.T....", "..TTtTtTt...", "..TTtTtTtT..", "..TTtTtTtTt.", "..TTtTtTtTt.", "T.TTTTTTTtt.", "TTTTTTTTttt.",
        ".TTTTTTTtte.", "..TTTTTttte.", "...ttttttee.", "...eeeeeee..", "...rrrrrpp.."],
    "stow": [
        "....WWW.....", "....WWw.....", "....WWw.....", "..WWWWwww...", "...WWWww....", "....Www.....", ".....w......",
        "tt.......te.", "tt.......te.", "tTTTTTTTTte.", "tttttttttee.", ".eeeeeeeee.."],
    "bypass": [
        "...WWWWW....", "..WWwwwWW...", ".WWg...gWW..", ".Wg.....gW..", ".Wg.....gW..", ".Wg.RR.WWWWW", ".Wg.RR..WWW.",
        ".Wg.rr...W..", ".Wg.rr......", ".Wg.........", ".wg.rr......", "............"],
    "risk": [
        "...WWWWWW...", "..WWWWWWWW..", ".WWWWWWWWWw.", ".WWWWWWWWww.", ".WkkWWkkWww.", ".WkkWWkkwww.", ".WWWkkWwwww.",
        "..WWWWWwww..", "...WWWwww...", "...WkWkwk...", "...Wkwkwk...", "....w.w....."],
    "retreat": [
        "...W........", "..WW........", ".WWWWWWWw...", "WWWWWWWWWw..", ".wwwwwwWWWw.", "..ww....WWw.", "...w.....Ww.",
        ".........Ww.", "........WWw.", "..WWWWWWWw..", "..wwwwwww..."],
    "attack": [
        ".....RR.....", ".....RR.....", "...RRRRRR...", "..RR.RR.rr..", "..R..RR..r..", "RRRRR..rrrrr", "RRRRR..rrrrr",
        "..R..rr..r..", "..RR.rr.rr..", "...rrrrrr...", ".....rr.....", ".....rr....."],
    "defend": [
        ".wwwwwwwwww.", "wBBBBBbbbbbg", "wBBBBBbbbbbg", "wBBWBBbbbbbg", "wBWWBBbbbbbg", "wBBBBBbbbbbg", "wBBBBBbbbbbg",
        ".wBBBBbbbbg.", ".wBBBBbbbbg.", "..wBBBbbbg..", "...wBBbbg...", ".....gg....."],
    "flee": [
        "......tt....", ".....ttte...", "W....ttte...", ".....ttte...", "WWW..tttee..", ".....ttttee.", "WW...ttttttt",
        "....tttttttt", "W..tttttttte", "...eeeeeeeee", "...EE.EEEEEE"],
    "trade": [
        "......yyyy..", ".....yYYyyo.", ".....yYyyyo.", ".....oyyyoO.", "......oOOO..", ".yyyy.......", "yYYyyo.yyyy.",
        "yYyyyoyYYyyo", "yyyyooyYyyyo", "oyyooOoyyyoO", ".oOOO..oOOO."],
    "talk": [
        ".WWWWWWWWWW.", "WWWWWWWWWWWw", "WWWWWWWWWWWw", "WWkkWkkWkkWw", "WWkkWkkWkkWw", "WWWWWWWWWWWw", "WWWWWWWWWWWw",
        ".WWWWWWwwww.", "..WWw.......", "..Ww........", "..w........."],
    "rest": [
        "...YYy......", ".YYy...WWWW.", ".Yy......Ww.", "YYy.....Ww..", "YYy....WWWW.", "YYy.........", "YYyy........",
        "YYyyy.....yy", ".Yyyyyyyyyo.", ".yyyyyyyyyo.", "..ooyyyyoo..", "....oooo...."],
    "road": [
        ".....ee.....", ".TTTTTTTTT..", ".TttttttttT.", ".tttttttttte", ".eeeeeeeee..", ".....te.....", "..TTTTTTTTT.",
        ".Ttttttttt..", ".etttttttt..", "..eeeeeeee..", ".....te.....", "...nnnnnn..."],
    "prev": [
        ".......WW...", "......WWw...", ".....WWw....", "....WWw.....", "...WWw......", "..WWw.......", "...Www......",
        "....Www.....", ".....Www....", "......Www...", ".......ww..."],
    "next": [
        "...WW.......", "...WWW......", "....WWw.....", ".....WWw....", "......WWw...", ".......WWw..", "......wwg...",
        ".....wwg....", "....wwg.....", "...wwg......", "...wg......."],
    "select": [
        "..........N.", ".........NNn", "........NNn.", ".......NNn..", "N.....NNn...", "NN...NNn....", "nNN.NNn.....",
        ".nNNNn......", "..nNn.......", "...n........"],
    "close": [
        "RR......RR.", "RRR....RRr.", ".RRR..RRr..", "..RRRRRr...", "...RRRr....", "...RRRr....", "..RRrrrr...",
        ".RRr..rrr..", "RRr....rrr.", "rr......rr."],
    "alert": [
        "....yyyy....", "....yYyo....", "....yYyo....", "....yYyo....", "....yYyo....", "....yyyo....", ".....yo.....",
        "............", "....yyyo....", "....yyyo....", ".....oo....."],
}


def radiation():
    """Знак радиации: три лепестка в круге."""
    cv = Cv(S, S)
    cv.shade(m_ellipse(S, S, 7.5, 7.5, 6.6, 6.6), ["L4", "L8", "L10", "L13"])
    for y in range(S):
        for x in range(S):
            dx, dy = x - 7.5, y - 7.5
            r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360
            blade = any(abs((a - q + 180) % 360 - 180) < 31 for q in (90, 210, 330))
            if r < 1.2 or (2.3 < r < 5.8 and blade):
                cv.px(x, y, "U31")
    return cv.outline()


GREYS = [f"U{i}" for i in (10, 12, 14, 16, 18, 20, 22)]


def grey(cv):
    """Недоступная версия: те же формы, но только серые цвета палитры."""
    out = cv.copy()
    outline = INDEX[OUTLINE]
    lum = (RGB.astype(float) @ np.array([0.3, 0.59, 0.11]))
    for y in range(cv.h):
        for x in range(cv.w):
            v = cv.a[y, x]
            if v not in (NONE, outline):
                k = int(np.clip((235 - lum[v]) / 200 * len(GREYS), 0, len(GREYS) - 1))
                out.a[y, x] = c(GREYS[k])
    return out


def build():
    for name, fn in ARTIFACTS.items():
        fn().save(f"assets/icons/artifact_{name}.png")
    for name, rows in ITEMS.items():
        cv = art(rows)
        cv.save(f"assets/icons/item_{name}.png")
        grey(cv).save(f"assets/icons/item_{name}_off.png")
    for name, rows in STATS.items():
        art(rows).save(f"assets/icons/stat_{name}.png")
    radiation().save("assets/icons/stat_radiation.png")
    for name, rows in BUTTONS.items():
        cv = art(rows)
        cv.save(f"assets/icons/btn_{name}.png")
        grey(cv).save(f"assets/icons/btn_{name}_off.png")


if __name__ == "__main__":
    build()
