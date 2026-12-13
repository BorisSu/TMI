// Original:
// Common law murder is the unlawful killing of a human being by another human being with malice aforethought. Malice aforethought includes the intention to kill. A person who intentionally causes the death of another person commits murder.

// Original:
// Common law murder is the unlawful killing of a human being by another human being with malice aforethought.
// Malice aforethought includes the intention to kill.
// A person who intentionally causes the death of another person commits murder.

// Language T:

class Law;
info {common, uncommon} (Law);

class CommonLaw : Law
@[
    common(this)
];

class Human : Entity;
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
info {with_malice_aforethought, without_malice} (Act);
info {murder, non_murder} (Act);
info {distinct} (Person, Person);
info {governed_by} (Act, Law);

proc kill(Person killer, Person target);
proc cause_death(Person actor, Person target);
proc commit(Person offender, Act offense);

class Murder : Act
@[
    unlawful(this) && with_malice_aforethought(this) && distinct(this.actor, this.victim)
];

class CommonLawMurder : Murder
@[
    governed_by(this, CommonLaw)
];

// Malice aforethought includes the intention to kill.
proc malice_includes_intent(Person killer, Person victim)
{
    Act killing_act := kill(killer, victim);
    if (intentional(killing_act))
        with_malice_aforethought(killing_act);
};

// A person who intentionally causes the death of another person commits murder.
proc intentional_causing_death_is_murder(Person actor, Person other)
{
    Act lethal_act := cause_death(actor, other);
    if (intentional(lethal_act) && distinct(actor, other))
    {
        murder(lethal_act);
        commit(actor, lethal_act);
    };
};

// Back-translation:
// Common is a property of law. Common law is law that is common.
// Murder is an act that is unlawful, done with malice aforethought, and whose actor and victim are distinct.
// Common-law murder is murder that is governed by common law.
// Malice aforethought includes intentionality of the killing act.
// A person who intentionally causes the death of a distinct other person commits murder.

//Gemini variant

// ============================================================================
//  Common Law Murder Definition in Language T
//  (All semantics formally encoded in T; comments are strictly documentary)
// ============================================================================

communicator LegalAuthority;
communicator Reader;

_reader := Reader;
_writer := LegalAuthority;

// ----------------------------------------------------------------------------
// 1. Core Ontology: Entities, Events & Legal Systems
// ----------------------------------------------------------------------------
class event
[
    event &start;
    event &finish;
];

class Law : Entity;
info {common, statutory} (Law l);

class CommonLaw : Law
[
    common(this);
];

CommonLaw common_law;

class Human : Entity;
class Person Human;                 // Person is a synonym for Human (Spec 2.2)

class Act : event
[
    Person actor;
    Person victim;
];

class Death : event
[
    Person deceased;
];

// ----------------------------------------------------------------------------
// 2. Legal Predicates (`info` routines) & Actions
// ----------------------------------------------------------------------------
info {lawful, unlawful} (Act a);
info {intentional, unintentional} (Act a);
info {with_malice_aforethought, without_malice} (Act a);
info {murder, non_murder} (Act a);
info {distinct} (Person p1, Person p2);
info {governed_by} (Act a, Law l);

proc kill(Person killer, Person target);
proc cause_death(Person actor, Person target);
proc commit(Person offender, Act offense);

// ----------------------------------------------------------------------------
// 3. Legal Definitions & Rules
// ----------------------------------------------------------------------------

// General murder: unlawful killing of a distinct person with malice aforethought
class Murder : Act
[
    unlawful(this);
    with_malice_aforethought(this);
    distinct(actor, victim);
];

// Common law murder: murder governed by common law
class CommonLawMurder : Murder
[
    governed_by(this, common_law);
];

// Rule 1: Malice aforethought includes the intention to kill
proc malice_includes_intent_to_kill(Person killer, Person victim)
{
    Act killing_act := kill(killer, victim);
    if (intentional(killing_act))
    {
        with_malice_aforethought(killing_act);
    };
};

// Rule 2: A person who intentionally causes the death of another commits murder
proc intentional_killing_is_murder(Person actor, Person other)
{
    Act lethal_act := cause_death(actor, other);
    if (intentional(lethal_act) && distinct(actor, other))
    {
        murder(lethal_act);
        commit(actor, lethal_act);
    };
};
