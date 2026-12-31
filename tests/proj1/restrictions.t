// Test file for declaration vs use of restrictions
// Correct forms and intentional mistakes

class Entity;
info {unlawful, lawful} (Act);

class Act : Entity
[
    // declaration of components (correct)
];

// Correct declaration with restriction
class Murder : Act
[
    unlawful(this);
];

// Correct use
Act some_act;
some_act@[ unlawful ];

// Mistake: using declaration syntax on an instance
some_act[ unlawful ];          //error wrong syntax for use

// Mistake: using use-syntax in a class header
class BadMurder : Act @[ unlawful(this) ];   //error @ not allowed in declaration

// Correct combined form (components + restriction)
class DocumentedAct : Act
{
    string description;
}
[
    unlawful(this);
];

// Correct use of the combined form
DocumentedAct doc;
doc@[ unlawful ];
