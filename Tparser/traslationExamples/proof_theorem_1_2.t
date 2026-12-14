/*
Original:
2 Proof of Theorem 1.2
To prove Theorem 1.2, we need two lemmas on systems of distinct representatives and polynomials. Let S_1, ..., S_n be n subsets of S; a system of distinct representatives (SDR) for them is a set {s_1, ..., s_n} ⊆ S where s_i ∈ S_i and s_i ≠ s_j for i ≠ j.

Lemma 2.1 (Hall’s marriage theorem [9]). The sets S_1, ..., S_n have an SDR if and only if |⋃_{i ∈ I} S_i| ≥ |I| for every I ⊆ {1, ..., n}.
For a polynomial P = P(x_1, ..., x_n), let deg(P) denote its degree and [x_1^{k_1} ⋯ x_n^{k_n}] P the coefficient of the indicated monomial.

Lemma 2.2 (Combinatorial Nullstellensatz [1]). Let F be a field and P ∈ F[x_1, ..., x_n]. Suppose deg P = ∑_{i=1}^n k_i, where k_i ≥ 0, and [x_1^{k_1} ⋯ x_n^{k_n}] P ≠ 0. For any sets S_i ⊆ F with |S_i| > k_i, there exist s_i ∈ S_i such that P(s_1, ..., s_n) ≠ 0.
Suppose that Theorem 1.2 is false and choose a counterexample H with the fewest vertices. Then H is connected, Δ(H) ≤ 6, mad(H) < 26/5, and every graph H − U with U ≠ ∅ has a strong 45-edge-coloring. A strong coloring of H − U is a partial strong coloring of H: if two retained edges have adjacent endpoints in H, the joining edge also lies in the induced subgraph H − U. Erasing selected colors preserves this property.
*/
// ============================================================================
// 1. Core Ontology: Mathematical Structures, Sets, Algebra & Graph Coloring
// ============================================================================

class Number : entity;
class Integer : Number;
class NonNegativeInteger : Integer;
class RealNumber : Number;
class RationalNumber : RealNumber;

class Set : entity
[
    NonNegativeInteger cardinality;
];

class EmptySet : Set;
class IndexSet : Set;
class Field : Set;
class PolynomialRing : Set
[
    Field base_field;
];

class Sequence : entity
[
    NonNegativeInteger length;
];

class Element : entity;
class Monomial : Element;
class Polynomial : Element
[
    NonNegativeInteger degree;
];

class SystemOfDistinctRepresentatives : Set;

class Vertex : entity;
class VertexSet : Set;

class Edge : entity
[
    Vertex endpoint_1;
    Vertex endpoint_2;
];
class EdgeSet : Set;

class Color : entity;
class ColorSet : Set;

class Graph : entity
[
    VertexSet V;
    EdgeSet E;
    NonNegativeInteger max_degree;
    RealNumber maximum_average_degree;
];

class Subgraph : Graph
[
    Graph supergraph;
];

class InducedSubgraph : Subgraph;

class Coloring : entity
[
    Graph target_graph;
    ColorSet used_colors;
];

class EdgeColoring : Coloring;
class StrongEdgeColoring : EdgeColoring;
class PartialStrongEdgeColoring : EdgeColoring;

class Statement : entity
[
    string label;
    string title;
    Reference source;
];

class Theorem : Statement;
class Lemma : Statement;

class Reference : entity
[
    string citation_key;
];

class Proof : entity
[
    Statement target;
];

class Counterexample : Graph
[
    Statement falsified_statement;
];

class Property : entity;

// ============================================================================
// 2. Predicates (info routines) & Operations (proc declarations)
// ============================================================================

info {in_set} (Element elem, Set container);
info {subset_of} (Set sub, Set super);
info {distinct, identical} (entity a, entity b);
info {denoted_by} (entity concept, string symbol);
info {iff} (event ev1, event ev2);
info {for_all} (entity var, Set domain);
info {exists} (entity var, Set domain);
info {true, false} (Statement stmt);
info {fewest_vertices} (Graph g, Statement context);
info {connected, disconnected} (Graph g);
info {adjacent, non_adjacent} (Vertex u, Vertex v);
info {retained} (Edge e, Subgraph sub);
info {selected} (Color c);
info {preserves} (event action, Property prop);

info {==, !=, <, >, <=, >=} (RealNumber a, RealNumber b);

