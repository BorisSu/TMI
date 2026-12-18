/*
Original:
Hanukkah[d] (Hebrew: חֲנֻכָּה, romanized: Ḥănukkā)[e] is an eight-day Jewish holiday beginning on 25 Kislev on the Hebrew calendar.[4] It commemorates the rededication of the Jerusalem Temple and its altar by the Maccabees in 164 BCE, during their revolt against the Seleucid Empire.[5][6]

The earliest accounts of the festival, 1 Maccabees and 2 Maccabees, both dating from the 2nd century BCE, focus on the Temple and altar; 2 Maccabees likens the celebration to the festival of Sukkot. The festival may also have been intended as a kind of independence day for the Hasmonean state, which was established in Judea following the Maccabean Revolt.[7] The Talmud tells of one day's supply of pure oil burning for eight days, which became the best-known explanation of the holiday.

The central observance is the lighting of a Hanukkah menorah, a nine-branched candelabrum with places for eight ceremonial lights and one additional candle, the shámash (שַׁמָּשׁ, 'attendant'), which is used to light the others. Aside from the shámash, one candle is lit on the first night, two on the second, and so on, until all eight are burning together on the final night.
*/

// ============================================================================
// 1. Core Ontology: Classes, Structures & Events
// ============================================================================

class Calendar : entity;
class Date : entity
[
    Calendar calendar;
    int day;
    string month;
];

class Year : entity
[
    int number;
];

class Century : entity
[
    int number;
];

class TimeSpan : entity
[
    int days;
];

class Night : entity
[
    int order;
];

class Place : entity;
class Region : Place;
class Building : Place;
class Structure : entity;

class Polity : entity;
class Empire : Polity;
class State : Polity;

class Group : entity;

class Text : entity;
class Account : Text;

class Substance : entity;
class Oil : Substance;
class Supply : entity
[
    Substance content;
    TimeSpan duration;
];

class Object : entity;
class Branch : Object;
class Holder : Object;

class Candle : Object;
class Light : Object;

class Candelabrum : Object
[
    Branch.. branches;
    Holder.. light_places;
];

class Menorah : Candelabrum;
class HanukkahMenorah : Menorah
[
    Candle.. ceremonial_candles;
    Candle shamash;
];

class Observance : event;
class Holiday : event
[
    TimeSpan duration;
    Date start_date;
    Observance central_observance;
];

class Festival : Holiday;
class IndependenceDay : Holiday;

class Revolt : event
[
    Group rebels;
    Polity opponent;
];

class Rededication : event
[
    Group actors;
    Building temple;
    Structure altar;
];

class Celebration : event;
class Establishment : event
[
    State polity;
    Region location;
];

class Burning : event
[
    Substance fuel;
    TimeSpan duration;
];

class Lighting : event
[
    HanukkahMenorah candelabrum;
    Candle igniter;
    Candle.. targets;
];

class Explanation : entity
[
    Holiday subject;
];

// ============================================================================
// 2. Predicates (info routines) & Operations (proc declarations)
// ============================================================================

info {jewish} (entity item);
info {hebrew} (entity item);
info {bce} (entity time_unit);
info {pure} (Substance s);
info {earliest} (Account.. accounts);
info {best_known} (Explanation exp);
info {central} (Observance obs);
info {ceremonial} (Light l);
info {additional} (Candle c);
info {progressive} (Lighting act);
info {burning_together} (Candle.. candles, Night n);
info {aside_from} (Candle.. group, Candle excluded);

info {denoted_by_hebrew} (entity concept, string script);
info {romanized_as} (entity concept, string romanization);
info {glossed_as} (entity concept, string gloss);
info {has_part} (entity whole, entity part);
info {dated_to} (entity item, Century c);
info {in_year} (event ev, Year y);
info {during} (event ev1, event ev2);
info {following} (event later_ev, event earlier_ev);
info {for_polity} (Holiday h, Polity p);
info {count} (entity.. items, int n);
info {lasts} (Holiday h, TimeSpan span);

info {possible, actual} (event ev);
info {was, is, will} (event ev);

proc begin_on(Holiday h, Date d);
proc commemorate(Holiday h, Rededication target);
proc focus_on(Account acc, Building b, Structure s);
proc liken(Account acc, Celebration c, Festival f);
proc intend_as(Festival f, IndependenceDay kind);
proc establish(State s, Region r);
proc tell_of(Text source, Burning ev);
proc become(Burning ev, Explanation exp);
proc light_with(Candle igniter, Candle.. targets);
proc light_on_night(Candle.. candles, Night n);

// ============================================================================
// 3. Domain Instances
// ============================================================================

Calendar hebrew_calendar;
hebrew(hebrew_calendar);

Date kislev_25;
kislev_25.{ calendar = hebrew_calendar; day = 25; month = "Kislev"; };

Year year_164_bce;
year_164_bce.{ number = 164; };
bce(year_164_bce);

Century second_century_bce;
second_century_bce.{ number = 2; };
bce(second_century_bce);

TimeSpan eight_days;
eight_days.{ days = 8; };

TimeSpan one_day;
one_day.{ days = 1; };

Building jerusalem_temple;
Structure temple_altar;
has_part(jerusalem_temple, temple_altar);

Group maccabees;
Empire seleucid_empire;

Revolt maccabean_revolt;
maccabean_revolt.{ rebels = maccabees; opponent = seleucid_empire; };

Region judea;
State hasmonean_state;

Account first_maccabees;
Account second_maccabees;
Account.. earliest_accounts;
earliest(earliest_accounts);
dated_to(first_maccabees, second_century_bce);
dated_to(second_maccabees, second_century_bce);

