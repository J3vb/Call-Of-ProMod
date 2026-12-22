"""Handling of the newer guns. Each contact names its places in the recordings, its layers and its pitch."""

from .recipe import Hit, PLASTIC, STEEL, bolt, draw, mag_in, mag_out, opens, pump, rounds, shuts

GUNS = {
    # AR-15 recordings: a dry aluminium receiver.
    "Kestrel": {
        "MagazineOut": mag_out(Hit("D_3:1462 D_5:1396", 1., -1.), Hit("D_1:2482 D_1:6224", .35, -4., .02)),
        "MagazineIn": mag_in(Hit("D_4:1288 D_2:2055", 1., -1.5), Hit("N_10:876 G_8:526", .4, -3., .004)),
        "BoltClosed": shuts(Hit("D_11:425 D_13:391", 1., -1.), Hit("D_12:332 D_7:383", .45, -5., .003)),
        "Draw": draw("132", "D_19:0 D_20:0", -2.),
    },
    # The same system with a long, solid stock.
    "Heron": {
        "MagazineOut": mag_out(Hit("D_3:4006 D_5:1396", 1., -2.5), Hit("W_5:1092 W_3:929", .4, -4., .01)),
        "MagazineIn": mag_in(Hit("D_2:8085 D_4:1288", 1., -3.), Hit("N_2:798 N_10:3010", .45, -4., .005),
                             weight=(140., 70., .18, .04)),
        "BoltClosed": shuts(Hit("D_13:1244 D_12:332", 1., -2.5), Hit("D_7:383 D_11:425", .45, -6., .004)),
        "Draw": draw("241", "D_17:0 D_22:0", -3.),
    },
    # AK recordings with a steel magazine that rocks in.
    "Falcon": {
        "MagazineOut": mag_out(Hit("C_11:301", 1., -1.5), Hit("N_3:970 A_3:1155", .4, -4., .03), tone=STEEL),
        "MagazineIn": mag_in(Hit("C_10:309", 1., -1.5), Hit("N_2:798 N_10:3010", .5, -3., .003), tone=STEEL),
        "BoltOpen": opens(Hit("C_0:459 C_12:363", 1., -1.5)),
        "BoltClosed": shuts(Hit("C_1:354 C_13:218", 1., -1.5), Hit("C_2:1492 C_14:1514", .4, -5., .003)),
        "Draw": draw("314", "C_3:368 C_5:108", -1.5),
    },
    # Smaller, with a plastic magazine.
    "Shrike": {
        "MagazineOut": mag_out(Hit("C_11:301", 1., 1.), Hit("D_3:1623 P_7:165", .3, 2., .02), tone=PLASTIC),
        "MagazineIn": mag_in(Hit("C_10:309", 1., .5), Hit("P_6:550 X_2:764", .45, 0., .003), weight=(170., 88., .14, .03)),
        "BoltOpen": opens(Hit("C_12:363 C_0:459", 1., 1.)),
        "BoltClosed": shuts(Hit("C_13:218 C_1:959", 1., .5), Hit("C_14:1514 C_2:1492", .3, -4., .003)),
        "Draw": draw("241", "C_4:462 C_6:365", 0.),
    },
    # A heavy stamped receiver. The handle slams forward from its notch.
    "Egret": {
        "MagazineOut": mag_out(Hit("D_5:1396 D_3:1462", 1., -4.5), Hit("N_11:544 N_3:970", .45, -4., .03), tone=STEEL),
        "MagazineIn": mag_in(Hit("N_10:3010 N_2:798", 1., -4.), Hit("D_2:2055 D_2:8085", .6, -5., .003),
                             weight=(135., 68., .2, .04), tone=STEEL),
        "BoltOpen": opens(Hit("C_12:1054 U_3:602", 1., -4.)),
        "BoltClosed": shuts(Hit("U_4:1774 C_2:1492", 1., -5.), Hit("D_12:332 D_13:391", .5, -7., .003),
                            weight=(170., 85., .16, .03)),
        "Draw": draw("423", "C_6:365 D_21:0", -4.),
    },
    # Plastic outside and in.
    "Ibis": {
        "MagazineOut": mag_out(Hit("W_5:1092 W_3:929", 1., -2.), Hit("X_3:825 X_5:1368", .4, -4., .01), tone=PLASTIC),
        "MagazineIn": mag_in(Hit("W_2:1082 W_4:1217", 1., -3.), Hit("X_2:764 X_4:3049", .5, -4., .003), tone=PLASTIC),
        "BoltOpen": opens(Hit("D_9:537 D_6:679", 1., -1.), tone=PLASTIC),
        "BoltClosed": shuts(Hit("D_7:383 D_12:332", 1., -2.), Hit("Q_9:855 Q_7:643", .5, -4., .002)),
        "Draw": draw("132", "W_17:421 W_18:434", -2.),
    },
    # Wood and milled steel, SKS recordings.
    "Jay": {
        "MagazineOut": mag_out(Hit("N_3:970 N_11:544", 1., -2.), Hit("C_11:301", .5, -3., .0)),
        "MagazineIn": mag_in(Hit("N_10:876 N_2:798", 1., -2.5), Hit("C_10:309", .6, -3.5, .002), weight=(140., 72., .18, .04)),
        "BoltOpen": opens(Hit("U_3:602 U_1:978", 1., -2.)),
        "BoltClosed": shuts(Hit("U_2:818 U_4:1774", 1., -2.), Hit("U_5:1323 U_2:3324", .4, -5., .003)),
        "Draw": draw("314", "U_7:817 U_8:1000", -2.),
    },
    "Siskin": {
        "MagazineOut": mag_out(Hit("N_11:2288 N_3:970", 1., -1.), Hit("A_5:207 A_3:1155", .45, -4., .01)),
        "MagazineIn": mag_in(Hit("N_10:3010 N_10:876", 1., -1.), Hit("A_4:930 A_4:2991", .5, -5., .003)),
        "BoltOpen": opens(Hit("U_1:978 U_5:1191", 1., -3.)),
        "BoltClosed": shuts(Hit("U_2:3324 U_2:818", 1., -3.), Hit("N_14:556 N_8:3823", .35, -4., .004)),
        "Draw": draw("243", "U_8:1000 U_7:817", -3.5),
    },
    # Long and thin, with a loose steel magazine.
    "Buzzard": {
        "MagazineOut": mag_out(Hit("C_11:301", 1., -3.), Hit("G_9:470 G_9:1218", .4, -4., .03), tone=STEEL),
        "MagazineIn": mag_in(Hit("C_10:309", 1., -3.), Hit("G_8:1894 G_8:526", .5, -4., .003), tone=STEEL),
        "BoltOpen": opens(Hit("C_0:1379 C_12:1054", 1., -3.)),
        "BoltClosed": shuts(Hit("C_14:1514 C_2:1492", 1., -3.), Hit("C_1:354 C_13:218", .4, -7., .003)),
        "Draw": draw("421", "C_5:816 C_3:1189", -3.),
    },
    # Everything is twice as heavy.
    "Condor": {
        "MagazineOut": mag_out(Hit("N_11:544 N_11:2288", 1., -7.), Hit("D_3:1462 D_5:1396", .6, -8., .0), loud=-32., tail=.36),
        "MagazineIn": mag_in(Hit("N_10:876 N_10:3010", 1., -7.), Hit("D_4:1288 D_2:8085", .6, -8., .004), loud=-29.5, tail=.32,
                             weight=(115., 55., .3, .055)),
        "BoltOpen": opens(Hit("C_0:459 U_3:602", 1., -7.), loud=-30.5, tail=.26),
        "BoltClosed": shuts(Hit("C_2:1492 C_1:354", 1., -7.5), Hit("U_2:818 U_4:1774", .6, -8., .004), loud=-29.,
                            tail=.32, weight=(130., 60., .28, .05)),
        "Draw": draw("432", "N_0:952 N_0:3075", -7.),
    },
    # A short handle that is slapped out of its notch.
    "Swift": {
        "MagazineOut": mag_out(Hit("G_9:470 G_9:1218", 1., 0.), Hit("D_3:3825 D_3:1462", .4, 1., .0)),
        "MagazineIn": mag_in(Hit("G_8:526 G_8:1894", 1., 0.), Hit("D_2:8085 D_4:1288", .4, 1., .003), weight=(170., 90., .12, .03)),
        "BoltOpen": opens(Hit("Q_5:720 Q_6:759", 1., -2.)),
        "BoltClosed": shuts(Hit("Q_12:706 Q_10:751", 1., -2.5), Hit("D_12:332 D_11:425", .5, 0., .002)),
        "Draw": draw("213", "G_4:889 G_5:566", 0.),
    },
    # A long plastic box that lies flat on top.
    "Petrel": {
        "MagazineOut": mag_out(Hit("W_3:929 W_5:1092", 1., 0.), Hit("X_5:3638 X_3:825", .5, -2., .02), tone=PLASTIC),
        "MagazineIn": mag_in(Hit("W_4:1217 W_2:1082", 1., -.5), Hit("F_2:987 F_4:1201", .5, -4., .003), tone=PLASTIC,
                             weight=(180., 92., .12, .03)),
        "BoltOpen": opens(Hit("Q_4:690 Q_5:720", 1., 0.), tone=PLASTIC),
        "BoltClosed": shuts(Hit("Q_7:643 Q_8:755", 1., -.5), Hit("X_15:682 X_16:922", .4, 0., .002)),
        "Draw": draw("342", "W_18:434 X_0:3708", 0.),
    },
    # Tiny and light.
    "Twite": {
        "MagazineOut": mag_out(Hit("R_4:2496 R_6:551", 1., 1.), Hit("F_5:941 X_5:1368", .4, 2., .0)),
        "MagazineIn": mag_in(Hit("R_3:1262 R_5:397", 1., 1.), Hit("F_4:1201 F_2:987", .4, 0., .002), weight=(200., 105., .08, .025)),
        "BoltOpen": opens(Hit("R_8:505 R_7:2164", 1., 1.), tone=STEEL),
        "BoltClosed": shuts(Hit("R_16:624 R_18:482", 1., 1.), tone=STEEL, weight=(230., 120., .07, .02)),
        "Draw": draw("124", "R_1:3819 R_1:1368", 2.),
    },
    # A steel box around a heavy bolt.
    "Dipper": {
        "MagazineOut": mag_out(Hit("X_5:1368 X_3:825", 1., -2.5), Hit("G_9:1218 G_9:470", .4, -1., .02), tone=STEEL),
        "MagazineIn": mag_in(Hit("X_4:930 X_2:764", 1., -2.5), Hit("G_8:1894 G_8:526", .45, -1., .003), tone=STEEL),
        "BoltOpen": opens(Hit("P_8:2823 P_0:4764", 1., 1., after=.1), Hit("Q_6:759 Q_4:690", .4, -3.)),
        "BoltClosed": shuts(Hit("G_3:719 P_1:976", 1., -1.), Hit("Q_10:2587 Q_9:855", .4, -4., .002), tone=STEEL),
        "Draw": draw("431", "G_4:1086 G_5:887", 1.),
    },
    # Savage bolt-action recordings, lower for a heavy stock.
    "Merlin": {
        **bolt("T_1:801", "T_2:540 T_2:1765 T_3:806 T_2:3143", "T_5:626 T_4:546", "T_6:914 T_6:2819", -2.),
        "RoundIn": rounds(Hit("T_0:839 T_0:2185 T_0:3737 T_10:703", 1., -1.)),
        "Draw": draw("314", "T_11:735 T_12:0", -3.),
    },
    # Tikka recordings: a smooth, hard-stopping bolt.
    "Linnet": {
        **bolt("W_6:1050 W_6:4356", "W_7:743 W_9:2210 W_8:473 W_7:2990", "W_12:582 W_10:494 W_12:2465 W_11:571",
               "W_14:1228 W_15:1371 W_16:1210", -3.),
        "RoundIn": rounds(Hit("W_0:1069 W_21:338 W_0:4207 W_0:7489", 1., -2.)),
        "Draw": draw("132", "W_17:421 T_11:735", -3.5),
    },
    # Winchester Model 12 recordings.
    "Osprey": {
        **pump("K_0:1473 K_4:1412 K_0:4291 K_2:882", "K_1:1073 K_5:1219", -1.),
        "RoundIn": rounds(Hit("K_3:1920 K_3:7024 K_3:4149", 1., -1.), Hit("H_3:3644 H_3:7571", .3, -3.), tail=.26,
                          weight=(170., 95., .08, .025)),
        "Draw": draw("243", "K_10:681 K_11:1021", -2.),
    },
    # Benelli Nova recordings. The shells go in against a stiff spring.
    "Nightjar": {
        "RoundIn": rounds(Hit("O_3:1866 O_3:7364", 1., -.5), Hit("O_3:1552 O_3:6979", .35, -1., -.11, .06, .06),
                          tail=.26, weight=(180., 100., .08, .025)),
        "Draw": draw("421", "O_11:900 O_12:1728", -1.),
    },
    # A hard box under stamped steel.
    "Grouse": {
        "CoverOpen": opens(Hit("G_0:491", 1., -4.), Hit("M_8:821 E_1:634", .5, -4., .04, .05), tail=.3),
        "BoxOut": mag_out(Hit("W_5:1092 W_3:929", 1., -7.), Hit("N_3:970 N_11:544", .7, -6., .06), loud=-32., tail=.4, tone=PLASTIC),
        "BoxIn": mag_in(Hit("N_10:3010 N_2:798", 1., -6.), Hit("W_2:1082 W_4:1217", .7, -7., .005), loud=-30., tail=.34,
                        weight=(125., 62., .24, .05)),
        "CoverShut": shuts(Hit("G_1:818", 1., -4.), Hit("M_9:960 E_2:712", .6, -5., .006), loud=-30., tail=.3,
                           weight=(150., 72., .2, .04)),
        "BoltOpen": opens(Hit("C_12:363 C_0:459", 1., -4.)),
        "BoltClosed": shuts(Hit("C_13:218 C_1:959", 1., -4.), Hit("D_13:391 D_12:332", .4, -7., .003)),
        "Draw": draw("342", "N_12:663 G_1:818", -5.),
    },
    # A steel drum and a thin lid.
    "Ptarmigan": {
        "CoverOpen": opens(Hit("M_8:821", 1., -3.), Hit("E_1:542 E_1:719", .4, -2., .03, .05), tail=.3, tone=STEEL),
        "BoxOut": mag_out(Hit("P_7:165", 1., -5.), Hit("G_9:470 N_3:970", .6, -6., .05), loud=-32., tail=.38, tone=STEEL),
        "BoxIn": mag_in(Hit("P_6:550 P_6:2551", 1., -6.), Hit("N_2:798 G_8:526", .7, -6., .004), loud=-30., tail=.34,
                        weight=(130., 65., .22, .045), tone=STEEL),
        "CoverShut": shuts(Hit("M_9:960", 1., -3.), Hit("G_1:818", .5, -2., .004), loud=-30., tail=.28,
                           weight=(160., 80., .16, .035), tone=STEEL),
        "BoltOpen": opens(Hit("U_1:978 U_3:602", 1., -4.5)),
        "BoltClosed": shuts(Hit("U_4:1774 U_2:3324", 1., -4.5), Hit("C_1:354 C_2:1492", .5, -5., .003)),
        "Draw": draw("213", "P_9:528 G_4:889", -5.),
    },
    # The heaviest lid and a belt in a soft bag.
    "Cormorant": {
        "CoverOpen": opens(Hit("E_1:634 M_8:821", 1., -5.), Hit("G_0:491", .6, -7., -.02, .05), tail=.32),
        "BoxOut": mag_out(Hit("N_11:544 N_11:2288", 1., -6.), Hit("cloth1:0 cloth3:0", .6, -6., .08), loud=-32., tail=.42),
        "BoxIn": mag_in(Hit("N_2:798 N_10:876", 1., -7.), Hit("cloth2:0 cloth4:0", .5, -6., -.05), loud=-30., tail=.36,
                        weight=(120., 58., .24, .05)),
        "CoverShut": shuts(Hit("E_2:712", 1., -6.), Hit("M_9:960", .7, -7., .008), loud=-29.5, tail=.32,
                           weight=(135., 62., .24, .045)),
        "BoltOpen": opens(Hit("U_3:602 C_0:1379", 1., -6.)),
        "BoltClosed": shuts(Hit("C_2:1492 U_2:818", 1., -6.), Hit("N_14:556 N_7:722", .4, -7., .004)),
        "Draw": draw("421", "M_17:869 N_12:663", -6.),
    },
    # Walther recordings: a plastic frame.
    "Wren": {
        "MagazineOut": mag_out(Hit("X_3:825 X_5:3638", 1., 0.), Hit("F_5:941", .3, -1., .01)),
        "MagazineIn": mag_in(Hit("X_2:764 X_4:3049", 1., 0.), Hit("F_2:987 F_4:1201", .35, -2., .002), weight=(190., 100., .1, .025)),
        "BoltClosed": shuts(Hit("X_15:682 X_17:1175", 1., 0.), Hit("F_15:1000 F_16:1026", .4, -2., .002), tone=STEEL),
        "Draw": draw("124", "F_0:2565 X_0:1591", 0.),
    },
    "Martin": {
        "MagazineOut": mag_out(Hit("X_3:825 X_5:3638", 1., -2.), Hit("A_5:207 A_3:1155", .35, -2., .01), tone=PLASTIC),
        "MagazineIn": mag_in(Hit("X_4:930 X_2:764", 1., -2.), Hit("A_4:2991 A_4:930", .4, -3., .003), tone=PLASTIC),
        "BoltClosed": shuts(Hit("X_16:922 X_11:785", 1., -2.), Hit("A_18:680 A_16:858", .4, -4., .003)),
        "Draw": draw("231", "X_0:3708 X_0:1591", -2.),
    },
    # 1911 recordings. The slide rings for a moment.
    "Dove": {
        "MagazineOut": mag_out(Hit("A_5:207 A_3:1155", 1., 0.), tone=STEEL),
        "MagazineIn": mag_in(Hit("A_4:930 A_4:2991", 1., 0.), Hit("A_2:2289 A_2:978", .35, -3., .003), tone=STEEL),
        "BoltClosed": shuts(Hit("A_17:929 A_16:858", 1., 0.), Hit("A_15:987 A_18:680", .4, -4., .003), tone=STEEL, tail=.32),
        "Draw": draw("314", "A_0:1914 A_0:4619", 0.),
    },
    # A pistol with the parts of a rifle.
    "Harrier": {
        "MagazineOut": mag_out(Hit("A_3:1155 A_5:207", 1., -4.), Hit("D_3:1462 D_3:3825", .4, -4., .01)),
        "MagazineIn": mag_in(Hit("A_4:2991 A_4:930", 1., -4.), Hit("D_4:1288 D_2:2055", .45, -5., .003), loud=-30.5,
                             weight=(140., 70., .2, .04)),
        "BoltClosed": shuts(Hit("A_16:858 A_17:929", 1., -4.5), Hit("C_13:218 C_1:354", .5, -5., .003), loud=-30.,
                            weight=(160., 75., .2, .035), tail=.3),
        "Draw": draw("432", "A_0:4619 A_0:1914", -4.),
    },
}