proc prove(Statement target);
proc need(Statement.. prerequisites, Proof context);
proc define(entity symbol, entity meaning);
proc suppose(event hypothesis);
proc choose(entity chosen, Set domain);
proc union_over(IndexSet I, Sequence family, out Set result);
proc monomial_coefficient(Polynomial P, Monomial mon, out Element coeff);
proc evaluate_polynomial(Polynomial P, Sequence args, out Element val);
proc delete_vertices(Graph g, VertexSet U, out InducedSubgraph sub);
proc erase_colors(Coloring col, ColorSet selected_cols);
proc has_sdr(Sequence subsets, out SystemOfDistinctRepresentatives sdr);
proc has_strong_coloring(Graph g, NonNegativeInteger k_colors, out StrongEdgeColoring sec);

// ============================================================================
// 3. Domain Instances & Formal Mathematical Definitions
// ============================================================================

// Section header & goal
Theorem thm_1_2;
thm_1_2.{ label = "Theorem 1.2"; };

Proof proof_thm_1_2;
proof_thm_1_2.{ target = thm_1_2; };

// "To prove Theorem 1.2, we need two lemmas on systems of distinct representatives and polynomials."
Lemma lemma_2_1;
Lemma lemma_2_2;
need({lemma_2_1, lemma_2_2}, proof_thm_1_2); //error set literal counted as extra arguments

// Definition of System of Distinct Representatives (SDR)
Set S;
NonNegativeInteger n;
Sequence S_family;
S_family.{ length = n; };
denoted_by(S_family, "S_1, ..., S_n");

Set S_i;
subset_of(S_i, S);

SystemOfDistinctRepresentatives sdr;
subset_of(sdr, S);
denoted_by(sdr, "{s_1, ..., s_n}");

NonNegativeInteger idx_i, idx_j;
Element s_i, s_j;
Set S_j;
in_set(s_i, S_i);
distinct(idx_i, idx_j) => distinct(s_i, s_j);

// Lemma 2.1 (Hall's marriage theorem [9])
Reference ref_9;
ref_9.{ citation_key = "[9]"; };
lemma_2_1.{ label = "Lemma 2.1"; title = "Hall's marriage theorem"; source = ref_9; };

IndexSet index_range;
denoted_by(index_range, "{1, ..., n}");
IndexSet I;
subset_of(I, index_range);

Set union_S_I;
union_over(I, S_family, union_S_I);
denoted_by(union_S_I, "\bigcup_{i \in I} S_i");

event sdr_exists_ev := has_sdr(S_family, sdr);
event hall_condition_ev := union_S_I.cardinality >= I.cardinality;
hall_condition_ev@[ for_all(I, index_range) ];
iff(sdr_exists_ev, hall_condition_ev);

// Polynomial notation: P = P(x_1, ..., x_n), deg(P), [x_1^{k_1} ... x_n^{k_n}] P
Sequence x_vars;
x_vars.{ length = n; };
denoted_by(x_vars, "x_1, ..., x_n");

Polynomial P;
denoted_by(P, "P(x_1, ..., x_n)");
denoted_by(P.degree, "deg(P)");

Monomial target_monomial;
denoted_by(target_monomial, "x_1^{k_1} ... x_n^{k_n}");
Element mon_coeff;
monomial_coefficient(P, target_monomial, mon_coeff);
denoted_by(mon_coeff, "[x_1^{k_1} ... x_n^{k_n}] P");

// Lemma 2.2 (Combinatorial Nullstellensatz [1])
Reference ref_1;
ref_1.{ citation_key = "[1]"; };
lemma_2_2.{ label = "Lemma 2.2"; title = "Combinatorial Nullstellensatz"; source = ref_1; };

Field F;
Element zero_F;
denoted_by(zero_F, "0");

PolynomialRing F_poly_ring;
F_poly_ring.{ base_field = F; };
denoted_by(F_poly_ring, "F[x_1, ..., x_n]");
in_set(P, F_poly_ring);

NonNegativeInteger k_i;
NonNegativeInteger sum_k_i;
denoted_by(sum_k_i, "\sum_{i=1}^n k_i");
k_i >= 0;

Set S_i_F;
subset_of(S_i_F, F);
S_i_F.cardinality > k_i;

Sequence s_tuple;
s_tuple.{ length = n; };
in_set(s_i, S_i_F);

Element P_eval;
evaluate_polynomial(P, s_tuple, P_eval);
denoted_by(P_eval, "P(s_1, ..., s_n)");

