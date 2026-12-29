/*
Original:
Desktop gyroscope brings Einstein's special relativity into the engineering classroom

More than 120 years after Albert Einstein published his first theory of relativity, Flinders University engineering students are getting new insights into this complex concept with a specially designed gyroscope.

From game controllers to complex automatic pilot systems, gyroscopes are commonly used in modern guidance systems to determine the direction something is pointing, including in high-speed fighter jets, spacecraft and rocket launches, and even in mobile phone displays.

Led by mathematical physicist Professor Samuel Drake, chair of electromagnetic warfare at Flinders University's Tonsley Campus, the Flinders team developed a desktop fiber-optic gyroscope (FOG) to put Einstein to the test. The findings are published in IEEE Access.

Relativity in modern engineering

Einstein's theories of relativity play a fundamental role in advanced modern timekeeping systems, which are increasingly important in GPS, satellite systems and space travel.

There are two theories of relativity: general relativity relates to gravity and special relativity to objects moving close to the speed of light, says Drake, from the College of Science and Engineering at Flinders.

"The general perception is that special relativity only needs to be accounted for when considering objects moving at rapid speed, but it is also used in gyroscope design to more accurately measure and predict objects in motion.

"This new classroom fiber-optic gyroscope gives engineering students a practical demonstration and brings the learning to life with a hands-on opportunity to visually see how Einstein's velocity addition formula works."

Other applications of relativity in theoretical physics include navigation, timekeeping and signal processing. It also provides insights for the growing discipline of relativistic metrology.

"Until the invention of atomic clocks, lasers and global satellite navigation systems, the only practical application of relativity was nuclear energy, a specialized and controversial area of work. Now there are many more fields in which to apply it, including electronic and electrical engineering.

"For the first time, we can now get engineers and non-physicists to learn the theory of relativity because we can demonstrate how it is applied in modern engineered systems," he says of the "FOG" experiments.

Measuring rotation with light
The new Flinders gyroscope coursework enables engineering and other students to make precise measurements of laser intensity to test the speed of light at varying rotation rates. It also gives students the ability to study the constant speed of light assumption and Galileo's velocity theories.

"Mechanical gyroscopes have been used in navigation for several decades, but a laser gyroscope is an accurate and more robust system, with fewer moving parts than old-fashioned gyroscopes, which had spinning wheels," says Drake.

"Although the rotational and propagation speeds involved are far below the speed of light, the operation of a fiber-optic gyroscope depends on the relativistic transformation of light speed in a moving medium."

Drake says the Flinders gyroscope also offers a hands-on way to demonstrate the "Sagnac effect," a relativistic effect that must be accounted for to achieve precise timing in a GPS-denied environment.
*/

// =============================================================================
// 1. Core Ontology: Entities, Devices, Concepts, People, Institutions & Events
// =============================================================================
class Entity : entity;
class Object : Entity;
class Medium : Object;
class Device : Object;
class System : Object;
class Part : Object;

class Gyroscope : Device;
class FiberOpticGyroscope : Gyroscope;
class MechanicalGyroscope : Gyroscope;
class LaserGyroscope : Gyroscope;
class GameController : Device;
class AutomaticPilotSystem : System;
class GuidanceSystem : System;
class FighterJet : Device;
class Spacecraft : Device;
class RocketLaunch : event;
class MobilePhoneDisplay : Device;
class TimekeepingSystem : System;
class SatelliteSystem : System;
class AtomicClock : Device;
class Laser : Device;
class Wheel : Part;
class MovingPart : Part;

class Concept : Entity;
class Theory : Concept;
class TheoryOfRelativity : Theory;
class GeneralRelativity : TheoryOfRelativity;
class SpecialRelativity : TheoryOfRelativity;
class VelocityTheory : Theory;
class Formula : Concept;
class VelocityAdditionFormula : Formula;
class Assumption : Concept;
class Phenomenon : Concept;
class RelativisticEffect : Phenomenon;
class SagnacEffect : RelativisticEffect;
class Gravity : Phenomenon;
class Light : Phenomenon;
class Insight : Concept;
class Finding : Concept;
class Discipline : Concept;
class Field : Concept;
class Application : Concept;
class Coursework : Concept;
class Demonstration : Concept;
class Opportunity : Concept;
class Ability : Concept;
class Direction : Concept;
class Perception : Concept;
class Environment : Entity;

