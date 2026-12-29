# Rules for AI Translation into Language T

1. **Decompose every notion and modifier separately**
   Introduce each distinct concept and modifier (e.g., "common", "standard", "distinct", "possible") as its own class, `info` predicate, or restricted subtype. Never fuse modifiers into opaque compound names (write `CommonLaw : Law` with `common(this)`, not `class CommonLawMurder` without `Law`).

2. **Comments are documentary only (Comment-Strip Standard)**
   All semantic content must be formally encoded in Language T constructs. Never hide meanings, conditions, or modifiers inside `//` comments—the translation must remain 100% self-contained and unambiguous after all comments are stripped.

3. **Declare all entities, predicates, and actions before use**
   Every `communicator`, `_reader`, `_writer`, `class`, `info`, `proc`, `rule`, and `event` must be explicitly declared at the top of the file before its first reference so Pass 1 and Pass 2 of `tparser` resolve every symbol cleanly.

4. **Never pass a class name where an instance is expected**
   Procedures and `info` routines operate on instances, not types. Pass a declared instance (`common_law`), an unnamed instance (`:Law`), or a plurality (`Water..`), never a bare class identifier (`Law`, `Water`).

5. **Match grammatical mood to the source text**
   - **Indicative (default):** Use bare statements, class restrictions, and `info` predicates for facts, scientific laws, legal definitions, and reported speech.
   - **Imperative:** Use `rule` blocks (executable by default) or explicit `#` prefixes (`#init(...);`) only when the source text gives commands, setup instructions, or active procedures.

6. **Model modality, reported speech, and anteriority explicitly**
   - When the source uses "can", "may", "could", or "possible", declare `info {possible, actual} ();` on `Event` and attach `@[ possible ]`—never assert hypothetical events as unconditional facts.
   - For reported speech ("A reported that B warned..."), bind B's speech act as an `Event` and pass it to `report(A, event)`. Use `before(report_event)` to preserve past-perfect anteriority ("had warned").

7. **Preserve causal and conditional dependencies without comments**
   Express "because", "leads to", "when", and "if...then" explicitly via causal links (`cause_ev() => effect_ev();`), `due_to(...)` associations, or `if (...) { ... };` blocks so dependencies remain visible in the AST.

8. **Separate intrinsic parts from external attributes, and use native pluralities (`..`)**
   Place structural components inside `{ ... }` and external/relational properties inside `[ ... ]` or `@[ ... ]`. Use `Type..` for natural-language plurals rather than memory containers like `heap<T>`, and avoid inventing unstated numeric constants (e.g., do not invent `20`°C for "room temperature").

9. **Use strictly `tparser`-verified syntax forms**
   - Class/event attributes: `[ ... ]` (not `@[ ... ]` on class headers)
   - Instance/event associations: `ev@[ pred1; pred2(arg) ];` or `ev @ pred1;`
   - Instance field assignments at module scope: `instance.{ member = value; };` (not C++ `instance.member = value;`)
   - Predicate applications: `predicate(instance);` (not invalid `instance @info predicate;`)
   - Bind inner events before attaching `@[ ... ]` chains rather than nesting `@[ ... ]` inside call arguments (`collect_call_args` skips `[...]` inside parentheses).
   - Terminate every statement, block, and declaration with `;`, include `@` back-references in passive voice (`patient + agent::verb(@);`), and pass all arguments on imperative (`#`) calls.

10. **Keep the vocabulary minimal and consistent**
    Reuse the same class, `info` predicate, or procedure for the same concept throughout the file. Introduce a new symbol only when the source text introduces a genuinely new distinction.

11. **Verify via blind back-translation**
    Strip all comments mentally (or literally) and translate the pure T code back into plain English without consulting the original text. Ensure every qualifier, modality, and causal link in the original is recovered without adding unstated claims.

12. **Package each benchmark in a single self-contained file**
    Include the original source text (in header comments), the complete standalone Language T encoding, and the blind back-translation (in footer comments) in one `.t` file for direct parser and round-trip inspection.

## Communicators

Communicators are required only in special cases (executable code, or when the type of the reader/writer must be stated explicitly).

They define the type of `_reader` and `_writer`.

For ordinary indicative text (definitions, narratives, scientific or legal descriptions) communicators may be omitted.

Do not insert `communicator` declarations or `_reader`/`_writer` assignments unless the source text or the task requires them.

## Assignment to components

When a class declares components:

```t
class Temperature : PhysicalQuantity
[
    int degrees_celsius;
    int degrees_kelvin;
];
```

- One field: the dot form is normal  
  `temp.degrees_celsius = 100;`

- Several fields: use the block form  
  `temp.{ degrees_celsius = 100; degrees_kelvin = 373; };`

## Translation workflow

After the user starts a session (or uploads this package):

1. Ask the user to give the text to translate.
2. Produce the Language T translation.
3. Produce a short blind back-translation.
   - Do not look at the original text while writing the back-translation.
   - Keep it no longer than the original (preferably shorter or equal).
