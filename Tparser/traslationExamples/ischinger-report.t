communicator Reader;
communicator Writer;

//ischinger example 

//Ischinger reported about a representative of one of the major tech companies who, in a background talk, had warned of the extinction of humanity due to the consequences of AI. As a second possibility, the representative of the tech firm had named 'a Chernobyl-like major catastrophe,' according to Ischinger. This could then lead to the world's governments deciding on joint regulations, 'so that things do not get out of control,' Ischinger said.



_reader := Reader;
_writer := Writer;

class Entity;
class TechCompany : Entity;
class Government : Entity;
class Regulation : Entity;
class Humanity : Entity;
class AI : Entity;

class Person : Entity
[
    TechCompany employer;
    string role;
];

class event
[
    event &start;
    event &finish;
    info {was, is, will} ();
    info {before, during, after} (event other);
    info {due_to} (Entity cause_item);
    info {prevent} (event avoided_outcome);
    info {possible, actual} ();
    info {first, second} ();
];

class BackgroundTalk : event;
class Catastrophe : event;
class Extinction : Catastrophe [ Humanity target; ];

info {all, some, few} <typename T> (T.. subset, T.. plurality);
info {major, minor} (Entity item);
info {chernobyl_like, ordinary} (Catastrophe c);
info {joint, unilateral} (Regulation.. regs);
info {in_control, out_of_control} (Entity affairs);

Person ischinger;
Person representative;

TechCompany.. major_tech_companies;
TechCompany employer_firm;
some(employer_firm, major_tech_companies);
major(employer_firm);
representative.{ employer = employer_firm; role = "representative"; };

BackgroundTalk talk;
AI ai_system;
Humanity humanity;
Entity affairs;
Government.. world_governments;
Regulation.. joint_regulations;
joint(joint_regulations);

event ai_consequences;
ai_consequences@[ due_to(ai_system) ];

Extinction extinction_of_humanity;
extinction_of_humanity.{ target = humanity; };
extinction_of_humanity@[ possible; due_to(ai_consequences) ];

Catastrophe chernobyl_catastrophe;
major(chernobyl_catastrophe);
chernobyl_like(chernobyl_catastrophe);
chernobyl_catastrophe@[ possible; due_to(ai_consequences) ];

proc report(Person who, event what);
proc warn_and_name(Person who, Catastrophe first_danger, Catastrophe second_danger);
proc decide(Government.. gs, Regulation.. regs);

// 1 & 2 Merged: One unified background talk statement & one report by Ischinger
event rep_warning := warn_and_name(representative, extinction_of_humanity, chernobyl_catastrophe);
event ischinger_report := report(ischinger, rep_warning);

extinction_of_humanity@[ first ];
chernobyl_catastrophe@[ second ];
rep_warning@[ during(talk); before(ischinger_report); was ];
ischinger_report@[ was ];

// 3. "This could then lead to the world's governments deciding on joint
//     regulations, 'so that things do not get out of control,' Ischinger said."
event losing_control := out_of_control(affairs);
event gov_decision := decide(world_governments, joint_regulations);
gov_decision@[ possible; will; due_to(rep_warning); prevent(losing_control) ];
report(ischinger, gov_decision)@[ was ];

//back translation
//Ischinger reported on a statement made by a representative of one of the major tech companies. During a background talk, the representative had warned of two possible dangers caused by the consequences of an AI system.
//The first danger named was the extinction of humanity. The second was a "Chernobyl-like" major catastrophe.
//According to Ischinger's report, this situation could then lead to the world's governments deciding on joint regulations. The purpose of this decision would be to prevent the loss of control over affairs ("so that things do not get out of control"), Ischinger said.