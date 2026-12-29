/*
Original:
Animal models have played an important role in advancing human health, yet public support for animal research has eroded. Only 45% of people find medical testing on animals morally acceptable, down from 65% 25 years ago (1). Reflecting this sentiment, governments have moved to replace animal models with nonanimal methods for research and regulatory purposes. Animal research remains an important component of developing safe and effective therapeutics, and the potential implications of moving away from its use will need to be balanced against federal directives and public sentiment. Amid such shifts, we gathered a group to explore a constructive path forward. Despite widely differing viewpoints, we converged on a multipartner framework studying naturally occurring disease in companion dogs under similar ethical standards to those used for human clinical trials. This presents a potential path for research facing scrutiny by including deliberative and responsive feedback mechanisms that enable scientists to navigate ethical and societal concerns.
*/

// =============================================================================
// 1. Core Ontology: Entities, Groups, Frameworks & Events
// =============================================================================

class Domain : entity;
class Model : entity;
class AnimalModel : Model;
class NonAnimalMethod : entity;
class Purpose : entity;
class Sentiment : entity;
class Support : entity;
class Percentage : entity;
class TimeSpan : entity;
class Directive : entity;
class Implication : entity;
class Path : entity;
class Viewpoint : entity;
class Framework : entity;
class Disease : entity;
class Standard : entity;
class Trial : entity;
class Mechanism : entity;
class Concern : entity;

class Reference : entity
[
    string citation_key;
];

class Organism : entity;
class Human : Organism;
class Animal : Organism;
class Dog : Animal;
class CompanionDog : Dog;

class Person : Human;
class Scientist : Person;

class Institution : entity;
class Government : Institution;

class Therapeutic : entity;

class Research : event;
class MedicalTesting : Research;

// =============================================================================
// 2. Predicates (info routines) & Actions (proc declarations)
// =============================================================================

info {important, minor} (entity item);
info {public, private} (entity item);
info {morally_acceptable, morally_unacceptable} (event act, Person.. evaluators);
info {research_purpose, regulatory_purpose} (Purpose p);
info {safe, unsafe} (Therapeutic t);
info {effective, ineffective} (Therapeutic t);
info {potential, actual} (entity item);
info {federal, non_federal} (Directive d);
info {constructive, destructive} (Path p);
info {forward} (Path p);
info {widely_differing, uniform} (Viewpoint.. views);
info {multipartner, single_partner} (Framework f);
info {naturally_occurring, induced} (Disease d);
info {ethical, unethical} (Standard s);
info {human_subject, animal_subject} (Trial tr);
info {clinical} (Trial tr);
info {similar_to} (Standard s1, Standard s2);
info {deliberative} (Mechanism m);
info {responsive} (Mechanism m);
info {societal} (Concern c);
info {for_purpose} (event act, Purpose p);
info {under_standard} (event act, Standard s);
info {amid} (event act, event.. context);
info {despite} (event act, Viewpoint.. contrast);
info {by_including} (event act, Mechanism.. means);
info {due_to} (event effect, entity cause);
info {against} (event act, entity.. counterweights);
info {years_ago} (TimeSpan span, int count);
info {percent} (Percentage pct, int val);
info {share_of} (Percentage pct, Person.. group);
info {implication_of} (Implication.. imps, event act);
info {cited_in} (event ev, Reference ref);

proc advance(AnimalModel.. models, Domain target);
proc erode(Support s);
proc find_acceptable(Person.. evaluators, MedicalTesting test);
proc move_to_replace(Government.. govs, AnimalModel.. old_m, NonAnimalMethod.. new_m);
proc remain_component(Research r, event dev_goal);
proc develop(Therapeutic.. meds);
proc move_away_from(Research target);
proc balance(Implication.. imps, Directive.. dirs, Sentiment.. sents);
proc gather(Person.. organizers, Person.. group);
proc explore(Person.. group, Path p);
proc converge_on(Person.. group, Framework f);
proc study(Framework f, Disease.. diseases, CompanionDog.. subjects);
proc present(Framework f, Path p);
proc face_scrutiny(Research r);
proc enable(Mechanism.. mechs, Scientist.. actors, event action);
proc navigate(Scientist.. actors, Concern.. issues);

// =============================================================================
// 3. Domain Instances
// =============================================================================

Reference ref_1;
ref_1.{ citation_key = "(1)"; };

Domain human_health;
AnimalModel.. animal_models;
NonAnimalMethod.. nonanimal_methods;

Support public_support;
public(public_support);

Sentiment public_sentiment;
public(public_sentiment);

Person.. people;
Person.. current_acceptors;
Person.. past_acceptors;

Percentage current_rate;
percent(current_rate, 45);
share_of(current_rate, current_acceptors);

Percentage past_rate;
percent(past_rate, 65);
share_of(past_rate, past_acceptors);

TimeSpan twenty_five_years;
years_ago(twenty_five_years, 25);

MedicalTesting animal_medical_testing;
Government.. governments;

Purpose research_use;
research_purpose(research_use);

Purpose regulatory_use;
regulatory_purpose(regulatory_use);

Research animal_research;
Therapeutic.. safe_effective_therapeutics;
safe(safe_effective_therapeutics);
effective(safe_effective_therapeutics);

