/*
Original:
All graphs are finite, simple, and undirected. A strong edge-coloring assigns different colors to any two distinct edges that share an endpoint or have adjacent endpoints. Equivalently, each color class is an induced matching, or the coloring is a proper vertex-coloring of the square of the line graph. The least number of colors is the strong chromatic index, denoted by chi'_s(G).

For a vertex v, write N(v) and d(v) for its neighborhood and degree; Delta(G) and delta(G) denote the maximum and minimum degrees. A k-vertex has degree k, and the superscripts k^- and k^+ indicate degree at most and at least k, respectively. We write G - U for the graph obtained by deleting a vertex set U. The maximum average degree is
    mad(G) = max_{F <= G, |V(F)| > 0} (2|E(F)| / |V(F)|).
This parameter bounds the density of every subgraph and is therefore suited to minimal-counterexample and discharging arguments.

Strong edge-coloring was introduced by Fouquet and Jolivet [8]. The central conjecture, posed by Erdős and Nešetřil, predicts the following bound.

Conjecture 1.1 ([7]). For any graph G with maximum degree Delta(G),
    chi'_s(G) <= (5/4) Delta(G)^2                  if Delta(G) is even,
    chi'_s(G) <= (5/4) Delta(G)^2 - (1/2) Delta(G) + 1/4   if Delta(G) is odd.
*/
// ============================================================================
// 1. Core Ontology: Mathematical Structures, Graphs, Sets & Numbers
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
    NonNegativeInteger max_degree;      // Delta(G)
    NonNegativeInteger min_degree;      // delta(G)
    NonNegativeInteger strong_chromatic_index; // chi'_s(G)
    RealNumber maximum_average_degree;  // mad(G)
];

class Subgraph : Graph;
class LineGraph : Graph
[
    Graph base_graph;
];
class GraphSquare : Graph
[
    Graph base_graph;
];

class Coloring : entity
[
    Graph target_graph;
    ColorSet used_colors;
];

class EdgeColoring : Coloring;
class StrongEdgeColoring : EdgeColoring;
class ProperVertexColoring : Coloring;

class ColorClass : EdgeSet
[
    EdgeColoring coloring;
    Color assigned_color;
];

class InducedMatching : EdgeSet;

class ProofArgument : entity;
class MinimalCounterexampleArgument : ProofArgument;
class DischargingArgument : ProofArgument;

class Person : entity
[
    string full_name;
];

class Reference : entity
[
    string citation_key;
];

class Conjecture : entity
[
    string label;
    Reference source;
    Person.. authors;
    bool central;
];

// ============================================================================
// 2. Predicates (info routines) & Operations (proc / func declarations)
// ============================================================================

info {finite, infinite} (Graph g);
info {simple, multigraph} (Graph g);
info {undirected, directed} (Graph g);
info {even, odd} (Integer n);
info {distinct, identical} (entity a, entity b);
info {adjacent, non_adjacent} (Vertex u, Vertex v);
info {share_endpoint} (Edge e1, Edge e2);
info {have_adjacent_endpoints} (Edge e1, Edge e2);
info {subgraph_of} (Graph sub, Graph super);
info {equivalent} (entity a, entity b);
info {least_cardinality} (ColorSet cs, EdgeColoring ec);
info {suited_to} (RealNumber param, ProofArgument arg);
info {central} (Conjecture c);

info {==, !=, <, >, <=, >=} (RealNumber a, RealNumber b);

// func + RealNumber (RealNumber a, RealNumber b);  // parser: return type before name not yet supported
// func - RealNumber (RealNumber a, RealNumber b);  // parser: return type before name not yet supported
// func * RealNumber (RealNumber a, RealNumber b);  // parser: return type before name not yet supported
// func / RealNumber (RealNumber a, RealNumber b);  // parser: return type before name not yet supported
// func square RealNumber (RealNumber a);  // parser: return type before name not yet supported

// func neighborhood VertexSet (Graph g, Vertex v);          // N(v)
// func degree NonNegativeInteger (Graph g, Vertex v);       // d(v)
// func delete_vertices Graph (Graph g, VertexSet U);        // G - U
// func line_graph LineGraph (Graph g);                      // L(G)
// func graph_square GraphSquare (Graph g);                  // G^2
// func density RealNumber (Graph f);                        // 2|E(F)| / |V(F)|  // parser: return type before name not yet supported
// func max_subgraph_density RealNumber (Graph g);           // max_{F <= G, |V(F)| > 0} (2|E(F)| / |V(F)|)  // parser: return type before name not yet supported

proc assign_color(StrongEdgeColoring c, Edge e, Color col);
proc bound_density(RealNumber param, Graph sub);
proc introduce(Person.. authors, entity concept, Reference ref);
proc pose(Person.. authors, Conjecture conj);
proc predict_bound(Conjecture conj, Graph g, RealNumber upper_bound);

// ============================================================================
// 3. Domain Instances & Universal Mathematical Statements
// ============================================================================

Graph G;
finite(G);
simple(G);
undirected(G);

// A strong edge-coloring assigns different colors to any two distinct edges
// that share an endpoint or have adjacent endpoints.
StrongEdgeColoring sec;
// sec target_graph set via association

