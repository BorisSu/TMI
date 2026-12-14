Language ***T***

This is the complete specification of ***T.*** It is updated version of the original specification presented in the part 6 of [Theory of Meaningful Information](https://www.generalinformationtheory.com/) (TMI).

The short introduction to this theory can be found at <https://doi.org/10.5281/zenodo.23403895>

Parser of ***T*** language with multiple examples, is [on GitHub](https://github.com/BorisSu/TMI)

# The Universal Representation Language ***T*** 

## General Characteristics

***T*** is an artificial human language based on extension of notational and grammatical system of C++. The expression means of ***T*** contains practically all C++ concepts including real, abstract and virtual classes, instances, procedures, multiple inheritance, templates, control statements (called sentences) etc. It has also several new concepts, which are necessary for non-executable representations. Because of new concepts and irregularities of C++ syntax, the syntax of ***T*** is only somewhat similar to that of C++.

***T*** is purposed for information exchange between various communicators. The communicators are either physical objects (human being, devices, computer programs) or logical entities, which are (or considered to be) able to read and/or write code composed in this language and execute designated actions. A human being is the ultimate communicator possessing all language functionality, while other communicators could possess limited abilities.

***T*** is not restricted to a particular representation domain or discourse and allows composition as executable as non-executable code from which the latter is the default code-form. It exploits the TMI view of the world, according to which, every real or imaginary entity can be viewed as an object whose behavior can be expressed in the manner of programming algorithms. Texts composed in various natural languages can be unrestrictedly translated into this language.

***T*** expresses conventional knowledge about objects, actions, properties, states with the help of miscellaneous sentence types as declarations, definitions, occurrences of procedures, conditional structures *if*, *for*, *switch* etc. Names of types and instances stay for nouns, verbs are represented by procedure names, the language also allows adjectives adverbs, pronouns, prepositions, conjunctions and quantifiers.

The lexical content of ***T*** is defined in dictionaries, which contain declarations and definitions of miscellaneous types, functions and instances. Assuming there is sufficient vocabulary, each text composed in any of human languages can be adequately translated in ***T*** in the same way as it can be translated to any other human language. Furthermore, the language allows explicit expression of kinds of information traditionally considered as inexpressible like tacit knowledge or even non-human knowledge.

***T*** allows multiple implementations. An implementation of ***T*** is its application in some communication environment where the whole language or some subset of it is used for the information exchange. The language allows the creation of a monolingual communication environment in which all programming tools existing on the system will be explicitly considered as miscellaneous communicating objects commanded by programs composed in this language. Additionally it can be used for writing various non-executable specifications (vocabularies, documentation etc.)

***T*** is its own meta-language using the same expression means for both the specification of a communication environment and for composing discourses exchanged in this environment. The ability of a language to specify its own grammar and semantics (meta-representation) is essentially similar to that of natural languages (English, Russian, Chinese etc.). See section [2.18](#meta-specifications-lexers-and-sentences) for additional information for meta-descriptions.

The formality in ***T*** is understood as the compliance between the formal and actual parameters of the respective procedures. The check for the compliance between the formal and actual parameters is the only action generally defined for the processing of ***T*** code. This is completely sufficient providing all entities referred with the help of this language are described in the terms of OO categories.

## Common Structure

***T*** is means of information exchange occurring between various communicators. An application of ***T*** is a discourse, which can be a monologue or sequence of monologues produced by participants. A monologue is a module, which is a text composed in ***T***, which includes a sequence of declarations, definitions, labels and commands devoted to a particular subject. A module can be a paper book, a book’s part; a file in the computer storage, a file’s part.

A module can include narrative and executive information. Narrative information is essentially a value or a collection of values describing something. Executable information requires execution of actions of some form from a module’s reader.

The virtual class Communicator is a central notion of ***T*** universe. Entities of this class possess class LanguageT, detailing the complete grammar. A Text in ***T*** is a sequence of entities of class sentence, which is a sequence of words and delimiters and other instances of sentence. Entities of this class essentially invocation of grammar procedures represented by the class lexer. So C++ like structures as call statement, “*if*”, “*while*”, “*for*” and other represented as invocation of this class. So C++ call statement is represented as

lexer implicit call(sentence callSentence); //implicit means that name is omitted in invocation

Statement “if” is represented as

lexer if(If_sentence is);

More details regarding representation of sentences can be found in [2.18](#meta-specifications-lexers-and-sentences).

The semantic of ***T*** is however different from C++, because ***T*** has indicative and imperative mood and the default is indicative - a norm of human languages. The differences between imperative and indicative code can be demonstrated in the example of the procedure foo defined as

proc foo()

{

foo1();

foo2();

}

In ***T***, the text “foo()” means not the invocation of foo as it normally is in the case of programming languages, but the declaration of an occurrence (event) of foo. An event is an instance of a procedure and can also be declared in the same way as an instance of a class. The following code shows a sequence of two foo events.

{

foo ff(); //an event of foo named ff

foo(); //an unnamed event of foo

}

If an occurrence of foo1() in foo() was named as f1 it could be referenced as ff.f1.

The command requiring execution of foo has to be written as.

\#foo(); // “#” designates a command, ***T*** has no preprocessor in the C style

A command’s executer will read the command body, interpret each procedure occurrence as a command and execute it. A name of an occurrence is interpreted as a command’s name.

The same with if statement. Below indicative informing the reader: - “*if the stain is small, washing out the stain is possible; otherwise a buying new shirt is needed*”. 

if (small(stain))

wash_out(stain);

else

need(buy(new_shirt));

Imperative form: - “*do test whether the stain is small; if so, wash it out; otherwise buy a new shirt*”.

\#if (small(stain))

wash_out(stain)

else

buy(new_shirt);

Indicative and imperative can also be combined

\#if (small(stain))

wash_out(stain);

else

^buy(new_shirt); //^buy is indicative, not a command

That means – “*do test whether the stain is small; if so, wash it out; otherwise buying a new sheet is needed*”.

It is also possible to write it in the following form

if (small(stain))

\#wash_out(stain);

else

buy(new_shirt);

## Expression Power: C++ vs *T*

The expression power of ***T*** can be shown using the following C++ example:

void main()

{

int i1=11;

printf(“Hello World has %i characters”,i1);

}

While semantics of above components is described in the definition of C++, composed in a natural language, normally English, in ***T*** it is completely described in this language.

\#tlanguage //a command requiring a reader to see this file as written in ***T***

class LanguageT

{

public:

lexer implicit call(sentence callSentence);

sentence If_sentence{...};

lexer if(If_sentence ifsent);

...

}

class Communicator: public LanguageT

{

...

}

class Programmer:public Communicator

{

...

}

class Cpp_processor:public Communicator

{

public:

...

enum ddigit (character){0,1,2,3,4,5,6,7,8,9};

sentence udnumber {ddigit number\[\];}

enum bit {0,1};

struct int

{

bit sign;

bit unumb\[31\];

int operator+(int);

int operator-(int);

int operator\*(int);

int operator/(int);

int operator=(int);

int(udnumber);

}

cfunc printf(char\* format,...);

}

class t_code_printer:public Communicator

{

...

}

Executing a C++ program

\_reader := Cpp_processor();

\_writer:= Programmer();

proc main()

{

int i1=11; //11 is an instance of the lexical type udnumber

printf(“Hello World has %i characters”,i1);

}

Printing a program

\_reader := t_code_printer();

proc main()

{

int i1=11;

printf(“Hello World has %i characters”,i1);

}

# Language structures

## Syntax specifics

### Two Character Sets for Composing Words 

***T*** words may be composed from two different character sets. The conventional words consist of letters, digits, and the sign “\_”. The special words are formed from characters traditionally utilized for operators ("+", “-", "\*", "/").

Both kinds of words possess the same rights. The name may include characters taken from only one alphabet. Hence, names composed from different alphabets may be distinguished without additional separators. In the expression “a=b+c”, object names (that is, a, b, c) are automatically separated from function names (that is, "=", "+").

proc ---(int); //this is the declaration of the procedure with the name “---“

### Universal Declaration Syntax 

All objects including procedures and arrays have explicit types. Thus, the “C” function declared as “int foo(int i)” in ***T*** has to be expressed as

cfunc foo(int i,out int);       

where the type “cfunc” is the class of C++ functions.

The declarations of the “C” array e.g., “int ii\[3\]” are changed to “carray ii int\[3\]” where carray is the class of “C” arrays.

### Dot Statement

The dot operator “.” allows referencing to parts of arbitrary containers. Thus, the expression a.b is a correct reference for the following components:

- procedure parameter: proc a(int b);

- actual parameter in a call: prc(.p2(4)); — the dot names the formal parameter whose actual value is given in parenthesis

- template parameter: proc a\<typename b\>(b c); //b is just additional parameter

- class component: class a {class b;};

- namespace entitiy: namespace a{int b;};

- component of complex enumerations.

- The dot also qualifies a procedure by the name of one of its parameters in an association statement: measureClothSize.person.{…} binds the actual parameter person (see [2.12](#associations-and-attributes)).

### @@ Statement

***T*** allows referring of a procedure by its parameter with the help of @@ qualifier. In case of many parameters of the same type, the first parameter of the type of qualifier is used

proc p(int a, float b);

p(3,12.5);

3@@p(12.5); //the same as previous

proc p1(int a, int b, float f);

int i=3;

p(i,13,12.5);

i@@p(13,12.5); //the same as previous

### Syntax of classes and procedures

The syntax of a class declaration is class \<classname\> \<classtype\> where classtype is either a C++-like structure or a simple type name. The latter case is equivalent to the typedef declaration.

class x {int xx;}; //the classical declaration

class x int; //same as “typedef int x”

The structure of a procedure is an ordering construct of any type.

proc prc(int k) if (k \< 0) return –k else return k \* 2;

proc prc_syn(int k) prc(k);

The last declaration describes prc_syn as a synonym of prc.

### No keyword “template” 

template \<class cl\>cl f (cl obj){return obj\*2;} // C<sup>++</sup> declaration

proc f\<class cl\> (cl  obj,out cl outobj){return obj\*2;} //***T*** declaration

## Text structure

The upper text entity is a text module, which may include following types of definitions and declarations.

- Classes;

- Procedures.

- Functions.

- Rules - sequences of commands syntactically equivalent to procedures.

Information statements (info) — comparison routines representing adjectives, adverbs, prepositions and quantifiers ([0](#_Ref509399575)).

- Definition of instances (classes, sets, sequences, events).

Declarations of aforementioned entities. A declaration of an entity is a reference to the proper definition of this entity.

## Types and instances

Instances of a class are individual objects. The declaration “object obj” declares instance of any class

Instances of a procedure are individual events. The declaration “event ev” declares instance of any procedure

The term *instance* designates either object or event. The declaration “instance inst” declared instance of either a class or a procedure.

The term *type* designates either a class (type of a thing) or a procedure (type of a process).

The term *entity* designates either an instance or a type. The declaration “entity ent” declared anything.

- A type is referred by the type name.

- An instance is referred by either a type name or an instance identifier.

## Causal relations

A causal relation is a sequence of two events, first of which initiates the second.

proc effect();

proc cause (out event);

cause()=\>effect();

## Grammar Moods (executable and non-executable code)

Assume there is two procedures

proc proc1();

proc person::proc2();

The procedure proc1() occurred somewhere and the information about its occurrence has to be delivered to the code reader. The procedure proc2() designates the kind of actions, which a code reader can do by request. The following code contains both non-executable and executable information.

proc1(); //informs a code reader about the occurrence of proc1()

Bob::proc2(); //informs a code reader that proc2() was done by Bob

\#proc2(); //requires from a code reader to execute proc2()

A sequence of commands can be defined as a rule. The rule rule1() includes two consequentially executed commands followed by the narrative describing the semantics of the second command

rule rule1()

{

proc1(); //command requiring executing proc1()

proc2(); //command requiring executing proc2()

^execute proc2()=\>proc3(); //informs that execution of proc2() causes occurrence of proc3()

}

//non-executable context

rule1(); // a command because rules are executable by default

\#rule1(); // the same as before

^rule1(); //informs about execution of rule1()

Within a rule body, unmarked statements are commands, not narratives: a rule is executable by default, specifier “^” changes executable command to indicative.

More examples of rules can be find in section [1.2](#common-structure)

## Names and References

A name is an identifier permanently assigned to an entity while a reference is its temporary identifier. ***T*** allows reassignments of the same reference. A reference assignment occurs with the help of the operator “:=” or “()”. In the below code, the reference bref firstly designates first and then second

int first,

second;

int &bref;

bref := first;

bref := second;

bref(second); //the same as before

The reference assignment also has a mirrored variant “=:” which references the left side object.

second =: bref; //the same as before

When a reference is initialized in the declaration point, it can be defined implicitly without the character “&”. References defined in this way cannot be reassigned again. The following definition introduce the reference which cannot be changed

int constRref := second;

constRfef := first; //Wrong, constRef cannot be reassigned

Parameters are references by default.

A number of predefined references have special meaning.

References you and I are set implicitly. They designate the text creator and the current text reader. The same functionality has the references \_reader and \_writer.

References \_write, \_read designate events of writing and reading the current text.

A reference that(type) designates the last event/instance of type. For example:

class Man :Human;

class Woman :Human;

Man Alex;

Woman Ann;

Man Peter;

that(Woman) //designates Ann;

that(Man) //designates Peter;

that(Human) //designates Alex;

Ann::work();

Alex::work();

that(Human::work) //designates Alex;

Below is the list of predefined references

| **Reference** | **Meaning** | **Used in** |
|----|----|----|
| \_reader, \_writer | current text reader / writer | [2.6](#names-and-references), [2.18](#meta-specifications-lexers-and-sentences) |
| I | text creator (refers \_writer) | [2.6](#names-and-references) |
| You | current reader (refers \_reader) | 2.6 |
| \_read, \_write | events of reading / writing the current text | 2.6, [3.2](#events) |
| that(type) | the last event/instance of the type | [2.6](#names-and-references) |
| \_r | output parameter of a function occurrence | [2.10](#procedures-functions-events-rules) |
| \_noun | the noun (patient) of a sentence | [3.1](#parts-of-speech) |
| \_v | the verb (procedure occurrence) of a sentence | 3.2 |
| it | the master object of the enclosing declaration | 3.2, 3.3 |
| it.it | the master object of the next enclosing level | 3.2 |
| @ | refers preceding object in parameter list | [2.13](#applications), [3.4](#translation-examples) |

## Unnamed entities and homonyms 

Differently from programming languages, natural languages use proper names fairly rarely. The general way to refer to entities in a natural language is a reference to the type of thing, but not to its name (e.g., “a *man* near to me”, “a *letter* lies on the *table*”). ***T*** allows both reference to things only with type and to refer to them with the help of an identifier and a type.

Hand left,right;

Leg left, right;

left:Hand;

right:Leg;

The unnamed object can be declared and referred with the help of placeholder angle brackets \<\< \>\> and construct :Type which designates the unnamed instance of this type

Letter \<\< \>\>; //this is the declaration of the unnamed object.

:Letter; // this is the reference to the unnamed object of the type Letter.

proc \<\<\>\> (int pk1); //this is the declaration of unnamed procedure

proc \<\<prc\>\>(int pk2); //the same as previously; the name in double angles is a comment

pk2=2; //OK, pk can be referred to directly because of the lack of procedure name

## Embedded Declarations

***T*** requires explicit declaration of all user-defined entities before their first use. The only exclusion are unnamed objects defined in the list of actual parameters. The language allows embedded declaration of external entities enclosed in the dollar “\$” signs. The code “\$Type\$Instance” means both the declaration as “Type Instance” and its immediate use. Non-executable code also allows declarations as “\$Type\$” meaning some unnamed instance of the type Type and “\$\$” meaning some unnamed instance of some arbitrary type.

class Buffer{...};

proc foo(Buffer);

Buffer buf_internal; //the definition of the object of the type Buffer

foo(buf_internal);

foo(\$Buffer\$buf_internal); //the compact form of the two above lines

## Type Specifiers

### Plurality (..)

The postfix operator .. denotes **plurality** in the sense of natural human languages — an unspecified multiplicity of entities, actions, or lexical items, independent of any storage structure. Pluralities have no prescribed layout; they serve as the basic abstract type of all pluralities and do not possess internal organization as do heap, array, and other container types.

Every kind of entity can be expressed as plural: objects, events (procedure occurrences), or lexical items (e.g., flower.., foo..(), blank..).

Cardinality bounds restrict a plurality to a specific count range from min to max (e.g., digit\[3..9\] for 3 to 9 digits).

So, following are two different definitions.

flower.. flowers; //flowers is abstract plurality without structure,

heap\<flower\> flowersHeap; //flowersHeap is something other

The first declares a genuine plurality of flowers with no internal structure, whereas heap is a structured container entity.

In programming, heaps, arrays, and similar collections are pieces (or collections of pieces) of computer memory holding binary entities, and their primary concern is element ordering and access rules. However, in the real world, containers can vary widely and their specification can often be left incomplete. Thus, flowers can be placed in various kinds of containers—such as a flowerbed, a vase, a human hand, or even a trash bin. Consequently, instead of a generic declaration like heap\<flower\>, one specifies flowerbed\<tulip\> or vase\<flower\>, where the access order and other characteristics of these containers plays no role.

### Struct 

***T*** struct represents a sequence of components, which can be either complex, or simple components. Consider the following structure

struct strt{int m_int;char m_char;};

This is a sequence consisting of m_int and m_char, where the first component m_int is a sequence of 4-byte elements. The simplest base of all components of strt is a char (a byte) are the complete length of this sequence is 5 bytes. ***T*** allows explicit definition of the simplest base as

struct bitstruct (byte) {int b_int; char b_ch;} //5-bytes struct

struct bitstruct (bit) {int b_int; char b_ch;} //40-bits struct

struct treestruct (tree){array trees tree\[20\]; tree tr;} //the sequence of 21 trees

A struct can be defined as an overlay of already defined sequence.

array memory byte\[0x1000\];

memory::struct sbytes (byte ){int obj1; array ari byte\[10\];};

sbytes st; //the structure st is allocated somewhere in memory

The value of the type struct can be given either in a traditional C notation or in the special notation of ***T***.

struct person {string name, Date borndate, int ssn;};

person john = {“John”, “23/03/1987”,12345678}; //traditional notation

person john = {“John” “23/03/1987” 12345678}; //***T*** special notation no commas in a sentence

person\[2\] couple = {“John” “23/03/1987” 12345; ”Mary” “13/12/1988” 3238388892;};

### Union 

In a union, at most one of the members can be present at any time. A union is a superclass of all its components. Thus, the union un is a superclass of classes: int, float, date:

union un {int a;float b; date c;}

proc f(un U);

float fl = 2.0;

int ii = 1;

f(fl); //correct, “fl” derives “u”;

f(ii); //correct, 13 is an int constant.

Accordingly, the derived entities inhere union attributes, which are the address and the pure virtual operation “sizeof”. The following union u2 is the subtype of u1 because all of its members are also members of u1.

union u2 {int a; date c;}

Union’s member can be unnamed. Below is the alternative declaration of un.

union un {int;float; date;}

### Enum

Enums are restrictions of the base type to a list of admissible entities, which can be values or objects. Consider the C++ enum

enum currency {dollar, frank, euro};

In this language, it will be interpreted as a restriction of the type int, which is named currency whose only admissible values are values 0,1,2 named respectively as dollar, franc and euro. In ***T***, this enum has to be represented as

enum currency (int){ dollar, franc, euro};

Difference between ***T*** enum and C enum consists of the treatments of values. Thus, the value of type currency can be both the named value as dollar and the unnamed value as 0 whereas C enum allows only constant names. Following code is correct ***T***, but wrong in C/C++:

my_currency=0; //true for ***T***, wrong for C<sup>++</sup>

A definition written in the way of the above C++ enum without explicit base

enum currencyName {dollar, franc, euro};

enumerates three lexical words, which could be associated with a particular meaning somewhere after the definition point.

A restriction can also be defined implicitly without the keyword “*enum*”. The following three declarations of my_currency are functionally equivalent.

currency my_currency;

int my_currency =\| currency;

int my_currency =\| {dollar=0, frank=1, euro=2};

The list of values can be alternatively given as:

int my_mycurrency =\| {{dollar, frank, euro} = {0..2}};

Enum’s basis can include several components, which can be reused separately. Thus, the union below represents correlations between a month number and its name:

enum month (int number, string name){1 “Jan”; 2 “Feb”; ..; 12 “Dec”;}

Correlations allow specifications of the mutual relations between different parameters of the same procedure. Consider the function write_month, which gets the number of a month, returning the string with the month name.

proc write_month(int number, out string name);

The following version of this function contains the specification of the dependencies existing between input and output parameters.

proc write_month(month.number number, out month.name name);

write_month(1,”Jan”); //OK

write_month(1,”Feb”); //Wrong, because input parameter 1 requires January

write_month(3); //Short form of write_month(3,”March”);

write_month(,”March”); //Short form, input parameter omitted

A reference to an object can be restricted as well. Following union confines the admissible values of a reference to an int object

int ai,bi,ci;

enum UOnlyAB int&{ai,bi}; //UOnlyAB is a reference to int which can refer only to ai or bi.

UOnlyAB onlyAB;

onlyAB:=ai; //OK

onlyAB:=ci; //Wrong, only ai and bi are allowed to be referred to by onlyAB

Procedures and lexers also be enumerated as any other entities.

proc add(int a, int b, out int res);

proc sub(int a, int b, out int res);

enum ArithOp (proc(int, int, out int)) { add, sub };

ArithOp op := add;

\#op(10, 4, result); // executes add(10, 4, result)

lexer lit_int(sentence int_literal);

lexer lit_float(sentence float_literal);

enum NumberLexer (lexer) { lit_int, lit_float };

## Procedures, Functions, Events, Rules

A procedure is a type of event. In general, an event has a structure (body), which may be omitted if unnecessary. A structure of an event can be defined through another event (in case when both events are synonyms) or as a collection (sequence or parallel set) of enclosed events. Following are examples of procedure’s definitions.

proc simultan() //The procedure simultan consists of the simultaneous occurrence of one and two

{{

one();

two();

}}

proc sequent() //The procedure sequent consists of consequent occurrence of one and two

{

one();

two();

}

proc sameAs() sequent(); //The procedure sameAs is the synonym of sequent

Unnamed procedures are also allowed.

proc \<\<choose\>\>(Article article)...; /the string in the double angle brackets is a comment

Functions are procedures producing some object. While being semantically completely similar to procedures, functions allow distinct grammar for representation of their occurrences. A function plus returns the sum of two integers

func plus int(int,int);

proc plus(int,int,out int); //this is the procedure equivalent of the above definition

plus(3,5,8); //designation in procedure style

plus.\_r(8)(3,5); //designation by intermediary of its output parameter. \_r predefined reference

plus(3,5); //this designation is equivalent to plus.\_r(8)

\#plus(3,5) //a command requiring execution of plus

An event is an occurrence of a procedure or function. It consists of a change or a sequence of changes and inclusive events.

proc prc(); //declaration of the procedure prc

prc(); //unnamed event of prc

prc() prc2; //the occurrence of prc named prc2

event myStory{…}; //the specification of an event. Mystory

myStory; //the narrative reference to an event.

If the procedure prc is defined in an application usp it has to be referred outside of this application as “usp::prc(p1,p2..,pn)” or as “usp prc(p1,p2..,pn)” if it stays at the sentence’s begin.

A rule is an executable equivalent of a procedure (function).

proc prc();

rule com{prc();};

\#prc(); //command requiring execution of prc

com(); //the same as before

^com(); //indicative text speaking about occurence of com, which occurred somewhere

rule com1 int(int); //declaration of a executable function.

rule com2 (int,out int); //the same as before

In general, procedures, functions and events are involved in the following language contexts

- A declaration of a procedure, function, event.

- A definition of a procedure, function, event.

- A reference to a procedure or its components.

- An event (occurrence) of a procedure, function.

- Occurrence of an event (defined by its definition)

- A reference to an event or its components.

- Commanding activities

The formal parameters of a procedure are specified in the comma separated parameter list. Formal parameters are essentially public objects known inside and outside of the procedure’s body. A formal parameter can be either a value parameter or a reference parameter.

A value parameter is a state of an object used in the procedure’s body. Thus, parameters of C/C++ functions are regarded as the values of function’s variables created immediately after the function’s start. Consider following C++ example

//C++ code

//first file

void Modulo11(int& res, int number) //mod 11 calculation of mod 11 number

{

res = number % 11;

}

//second file

void Modulo11(int&, int);

extern int reslt;

extern int num;

Modulo11(reslt, num); //mod 11 calculation of mod 11 number of num

Modulo11(reslt, 256); //mod 11 calculation of mod 11 number 256

In C++, the variable res is the pointer to an int, in this case a pointer to reslt, the parameter number is an automatic variable created at the start of Modulo11 and initialized by the externally set value. The same executable code can also be defined in ***T***.

cfunc Modulo11(int &res, int number);

A non-executable procedure Modulo11 can be declared in a number of ways

proc Modulo11 (int &res, int number ); //a non-executable version of above declaration

extern int num;

proc Modulo11(int &res, local int num );//only values of the object num can be used

proc Modulo11(int &res, \$int\$num ); //just the same; only in the shorter form

The second parameter can also be omitted

Modulo11(reslt); // the value of variable num is unclear and is ignored

Modulo11(reslt, num); //the same as before

Modulo11(reslt, 256); // the occurrence with num equal to 256

Modulo11(reslt, \$int\$num2); //Wrong! Only the values of num are allowed

The main purpose of value parameters in ***T*** consists in eliminating of side effect occurring when some procedure uses values of objects defined outside its body.

In general, the indicative occurrence of some function can be designated in a number of ways.

proc prc1(int p1,int p2);

prc1(3,4); //conventional positional list

prc1(.p2(4),.p1(3)); //dot with following word references parameter through its name

In case of mixing positions with names in the same list, positional parameters have preference.

prc1(.p2(5),4); //means prc1.p2 = 5, prc1.p2 = 4. prc1.p1 gets no value

In the indicative code, the actual parameters may be expressed partially.

proc prc3 (int n1,int n2,int n3);

prc3(3); //OK

prc3(3,,5); //OK

\#prc3(3,4,5); //OK, an imperative invocation of prc3

\#prc3 (3,,5); //wrong, the imperative code needs setting of all actual parameters

Any procedure, function, rule, or info routine taking a single input operand may be invoked in functional notation (op(x)) or as a unary operator in prefix (op x) or postfix (x op) form.

The default prefix unary form is declared with a single input parameter:

proc inc(int &x);

func neg int(int x);

\#inc a; // equivalent to \#inc(a)

neg a; // equivalent to neg(a)

Postfix Unary Form is declared with an empty leading parameter slot

proc ++(, int &x); // postfix increment: x++

func ! int(, int x); // postfix factorial: x!

\#a++; // equivalent to \#++(a)

5!; // equivalent to !(5)

A procedure without parameters declared inside a type usespace automatically acts as a postfix unary operator on instances of Type:

int::{ proc ++(); };

\#a++; // equivalent to \#a::++()<span id="_Ref509399575" class="anchor"></span>

## Information Statements

A literal structure called **information statement** (abbr. info statement) is basis construct used for representation of adjectives and adverbs.

An info statement represents the complete information associated with the execution of a comparison routine. Its syntax is similar to a function call extended by the result of a comparison as its first parameter.

info \<\<group_name\>\> returned_enum (\<param_list\>)/priority(\<n\>) proc body;

where \<\<group_name\>\>, proc body and /priority(\<n\>) are optional, and returned_enum may be either a named enum or an inline value set {v1, v2, ...}.

Thus, the function isEqual allows two info statements

int num1, num2;

proc isEqual(out bool, int, int);

isEqual(true, num1, num2); // this info sentence means "num1 is equal to num2"

isEqual(false, num1, num2); // this info sentence means "num1 is not equal to num2"

If the comparison routine produces a unique value, the procedure name can be replaced by the name of this value.

enum equility int{equal, nequal};

proc isEqual(out equility e, int, int);

nequal(num1, num2); //this indicative sentence means that "num1 is not equal to num2"

Yet another possibility is to define lexical enum listing a sequence of ***T*** words.

enum result {\<, ==, \> }; //signs “\<”, “==”, “\>” are admissible names in ***T***

func compare result(int &first, int &second);

Depending on the input values, compare returns “\>”, “==”, “\<”. Accordingly, its occurrence can be designated with the help of the following construct

\>(a,b); //means compare( a,b) produces “\>”

\<(a,b); //means compare( a,b) produces “\<”

==(a,b); //means compare( a,b) produces “==”

The next step of simplification of the above notation is possible with a special form of a comparison routine returning a lexical word. Its syntax is

info \<returned enum\>(\<param1\> \[, param2,...paramn\])

//\<returned_enum\> may be a named enum or an inline enum constructor {v1, v2, …}.

This kind of info statement can be written in the function-like notation for every number of parameters, or as a binary operator in case of two parameters and as a unary operator for a single parameter. The function isEqual() can be redefined as follows:

info {equal,nequal}(int,int);//equal, unequal are legal lexical words

num1 equal num2; //the indicative sentence means "num1 is equal to num2" binary operator

num1 nequal num2; //the indicative sentence means "num1 is not equal to num2" binary operator

equal (num1, num2); //the indicative sentence means "num1 is equal to num2" functional notation

nequal(num1, num2); //the indicative sentence means "num1 is not equal to num2" functional notation

The statement with one input parameter can be written in a function-like notation or a unary operator in a postfix or prefix form. The default form is prefix. The following info routine has to be produced during the comparison between the actual grass color and the predefined set of available colors.

enum Color {black, white, green, brown, yellow, red, orange};

info Color(Object); //prefix form

info Color(Object, out); //postfix form

green grass;

green(grass);

An unary postfix operator needs to be declared as:

info Color(Object, out); //second variant

grass green;

## Associations and Attributes

The common way of representing entities like a person consists of defining the class, whose components are a person’s attributes like age, position, clothing size etc. While this is very effective way of defining distinct entities, it is incorrect from the viewpoint of actually existing relations between persons and their attributes. The only parts of a real person are the person’s body parts and internal organs while all aforementioned attributes are external objects related to this person in one way or another.

***T*** provides the concept of association that allows referring to entities by their features and affiliations as “his mood”, “the smoking pipe of Hemmingway”, “a house in London”. Associations are the most fundamental kind of relationships. All other relationships like relations between an object and its parts, between a class and its method are based on this concept.

Associations are defined as relations between entities defined on the same level. The objects name and shirtSize are associated entities:

string name;

char shirtSize;

The relations between these entities can be expressed using the following two constructs:

- The horizontal qualifications between associated elements refer to the object shirtSize as name@shirtSize.

- The association constraint is used for expressing dependencies existing between association members. Thus, the meaning of the phrase “Peter’s shirt size is ‘M’” can be expressed as name(“Peter”)@\[shirtSize(“M”)\];

Alternatively, associations can be defined in the form of attributes, which reference the associated object only through the head entity. The following is the association between name and shirtSize expressed in the form of attributes.

string name \[char shirtSize;\];

name; //OK

name@shirtSize; //OK

shirtSize@name; //Wrong. shirtSize is not defined as a sovereign entity.

The number of attributes is unlimited and many of them can be referred to in the same sentence.

string name \[char shirtSize; Date birthDay\];

name(Robert)@\[shirtSize(“M”);birthDay(1.1.1980);\]

In most cases, associations are used for expressing dependencies between objects participating in the same algorithm. Consider the following example:

class Person {public: string name; char clothSize;...}

class Cloth {public: string clothKind; char clothSize;...}

proc measureClothSize(Person &person, Cloth &cloth, out char size);

proc buyCloth(Person &buyer, Cloth &cloth);

...

extern Person aPerson;

extern Cloth aCloth;

There are several ways to express the information “Peter bought a shirt of size M”. One is to define a respective info statement.

measureClothSize(Peter, Shirt, ‘M’);

Another way consists of redefining measureClothSize as an unnamed procedure and use its paramters in the association statement.

proc (Person &person, Cloth &cloth, out char size); //this unnamed procedure is identical to

// measureClothSize

Person(Peter)@\[cloth(Shirt),size(‘M’)\]; // first specification variant

Person(Peter)@cloth(Shirt)@size(“M”); // second specification variant

Below specifications are made with the help of object’s constraint (see section [2.15](#restrictions) for details).

aPerson.{name=”Peter”;clothSize=’M’;} // means: “aPerson’s name is Peter, its clothSize is M”

Alternatively, the same meaning can be expressed as

aPerson.{name=”Peter”}.clothSize==’M’;

Following phrase expresses the meaning “Peter bought a shirt of the size M”.

aPerson.{name=”Peter”}@\[aCloth.{clothKind(“shirt”); clothSize(‘M’) } \]

“A sheet of the size M was bought by Peter”. This phrase has almost the same meaning as before but still defers in details

aPerson.{name=”Peter”}@aCloth.{clothKind(“shirt”); clothSize(‘M’)};

Another version of the above sentence.

aPerson.{name=”Peter”}@aCloth. clothSize(“M”)@clothKind(“shirt”);

This method of expressing the same associations consists of explicitly binding them to the respective algorithms.

measureClothSize.person.{name=”Peter”;clothSize=’M’};

buyCloth.{ buyer.name(”Peter”);cloth.{clothKind(“shirt”);clothSize(‘M’) } };

The last sentence however looks pretty unnatural. We don’t say “bought shirt of size M by Peter” but rather “Peter bought a shirt of size M”. ***T*** allows exactly such expressions referencing a procedure by the name of its actual parameter with the help of “@@”

aPerson.{name(“Peter”)}@@buyCloth.{cloth.{clothKind(“shirt”);clothSize(‘M’) } }

## Applications

An application (usespace) is a code piece qualified by some entity, components of which are visible in this code piece. The entities defined inside the block can be referred with an application object followed by the double colon “::”, which can be omitted in certain cases. The qualifying object can be either class or instance.

class Obj {int ii; int c};

Obj obj;

obj::{ii = 4;};

All components and methods of an instance are original members of its application. Furthermore, it can be extended by additional references to its original members and procedures whose body referencing original members and methods, starting from or references

Obj::

{

proc someproc(){...};

int &aref := ii; //aref is reference to ii from instance of Obj

}

Obj::someproc(); //OK

Obj::aref;

obj::aref = 3; //OK

obj aref = 3; //wrong, a component can only be referred with “::”

obj::someproc(); //OK

obj someproc(); //OK, the same as before

A double-colon sign “::” is used exclusively for reference to application components. Differently from C++ it is not used for reference to the class members.

Among other, application are used for representation of *changes*. Changes are elementary procedures representing sequences of object’s states. Thus, a clench of a fist is a change of the fist, a turn of a fan is a change of a fan, the working of a motor is a change of a motor, a C++ program is a change of a C++ innate processor. The following code represents grows of an apple during some time.

class Apple

{

int size;

...

}

Apple apple;

apple.size = 20; //Admit the size in given in mm.

apple.size = 25; //The distance between events of

apple.size = 30; //size measurements is undefined

In ***T***, this change can be represented by the four alternative ways

apple::{size(20);size(25);size(30);} //an occurrence of change

apple::{proc grow(){size(20);size(25);size(30);}}//the declaration

proc apple::grow(){size(20);size(25);size(30);} //the alternative declaration

proc apple::grow()size::{(20);(25);(30);} //yet more optimized alternative declaration

apple::grow(); //an occurrence of this change

In case if the application’s name stays at the sentence begin, it can be used for referencing an event (procedure occurrence).

apple grow(); //OK

apple size=30; //Wrong! size is not an event

Changes are analogous to verbs in natural languages and can be used in active and passive forms. Thus, the sentence “Bob puts the cup on the table” can be expressed in ***T*** as follows

Bob put(table, cup);

The passive form of this sentence “the cup is put on the table by Bob” has following syntax:

cup + Bob::put(table,@); //”@” is the predefined reference to the object preceding +

Class methods referring no entities outside of this class are its inborn changes.

An application usespace may also be attached directly to the definition of a class. See [2.20](#classes-in-t-and-their-difference-from-c) for details.

## Components

A component is a part of some entity.

class Obj

{

int m1,m2,m3;

};

Obj obj;

obj.int comp; //comp is some int component of the instance obj

comp := obj.m2; // comp designates obj.m2;

Obj obj2;

comp := obj2.m2; //Wrong comp is not a component of obj2

Obj.int classcomp; // classcomp can be the part of any Obj instance

classcomp := obj.m2; //OK, the class component can refer whatever class instances

classcomp := obj2.m2; //OK

Members of a class are inborn components of this class.

## Restrictions

A restriction is an operation of constraining some object.

class numbers {int num1,num2;};

class restr:= numbers.{num1=1;num2=3} // restr is numbers with num1== 1; num2 == 3

restr vl;

numbers nInst1, nInst2;

nInst1.{num1 = 3;};

nInst2 = nInst1.{num2 = 4;} // num1 of nInst2 is equal 3, num2 is equal 4

Another kind of restriction is the specialization of procedures:

proc base(int k);

proc base_val:=base(3);

base_val(); //this is equivalent of base(3)

A value is a state of some object. It differs from its owner object by the constrained members or/and new methods, which refer exclusively the methods of the owner. Values can also be introduced as abstract entities without explicit specification of their features. The exact characteristics of the value null of the class bit are unknown at the declaration point.

class null := bit.{?};

## Grammar Structures 

***T*** uses a number of grammar structures including C++ like structures (“*if*”, “*while*”, “*for*”, “*do*”, “*switch*”, “*case*”, “*break*”, “*return*”, “*continue*”, “*goto*”). The main indicative sentence of ***T*** is the indicative equivalent of the call statement of C<sup>++</sup> with the following syntax

action,association,association..;

where association is between this action and its environment.

The sentence “I started to work during a rainfall” can be written by three ways:

I::work()@start@\[was;during(rainfall)\];

I::work()@start, was,during(rainfall);

I work()@start, was,during(rainfall);

Active and passive expression forms are allowed. Procedures representing actions can be expressed in either active or passive form. In the active form, the agent (actor) precedes the procedure:

Bob::put(table, cup); // active: "Bob puts the cup on the table"

In the passive form, the patient (affected object) is placed first, linked by + to the action, and referenced inside the parameter list via the predefined back-reference @ (or \_noun):

cup + Bob::put(table, @); // passive: "the cup is put on the table by Bob"

Alternatively, the patient may be separated as a leading sentence clause with “,” and referenced via \_noun as cup, Bob::put(table, \_noun);

## Embedded Text Constants

An embedded text constant is a literal string that is not parsed or interpolated. It is a value — a piece of text that can be passed to a lexer, a sentence, or any construct that expects text.

The syntax is:

text \<name\> = \<\<\<DELIM

... complete text ...

DELIM;

The \<\<\<DELIM is the opening marker. The text continues until a line that is **exactly** DELIM. The delimiter is user-chosen, so it can be any string including quotes, backslashes, and other special characters, without escaping.

**Example:**

text hello_cpp = \<\<\<CPP_END

void main() { printf("Hello World"); }

CPP_END;

Alternatively “\<\<\<” and “\>\>\>” without markers can be used as open and closing brackets.

text hello_cpp = \<\<\<

void main() { printf("Hello World"); }

\>\>\>

## Meta-specifications, lexers and sentences 

The failure of BNF in expressing the meaning of a program results from its restriction to the syntax specification. For instance, if there is a function call statement like “foo(a,b,3);” its structure can be described in BNF, but this specification will say nothing the way of processing this statement.

***T*** goes completely different way explicitly referencing the communicators exchanging texts in this language. The set of lexical generators and readers can be referenced through the predefined references \_reader and \_writer. The referenced entities can do miscellaneous things, though their only mandatory actions are that concerned with the generation and (or) reading a text composed in this language. The externally accessible function level of a communicator consists of lexical procedure, whose parameters are valid code items. Every code item has its lexical procedure what makes it possible to represent the language items as well as operations with them.

***T*** uses several meta-constructs for representation of the lexical structures. In essence, it is the conventional specifiers denoting functions, structs, unions, arrays with the only difference that its parameters are not simple strings but the lexical items.

The fundamental metaclass sentence defines classes of sequentially organized linguistic entities. While its syntax is similar to that of *struct*, member and type names may be omitted. Elements of sentence may be separated by one or more blanks, comments and the characters tabulation, new line, and carriage return.

The fundamental metaclass lexunion defines a union of lexical element.

The fundamental metaclass lexer is used for representation of lexical procedures, which are procedures, whose input parameters consists of the code items.

Let us consider the declaration of a C++ lexical procedure implementing a function call. Differently from C++, ***T*** allows reverse declaration order.

lexer implicit call(sentence callSentence); //The specifier implicit is explained below

sentence callSentence

{

lexword functionName;

sentence

{

“(“;

actParList;

“)”;

} parameterList;

}

sentence actParList

{

parameter par;

commaList..;

}

lexunion commaList

{

blanks;

“,”;

blanks;

parameter;

}

lexunion parameter

{

expression expr; //is not defined in this text

lexword name;

literal lit; //is not defined in this text

};

typedef “ ” blank;

lexunion blanks

{

void;

blank..;

} //optional blanks

sentence lexword //letword is a sequence of letters with a length of 1 to 20 bytes

{

letter;

lexunion

{

letter;

digit;

“\_”;

}.. rest\[0..19\]; //rest is a string, which can contain from 0 till 19 letters or digits.

}

Every communication context implicitly provides a built-in virtual module named lex containing all lexical structures known in project, which are those actually applied in the current communication (standard ***T*** syntax structures) as well as those explicitly declared and visible in the project. Inside lex, each lexer is exposed as a standard procedure whose occurrence is expressed according general rules. Thus, while the standard occurrence of the lexical procedure if described above is

if (a \< b) a = b;

Using the feature of lex module, its explicit procedure occurrence is

lex.if("if (a \< b) a = b;");

**Below is the list of all lexical constructs**

| sentence | a sequence of arbitrary lexical elements |
|----|----|
| lexphrase | a sequence of arbitrary lexical elements, differently from sentence possesses parameters |
| lexunion | a choice among lexical elements, tried in order |
| lexer | a lexical procedure whose parameters are code items |
| implicit | omits the lexer's name at invocation |
| .. | zero or more repetitions of the preceding element |
| void | the empty string |
| character | the basic class of all characters, including delimiters |

## Project Structure, Containers, and Visibility Rules

### File-System Based Container Hierarchy

A Language ***T*** project is organized as a hierarchical tree of named containers mapped directly onto the file system:

**Project Container(**project**)**: The root directory passed to the processor constitutes the top-level project container. All directories, files, and communicators belong to this root scope.

**Directory Containers(**directory**)**: Every subdirectory within the project directory is represented as a nested directory container whose parent scope is its enclosing directory (or the project container at the root).

**File Containers(**file**):** Every source file (.t or .txt) is represented as a file container whose parent scope is its enclosing directory container.

**Internal Containers** (namespace, communicator, class, struct, union, proc, event): are components of a file and so visible inside its scope. Unlike C/C++, ***T*** files are not isolated units requiring textual \#include directives, every file is a first-class named container addressable within the project hierarchy.

### Visibility of standard libraries

Any file whose base name begins with stdlib (e.g., stdlib.t, stdlib-1.t, stdlib-cpp.t) is designated as a standard library module. Within any directory, stdlib files are parsed and registered before regular user modules.

Every stdlib file container is automatically added to the visible scope list of all sibling files in the same directory as well as all nested subdirectories and their files.

Consequently, declarations inside stdlib files are directly accessible without qualification across the project, while still remaining explicitly addressable via their file container name (e.g., file2.Person).

### Name Resolution and Qualified Paths

Identifiers and dot-qualified paths are resolved according to the following rules:

1.  **Lexical Scope Lookup:** An unqualified identifier is searched first in the current container (namespace, class, proc, file), then recursively upward through enclosing parent containers (file → directory → project).

2.  **Imported/Visible Scope Lookup:** At each container level, if an identifier is not found in the container's own members, the resolver searches its attached visible scopes—including inherited base classes, stdlib file containers, and any communicator bound via \_reader.

3.  **Dot-Qualified Container Paths:** Any container starting from root directory can be traversed using the dot operator (.):

- dir_name.file_name.symbol resolves symbol inside file_name within dir_name.

- file_name.symbol resolves symbol directly from a sibling or project-level file container.

- instance.member or ClassName::member resolves members of applications, types and instances.

### Communicator Binding

**Predefined Discourse References:** Every file container implicitly defines the predefined discourse references I, you, \_reader, \_writer, \_read, and \_write.

**Explicit Communicator Assignment:** A file may specify its active reader and writer communicators at module scope:

\_reader := Cpp_processor;

\_writer := Programmer;

When \_reader is bound to a declared communicator, that communicator's scope is linked into the file's visible scopes, making the communicator's vocabulary and lexical rules directly accessible within the file.

### Two-Pass Semantic Verification

**Pass 1 (Declaration & Hierarchy Construction):** All stdlib files are processed first, followed by regular project files. All containers (directory, file, namespace, communicator, class, struct, union, enum, info, proc, event, lexical-rule) and declarations (instance, field, text) are registered in their respective scopes.

**Pass 2 (Cross-File Semantic Verification):** All references, dot-qualified paths, association chains (@), causal links (=\>), grammatical moods (# imperative vs. default indicative), parameter type compatibilities, and embedded text lexers (\<\<\< ... \>\>\>) are validated against the complete project symbol table.

### “Using” Directive

This directive allows any project file or namespace to be automatically visible in a file in the same way as stdlib files. The format of the directive is:

using container_path;

Internally directive is a lexer so it is as a command by default and doesn’t require the \# sign.

## Classes in *T* and their difference from C++

Unlike C++, *T* explicitly distinguishes between *inborn components* (intrinsic parts of a class) and *associated entities* or *application procedures* (external actions related to the class). In C++, member functions appear syntactically inside the class body as if they were physical parts of the object, even though they are external routines operating on an implicit this pointer.

C++ Representation

class Account

{

public:

const char\* owner;

double balance;

void deposit(double amount)

{

if (amount \> 0.0) { balance += amount; }

}

};

Account ac{"Alice", 100.0};

ac.deposit(15.0);

Under the hood, C++ translates deposit into an external function whose first parameter is an implicitly passed pointer to the Account instance:

void Account_deposit(Account\* acc, double amount)

{

if (amount \> 0.0) { acc-\>balance += amount; }

}

For *T* deposit is an associated procedure attached to the class via square brackets:

class Account

{

public:

const char\* owner;

double balance;

}

\[

proc deposit(Account &acc, double amount)

{

if (amount \> 0.0) { acc.balance += amount; }

};

\];

Account ac{"Alice", 100.0};

ac@deposit(15.0); // Indicative: expresses an occurrence (event) of deposit associated with ac

\#ac@deposit(15.0); // Imperative: commands execution of deposit on ac

Alternatively, *T* defines class methods as members of an application usespace attached directly to the class

class Account

{

public:

const char\* owner;

double balance;

}::

{

proc deposit(double amount)

{

if (amount \> 0.0) { balance += amount; }

};

};

Account ac{"Alice", 100.0};

ac::deposit(15.0); // Indicative: informs that deposit occurred on ac

ac deposit(15.0); // Indicative shorthand at the start of a sentence

\#ac::deposit(15.0); // Imperative: commands execution of deposit on ac

***T*** however, can emulate C++ notation it by storing an explicit procedure reference inside the class

// Bound to an associated procedure (from Representation 1):

class Account

{

public:

const char\* owner;

double balance;

proc deposit := it@deposit;

};

// Or bound to an application usespace procedure (from Representation 2):

class Account

{

public:

const char\* owner;

double balance;

proc deposit := it::deposit;

};

Account ac{"Alice", 100.0};

\#ac.deposit(15.0); // Imperative invocation using C++-like dot syntax

# Example representations 

This chapter is completely devoted to examples of non-executable representations, which are differed by their goals and composition rules from executable representations (programs). Essential differences between these two kinds of code can be seen in the following comparison.

1.  Purpose*.*

*Executable code.* Programs are sequences of instructions controlling behavior of code readers, which actually executes the actions designated by the code. The command “put the book on the table” means among other that a receiver of this message is able to take the requested book and put it in on the mentioned table.

*Non-executable code.* Narratives are pure data informing their readers about something. Generally, they do not require executable activity from the side of code readers. The sentence “the book is put on the table” implies no spatial, time or logical relations between its reader and the depictured process.

2.  Completeness.

*Executable code*. A program is a hierarchical structure of subroutines (functions), the lowest level of which consists of the low-level machine code executed by the physical computer’s processor. In order to execute a program, a computer has to know how to execute each its subroutine, i.e. it has to possess all implementations of all subroutines referred throughout execution. Even a single unrecognized machine code instruction will stop program’s execution and the same will occur after single invocation of a missing subroutine.

*Non-executable code.* In general, narratives require only prototypes of actions, while their implementation details are needed in rather exceptional cases. The phrase “the flight c367 is landing” delivers sufficient information to the persons awaiting this message, while detailed description of landing is necessary only in extraordinary cases.

3.  Directness is a consequence of completeness.

*Executable code.* The only relevant characteristic of an executable procedure foo is its implementation. The same is true for the software objects..

*Non-executable code.* The characteristics of environment are oft more important in non-executable code than those of a referred entity. Thus, the phrase “Bob is born” designates an event of the procedure give_birth but the detailed algorithm of this procedure is hardly of any interest in general case, while indirect associations like the date and the place of birth has to be required much more frequently.

Another example. The sentence “The travel was long and tiring” said nothing about the travel itself, but only about feeling associated with it and the time span it took.

4.  Type-centration*.*

*Executable code.* Implementation of instances tend to be defined in their types (classes and procedures), which normally express the complete understanding of the represented algorithm. Despite distinct instances of classes could be processed differently this is often viewed as the bad programming style.

*Non-executable code.* In general, each event can possess its own implementation. A procedure in non-executable code is normally an abstract procedure characterized by its parameters and attributes, while the detailed specification of its algorithm can be completely different for each its occurrence or a group thereof. Thus, events “Bob is born” and “John is born” refer to the same procedure give_birth but these events can be such different that they will require distinct descriptions of each case.

5.  Sequentiality*.*

*Executable code.* Programs are basically consecutive because their statements are processed by the same processing unit by default. Parallel algorithms are represented as sets of consecutively executed programs.

*Non-executable code.* Most algorithms occur in parallel while sequential algorithms are rather exception. “Roses grow in the garden” means the parallel grows of many roses on a particular place.

The presumption of this work is that the ontologies of event and time defined on the base of other approaches (Clark and Porter 1999; Oaklander 2004; Smith, Welty, and McGuiness 2004; etc.) are expressible in terms of the commonsense ontologies below.

## Parts of Speech

*Adjectives and Adverbs* are represented by info routines.

info {fair, unfair}(Object);

person Bill;

fair Bill;

*Prepositions* *about*, *below*, *from*, *out* are implemented with info statements. The following info statement characterizes the relationship between an entity and a container

info {from, none} (Object part, Object obj);

struct S{int i1,i2; float f;} //the container S includes i1, i2 and f

float from S; //designates “f from S”

int.. from S; //designates “i1 and i2 objects from S”

*Quantifiers* as *all*, *some*, *few* are represented with info routines. They are essentially relations between a heap and its subset.

info {all, many, some, few, undef} \<typename ***T***\>(heap\<***T***\> subset, heap\<***T***\> plurality);

Student.. campusStudents;

Student.. &distinguishedStudents;

Student.. &commonStudents;

distinguishedStudents few campusStudents;

commonSstudents many campusStudents;

Using the preposition *from* allows following definitions.

Object my_university; //includes buildings and persons

// unnamed heap including all students from my_university

Student.. from my_university;

// unnamed heap including some students from my_university

Student.. some Student.. from my_university;

// heap with a name stdnts, includes some students from my_university

Student.. some \$Student..\$allStdnts from my_university;

// the same as before

Student.. some allStdnts;

*Verbs* designate events (occurrences) of procedures. The basic construct used for expression of procedures is an application.

proc apple::grow(){size(20);size(25); //the declaration

apple::grow(); //an occurrence of this change

Verbs can be used in active and passive forms Thus, the sentence “Peter puts the cup on the table” can be expressed in ***T*** as follows:

Pete::put(table, cup);

The passive form of this sentence “the cup is put on the table by Pete” has the following syntax:

cup, Pete::put(table,\_noun); //\_noun is the predefined reference

General syntax of a sentence can be found in [2.16](#grammar-structures).

*Pronouns* are represented as references (temporary names) used to refer to an object. Such nouns as *neighbor*, *patient*, *chief* etc. are also references to real objects.

*Pluralities* are intended to represent the plural form of human languages. The phrase “children plant trees” will be translated to ***T*** as follows

child..::plant.. (tree..);

## Events

An event is an occurrence of a procedure. It consists of a change or a sequence of changes and inclusive events.

proc prc(); //declaration of the procedure prc

prc(); //unnamed event of prc

A change consisting of similar states represents a process of perpetuation of something, e.g., “a cat on a mat” means the place of the cat is not changed during observation time.

Representation of events essentially depends on the code form. While the event implementation (algorithm) is important in the imperative code, it is normally not true for the narrative representation. The general way of narratives consists of expressing relations between specified and related events. For example, the phrase “he came home at the end of the day” denotes a coincidental time between the process of someone coming home and the day ending occurring at this moment. The event (the day ending) is considered as being the longer of both processes. So the exact semantics of this phrase is that an event of coming home occurred somewhere *during* the ending of the day.

**The** phrase "I was at home" implies a connection in time of the event of me being at home relative to the event of producing this phrase.

The phrase “the train leaves at 15.00” means that the train departure occurs simultaneously with the clocks showing 15.00.

The phrase “Bill drove 15 hours” in turn means that the duration of Bill’s drive lasted the same amount of time as a clock needs to count 15 hours.

The declaration below introduces essential attributes of an event, which relate to the designated event in this or another way. The type event is a basic type, its definition is impossible without a recursion, so it is essentially a pseudo-declaration. The predefined reference it is used in the brackets for referring to the master object. The reference it.it allows referencing the master object of the encircling level and so on. The master object is the default first parameter.

proc event

\[

//Associated events start and finish are parts of the main event.

event &start; //start of the main event

event &finish; //finish of the main event

event &occur; //synonym of the main event

//An event ev is an independent event occurring simultaneously with the main event

info {was,is,will}(){};

info {at,false}(){event ev1};

info {lasts,false}(){event ev1;};

info {before,during,after}(){event ev};

//event enclosing includes the main event

info {in,false}(){event enclosing}

\[

//the following code define relations between respective events

( enclosing@start before it.it@start \|\|

enclosing@start during it.it@start)

&&

( enclosing@finish after it.it@finish \|\|

enclosing@finish during <it.it@finish> );

\]

info {on, near, in} (Place where, Object on_what); //3.2: a place on an object

info {on, in, outside} (Place where, Place enclosing); //3.5: a place on/inside a place

//following procedure compares the main event this with the time of the text production

Place place \[it.it on it;\]; //the place of events occurrence

\]

Grammar tenses establish a relationship between the time of producing the sentence by a code writer and a time of an event. The info statement registering the event’s tense can be defined as:

info {was,is,will}(){event ev}

{

extern event \_write;

if( \_write during ev )

return is;

elsif( \_write after ev )

return was;

else return will;

}

Bob::goto(cinema),\_v was; //means “Bob went to a cinema”

Bob::walk@\[be\](); //means “Bob walks”

Grammar tenses can be redefined as references in the body of the class event.

class event: proc

{

literal \_w := was(this); //past time

literal \_wi := will(this); //future time

literal \_p := is(this); //present time

}

Foo().\_w; //this event of Foo occurred in the past

## Time

A time (date-time) is a state of a clock. A clock is a device implementing four general procedures: count, stay, reset, stop. The procedure count refers to the counting procedures Second, Minute, Hour, Day, Month, Year, Era. The value stored in seconds, minutes, hours, days, months, years represents the current clock‘s time.

A state of a clock is an event of persisting a current state. The event finishes with the change of the smallest component (e.g., the state 1.1.2008 13:30:31 ends when a number of seconds changes to 32).

class Time

{

public:

//type integer is the language number consisting of digits

integer years,

months,

days,

hours,

minutes,

seconds;

time(){years = months = days = hours = minutes = seconds = 0;}

time(integer seconds = 0, integer minutes = 0,integer hours= 0,integer days= 0,

integer months = 0,integer years = 0);

}

class Clock;

//the following procedures are applications of a Clock

Clock::{

public:

Time\<\<\>\>; //elements of unnamed object can be referenced directly

proc Second ();

proc Minute (){for(seconds = 0; seconds \< 60; seconds++) Second();}

proc Hour (){for(minutes = 0; minutes \< 60; minutes++) Minute();}

proc Day (){for(hours = 0; hours \< 24; hours++) Hour();}

proc Month(integer ndays){for( days=0; days \< ndays; days++) Day();};

proc Year(bool leap_year = false);

proc Era() {for(years = 0;;years++) Year(years / 4 \* 4 == years)};

proc count() {Era();} //the counting procedure

proc stay(); //the staying (non-counting) procedure

proc reset() //resets time to null

proc stop(); //the stopping procedure

}

proc Clock::Year(bool leap_year = false)

{

months = 1; Month January(31);

months = 2; Month February(leap_year ? 29 : 28);

months = 3; Month March(31);

months = 4; Month April(30);

months = 5; Month May(31);

months = 6; Month June(30);

months = 7; Month July(31);

months = 8; Month August(31);

months = 9; Month September(30);

months = 10; Month October(31);

months = 11; Month November(30);

months = 12; Month December(31);

};

The event Ptime represents the passing time, which lasts the same time span as the attribute occurred.

class Ptime

{

public:

Time ptime;

extern Clock clk;

Ptime(event ev_begin, event ev_end)

{

Time t1 = clk.count()@\[it at ev_begin\];

Time t2 = clk.count()@\[it at ev_end;\];

ptime = t2 – t1;

}

Ptime(event occurred)

{

Time t1 = clk.count()@\[it at occurred@start\];

Time t2 = clk.count()@\[it at occurred@finish;\];

ptime = t2 – t1;

}

}

The class Ctime represents the current date-time, which has passed since the start of A.D.

event first_day_of_A_D; //the first day of A.D.

class Ctime

{

public:

Time ctime; //Ctime is the current date-time shown by some clock

Ctime(event ev):moment(ev)

{

ctime = \$Clock\$.count()@\[it at ev@start\] –

\$Clock\$.count()@\[it at first_day_of_A_D@start\];

}

}\[event moment;\];

The class age represents the age of an object at a query-point.

class age Time.years

\[

object aged; //the object whose age is queried

Ctime querypoint; //the time of the query

Ptime pt(aged@creation,querypoint@moment);

it == pt@years;

\]

I walk(),during(Ptime(.hour(3))); //I am walking during three hours

I walk@\[during(Ptime(.hours=3))\]; //the same

I walk()@start,at(Ctime(0, 15,13,15,11,2003));//I started to work at 13:15 15/11/2003

I walk(),finish@\[at(Ctime(13,15))\]; //the same as before

## Translation Examples

Below is the translation of several English phrases into ***T***. The phrases used here are originally defined in (Sowa 2010 Thematic Roles). They also can be found at <http://www.jfsowa.com/ontology/thematic.htm>

Example: “Diamonds were given to Ruby“.

class diamond;

human Ruby;

proc object::give(entity what, entity whom);

diamond.. + some::give.\_w(@, Ruby);

Example: “Mary waited until noon“.

proc human::wait(event ev) //wait period

human Mary;

event noon;

ev till noon@start;

ev was;

Mary wait.\_w(event@till(noon@start) );//alternative

Example “Mary waited three hours”.

Mary wait() ev;

Ptime hours(integer n) { ptime.hours = n; }

ev@\[was, during hours(3)\];

Example: “The truck was serviced for 5 hours“.

Worker someone;

class Truck; //dictionary definition

proc Worker::service(object served);

Truck truck; //the served truck

truck + someone::service.\_w(served(@)@during(Ptime(.hours = 5)));

Example: “Vehicles arrive at a station“.

class Place; //dictionary definition

class Vehicle::

{

proc arrive(Place target);

}

class Station : Place;

Vehicle.. arrive.. (\$Station\$);

Example: “The key opened the door“.

class Lock

{

class Keyhole{...};

Keyhole keyhole;

....

}

class Door

{

Lock lock;

....

};

class opened_door Door.{...}; //the Door state when it is opened

class closed_door Door.{...}; //the Door state when it is closed

class locked_door Door.lock.{...}; //the Lock locked the Door

class unlocked_door Doo.lock.{...};//the Lock unlocked the Door

Door::

{

proc locking(); //the process of door locking

proc unlocking (); //the process of door unlocking

proc opening(); //the process of door opening

proc closing(); //the process of door closing

};

class Key::{

proc insert(Lock.Keyhole);

enum Direction{left,right};

proc turn(enum Direction);

};

class Hole;

Object::

{

proc put(Object what,Hole into);

proc push(Object what);

}

Door door;

Key key;

key + some::put(@,door.keyhole);

key turn(right);

if( some::push(door) ) door::opening();

## Translation of a big sentence.

The following English sentence is translated to ***T***: “Back in 1969, when Grazyna Bialowas was 18 years old, she and a friend planted two rows of trees to beautify the state-owned cable factory that was the center of her world in the town of Ozarow, outside Warsaw.”

The most important thing needed for the translation is a vocabulary defining notions referred to in the translated text. This sentence refers to a lot of concepts such as *place*, *time*, *event, age, beautifullness, center, world, outside, ownership, tree, row, factory*. The complete definition of these notions requires a place far exceeding the size of this article, however the example might well be served also by the “light” definitions exposing only properties referred to in the example.

Each definition may contain two parts: the definition of components and the definition of attributes characterizing its environment. Most of the following definitions contain only the second part, similar to the definitions carried out on the natural language. Thus, the notion of *place* is defined by characterizing its attributes such as intime anchoring a place to the particular time and inplace representing the enclosing place.

class Place {/\*..\*/}

\[

event intime;

Place inplace;

\]

The class object is characterized by its location and its owner.

class object {/\*..\*/}

\[

Place location;

entity owner;

event creation; //the event of this object's creation

\]

The beautification criteria is defined with the help of two procedures. The first one decides whether this place is better/uglier than the other, and the procedure beautify defines the beatifying process.

info \<\<beauty_comparison\>\> {beauteous, ugly} (Place place1,Place place2);

proc beautify(Place bp,event beautification)

{

bp@intime(event@\[after,beautification\]), //bp after beautification

beauteous, //is beautifully then

bp@intime@(event@\[before,beautification\]);//before it

}

The following classes declare other entities referred to in the subject sentence

class human : object {/\*...\*/};

class plant{/\*...\*/};

class tree : plant;

class row\<typename T\> : heap\<T\>

{

row(integer count);

};

proc human::implant(plant what);

human Grazyna, a_friend;

Place cable_factory \[=:object@@owner(State)\];

class Sphere;

class World : Sphere

{

/\*..\*/

Place center; //the place at the center of this World

}

class Town : Place {/\*..\*/};

Town Ozarow;

The reference then is a reference to the event occurring previosly. For the sake of space, I omitted the complete definition of then, which is the past event.

class then :event \[event now@after(then)\]; //event then precedes event now 

The following info statement represents the criteria of being outside

info {far,near} (Place mainplace,Place otherplace);

The event Grazynas_act is the action performed by Grazyna and a friend.

event Grazynas_act \[during( Grazyna@age == 18)\]

{

{Grazyna,a_friend}.implant.. (tree.. @\[ from row\<tree\>..(2) \]);

//the unnamed event “age == 18 == true” is given directly not as a reference

}

Below is the translation of the sentence components

then(event@\[at(.years:=1969)\]),

Grazynas_act@\[it=:beautify().beautification;was,place(cable_factory)\];

Cable factory is the center of her world.

World@\[owner(Grazyna)\].center(cable_factory); cable_factory@inplace(Ozarow=:otherplace@\[mainplace(Warsaw),far\]);

The whole sentence can be represented by a single ***T*** sentence as follows.

then(event@\[at(.years:=1969)\]),

{ {Grazyna,a_friend}::implant.. (tree.. from row\<tree\>..(2)) }@

\[

during(Grazyna@age == 18);

it=:beautify().beautification; //it is the implicit reference to

was; //the master event

place

(

cable_factory @

\[

World @\[owner(Grazyna)\].center(it), //cable_factory is a center

inplace (Ozarow@\[near Warsaw\])

\]

)

\];
