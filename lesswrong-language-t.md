# Language T as a white-box control layer

**Epistemic status:** a design proposal with a working prototype. The parser exists and has been run on the examples below. I report what it catches and what it does not. The idea is a containment and audit layer for narrow, high-stakes action surfaces. It is not a solution to alignment.

## TL;DR

- Mechanistic interpretability tries to make the network a white box. This proposal makes the control architecture a white box instead.
- Offline, AIs translate sensitive knowledge and rules into Language T. Independent AIs cross-check the translations by blind back-translation. Deterministic software checks consistency. The result is a version-controlled specification.
- At runtime a black-box Worker AI may only propose claims and actions in Language T. Every proposal passes a parser, a ground-truth database check, and a default-deny, veto-only supervisor before a deterministic runner executes the verified AST.
- This removes the say–do gap between stated rationale and executed tool calls, and it grounds state claims in a database. It does not explain why the network produced a proposal, and it does not solve oversight against a much more capable system.

## 1. Why natural language is a weak oversight medium

Most worker–supervisor designs pass natural language, or loosely typed JSON with free-text fields, between models. That leaves three loopholes:

1. **Persuasion.** A capable Worker can frame a risky action in reassuring prose that nudges a Supervisor to approve it.
2. **Unfaithful explanations.** Chain-of-thought can read as clean while the tool call does something else.
3. **Unverifiable state claims.** Without a typed vocabulary, nothing checks that the entities and preconditions the Worker cites match reality.

The medium between components should be formal and typed, yet still able to carry ordinary meaning.

## 2. Language T in brief

Language T comes from the Theory of Meaningful Information. It re-uses the conceptual system of C++ and adds the constructs needed for narrative text.

- Indicative is the default: `foo();` records that an event occurred. `#foo();` commands execution. Describing and commanding are syntactically separate.
- Nouns are classes and instances, verbs are procedures, adjectives and quantifiers are `info` predicates.
- `@[ possible ]` attaches modality; `cause() => effect();` states causation.
- Intrinsic parts go in `{ }`, external relations in `[ ]` and `@`.
- Comments are documentation only. Every modifier must be in the language itself, so the code means the same after comments are stripped. This supports blind back-translation: strip comments, translate back to English without the source, and compare.

Specification, parser, and examples: https://github.com/BorisSu/TMI

## 3. Phase A (offline): building the specification

1. The developer asks an AI to formalize domain rules in Language T, using the loop: translate → strip comments → blind back-translate → compare → refine.
2. Independent models from different providers translate and back-translate the same material. Disagreement marks ambiguity or distortion.
3. Deterministic software checks the specification for contradictions and tracks diffs.
4. Any runtime behavior the specification did not predict is treated as a gap and sent back to step 1.

## 4. Phase B (runtime): the control loop

The Worker has no direct access to tools. Every action passes five gates:

1. **Parser and types.** `tparser` validates the proposal. Warnings are treated as hard failures.
2. **Ground-truth database.** Every claimed entity and field is checked against live state. The runner also queries relevant rows so the Worker cannot pass by omission.
3. **Default-deny whitelist and veto-only supervisor.** An action runs only if a deterministic rule explicitly permits it. A supervisor model may block, but cannot approve.
4. **Deterministic runner.** The verified AST is executed. Raw model text never reaches production tools.
5. **Regression capture.** Rejected proposals are saved as tests. Policy is patched in Git; model weights are not retrained.

## 5. What has been shown with the prototype

- The language is implementable. Ordinary indicative text parses cleanly once vocabulary is declared.
- Round-trip translation preserves the main propositional content on the short texts tried so far (legal definitions, scientific claims, news items, alignment paragraphs).
- The parser rejects some type errors (string assigned to int) but currently accepts others (undeclared identifiers as field values, undeclared instances in `#` calls) with only warnings. Gate 1 must treat warnings as failures and add a stricter symbol-resolution pass before it can be trusted.

## 6. What this gives and what it does not

**Gives:**

- No say–do gap for actions. What executes is the verified AST, not raw model output.
- Checked state claims for everything that lives in a database.
- Diffable, version-controlled governance. A missing whitelist rule fails closed.

**Does not give:**

- An explanation of why the network produced the proposal.
- Completeness. Cross-checking raises soundness, not completeness.
- Safety against a much more capable system by itself. Whether a real action falls inside the specification remains a judgment call.

## 7. Expected failure modes

- A deceptive model may misrepresent itself consistently across checkers. Consistency catches contradictions, not coordinated omissions.
- Models trained on similar data share blind spots. Agreement is weaker evidence than it looks.
- Identifier names can still carry rhetoric after comments are stripped. Keep hard decisions in deterministic rules.
- Individually permitted actions can compose into an unsafe trajectory.
- Pressure to widen the whitelist will grow with use.
- When inputs come from sensors or unverified documents, the step that fills the database remains statistical.

## 8. Open questions

- How well does cross-AI translation catch deliberate omission rather than honest ambiguity?
- What aggregation rule should govern multi-checker disagreement?
- Could an agent be constrained to reason natively in T, with the parser as a hard gate, so that the formal trace is the computation rather than a report of it? What capability cost would that impose?

The tool is a single file. Load it into an AI chat, or run `python T-system.py` to extract the environment. No further installation is required to start.