class Quantity : Entity;
class Speed : Quantity;
class RotationRate : Quantity;
class Intensity : Quantity;
class Timing : Quantity;
class TimeSpan : Quantity
[
    int years;
];

class Person : Entity
[
    string full_name;
    string title;
];
class Physicist : Person;
class MathematicalPhysicist : Physicist
[
    string full_name;
    string title;
];
class NonPhysicist : Person;
class Engineer : Person;
class Student : Person;
class EngineeringStudent : Student;
class Team : Entity;

class Institution : Entity
[
    string name;
];
class University : Institution
[
    string name;
];
class College : Institution;
class Campus : Place;
class Journal : Entity
[
    string name;
];

class Place : Entity;
class Classroom : Place;
class EngineeringClassroom : Classroom;

class Process : event;
class SpaceTravel : Process;
class Navigation : Process;
class Timekeeping : Process;
class SignalProcessing : Process;
class GyroscopeDesign : Process;
class Learning : Process;
class Measurement : Process;
class Experiment : Process;
class Operation : Process;
class Transformation : Process;

// =============================================================================
// 2. Predicates (info routines) & Operations (proc declarations)
// =============================================================================
info {desktop, classroom_type, specially_designed, new, old_fashioned} (Gyroscope g);
info {complex, fundamental, practical, specialized, controversial, constant, relativistic} (Concept c);
info {modern, advanced, robust, accurate, engineered} (System s);
info {high_speed} (FighterJet j);
info {moving} (Object obj);
info {spinning} (Wheel w);
info {growing} (Discipline d);
info {theoretical_physics} (Discipline d);
info {electronic, electrical} (Field f);
info {nuclear_energy} (Field f);
info {global_satellite_navigation} (System s);
info {gps_denied} (Environment env);
info {precise} (Quantity q);
info {varying} (RotationRate.. rates);
info {general} (Perception p);
info {hands_on, visual} (Concept c);
info {first, only} (Entity e);
info {two} (Theory.. theories);
info {several_decades} (TimeSpan span);
info {more_than} (TimeSpan span, int threshold);
info {fewer} (MovingPart.. a, MovingPart.. b);
info {close_to} (Speed a, Speed b);
info {far_below} (Speed a, Speed b);
info {rapid} (Speed s);

info {possible, actual, necessary} (event ev);
info {was, is, will} (event ev);
info {years_after} (event later_ev, event earlier_ev, TimeSpan span);
info {for_first_time} (event ev);
info {quoted} (event ev);
info {about} (Entity info_item, Entity topic);
info {authored_by} (Concept work, Person author);
info {affiliated_with} (Entity member, Entity org);
info {led_by} (Team t, Person leader);
info {chair_of} (Person p, Field f);
info {located_at} (Entity item, Place loc);
info {into} (Concept c, Place p);
info {in_place} (Entity item, Entity container);
info {has_part} (Object whole, Part.. parts);
info {denoted_by} (Entity concept, string symbol);
info {used_in} (Object tool, Entity context);
info {used_for} (Object tool, Entity purpose);
info {relates_to} (Theory t, Entity subject);
info {plays_role_in} (Theory.. theories, System.. systems);
info {increasingly_important_in} (System.. sys, Entity domain);
info {applies_to} (Theory t, Entity domain);
info {depends_on} (Process proc_ev, Concept factor);
info {due_to} (event effect_ev, event cause_ev);

