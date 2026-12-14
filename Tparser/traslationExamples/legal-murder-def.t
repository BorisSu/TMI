/*
Original:
Common law murder is the unlawful killing of a human being by another human being with malice aforethought.
Malice aforethought includes the intention to kill.
A person who intentionally causes the death of another person commits murder.
*/

// ---------- Vocabulary ----------

class Law;
info {common} (Law);

class CommonLaw : Law
[
    common(this);
];

class Human : entity;
class Person : Human;

class Act : event
[
    Person actor;
    Person victim;
];

class Death : event
[
    Person deceased;
];

info {lawful, unlawful} (Act);
info {intentional, unintentional} (Act);
info {with_malice_aforethought} (Act);
info {murder} (Act);
info {governed_by} (Act, Law);
info {includes} (entity, entity);
info {intention_to_kill} (Person);
info {causes_death} (Person, Person);
info {commits} (Person, Act);

proc kill(Person killer, Person target);
proc cause_death(Person actor, Person target);

// Instances
CommonLaw common_law;
Person person_a;
Person person_b;

// ---------- Statements ----------

// Common law murder is the unlawful killing of a human being by another human being with malice aforethought.
class Murder : Act
[
    unlawful(this);
    with_malice_aforethought(this);
    distinct(this.actor, this.victim);
];
Murder murder;
governed_by(murder, common_law);   // if needed; or simply use the class restriction

// Alternative explicit form matching the definition:
event killing := kill(person_a, person_b);
unlawful(killing);
with_malice_aforethought(killing);
killing@[ murder ];

// Malice aforethought includes the intention to kill.
info {malice_aforethought} (Act);
malice_aforethought(killing);
includes(malice_aforethought, intention_to_kill(person_a));

// A person who intentionally causes the death of another person commits murder.
event causing := cause_death(person_a, person_b);
intentional(causing);
Death death_of_b;
death_of_b.deceased = person_b;
causing => death_of_b;
commits(person_a, murder);

/*
Short blind back-translation:
Common-law murder is the unlawful killing of one human being by another human being done with malice aforethought. Malice aforethought includes the intention to kill. A person who intentionally causes the death of another person commits murder.
*/