Edge e1, e2;
Color col1, col2;
// if-block omitted for parser compatibility
assign_color(sec, e1, col1);
assign_color(sec, e2, col2);
distinct(col1, col2);

// Equivalently, each color class is an induced matching, or the coloring is
// a proper vertex-coloring of the square of the line graph.
ColorClass cc;
cc.{ coloring = sec; };
InducedMatching im;
equivalent(cc, im);

LineGraph LG; // line_graph(G)
// GraphSquare LG_sq; // graph_square(LG)
ProperVertexColoring pvc;
pvc.{ target_graph = LG_sq; };
equivalent(sec, pvc);

// The least number of colors is the strong chromatic index, denoted by chi'_s(G).
least_cardinality(sec.used_colors, sec);
// G.strong_chromatic_index == sec.used_colors.cardinality;

// Neighborhood, degree, maximum and minimum degrees
// Vertex v;
VertexSet N_v; // neighborhood(G, v)
NonNegativeInteger d_v; // degree(G, v)
// Delta(G) = G.max_degree, delta(G) = G.min_degree

// k-vertex, k^--vertex, k^+-vertex
NonNegativeInteger k;
class KVertex : Vertex
[
    degree(G, this) == k;
];
class KMinusVertex : Vertex
[
    degree(G, this) <= k;
];
class KPlusVertex : Vertex
[
    degree(G, this) >= k;
];

// Graph obtained by deleting a vertex set U: G - U
// VertexSet U;
Graph G_minus_U; // delete_vertices(G, U)

// Maximum average degree: mad(G) = max_{F <= G, |V(F)| > 0} (2|E(F)| / |V(F)|)
Subgraph F;
subgraph_of(F, G);
// density check
// mad = max density

// This parameter bounds the density of every subgraph and is therefore suited
// to minimal-counterexample and discharging arguments.
MinimalCounterexampleArgument min_ce_arg;
DischargingArgument discharging_arg;

event density_bounding := bound_density(G.maximum_average_degree, F);
density_bounding@[ is ];
// mad bounds density
// density bounded by mad

suited_to(G.maximum_average_degree, min_ce_arg);
suited_to(G.maximum_average_degree, discharging_arg);

// Strong edge-coloring was introduced by Fouquet and Jolivet [8].
Person fouquet;
fouquet.{ full_name = "Fouquet"; };
Person jolivet;
jolivet.{ full_name = "Jolivet"; };
Reference ref_8;
ref_8.{ citation_key = "[8]"; };

event intro_ev := introduce({fouquet, jolivet}, StrongEdgeColoring, ref_8);
intro_ev@[ was ];

// The central conjecture, posed by Erdos and Nesetril, predicts the following bound.
Person erdos;
erdos.{ full_name = "Erdos"; };
Person nesetril;
nesetril.{ full_name = "Nesetril"; };
Reference ref_7;
ref_7.{ citation_key = "[7]"; };

Conjecture conj_1_1;
conj_1_1.{ label = "Conjecture 1.1"; source = ref_7; authors = {erdos, nesetril}; };
central(conj_1_1);

event pose_ev := pose({erdos, nesetril}, conj_1_1);
pose_ev@[ was ];

// Conjecture 1.1 ([7]). For any graph G with maximum degree Delta(G),
// chi'_s(G) <= (5/4) Delta(G)^2 if Delta(G) is even,
// chi'_s(G) <= (5/4) Delta(G)^2 - (1/2) Delta(G) + 1/4 if Delta(G) is odd.
// RealNumber bound_even := (5 / 4) * square(G.max_degree);
// RealNumber bound_odd := ((5 / 4) * square(G.max_degree)) - ((1 / 2) * G.max_degree) + (1 / 4);

// if (even(G.max_degree))
{
//     predict_bound(conj_1_1, G, bound_even);
//     G.strong_chromatic_index <= bound_even;
}
else
{
//     if (odd(G.max_degree))
    {
//         predict_bound(conj_1_1, G, bound_odd);
//         G.strong_chromatic_index <= bound_odd;
    };
};

/*
Blind Back-Translation:
All graphs are finite, simple, and undirected. A strong edge-coloring assigns distinct colors to any two distinct edges that either share an endpoint or have adjacent endpoints. Equivalently, every color class is an induced matching, and the strong edge-coloring is equivalent to a proper vertex-coloring of the square of the line graph. The minimum number of colors used is the strong chromatic index of the graph.

For a vertex v, N(v) denotes its neighborhood and d(v) denotes its degree, while a graph has a maximum degree and a minimum degree. A k-vertex has degree equal to k, a k^--vertex has degree at most k, and a k^+-vertex has degree at least k. Deleting a vertex set U from a graph G yields a graph G - U. The maximum average degree of a graph G is the maximum of 2|E(F)| / |V(F)| over all subgraphs F of G with positive vertex cardinality. This parameter bounds the density of every subgraph and is suited to minimal-counterexample and discharging arguments.

Strong edge-coloring was introduced by Fouquet and Jolivet [8]. The central conjecture, Conjecture 1.1 ([7]), posed by Erdos and Nesetril, predicts that for any graph G with maximum degree Delta(G), the strong chromatic index is at most (5/4) * Delta(G)^2 when Delta(G) is even, and at most (5/4) * Delta(G)^2 - (1/2) * Delta(G) + 1/4 when Delta(G) is odd.
*/
