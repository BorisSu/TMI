/*
Original:
Berlin (dpa) – Federal Chancellor Friedrich Merz has left for Florida to attend the G20 summit. Around 30 heads of state and government are attending the gathering of major economies from across the globe at a golf resort owned by US President Donald Trump.

Trump has put exclusively economic issues on the agenda: growth, innovation and energy. It is unclear to what extent efforts to end the war in Ukraine will also feature in the talks. In a surprise announcement in the evening, Trump said that Russian President Vladimir Putin would join the summit by video link, with his Foreign Minister Sergei Lavrov representing him in Miami.

European leaders previously pushed for Ukrainian President Volodymyr Zelenskiy to attend the summit too, but Trump rejected the idea. “Zelenskiy is not a member of the G20,” the US president said.
*/

class Country : entity;
class Economy : entity;
class Forum : entity;
class Agenda : entity;
class Issue : entity;
class Effort : entity;
class Medium : entity;
class City : place;
class State : place;
class GolfResort : place
[
    person owner;
];

class person
[
    Country country;
    string title;
];

class Summit : event
[
    Forum forum;
    place location;
    Agenda agenda;
];

class War : event
[
    place location;
];

class Announcement : event
[
    person speaker;
    event content;
];

class Dateline : event
[
    place location;
    string agency;
];

info {major, minor} (Economy);
info {economic} (Issue);
info {exclusive} (Agenda);
info {surprising} (Announcement);
info {unclear} (entity);
info {to_what_extent} (event);
info {in_evening} (event);
info {around_30} (person..);
info {global} (Economy..);
info {european} (person..);
info {member_of, non_member_of} (person, Forum);
info {by_video_link} (event);
info {purpose} (event, event);
info {with_accompaniment} (event, event);
info {quoted} (event);

proc leave_for(person traveler, place dest);
proc attend(person participant, event gathering);
proc put_on(person actor, Issue.. items, Agenda target);
proc end_war(Effort.. efforts, War target_war);
proc feature_in(Effort.. efforts, event discussions);
proc say(person speaker, event statement);
proc join(person participant, event gathering);
proc represent(person representative, person principal, place location);
proc push_for(person.. advocates, event desired_ev);
proc reject(person decider, event proposal);

City berlin;
City miami;
State florida;
Country germany;
Country usa;
Country russia;
Country ukraine;

Forum g20;
Agenda summit_agenda;
Medium video_link;

person friedrich_merz;
friedrich_merz.{ country = germany; title = "Federal Chancellor"; };

person donald_trump;
donald_trump.{ country = usa; title = "President"; };

person vladimir_putin;
vladimir_putin.{ country = russia; title = "President"; };

person sergei_lavrov;
sergei_lavrov.{ country = russia; title = "Foreign Minister"; };

person volodymyr_zelenskiy;
volodymyr_zelenskiy.{ country = ukraine; title = "President"; };

person.. heads_of_state_and_government;
around_30(heads_of_state_and_government);

person.. european_leaders;
european(european_leaders);

GolfResort trump_golf_resort;
trump_golf_resort.{ owner = donald_trump; };

Economy.. major_economies;
major(major_economies);
global(major_economies);

Issue growth;
Issue innovation;
Issue energy;
economic(growth);
economic(innovation);
economic(energy);

Issue.. economic_issues;
exclusive(summit_agenda);

Summit g20_summit;
g20_summit.{ forum = g20; location = trump_golf_resort; agenda = summit_agenda; };

War ukraine_war;
ukraine_war.{ location = :place; }; // ukraine is Country, location expects place

Effort.. peace_efforts;

// Dateline
Dateline berlin_dpa;
berlin_dpa.{ location = berlin; agency = "dpa"; };
berlin_dpa@[ was ];

// Sentence 1
event merz_attendance := attend(friedrich_merz, g20_summit);
event merz_departure := leave_for(friedrich_merz, florida);
merz_departure@[ was; purpose(merz_attendance) ];

// Sentence 2
event leaders_attendance := attend(heads_of_state_and_government, g20_summit);
leaders_attendance@[ is ];

// Sentence 3
event agenda_setting := put_on(donald_trump, economic_issues, summit_agenda);
agenda_setting@[ was ];

// Sentence 4 — "to what extent"
event ending_ukraine_war := end_war(peace_efforts, ukraine_war);
event talks_featuring := feature_in(peace_efforts, g20_summit);
talks_featuring@[ will; possible; to_what_extent ];
unclear(talks_featuring);

// Sentence 5
event putin_joining := join(vladimir_putin, g20_summit);
putin_joining@[ will; by_video_link ];

event lavrov_representing := represent(sergei_lavrov, vladimir_putin, miami);
putin_joining@[ with_accompaniment(lavrov_representing) ];

Announcement evening_announcement;
evening_announcement.{ speaker = donald_trump; content = putin_joining; };
surprising(evening_announcement);
evening_announcement@[ was; in_evening ];

event trump_statement := say(donald_trump, putin_joining);
trump_statement@[ was; during(evening_announcement) ];

// Sentence 6
event zelenskiy_attendance := attend(volodymyr_zelenskiy, g20_summit);
event eu_push := push_for(european_leaders, zelenskiy_attendance);
event trump_rejection := reject(donald_trump, zelenskiy_attendance);
eu_push@[ was; before(trump_rejection) ];
trump_rejection@[ was ];

// Sentence 7 — direct quote
non_member_of(volodymyr_zelenskiy, g20);
event trump_quote := say(donald_trump, zelenskiy_attendance);
trump_quote@[ was; quoted ];
/*
Blind back-translation
Berlin (dpa). German Federal Chancellor Friedrich Merz left for Florida in order to attend the G20 summit. Around 30 heads of state and government are attending the G20 summit of major global economies at a golf resort owned by US President Donald Trump.
Trump put exclusively economic issues (growth, innovation, energy) on the summit agenda. It is unclear to what extent efforts to end the war in Ukraine will feature in the summit talks. In a surprising evening announcement Trump said that Russian President Vladimir Putin will join the summit by video link, with Russian Foreign Minister Sergei Lavrov representing him in Miami.
Earlier, European leaders pushed for Ukrainian President Volodymyr Zelenskiy to attend the summit, but Trump rejected it. Zelenskiy is not a member of the G20 — the US president said (quoted).
*/