proc bring(Object tool, entity topic, entity dest);
proc publish(Person author, Concept work);
proc publish_in(Finding.. findings, Journal outlet);
proc gain(Person.. recipients, Insight.. insights);
proc determine(GuidanceSystem.. sys, Direction dir);
proc point(Object obj, Direction dir);
proc develop(Team creator, Device item);
proc test(Team actor, Entity subject);
proc say(Person speaker, event content);
proc account_for(Entity actor, Concept factor);
proc consider(Entity actor, Object.. objs);
proc measure(Entity actor, Quantity target);
proc predict(Entity actor, Object.. objs);
proc give(Object giver, Person.. recipients, Concept benefit);
proc see(Person.. observers, Process target);
proc work_proc(Formula f);
proc invent(Entity inventor, Entity.. inventions);
proc apply_theory(Entity actor, Theory t, Field.. targets);
proc get_to_learn(Person actor, Person.. learners, Theory t);
proc demonstrate(Entity demonstrator, Entity subject);
proc enable(Concept enabler, Person.. actors, event action);
proc study(Person.. learners, Concept.. topics);
proc offer(Object provider, Concept benefit);
proc achieve(Entity actor, Quantity goal);

// =============================================================================
// 3. Domain Instances
// =============================================================================
Person albert_einstein;
albert_einstein.{ full_name = "Albert Einstein"; };

MathematicalPhysicist samuel_drake;
samuel_drake.{ full_name = "Samuel Drake"; title = "Professor"; };

University flinders_university;
flinders_university.{ name = "Flinders University"; };

College college_of_science_and_engineering;
affiliated_with(college_of_science_and_engineering, flinders_university);

Campus tonsley_campus;
affiliated_with(tonsley_campus, flinders_university);

Field electromagnetic_warfare;
chair_of(samuel_drake, electromagnetic_warfare);
located_at(samuel_drake, tonsley_campus);
affiliated_with(samuel_drake, college_of_science_and_engineering);

Team flinders_team;
affiliated_with(flinders_team, flinders_university);
led_by(flinders_team, samuel_drake);

Journal ieee_access;
ieee_access.{ name = "IEEE Access"; };

TheoryOfRelativity.. theories_of_relativity;
two(theories_of_relativity);
authored_by(theories_of_relativity, albert_einstein);

SpecialRelativity special_relativity;
authored_by(special_relativity, albert_einstein);
first(special_relativity);
complex(special_relativity);

GeneralRelativity general_relativity;
authored_by(general_relativity, albert_einstein);

Gravity gravity;
Light light;
Speed speed_of_light;

FiberOpticGyroscope desktop_fog;
desktop(desktop_fog);
specially_designed(desktop_fog);
classroom_type(desktop_fog);
denoted_by(desktop_fog, "FOG");

EngineeringClassroom engineering_classroom;
EngineeringStudent.. flinders_engineering_students;
affiliated_with(flinders_engineering_students, flinders_university);
Student.. other_students;

// =============================================================================
// 4. Discourse Translation (Indicative)
// =============================================================================

// --- Headline & Lead ---
event bringing_ev := bring(desktop_fog, special_relativity, engineering_classroom);
into(special_relativity, engineering_classroom);
bringing_ev@[ is ];

TimeSpan elapsed_120_years;
more_than(elapsed_120_years, 120);

event einstein_pub := publish(albert_einstein, special_relativity);
einstein_pub@[ was ];

Insight.. new_insights;
about(new_insights, special_relativity);

event gaining_insights := gain(flinders_engineering_students, new_insights);
gaining_insights@[ is; years_after(gaining_insights, einstein_pub, elapsed_120_years) ];
used_in(desktop_fog, gaining_insights);

// --- Gyroscope Applications ---
Gyroscope.. gyroscopes;
GuidanceSystem.. modern_guidance_systems;
modern(modern_guidance_systems);
used_in(gyroscopes, modern_guidance_systems);

GameController.. game_controllers;
AutomaticPilotSystem.. autopilot_systems;
complex(autopilot_systems);
FighterJet.. fighter_jets;
high_speed(fighter_jets);
Spacecraft.. spacecrafts;
RocketLaunch.. rocket_launches;
MobilePhoneDisplay.. phone_displays;