Text talmud;

Festival sukkot;
IndependenceDay independence_day;

HanukkahMenorah hanukkah_menorah;
Branch.. menorah_branches;
count(menorah_branches, 9);
Holder.. light_holders;
count(light_holders, 8);
Light.. ceremonial_lights;
ceremonial(ceremonial_lights);
count(ceremonial_lights, 8);

Candle.. eight_candles;
count(eight_candles, 8);

Candle shamash;
additional(shamash);
denoted_by_hebrew(shamash, "שַׁמָּשׁ");
romanized_as(shamash, "shámash");
glossed_as(shamash, "attendant");

hanukkah_menorah.{ ceremonial_candles = eight_candles; shamash = shamash; };
has_part(hanukkah_menorah, menorah_branches);
has_part(hanukkah_menorah, light_holders);
has_part(hanukkah_menorah, shamash);

Lighting menorah_lighting;
menorah_lighting.{ candelabrum = hanukkah_menorah; igniter = shamash; targets = eight_candles; };
central(menorah_lighting);

Festival hanukkah;

// ============================================================================
// 4. Discourse Translation (Indicative)
// ============================================================================

// Paragraph 1, Sentence 1: Hanukkah definition & calendar start
jewish(hanukkah);
denoted_by_hebrew(hanukkah, "חֲנֻכָּה");
romanized_as(hanukkah, "Ḥănukkā");
lasts(hanukkah, eight_days);
hanukkah.{ duration = eight_days; start_date = kislev_25; central_observance = menorah_lighting; };

event start_ev := begin_on(hanukkah, kislev_25);
start_ev@[ is ];

// Paragraph 1, Sentence 2: Commemoration of the Temple rededication
Rededication temple_rededication;
temple_rededication.{ actors = maccabees; temple = jerusalem_temple; altar = temple_altar; };
temple_rededication@[ was; in_year(temple_rededication, year_164_bce); during(temple_rededication, maccabean_revolt) ];

event commem_ev := commemorate(hanukkah, temple_rededication);
commem_ev@[ is ];

// Paragraph 2, Sentence 1: Earliest accounts
Celebration hanukkah_celebration;
event focus_1 := focus_on(first_maccabees, jerusalem_temple, temple_altar);
event focus_2 := focus_on(second_maccabees, jerusalem_temple, temple_altar);
focus_1@[ is ];
focus_2@[ is ];

event liken_ev := liken(second_maccabees, hanukkah_celebration, sukkot);
liken_ev@[ is ];

// Paragraph 2, Sentence 2: Possible Hasmonean independence day
event est_hasmonean := establish(hasmonean_state, judea);
est_hasmonean@[ was; following(est_hasmonean, maccabean_revolt) ];

for_polity(independence_day, hasmonean_state);
event intend_ev := intend_as(hanukkah, independence_day);
intend_ev@[ was; possible ];

// Paragraph 2, Sentence 3: Talmudic oil account
Oil pure_oil;
pure(pure_oil);

Supply one_day_oil_supply;
one_day_oil_supply.{ content = pure_oil; duration = one_day; };

Burning oil_burning;
oil_burning.{ fuel = pure_oil; duration = eight_days; };
oil_burning@[ was ];

event talmud_tell := tell_of(talmud, oil_burning);
talmud_tell@[ is ];

Explanation oil_explanation;
oil_explanation.{ subject = hanukkah; };
best_known(oil_explanation);

event become_exp := become(oil_burning, oil_explanation);
become_exp@[ was ];

// Paragraph 3, Sentences 1 & 2: Menorah lighting & nightly progression
event ignite_others := light_with(shamash, eight_candles);
ignite_others@[ is ];

Night first_night;
first_night.{ order = 1; };
Night second_night;
second_night.{ order = 2; };
Night final_night;
final_night.{ order = 8; };

Candle.. first_night_candles;
count(first_night_candles, 1);
aside_from(first_night_candles, shamash);

Candle.. second_night_candles;
count(second_night_candles, 2);
aside_from(second_night_candles, shamash);

event light_night_1 := light_on_night(first_night_candles, first_night);
event light_night_2 := light_on_night(second_night_candles, second_night);
event light_night_8 := light_on_night(eight_candles, final_night);

progressive(menorah_lighting);
light_night_1@[ is ];
light_night_2@[ is ];
light_night_8@[ is ];
burning_together(eight_candles, final_night);

/*
Blind back-translation:
Hanukkah (Hebrew: חֲנֻכָּה, romanized: Ḥănukkā) is an eight-day Jewish festival that begins on 25 Kislev on the Hebrew calendar. It commemorates the rededication of the Jerusalem Temple and its altar by the Maccabees in 164 BCE during the Maccabean Revolt against the Seleucid Empire.

The earliest accounts of the festival, 1 Maccabees and 2 Maccabees, both dated to the 2nd century BCE, focus on the Jerusalem Temple and its altar, and 2 Maccabees likens the celebration to the festival of Sukkot. The festival may also have been intended as an independence day for the Hasmonean state, which was established in Judea following the Maccabean Revolt. The Talmud tells of a one-day supply of pure oil burning for eight days, which became the best-known explanation of the holiday.

The central observance is the lighting of a Hanukkah menorah, a nine-branched candelabrum with places for eight ceremonial lights and one additional candle, the shámash (שַׁמָּשׁ, "attendant"), used to light the others. Aside from the shámash, one candle is lit on the first night, two on the second night, and so on progressively until all eight candles are burning together on the eighth and final night.
*/