event nullstellensatz_hyp := P.degree == sum_k_i && distinct(mon_coeff, zero_F);
event nullstellensatz_conc := distinct(P_eval, zero_F);
nullstellensatz_conc@[ exists(s_i, S_i_F) ];
nullstellensatz_hyp() => nullstellensatz_conc();

// Proof by contradiction setup
// "Suppose that Theorem 1.2 is false and choose a counterexample H with the fewest vertices."
event thm_false_ev := false(thm_1_2);
suppose(thm_false_ev);

Counterexample H;
H.{ falsified_statement = thm_1_2; };
fewest_vertices(H, thm_1_2);
thm_false_ev() => choose(H, Counterexample);

// Properties of minimal counterexample H
// "Then H is connected, \Delta(H) <= 6, mad(H) < 26/5, and every graph H - U with U != \emptyset has a strong 45-edge-coloring."
connected(H);
denoted_by(H.max_degree, "\Delta(H)");
H.max_degree <= 6; //error deep field access

denoted_by(H.maximum_average_degree, "mad(H)");
RationalNumber bound_26_5;
denoted_by(bound_26_5, "26/5");
H.maximum_average_degree < bound_26_5; //error deep field access

VertexSet U;
EmptySet empty_set;
distinct(U, empty_set);

InducedSubgraph H_minus_U;
delete_vertices(H, U, H_minus_U);
denoted_by(H_minus_U, "H - U");

NonNegativeInteger colors_45;
denoted_by(colors_45, "45");
StrongEdgeColoring sec_H_minus_U;
event sub_has_45_sec := has_strong_coloring(H_minus_U, colors_45, sec_H_minus_U);
thm_false_ev() => sub_has_45_sec();

// Partial strong coloring property
// "A strong coloring of H - U is a partial strong coloring of H: if two retained edges have adjacent endpoints in H, the joining edge also lies in the induced subgraph H - U."
PartialStrongEdgeColoring psec_H;
psec_H.{ target_graph = H; }; //error inheritance field not visible on derived class
define(sec_H_minus_U, psec_H);

Edge e1, e2, joining_edge;
Vertex v1, v2;
retained(e1, H_minus_U);
retained(e2, H_minus_U);
e1.{ endpoint_1 = v1; };
e2.{ endpoint_1 = v2; };
joining_edge.{ endpoint_1 = v1; endpoint_2 = v2; };

event adj_endpoints_ev := adjacent(v1, v2);
event joining_in_sub_ev := in_set(joining_edge, H_minus_U.E);
adj_endpoints_ev() => joining_in_sub_ev();

// "Erasing selected colors preserves this property."
Property partial_strong_coloring_prop;
ColorSet selected_colors;
Color sel_c;
selected(sel_c);
in_set(sel_c, selected_colors);

event erase_ev := erase_colors(psec_H, selected_colors);
preserves(erase_ev, partial_strong_coloring_prop);

/*
Blind Back-Translation:
2 Proof of Theorem 1.2
To prove Theorem 1.2, two lemmas are needed (lemma_2_1 and lemma_2_2). Given a set S and n subsets S_1, ..., S_n <= S, a system of distinct representatives (SDR) {s_1, ..., s_n} <= S has s_i in S_i with s_i != s_j whenever i != j.

Lemma 2.1 (Hall's marriage theorem [9]). The family S_1, ..., S_n has an SDR if and only if |\bigcup_{i \in I} S_i| >= |I| for all I <= {1, ..., n}.
For a polynomial P = P(x_1, ..., x_n), deg(P) denotes its degree and [x_1^{k_1} ... x_n^{k_n}] P denotes the coefficient of the monomial x_1^{k_1} ... x_n^{k_n}.

Lemma 2.2 (Combinatorial Nullstellensatz [1]). Let F be a field and P in F[x_1, ..., x_n]. If deg(P) = \sum_{i=1}^n k_i (with k_i >= 0) and [x_1^{k_1} ... x_n^{k_n}] P != 0, then for any subsets S_i <= F satisfying |S_i| > k_i, there exist s_i in S_i such that P(s_1, ..., s_n) != 0.
Suppose Theorem 1.2 is false, and choose a counterexample H with the fewest vertices. Consequently, H is connected, \Delta(H) <= 6, mad(H) < 26/5, and for every U != \emptyset, the induced subgraph H - U has a strong 45-edge-coloring. A strong edge-coloring of H - U is a partial strong edge-coloring of H: if two retained edges in H - U have adjacent endpoints in H, the joining edge also belongs to the edge set of H - U. Erasing selected colors preserves this property.
*/