in_place(game_controllers, modern_guidance_systems);
in_place(autopilot_systems, modern_guidance_systems);
in_place(fighter_jets, modern_guidance_systems);
in_place(spacecrafts, modern_guidance_systems);
in_place(rocket_launches, modern_guidance_systems);
in_place(phone_displays, modern_guidance_systems);

Object something;
Direction pointing_dir;
point(something, pointing_dir);
event det_dir := determine(modern_guidance_systems, pointing_dir);
det_dir@[ possible ];
used_for(gyroscopes, det_dir);

// --- Development & IEEE Access Publication ---
event develop_fog := develop(flinders_team, desktop_fog);
event test_einstein := test(flinders_team, albert_einstein);
develop_fog@[ was ];
test_einstein@[ possible ];
develop_fog() => test_einstein();

Finding.. fog_findings;
event pub_findings := publish_in(fog_findings, ieee_access);
pub_findings@[ is ];

// --- Relativity in Modern Engineering ---
TimekeepingSystem.. modern_timekeeping;
advanced(modern_timekeeping);
modern(modern_timekeeping);
plays_role_in(theories_of_relativity, modern_timekeeping);

Entity gps;
SatelliteSystem.. satellite_systems;
SpaceTravel space_travel;
increasingly_important_in(modern_timekeeping, gps);
increasingly_important_in(modern_timekeeping, satellite_systems);
increasingly_important_in(modern_timekeeping, space_travel);

Object.. near_light_objects;
moving(near_light_objects);
Speed object_speed;
close_to(object_speed, speed_of_light);

relates_to(general_relativity, gravity);
relates_to(special_relativity, near_light_objects);

event drake_says_theories := say(samuel_drake, relates_to(special_relativity, near_light_objects));
drake_says_theories@[ is ];

// --- Drake Quote 1: Gyroscope Design & Classroom Demonstration ---
Perception general_perception;
general(general_perception);

Object.. rapid_objects;
moving(rapid_objects);
Speed rapid_speed;
rapid(rapid_speed);

event consider_rapid := consider(samuel_drake, rapid_objects);
consider_rapid@[ possible ];
event account_sr := account_for(samuel_drake, special_relativity);
account_sr@[ necessary; possible ];
consider_rapid() => account_sr();

GyroscopeDesign gyro_design;
used_in(special_relativity, gyro_design);
Object.. moving_objects;
moving(moving_objects);
event measure_motion := measure(gyro_design, object_speed);
event predict_motion := predict(gyro_design, moving_objects);
measure_motion@[ possible ];
predict_motion@[ possible ];

Demonstration practical_demo;
practical(practical_demo);
Opportunity hands_on_opp;
hands_on(hands_on_opp);
visual(hands_on_opp);
VelocityAdditionFormula einstein_vel_formula;
authored_by(einstein_vel_formula, albert_einstein);
Learning classroom_learning;

event formula_works := work_proc(einstein_vel_formula);
formula_works@[ possible ];
event see_formula := see(flinders_engineering_students, formula_works);
see_formula@[ possible ];

give(desktop_fog, flinders_engineering_students, practical_demo);
give(desktop_fog, flinders_engineering_students, hands_on_opp);
bring(desktop_fog, classroom_learning, engineering_classroom);

event drake_quote_1 := say(samuel_drake, formula_works);
drake_quote_1@[ is; quoted ];

// --- Theoretical Physics Applications & Relativistic Metrology ---
Navigation navigation;
Timekeeping timekeeping;
SignalProcessing signal_processing;
applies_to(special_relativity, navigation);
applies_to(special_relativity, timekeeping);
applies_to(special_relativity, signal_processing);

Discipline relativistic_metrology;
relativistic(relativistic_metrology);
growing(relativistic_metrology);
Insight.. metrology_insights;
about(metrology_insights, relativistic_metrology);
give(special_relativity, flinders_engineering_students, metrology_insights);

