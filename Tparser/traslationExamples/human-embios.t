/*
Original:
Approximately 20% of human embryos, corresponding to around 30–40 million conceptions annually, inherit the wrong number of chromosomes. These inherited constitutive aneuploidies, a leading cause of conception failure, miscarriage, and developmental disorders such as Down syndrome, arise primarily through meiotic chromosome segregation errors during parental gametogenesis. These errors occur far more frequently during oogenesis than spermatogenesis and are strongly influenced by maternal age with most errors in older human oocytes arising during the first meiotic division. Several mechanisms have been proposed to explain this maternal age effect, including a production line hypothesis that higher quality oocytes ovulate earlier in adult life, ovulation-induced damage, and age-dependent deterioration of meiotic chromosomes, the chromosome segregation machinery or checkpoints. However, the mechanistic causes of age-dependent meiotic chromosome segregation errors during human oogenesis remain to be fully established.
*/

// ---------- Vocabulary ----------

class Embryo;
class Human;
class Chromosome;
class Aneuploidy : entity
[
    info {constitutive, inherited} (this);
];
class Conception;
class ConceptionFailure;
class Miscarriage;
class DevelopmentalDisorder;
class DownSyndrome : DevelopmentalDisorder;

class Gametogenesis;
class Oogenesis : Gametogenesis;
class Spermatogenesis : Gametogenesis;
class Oocyte;
class Parental;

class MeioticDivision;
class FirstMeioticDivision : MeioticDivision;

class ChromosomeSegregationError : event;
class MaternalAge;
class MaternalAgeEffect;

class Mechanism;
class ProductionLineHypothesis : Mechanism;
class OvulationInducedDamage : Mechanism;
class AgeDependentDeterioration : Mechanism;

class Quality;
class Ovulation;
class ChromosomeSegregationMachinery;
class Checkpoint;

// Info predicates
info {approximately} (entity, float percent);
info {corresponding_to} (entity, entity);
info {around} (entity, int low, int high, string unit);
info {annually} (entity);
info {inherit} (Embryo, Aneuploidy);
info {wrong_number} (Chromosome..);
info {leading_cause} (Aneuploidy, entity);
info {primarily} (event, event);
info {arise_through} (Aneuploidy, event);
info {far_more_frequently} (event, event, event);
info {strongly_influenced_by} (event, entity);
info {most} (event, event);
info {in_older} (event, Oocyte);
info {proposed_to_explain} (Mechanism.., entity);
info {higher_quality} (Oocyte);
info {ovulate_earlier} (Oocyte, string period);
info {age_dependent} (entity);
info {remain_to_be_fully_established} (entity);

// Procedures / events
proc segregate(Chromosome..);
event meiotic_segregation_error;
event oogenesis_error;
event spermatogenesis_error;

// Instances
Embryo.. human_embryos;
Aneuploidy.. constitutive_aneuploidies;
constitutive(constitutive_aneuploidies);
inherited(constitutive_aneuploidies);

Conception.. annual_conceptions;
around(annual_conceptions, 30, 40, "million");
annually(annual_conceptions);

Chromosome.. chromosomes;
wrong_number(chromosomes);

Oocyte.. older_human_oocytes;
MaternalAge maternal_age;
MaternalAgeEffect maternal_age_effect;

Mechanism.. proposed_mechanisms;
ProductionLineHypothesis production_line;
OvulationInducedDamage ovulation_damage;
AgeDependentDeterioration chromosome_deterioration;
AgeDependentDeterioration machinery_deterioration;
AgeDependentDeterioration checkpoint_deterioration;

// ---------- Statements ----------

// Approximately 20% of human embryos ... inherit the wrong number of chromosomes.
approximately(human_embryos, 20);
inherit(human_embryos, constitutive_aneuploidies);
wrong_number(chromosomes);
corresponding_to(human_embryos, annual_conceptions);

// These inherited constitutive aneuploidies, a leading cause of ...
leading_cause(constitutive_aneuploidies, ConceptionFailure);
leading_cause(constitutive_aneuploidies, Miscarriage);
leading_cause(constitutive_aneuploidies, DownSyndrome);

// arise primarily through meiotic chromosome segregation errors during parental gametogenesis.
event segregation_errors := meiotic_segregation_error;
arise_through(constitutive_aneuploidies, segregation_errors);
primarily(constitutive_aneuploidies, segregation_errors);
segregation_errors @ during(parental_gametogenesis);

// These errors occur far more frequently during oogenesis than spermatogenesis
event oogenesis_errors := oogenesis_error;
event spermatogenesis_errors := spermatogenesis_error;
far_more_frequently(oogenesis_errors, spermatogenesis_errors, segregation_errors);

// and are strongly influenced by maternal age
strongly_influenced_by(segregation_errors, maternal_age);

// with most errors in older human oocytes arising during the first meiotic division.
event first_division_errors;
most(first_division_errors, segregation_errors);
in_older(first_division_errors, older_human_oocytes);
first_division_errors @ during(FirstMeioticDivision);

// Several mechanisms have been proposed to explain this maternal age effect
proposed_to_explain(proposed_mechanisms, maternal_age_effect);
// proposed mechanisms listed above

// including a production line hypothesis that higher quality oocytes ovulate earlier in adult life
higher_quality(production_line@oocytes);
ovulate_earlier(production_line@oocytes, "adult life");

// ovulation-induced damage
// (already named)

// and age-dependent deterioration of meiotic chromosomes, the chromosome segregation machinery or checkpoints
age_dependent(chromosome_deterioration);
age_dependent(machinery_deterioration);
age_dependent(checkpoint_deterioration);

// However, the mechanistic causes ... remain to be fully established
remain_to_be_fully_established(mechanistic_causes_of(segregation_errors));

/*
Short blind back-translation:
About 20% of human embryos (roughly 30–40 million conceptions per year) inherit the wrong number of chromosomes. These inherited constitutive aneuploidies are a leading cause of conception failure, miscarriage, and developmental disorders such as Down syndrome. They arise primarily through meiotic chromosome segregation errors during parental gametogenesis. These errors occur far more often in oogenesis than in spermatogenesis and are strongly influenced by maternal age; most errors in older human oocytes arise during the first meiotic division. Several mechanisms have been proposed to explain the maternal age effect, including a production-line hypothesis (higher-quality oocytes ovulate earlier), ovulation-induced damage, and age-dependent deterioration of meiotic chromosomes, the segregation machinery, or checkpoints. However, the mechanistic causes of these age-dependent errors during human oogenesis remain to be fully established.
*/