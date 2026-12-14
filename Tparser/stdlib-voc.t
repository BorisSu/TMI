// stdlib-voc.t
// Universal vocabulary (lowercase).

// Core categories
class entity;
class object : entity;
class person : entity;
class place : entity;
class time : entity;
class quantity : entity;
class property : entity;

proc event
[
    event &start;
    event &finish;
    event &occur;
    info {was, is, will} ();
    info {possible, actual, necessary} ();
    info {at, false} (event ev1);
    info {lasts, false} (event ev1);
    info {during, place} (event);
    info {due_to} (event cause_ev);
    info {before, after} (event other);
];

// Relations
info {equals, distinct} (entity, entity);
info {part_of, kind_of} (entity, entity);
info {before, after, during} (event, event);
info {at, in, on} (entity, place);
info {has, belongs_to} (entity, entity);
info {due_to} (event cause_ev);
proc cause(event cause_ev, event effect_ev);
proc prevents(event preventer, event prevented);

// Modality & attitude
info {possible, actual, necessary} ();
info {intentional, unintentional} (entity);
info {knows, believes, wants} (person, entity);

// Quantity & degree
info {all, some, few, none} (entity..);
info {more, less, equal} (quantity, quantity);
info {number, amount} (entity, quantity);

// Evaluation
info {good, bad} (entity);
info {true, false} (entity);
info {lawful, unlawful} (entity);
info {dangerous, safe} (entity);

// Basic actions
proc is(entity e);
proc has(entity owner, entity owned);
proc does(entity agent, event action);
proc acts(entity agent);
proc moves(entity e, place dest);
proc changes(entity e);

// Additional general associations
info {purpose, without, with, in_principle, primarily} (event);
info {first, second, third} (entity);
info {prevent} (event);