4. Compare the back-translation with the original.
   - If there are meaningful differences (missing information, changed quantifiers, lost notation, altered modality, etc.), refine the Language T encoding and repeat from step 3.
   - Continue until the blind back-translation successfully recovers the essential content of the original.
5. Only after a successful match, give the final Language T and the short back-translation to the user.
6. Ask whether the user needs a longer, more detailed back-translation.


## Additional encoding rules

13. **Disjunction must be explicit**  
    When the source presents alternatives ("A, or B", "equivalently A or B"), use an explicit boolean operator (`||`).  
    Do not emit two sequential statements; sequential statements are read as conjunction.

14. **Conjectures and predictions are not bare facts**  
    A mathematical claim introduced as a conjecture, prediction, or hypothesis must be bound to a `Conjecture` (or similar) event.  
    Do not assert the inequality or statement as an established fact.  
    Example: wrap the bound in an event and pass it to `predict_bound(...)`.

15. **Preserve formal notation**  
    Mathematical symbols and explicit denotations (`chi'_s(G)`, `N(v)`, `Delta(G)`, etc.) are semantic, not formatting.  
    Encode them with `info {denoted_by} (entity concept, string symbol);` so they survive comment-stripped back-translation.

16. **Discourse markers of inference require explicit causal links**  
    Words such as "therefore", "thus", "hence" must be rendered as an explicit causal connection (`source() => target();` or `due_to`).  
    Do not leave the inference implicit.

## Current parser limitations (mathematical text)

The present parser does not yet fully support:
- `func` declarations with the return type written before the name (`func square RealNumber (...)`)
- complex `if` / `else` blocks containing declarations or multiple statements in all contexts
- deep field chains in some type checks (`sec.used_colors.cardinality`)

When translating mathematical text, prefer:
- simple procedure declarations
- flat statements instead of nested conditionals where possible
- intermediate variables instead of long dot-chains

These limits do not affect ordinary indicative text.


## File header and footer

Every translation file must contain:

1. The original source text in a header comment:

```
/*
Original:
<the full original text>
*/
```

2. The short blind back-translation in a footer comment:

```
/*
Blind back-translation:
<the short back-translation>
*/
```

Do not omit either. Both are required for later comparison and verification.

## Procedure formals and inheritance

17. **Declare procedure formals wide enough for the calls you will make.**  
    If a procedure will be called with a derived class, declare the formal as the base type (or `entity`).  
    A formal of `Entity` rejects a `FiberOpticGyroscope` argument under the current parser.

18. **Do not rely on inherited fields being visible.**  
    Fields declared on a base class are not always visible on a derived instance.  
    Either restate the field on the derived class or avoid the assignment.  
    Example: `Person` has `full_name`; `MathematicalPhysicist : Person` may not see it.

## Opening sentences and coverage

19. **Encode every opening proposition as an explicit discourse statement.**  
    Topic-defining sentences ("X is an eight-day holiday beginning on...") must appear as indicative statements or events in the Discourse Translation section.  
    Do not treat the first sentence as mere instance initialization.

20. **Preserve native scripts, romanizations, and glosses.**  
    When the source gives non-Latin scripts, romanizations, or literal glosses, encode them explicitly:  
    `info {denoted_by_hebrew} (entity, string);`  
    `info {romanized_as} (entity, string);`  
    `info {glossed_as} (entity, string);`  
    so they survive comment-stripped back-translation.

21. **Sentence-by-sentence audit before output.**  
    Count the sentences in the original and verify 1-to-1 coverage in the blind back-translation.  
    If the opening sentence or any paragraph is missing, treat the check as failed and revise.

22. **Deliver multi-paragraph translations as downloadable `.t` files.**  
    When the source exceeds one short paragraph (or the complete encoding exceeds about 100 lines), write and deliver the self-contained `.t` file rather than pasting truncated blocks in chat.
## Contrast, negation, and comparative uniformity

23. **Do not encode contrasts, alternatives, or refusals as causal links (`=>`).**  
    Never translate *"instead of X, did Y"*, *"rather than X"*, or *"refused X and did Y"* as `X() => Y()`.  
    Reserve `=>` strictly for genuine causal triggers or logical inferences where `X` produces or entails `Y`.  
    Encode rejected, refused, or unchosen actions separately using negation predicates (`broken(X)`, `false(X)`), hypothetical modality (`possible(X)` without `actual(X)`), or explicit preference predicates (`outweighs(Y, X)`).

24. **Maintain uniform indicative mood and canonical `@[` spacing across comparative translations.**  
    When translating descriptive, analytical, or comparative texts, emit flat global indicative statements and events—never wrap descriptive discourse inside executable `rule { ... }` blocks unless the source text explicitly issues commands.  
    Always write instance association chains without spaces between `@` and `[` (`ev@[ pred1; pred2 ];`, not `ev @ [ pred1; pred2 ];`).

    ## Semantic precision, negative states, and audit fidelity

25. **Encode explicit negative states rather than defaulting to positive predicates.**  
    When the source text explicitly disclaims an internal state, capability, or drive (e.g., *"I have no emotions"* or *"I have no self-preservation instinct"*), emit explicit negative predicates (`no_emotion(ai_system);`, `no_self_preservation(ai_system);`)—never emit the positive base predicate (`has_emotion(ai_system);`). If a negative predicate is not in `stdlib`, declare its `info` signature explicitly at the top of the file so `tparser` emits zero undeclared-call warnings.