// --- Drake Quote 2: Historical vs Modern Applications ---
AtomicClock.. atomic_clocks;
Laser.. lasers;
System.. gnss_systems;
global_satellite_navigation(gnss_systems);

Field nuclear_energy;
specialized(nuclear_energy);
controversial(nuclear_energy);
only(nuclear_energy);
practical(nuclear_energy);
applies_to(special_relativity, nuclear_energy);

Field electronic_eng;
electronic(electronic_eng);
Field electrical_eng;
electrical(electrical_eng);
Field.. modern_fields;
in_place(electronic_eng, modern_fields);
in_place(electrical_eng, modern_fields);

event inventions_ev := invent(flinders_team, atomic_clocks);
inventions_ev@[ was ];
event apply_modern := apply_theory(samuel_drake, special_relativity, modern_fields);
apply_modern@[ is; possible ];
inventions_ev() => apply_modern();

event drake_quote_2 := say(samuel_drake, apply_modern);
drake_quote_2@[ is; quoted ];

// --- Drake Quote 3: Teaching Engineers & Non-Physicists ---
Engineer.. engineers;
NonPhysicist.. non_physicists;
System.. modern_engineered_systems;
modern(modern_engineered_systems);
engineered(modern_engineered_systems);

Experiment.. fog_experiments;
denoted_by(fog_experiments, "FOG");

event demo_applied := demonstrate(flinders_team, modern_engineered_systems);
demo_applied@[ possible ];
event learn_relativity := get_to_learn(samuel_drake, engineers, special_relativity);
event learn_non_phys := get_to_learn(samuel_drake, non_physicists, special_relativity);
learn_relativity@[ is; possible; for_first_time; due_to(demo_applied) ];
learn_non_phys@[ is; possible; for_first_time; due_to(demo_applied) ];

event drake_quote_3 := say(samuel_drake, learn_relativity);
drake_quote_3@[ is; quoted; about(drake_quote_3, fog_experiments) ];

// --- Measuring Rotation with Light ---
Coursework gyro_coursework;
affiliated_with(gyro_coursework, flinders_university);

Intensity laser_intensity;
Measurement.. precise_measurements;
RotationRate.. rotation_rates;
varying(rotation_rates);

event measure_laser := measure(flinders_engineering_students, laser_intensity);
event test_light_speed := test(flinders_engineering_students, speed_of_light);
measure_laser@[ possible ];
test_light_speed@[ possible ];
measure_laser() => test_light_speed();
enable(gyro_coursework, flinders_engineering_students, measure_laser);
enable(gyro_coursework, other_students, measure_laser);

Assumption constant_light_speed;
constant(constant_light_speed);
Person galileo;
galileo.{ full_name = "Galileo"; };
VelocityTheory.. galileo_theories;
authored_by(galileo_theories, galileo);

event study_topics := study(flinders_engineering_students, constant_light_speed);
study_topics@[ possible ];
enable(gyro_coursework, flinders_engineering_students, study_topics);

// --- Drake Quote 4: Mechanical vs Laser Gyroscopes ---
MechanicalGyroscope.. mech_gyros;
TimeSpan decades;
several_decades(decades);
used_in(mech_gyros, navigation);

LaserGyroscope laser_gyro;
accurate(laser_gyro);
robust(laser_gyro);

Gyroscope.. old_gyros;
old_fashioned(old_gyros);
Wheel.. spinning_wheels;
spinning(spinning_wheels);
has_part(old_gyros, spinning_wheels);

MovingPart.. laser_moving_parts;
MovingPart.. old_moving_parts;
has_part(laser_gyro, laser_moving_parts);
has_part(old_gyros, old_moving_parts);
fewer(laser_moving_parts, old_moving_parts);

event drake_quote_4 := say(samuel_drake, used_in(mech_gyros, navigation));
drake_quote_4@[ is; quoted ];

// --- Drake Quote 5: Relativistic Transformation in Moving Medium ---
Speed rotational_speed;
Speed propagation_speed;
far_below(rotational_speed, speed_of_light);
far_below(propagation_speed, speed_of_light);

