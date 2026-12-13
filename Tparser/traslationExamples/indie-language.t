communicator Reader;
communicator Writer;

//indie language example
//A thing has a number called weight. 1kg specifies a weight. The weight of a thing is usually 1kg.
//A container has a number called breaking strain. 1kg specifies a breaking strain.
//Definition: a container is bursting if the total weight of all things in it is greater than its breaking strain.

//  Every turn when a visible container (called the sack) is bursting:
//     say "[The sack] bursts under the strain! [A list of things in the sack] fall[s] to the floor.";
//     now every thing in the sack is in the location of the sack;
 //    remove the sack from play.

//A paper bag is a container with breaking strain 2kg. A feather is a thing with weight 0kg. A coin is a thing. A lead pig is a thing with weight 10kg.

// Original:
// A thing has a number called weight. 1kg specifies a weight. The weight of a thing is usually 1kg.
// A container has a number called breaking strain. 1kg specifies a breaking strain.
// Definition: a container is bursting if the total weight of all things in it is greater than its breaking strain.
// Every turn when a visible container (called the sack) is bursting:
//      say "[The sack] bursts under the strain! [A list of things in the sack] fall[s] to the floor.";
//      now every thing in the sack is in the location of the sack;
//      remove the sack from play.
// A paper bag is a container with breaking strain 2kg. A feather is a thing with weight 0kg. A coin is a thing. A lead pig is a thing with weight 10kg.

_reader := Reader;
_writer := Writer;

// ----------------------------------------------------------------------------
// 1. Core World Classes, Places & Units
// ----------------------------------------------------------------------------
class Entity;
class Place : Entity;
class Floor : Place;

class Weight
{
    int kg_value;
}::
{
    info <<compare>> {==, !=, <, >, <=, >=} (Weight other);
    proc + (Weight other, out Weight sum);
    proc = (Weight src);
};

// Postfix unit constructor: `1 kg` -> Weight(1)
func kg Weight(, int value);

int::{
    info <<compare>> {==, !=, <, >, <=, >=} (int op2);
    proc + (int op2, out int sum);
    proc = (int src);
};

class Thing : Entity
[
    Weight item_weight;
    Place location;
    bool in_play;
];

class Container : Thing
[
    Weight strain_limit;
    Thing.. contents;
];

// ----------------------------------------------------------------------------
// 2. Relational Properties, Predicates & Quantifiers
// ----------------------------------------------------------------------------
proc weight(Thing &t, out Weight w);
proc breaking_strain(Container &c, out Weight w);

info {visible, hidden} (Thing target);
info {in, outside} (Thing item, Container box);
info {all, some, few} <typename T> (T.. subset, T.. plurality);

// ----------------------------------------------------------------------------
// 3. Default Weight Rule ("The weight of a thing is usually 1kg.")
// ----------------------------------------------------------------------------
rule set_default_weight(Thing &t)
{
    t.item_weight.kg_value = 1;
    t.in_play = true;
};

// ----------------------------------------------------------------------------
// 4. Definition: `bursting`
// ----------------------------------------------------------------------------
proc sum_weights(Thing.. items, out Weight total);

info {bursting, intact} (Container &box)
{
    Weight total;
    Weight limit;
    sum_weights(box.contents, total);
    breaking_strain(box, limit);
    if (total > limit)
        return bursting;
    else
        return intact;
};

// ----------------------------------------------------------------------------
// 5. Turn event & Executable Turn Rule
// ----------------------------------------------------------------------------
proc say(string message);
proc say_list_in(Container &box);
proc move_all_in(Container &box, Place &dest);
proc remove_from_play(Thing &target);

event turn;

rule every_turn(Container &sack)
{
    if (visible(sack) && bursting(sack))
    {
        say("The sack bursts under the strain!");
        say_list_in(sack);
        say("falls to the floor.");
        move_all_in(sack, sack.location);
        remove_from_play(sack);
    };
};

// Causal trigger: every turn event initiates `every_turn`
turn() => every_turn();

// ----------------------------------------------------------------------------
// 6. World Instances & Imperative Setup
// ----------------------------------------------------------------------------
Floor ground_floor;

Container paper_bag;
#set_default_weight(paper_bag);
paper_bag.strain_limit.{ kg_value = 2; };
paper_bag.{ location = ground_floor; };

Thing feather;
#set_default_weight(feather);
feather.item_weight.{ kg_value = 0; };
feather.{ location = ground_floor; };

Thing coin;
#set_default_weight(coin);
coin.{ location = ground_floor; };

Thing lead_pig;
#set_default_weight(lead_pig);
lead_pig.item_weight.{ kg_value = 10; };
lead_pig.{ location = ground_floor; };


//Blind Back-Translation (Read Strictly from the Comment-Stripped Code)

//A weight is measured in kilograms (kg). Every thing has an item weight (which defaults to 1 kg), a place location, and an active //status in play. A container is a thing that also has a breaking strain limit (a weight) and contents (zero or more things).
//A container is bursting if the summed weight of all things in its contents exceeds its breaking strain limit.
//On every turn, when a container (called the sack) is both visible and bursting:

//1. Announce: "The sack bursts under the strain!", list the items in the sack, and announce: "falls to the floor."
//2. Move all items in the sack to the sack's location.
//3. Remove the sack from play.
//On the ground floor:
//• paper_bag is a container with default weight 1 kg and breaking strain 2 kg.
//• feather is a thing with weight 0 kg.
//• coin is a thing with default weight 1 kg.
//• lead_pig is a thing with weight 10 kg.