Implication.. shift_implications;
potential(shift_implications);

Directive.. federal_directives;
federal(federal_directives);

Person.. we;
Person.. gathered_group;
Viewpoint.. group_viewpoints;
widely_differing(group_viewpoints);

Path constructive_path;
constructive(constructive_path);
forward(constructive_path);

Framework multipartner_framework;
multipartner(multipartner_framework);

Disease.. natural_diseases;
naturally_occurring(natural_diseases);

CompanionDog.. companion_dogs;

Standard framework_ethics;
ethical(framework_ethics);

Standard human_trial_ethics;
ethical(human_trial_ethics);
similar_to(framework_ethics, human_trial_ethics);

Trial.. human_clinical_trials;
human_subject(human_clinical_trials);
clinical(human_clinical_trials);

Path potential_path;
potential(potential_path);

Research scrutinized_research;

Mechanism.. feedback_mechanisms;
deliberative(feedback_mechanisms);
responsive(feedback_mechanisms);

Scientist.. scientists;
Concern.. ethical_and_societal_concerns;
societal(ethical_and_societal_concerns);

// =============================================================================
// 4. Discourse Translation (Indicative)
// =============================================================================

// Sentence 1: Animal models have played an important role in advancing human health, yet public support for animal research has eroded.
event advancing_health := advance(animal_models, human_health);
important(advancing_health);
advancing_health@[ was ];

event support_erosion := erode(public_support);
support_erosion@[ was ];

// Sentence 2: Only 45% of people find medical testing on animals morally acceptable, down from 65% 25 years ago (1).
event current_evaluation := find_acceptable(current_acceptors, animal_medical_testing);
morally_acceptable(animal_medical_testing, current_acceptors);
current_evaluation@[ is ];
cited_in(current_evaluation, ref_1);

event past_evaluation := find_acceptable(past_acceptors, animal_medical_testing);
morally_acceptable(animal_medical_testing, past_acceptors);
past_evaluation@[ was; at(twenty_five_years) ];
cited_in(past_evaluation, ref_1);

// Sentence 3: Reflecting this sentiment, governments have moved to replace animal models with nonanimal methods for research and regulatory purposes.
event replacement_move := move_to_replace(governments, animal_models, nonanimal_methods);
replacement_move@[ was; due_to(public_sentiment); for_purpose(research_use); for_purpose(regulatory_use) ];

// Sentence 4: Animal research remains an important component of developing safe and effective therapeutics, and the potential implications of moving away from its use will need to be balanced against federal directives and public sentiment.
event developing_therapeutics := develop(safe_effective_therapeutics);
developing_therapeutics@[ possible ];

event research_role := remain_component(animal_research, developing_therapeutics);
important(research_role);
research_role@[ is ];

event moving_away := move_away_from(animal_research);
moving_away@[ possible ];
implication_of(shift_implications, moving_away);

event balancing_act := balance(shift_implications, federal_directives, public_sentiment);
balancing_act@[ will; necessary; due_to(moving_away) ];

// Sentence 5: Amid such shifts, we gathered a group to explore a constructive path forward.
event exploring_path := explore(gathered_group, constructive_path);
exploring_path@[ possible ];

event gathering_group := gather(we, gathered_group);
gathering_group@[ was; amid(replacement_move); purpose(exploring_path) ];

// Sentence 6: Despite widely differing viewpoints, we converged on a multipartner framework studying naturally occurring disease in companion dogs under similar ethical standards to those used for human clinical trials.
event framework_study := study(multipartner_framework, natural_diseases, companion_dogs);
framework_study@[ under_standard(framework_ethics) ];

event convergence := converge_on(we, multipartner_framework);
convergence@[ was; despite(group_viewpoints) ];

// Sentence 7: This presents a potential path for research facing scrutiny by including deliberative and responsive feedback mechanisms that enable scientists to navigate ethical and societal concerns.
event scrutiny_ev := face_scrutiny(scrutinized_research);
scrutiny_ev@[ is ];

event navigating_concerns := navigate(scientists, ethical_and_societal_concerns);
navigating_concerns@[ possible ];

event enabling_scientists := enable(feedback_mechanisms, scientists, navigating_concerns);

event path_presentation := present(multipartner_framework, potential_path);
path_presentation@[ is; by_including(feedback_mechanisms) ];

/*
Blind Back-Translation:
Animal models played an important role in advancing human health, while public support for animal research eroded.
Currently, 45% of people find medical testing on animals morally acceptable, compared to 65% 25 years ago (1).
Because of this public sentiment, governments moved to replace animal models with nonanimal methods for research and regulatory purposes.
Animal research remains an important component of developing safe and effective therapeutics, and the potential implications of possibly moving away from animal research will necessarily be balanced against federal directives and public sentiment.
Amid these shifts, we gathered a group to explore a constructive path forward.
Despite widely differing viewpoints, we converged on a multipartner framework studying naturally occurring diseases in companion dogs under ethical standards similar to those of human clinical trials.
This multipartner framework presents a potential path for research facing scrutiny by including deliberative and responsive feedback mechanisms that enable scientists to navigate ethical and societal concerns.
*/
