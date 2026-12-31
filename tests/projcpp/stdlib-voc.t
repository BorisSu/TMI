// stdlib-voc.t
// Minimal shared vocabulary for Language T examples.
// Included automatically when present in a project directory.

class Entity;

class event
[
    event &start;
    event &finish;
    info {possible, actual} ();
    info {was, is, will} ();
];

info {equals} (Entity, Entity);
info {distinct} (Entity, Entity);
info {before, after} (event, event);

proc cause(event cause_ev, event effect_ev);