Medium moving_medium;
moving(moving_medium);
Operation fog_operation;
Transformation relativistic_transform;
relativistic(relativistic_transform);
in_place(relativistic_transform, moving_medium);
depends_on(fog_operation, relativistic_transform);

event drake_quote_5 := say(samuel_drake, depends_on(fog_operation, relativistic_transform));
drake_quote_5@[ is; quoted ];

// --- Sagnac Effect & GPS-Denied Environment ---
SagnacEffect sagnac_effect;
denoted_by(sagnac_effect, "Sagnac effect");
Environment gps_denied_env;
gps_denied(gps_denied_env);
Timing precise_timing;
precise(precise_timing);

event achieve_timing := achieve(desktop_fog, precise_timing);
achieve_timing@[ possible; in_place(achieve_timing, gps_denied_env) ];
event account_sagnac := account_for(desktop_fog, sagnac_effect);
account_sagnac@[ necessary; possible ];
account_sagnac() => achieve_timing();

Demonstration sagnac_demo;
hands_on(sagnac_demo);
about(sagnac_demo, sagnac_effect);
offer(desktop_fog, sagnac_demo);

event drake_says_sagnac := say(samuel_drake, offer(desktop_fog, sagnac_demo));
drake_says_sagnac@[ is ];

/*
Blind back-translation:
A desktop fiber-optic gyroscope (FOG) brings Albert Einstein's special relativity into the engineering classroom. 

More than 120 years after Albert Einstein published his first theory of relativity, engineering students at Flinders University are gaining new insights into this complex concept using a specially designed gyroscope.

Gyroscopes are commonly used in modern guidance systems—including game controllers, complex automatic pilot systems, high-speed fighter jets, spacecraft, rocket launches, and mobile phone displays—to determine the direction an object is pointing. Led by mathematical physicist Professor Samuel Drake, chair of electromagnetic warfare at Flinders University's Tonsley Campus, the Flinders team developed a desktop fiber-optic gyroscope to test Einstein's theory, with findings published in IEEE Access.

Relativity in modern engineering: Einstein's theories of relativity play a fundamental role in advanced modern timekeeping systems, which are increasingly important in GPS, satellite systems, and space travel. Drake, from the College of Science and Engineering at Flinders, states that there are two theories of relativity: general relativity relates to gravity, and special relativity relates to objects moving close to the speed of light. He notes that while general perception holds that special relativity only needs to be accounted for with objects moving at rapid speeds, it is also used in gyroscope design to more accurately measure and predict objects in motion. He adds that this new classroom fiber-optic gyroscope gives engineering students a practical demonstration and brings learning to life with a hands-on, visual opportunity to see how Einstein's velocity addition formula works. Other applications of relativity include navigation, timekeeping, and signal processing, while also providing insights for the growing discipline of relativistic metrology. Drake explains that until the invention of atomic clocks, lasers, and global satellite navigation systems, nuclear energy—a specialized and controversial field—was the only practical application of relativity, whereas now it can be applied in many fields including electronic and electrical engineering. Speaking of the "FOG" experiments, he says that for the first time, engineers and non-physicists can learn the theory of relativity because its application in modern engineered systems can be demonstrated.

Measuring rotation with light: The new Flinders gyroscope coursework enables engineering and other students to make precise measurements of laser intensity to test the speed of light at varying rotation rates, and to study the constant speed of light assumption and Galileo's velocity theories. Drake notes that mechanical gyroscopes have been used in navigation for several decades, whereas a laser gyroscope is an accurate, more robust system with fewer moving parts than old-fashioned gyroscopes with spinning wheels. He explains that although the rotational and propagation speeds involved are far below the speed of light, the operation of a fiber-optic gyroscope depends on the relativistic transformation of light speed in a moving medium. Finally, Drake says the Flinders gyroscope also offers a hands-on demonstration of the "Sagnac effect," a relativistic effect that must be accounted for to achieve precise timing in a GPS-denied environment.
*/
