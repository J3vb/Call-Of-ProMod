"""Handling of the older guns. Each contact names its places in the recordings, its layers and its pitch."""

from .recipe import Contact, Hit, STEEL, WOOD, bolt, draw, mag_in, mag_out, opens, pump, rounds, shuts, strip

# The empty steel clip leaves on its spring and rings while it turns over.
PING = (3480., .34, .150), (3527., .21, .118), (5230., .17, .092), (7410., .11, .060), (1910., .10, .045)

GUNS = {
    # Arisaka recordings: a bolt of the same family.
    "Alder": {
        **bolt("E_3:639", "E_4:770 E_5:714 E_4:2764 E_4:4951", "E_7:683 E_6:446", "E_8:609 E_8:2204", -1.5, tone=WOOD),
        "ClipIn": Contact((Hit("E_0:7660 B_0:2209", 1., 1., before=.1), Hit("S_10:1313 S_10:6898", .3, -3.)), -34., .2),
        "RoundsIn": strip("E_0:1777 E_0:4707 E_0:7773 B_0:4181", -1.),
        "RoundIn": rounds(Hit("E_0:1777 E_0:4707 E_0:7773 B_14:1371", 1., -1.5), tone=WOOD),
        "Draw": draw("132", "E_10:646 E_11:593", -2.),
    },
    # A short, quick bolt.
    "Lark": {
        **bolt("N_4:704 N_4:2294", "N_6:1189 N_13:688 N_5:866", "N_7:722 N_14:556 N_8:3823", "N_9:807", 1., tone=WOOD),
        "ClipIn": Contact((Hit("M_1:1186 M_1:3304", 1., 2., before=.1), Hit("S_10:3652 S_10:1313", .3, -1.)), -34., .2),
        "RoundsIn": strip("N_12:703 M_1:3769 U_0:5573 N_12:663", 1.),
        "RoundIn": rounds(Hit("N_12:703 U_0:5573 M_1:1186 N_0:952", 1., 1.), tone=WOOD),
        "Draw": draw("241", "T_12:0 N_12:663", 0.),
    },
    # Its own recordings: a stiff bolt that takes force.
    "Plover": {
        **bolt("M_2:778", "M_4:1004 M_3:746", "M_6:934 M_5:986", "M_7:762", 0., tone=STEEL),
        "ClipIn": Contact((Hit("M_1:3304 M_1:1186", 1., 0., before=.1), Hit("S_10:6898 S_10:9238", .3, -4.)), -34., .2),
        "RoundsIn": strip("M_1:3769 M_1:1186 M_18:1072 M_1:5879", 0.),
        "RoundIn": rounds(Hit("M_1:1186 M_18:3051 M_1:3769 M_0:696", 1., 0.), tone=STEEL),
        "Draw": draw("423", "M_11:899 M_17:869", 0.),
    },
    # Springfield recordings.
    "Lapwing": {
        **bolt("B_1:795", "B_2:877 B_3:517 B_2:3028", "B_5:1069 B_4:749", "B_6:475", -.5),
        "RoundIn": rounds(Hit("B_0:4181 B_0:8469 B_0:2209 B_14:1371", 1., -.5)),
        "Draw": draw("314", "B_8:631 B_13:1080", -1.),
    },
    "Magpie": {
        "ClipOut": Contact((Hit("U_2:818 U_2:3324", .7, 2., after=.12), Hit("A_17:929 A_16:858", .4, 3.)), -34., .62,
                           density=.2, body=.2, ring=PING),
        "ClipIn": Contact((Hit("U_0:5573 U_0:8854", 1., -1., before=.1), Hit("N_2:798 G_8:526", .4, 1.)), -33.5, .2),
        "RoundsIn": Contact((Hit("U_0:1676 U_0:13026", 1., -2.), Hit("N_10:876 N_10:3010", .6, -3., .002)), -31.5, .22,
                            (150., 80., .14, .03), .28),
        "BoltOpen": opens(Hit("U_3:602 U_1:978", 1., -1.)),
        "BoltClosed": shuts(Hit("U_2:3324 U_4:1774", 1., -1.5), Hit("U_5:1323 U_2:818", .5, -5., .003), loud=-30.),
        "Draw": draw("243", "U_7:817 U_8:1000", -1.),
    },
    "Goshawk": {
        "MagazineOut": mag_out(Hit("N_3:970 N_11:2288", 1., 0.), Hit("W_3:929 W_5:1092", .5, -2., .0), tone=WOOD),
        "MagazineIn": mag_in(Hit("N_2:798 N_10:876", 1., 0.), Hit("P_6:2551 P_6:550", .5, -2., .003), tone=WOOD),
        "BoltOpen": opens(Hit("U_5:1191 U_3:602", 1., 0.)),
        "BoltClosed": shuts(Hit("U_5:1323 U_4:1774", 1., -.5), Hit("E_6:446 E_7:683", .35, -3., .003)),
        "Draw": draw("421", "E_11:593 E_10:646", 0.),
    },
    "Curlew": {
        "MagazineOut": mag_out(Hit("P_7:165", 1., -2.), Hit("C_11:301", .5, -2., .01), tone=STEEL),
        "MagazineIn": mag_in(Hit("P_6:550 P_6:2551", 1., -2.), Hit("C_10:309", .5, -2., .003), tone=STEEL),
        "BoltOpen": opens(Hit("U_1:978 U_3:602", 1., 1.)),
        "BoltClosed": shuts(Hit("U_4:1774 U_2:818", 1., 1.), Hit("M_5:986 M_6:934", .3, -2., .003)),
        "Draw": draw("231", "M_17:1211 M_11:899", -1.),
    },
    # Ruger 10/22 recordings: small and light, as it should be.
    "Tern": {
        "MagazineOut": mag_out(Hit("Q_3:762", 1., -1.), Hit("G_9:1218 F_5:941", .4, 1., .02)),
        "MagazineIn": mag_in(Hit("Q_2:700 Q_2:2636", 1., -1.), Hit("G_8:526 F_4:1201", .4, 1., .003), weight=(180., 95., .11, .03)),
        "BoltOpen": opens(Hit("Q_6:759 Q_5:720", 1., -1.)),
        "BoltClosed": shuts(Hit("Q_12:706 Q_9:855", 1., -1.5), Hit("U_2:818 U_4:1774", .3, 2., .002)),
        "Draw": draw("124", "U_8:1000 U_7:817", 2.),
    },
    # Pressed steel with a long, heavy magazine.
    "Raven": {
        "MagazineOut": mag_out(Hit("N_11:544 N_3:970", 1., -3.), Hit("D_3:3825 D_3:1462", .4, -5., .0), tone=STEEL),
        "MagazineIn": mag_in(Hit("G_8:1894 G_8:526", 1., -4.), Hit("C_10:309", .6, -4., .003), weight=(140., 70., .18, .04), tone=STEEL),
        "BoltOpen": opens(Hit("U_3:602 C_12:363", 1., -2.5), tone=STEEL),
        "BoltClosed": shuts(Hit("C_14:1514 C_13:218", 1., -2.5), Hit("U_2:3324 U_5:1323", .5, -4., .002), tone=STEEL),
        "Draw": draw("342", "G_4:889 G_5:887", -3.),
    },
    # A machine gun in the shape of a rifle.
    "Bustard": {
        "MagazineOut": mag_out(Hit("G_9:470 G_9:1218", 1., -5.), Hit("A_3:1155 A_5:207", .5, -7., .02)),
        "MagazineIn": mag_in(Hit("N_10:876 D_4:1288", 1., -5.5), Hit("A_4:930 A_4:2991", .5, -7., .003), loud=-30.5,
                             weight=(130., 64., .22, .045)),
        "BoltOpen": opens(Hit("G_10:286 G_2:942", 1., -5.), loud=-31., tail=.3),
        "Draw": draw("413", "B_13:1080 B_8:631", -5.),
    },
    # The magazine drops in from above.
    "Crane": {
        "MagazineOut": mag_out(Hit("N_3:970 N_11:544", 1., -4.5), Hit("P_7:165", .5, -5., .0)),
        "MagazineIn": mag_in(Hit("N_2:798 N_10:3010", 1., -5.), Hit("P_6:550 P_6:2551", .6, -5., .004), loud=-30.5,
                             weight=(135., 66., .22, .045)),
        "BoltOpen": opens(Hit("P_0:1545 P_8:856", 1., -4.), loud=-31., tail=.3),
        "Draw": draw("432", "H_11:2640 N_0:3075", -5.),
    },
    # Swedish K recordings: a tube with a heavy bolt.
    "Sparrow": {
        "MagazineOut": mag_out(Hit("G_9:470 G_9:1218", 1., -1.)),
        "MagazineIn": mag_in(Hit("G_8:526 G_8:1894", 1., -1.)),
        "BoltOpen": opens(Hit("G_2:942 G_2:4944", 1., -1.), tail=.3),
        "Draw": draw("213", "G_5:887 G_4:889", 0., .3),
    },
    # Bare welded tube: thinner and with more rattle.
    "Starling": {
        "MagazineOut": mag_out(Hit("G_9:1218 G_9:470", 1., 3.), Hit("Q_3:762", .4, 0., .03), tone=STEEL),
        "MagazineIn": mag_in(Hit("G_8:1894 G_8:526", 1., 2.5), Hit("Q_2:2636 Q_2:700", .4, 0., .003), tone=STEEL,
                             weight=(180., 95., .11, .03)),
        "BoltOpen": opens(Hit("G_10:1046 G_10:286", 1., 2.5), tail=.3, tone=STEEL),
        "Draw": draw("341", "G_1:818 G_0:491", 3., .3),
    },
    # Milled from solid steel, with a wooden grip.
    "Rook": {
        "MagazineOut": mag_out(Hit("A_3:1155 A_5:207", 1., -3.), Hit("G_9:470 G_9:1218", .5, -4., .02)),
        "MagazineIn": mag_in(Hit("A_4:930 A_4:2991", 1., -3.), Hit("G_8:526 G_8:1894", .6, -4., .003), weight=(145., 74., .18, .035)),
        "BoltOpen": opens(Hit("G_2:4944 G_10:1046", 1., -3.5), Hit("A_12:1070 A_13:1248", .4, -4.), tail=.3),
        "Draw": draw("124", "A_1:1063 A_0:1914", -3.),
    },
    # Stamped and dull, with a crank.
    "Pipit": {
        "MagazineOut": mag_out(Hit("G_9:1218 N_3:970", 1., -3.), Hit("R_4:2496 R_6:551", .3, -5., .03), tone=WOOD),
        "MagazineIn": mag_in(Hit("N_10:3010 G_8:526", 1., -3.), Hit("F_2:987 F_4:1201", .5, -6., .003), tone=WOOD),
        "BoltOpen": opens(Hit("P_8:4673 P_0:7550", 1., -3.), Hit("N_6:1189 N_13:688", .4, -5.), tail=.3, tone=WOOD),
        "Draw": draw("231", "P_2:4920 P_2:2837", -3.),
    },
    # Its own recordings: a drum, and a bolt in a jacket of sheet steel.
    "Bittern": {
        "MagazineOut": mag_out(Hit("P_7:165", 1., 0.), Hit("N_3:970 N_11:2288", .3, -2., .04)),
        "MagazineIn": mag_in(Hit("P_6:550 P_6:2551", 1., -1.), Hit("N_2:798 N_10:876", .35, -4., .004), weight=(145., 74., .18, .04)),
        "BoltOpen": opens(Hit("P_0:1545 P_8:2823", 1., 0.), tail=.3),
        "Draw": draw("412", "P_9:528 P_3:538", 0.),
    },
    "Dunlin": {
        "MagazineOut": mag_out(Hit("P_7:165", 1., 3.), Hit("C_11:301", .5, 2., .01), tone=STEEL),
        "MagazineIn": mag_in(Hit("P_6:2551 P_6:550", 1., 2.), Hit("C_10:309", .5, 2., .002), weight=(180., 95., .11, .03), tone=STEEL),
        "BoltOpen": opens(Hit("P_0:4764 P_8:4673", 1., 2.5), tail=.28, tone=STEEL),
        "Draw": draw("143", "P_9:528 P_3:538", 2.),
    },
    # Charles Daly recordings, lower: a long steel pump.
    "Gannet": {
        **pump("H_0:1471 H_4:5128 H_2:1014 H_6:1351", "H_1:1170 H_5:1285 H_2:1306", -1.5, tone=STEEL),
        "RoundIn": rounds(Hit("H_3:3644 H_3:7571 H_3:1218", 1., -1.), Hit("K_3:7024 K_3:4149 K_3:1920", .3, -3.), tail=.26,
                          weight=(170., 95., .08, .025)),
        "Draw": draw("423", "H_11:405 H_12:245", -2.),
    },
    # Ruger Mark III recordings. The toggle folds down with two clicks.
    "Finch": {
        "MagazineOut": mag_out(Hit("R_4:2496 R_6:551", 1., -1.), tone=STEEL),
        "MagazineIn": mag_in(Hit("R_5:397 R_3:1262", 1., -1.), Hit("F_4:1201 F_2:987", .3, 0., .002), tone=STEEL,
                             weight=(190., 100., .1, .025)),
        "BoltClosed": shuts(Hit("R_17:614 R_12:610", 1., -1.), Hit("R_10:492 R_11:510", .4, -4., .025, .02), tone=STEEL),
        "Draw": draw("314", "S_7:663 S_7:1977", 0.),
    },
    # Bersa recordings.
    "Stint": {
        "MagazineOut": mag_out(Hit("F_5:941", 1., -1.), Hit("A_5:207 A_3:1155", .4, 2., .01)),
        "MagazineIn": mag_in(Hit("F_4:1201 F_2:987", 1., -1.), Hit("A_4:930 A_4:2991", .35, 1., .003)),
        "BoltClosed": shuts(Hit("F_17:1001 F_16:1026", 1., -1.5), Hit("A_18:680 A_15:987", .4, 1., .002), tone=STEEL),
        "Draw": draw("142", "F_0:2897 F_0:2565", -1.),
    },
    # Revolver recordings, lower.
    "Puffin": {
        "BarrelOpen": Contact((Hit("V_11:1569 V_14:4850", 1., -4.), Hit("S_10:1313 S_10:6898", .4, -5., -.1, .03, .08)),
                              -32., .24, (190., 100., .08, .025), .28),
        "CasesOut": Contact((Hit("S_3:3333 S_3:14208", 1., -2., after=.14),
                             *(Hit("S_2:4560 S_2:9997 S_2:7374", .16 - .015 * i, 1.5 * (i % 3) - 1., .19 + .045 * i, .004, .12)
                               for i in range(6))), -34., .56, body=.2),
        "RoundsIn": Contact((Hit("V_18:3493 V_18:1420", .6, -2., -.06, .06, .05), Hit("V_18:9651 V_2:9512", 1., -3., 0., .04),
                             Hit("S_2:1572 S_2:11506", .5, -3., .01, .01)), -32.5, .22, (180., 95., .08, .025), .3),
        "BarrelShut": Contact((Hit("V_12:896 V_12:3756", 1., -4.), Hit("V_15:965 V_1:1252", .6, -6., .003)), -31., .24,
                              (160., 80., .16, .03)),
        "Draw": draw("231", "V_7:903 V_7:215", -4.),
    },
}
