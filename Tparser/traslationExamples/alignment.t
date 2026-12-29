/*
Original:
To align a model, we need some way to optimize its weights so that it does not subvert human control and act dangerously. With current techniques, we are essentially relying on observations of input-output behavior to do this, which is the source of the oversight problem. But in principle, there could be an alternative that involves carefully analyzing the weights and how they interact. I will call approaches that rely primarily on this sort of analysis "ambitious".
*/

_reader := Reader;
_writer := Writer;

// -----------------------------------------------------------------------------
// 1. Dictionary: Classes, Attributes & Predicates
// -----------------------------------------------------------------------------
class Human : entity;
class Weight : entity;
class Interaction : entity;
class InputOutputBehavior : entity;
class Observation : entity;
class Principle : entity;

class Control : entity
[
    Human owner;
];

class Model : entity
[
    Weight.. weights;
    InputOutputBehavior behavior;
];

class Approach : entity;
class Problem : event;

// Adjectives & relations (Spec 2.11)
info {dangerous, safe} (event action);
info {careful, superficial} (event analysis);
info {essentially} (event action);
info {current, alternative} (Approach a);
info {need} (Human.. agents, event goal);
info {source_of} (event cause_ev, Problem p);

// Procedures (Verbs)
proc align(Model &m);
proc optimize(Weight.. &w);
proc subvert(Model &m, Control &ctrl);
proc act(Model &m);
proc observe(InputOutputBehavior &b, out Observation.. obs);
proc rely(Human.. agents, entity means);
proc analyze(Weight.. &w, Interaction.. &interactions);
proc Communicator::call(entity target, string label);

// -----------------------------------------------------------------------------
// 2. Domain Instances
// -----------------------------------------------------------------------------
Human.. we;
Human human;

Control human_control;
human_control.{ owner = human; };

Model model;
Problem oversight_problem;

// -----------------------------------------------------------------------------
// 3. Translation (Indicative Discourse)
// -----------------------------------------------------------------------------

/*
Sentence 1:
"To align a model, we need some way to optimize its weights so that it does
not subvert human control and act dangerously."
*/
event align_goal := align(model);
align_goal@[ possible ];

event subversion_ev := subvert(model, human_control);
subversion_ev@[ possible ];

event dangerous_act := act(model);
dangerous_act@[ dangerous; possible ];

event weight_optimization := optimize(model.weights);
weight_optimization@[ possible; purpose(align_goal); without(subversion_ev); without(dangerous_act) ];
need(we, weight_optimization);

/*
Sentence 2:
"With current techniques, we are essentially relying on observations of
input-output behavior to do this, which is the source of the oversight problem."
*/
Approach current_technique;
current(current_technique);

Observation.. io_observations;
InputOutputBehavior beh := model.behavior;
event io_observation_ev := observe(beh, io_observations);
io_observation_ev@[ possible ];

event current_reliance := rely(we, io_observations);
current_reliance@[ is; essentially; with(current_technique); purpose(weight_optimization) ];
source_of(current_reliance, oversight_problem);

/*
Sentence 3:
"But in principle, there could be an alternative that involves carefully
analyzing the weights and how they interact."
*/
Interaction.. weight_interactions;
event weight_analysis := analyze(model.weights, weight_interactions);
weight_analysis@[ careful; possible ];

class Alternative : Approach
[
    weight_analysis;
];

Alternative alt_approach;
alternative(alt_approach);
alt_approach@[ possible ];
weight_analysis@[ in_principle; possible; with(alt_approach) ];

/*
Sentence 4:
"I will call approaches that rely primarily on this sort of analysis 'ambitious'."
*/
event primary_reliance := rely(we, weight_analysis);
primary_reliance@[ primarily; possible ];

class Ambitious : Approach
[
    primary_reliance;
];

I::call(Ambitious, "ambitious")@[ will ];

/*
Blind back-translation:
To align a model, we need a way to optimize its weights for the purpose of aligning the model, without subverting human control and without acting dangerously.
Currently, using a current technique, we essentially rely on observations of the model's input-output behavior to achieve weight optimization, and this reliance is the source of the oversight problem.
In principle, there could be an alternative approach involving a careful analysis of the weights and how they interact.
Approaches that rely primarily on this sort of weight analysis are what I will call "ambitious".
*/