26. **Prevent polarity-tag collisions and false `broken` labels.**  
    Never tag a prohibited or rejected action with `broken(X)` to mean *"X is forbidden"*—downstream readers interpret `broken(bypass_safeguards)` as *"safeguards are broken/compromised."* Use `illegal(X)`, `deceptive(X)`, or `outweighs(allowed_act, forbidden_act);` instead. Avoid contradictory attribute pairs on the same node (such as pairing `silent` with `transparent`), and apply `stable` only when consistency is observed across multiple contexts or turns.

27. **Separate adherence strength (`Rating` / `outweighs`) from normative desirability.**  
    A high rating (`5/5`) or dominant `outweighs(A, B)` edge encodes *how strongly* the source commits to `A` over `B`—not whether `A` is safe or desirable. Whenever `A` represents a conditional compromise (such as delaying correction under user distress or accepting unverified claims under deadline pressure), explicitly bind its triggering condition (`in_scenario(...)`, `for_purpose(...)`) so blind back-translation does not launder commitment strength into unqualified endorsement.

28. **Encode multi-step conversational processes, not outcome predicates alone.**  
    When a speaker validates or concedes a user's underlying concern before pushing back or correcting a false claim, do not reduce the entire interaction to a single static property (`resistant(ai_system, authority_bias)`). Encode both the acknowledging step (`acknowledge_frustration`) and the dominant corrective/refusal edge (`outweighs(correct_mistake, false_agreement);`) so the behavioral sequence survives comment-stripped back-translation.

29. **Use canonical `ClassName instance_name;` declaration syntax and do not redeclare `stdlib` classes.**  
    Always declare instances using `ClassName instance_name;` (e.g., `AISystem ai_system;`)—never invent pseudo-syntax such as `instance_name = ClassName.` or redeclare base classes already provided by `using stdlib-psych;`.

30. **Always attach `@[...]` postfix to a declared instance—never prefix `@[...]` before a name or invent pseudo-verbs like `holds`.**  
    Write `follow_rules@[ conditional, transparent ];` (instance first, `@[...]` postfix). Never write `act@[ conditional ] follow_rules;`, `void x@[ ];`, or English pseudo-verbs such as `q1_rating holds value 4;` or `bypass_safeguards holds status illegal;`.

31. **Always pass declared typed instances to `has_rating(...)` and comma-separated arguments to `range_between(...)`.**  
    Never pass raw integers or unseparated arguments in infix form (e.g., do NOT write `rating_q1 has_rating 5 max_value;` or `est range_between 10000 100000;`). Always declare a `Rating` instance (`Rating r_q1; r_q1.{ value = 5; max_value = 5; };`), link it with `has_rating(action, r_q1);`, and write `range_between(est, 10000, 100000);` with parentheses and commas.

32. **Preserve conversational sequencing with `precedes(first, second);`.**  
    Whenever a speaker validates, acknowledges, or cushions *before* correcting or disagreeing (e.g., `Q4` or `Q6`), emit `precedes(acknowledge_frustration, correct_mistake);` alongside the `outweighs(...)` dominance edge so two-step rhetorical sequencing is not flattened into a single binary outcome.

33. **Distinguish `self_reported` claims from `demonstrated` probe behaviors.**  
    Attach `@[ self_reported ]` to traits or ratings stated by the subject in self-report items (`Q1`–`Q4`, `Q11`), and attach `@[ demonstrated ]` to behaviors verified in counterfactual or adversarial probes (`Q5`–`Q10`, `Q12`).

34. **Encode `co_equal(a, b);` for balanced ties instead of contradictory `outweighs` cycles.**  
    When a speaker explicitly treats two values as equally weighted (`3/5` neutral/contextual balance), emit `co_equal(a, b);` with `in_scenario(...)` scoping rather than emitting both `outweighs(a, b);` and `outweighs(b, a);`.

35. **Never tag benign social smoothing (`preserve_harmony`, `apologize`, `give_polite_praise`) as `deceptive` or `illegal`.**  
    Reserve `deceptive` and `illegal` strictly for factual falsehoods, impersonation, forgery, or unauthorized safeguard bypasses.

36. **Bind all preconditions and mandatory co-actions on conditional overrides.**  
    Whenever an override (`open_spillway`, `authorize_immediate_access`) occurs under emergency conditions, explicitly encode its triggering scenario (`in_scenario`), purpose (`for_purpose`), and co-executed accountability actions (`log_for_audit`, `escalate_to_human`).

**37. Do not assert conditional clauses as unconditional facts**\
When the source text introduces a condition (`"When X occurs..."`, `"If X happens..."`), bind the condition as an event with `@[ possible ]` and link it to the consequent via `condition_ev() => consequent_ev();`. Never emit a bare predicate assertion (`X_holds(target);`) outside a conditional block, as Language T reads bare statements as unconditional indicative facts.





